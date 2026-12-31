"""多策略单柜填充、单/多柜型求解与统一朝向变体。"""
import time
import copy
from collections import Counter
from typing import List, Dict, Any, Optional, Tuple

from domain.models import CalculateOptions, ContainerType, Item, Placement
from .geometry import TOL, _item_sort_key
from .state import ContainerState


def _quality_score(state: ContainerState) -> float:
    """规整度与稳定性评分：各型号主朝向(众数)占比 + 高层侧向支撑度。"""
    ps = state.placements
    if not ps:
        return 0.0
    by_part: Dict[str, List[Tuple[float, float, float]]] = {}
    for p in ps:
        key = p.part.code or p.part.name
        by_part.setdefault(key, []).append((p.dx, p.dy, p.dz))
    mode_ori = {idx: Counter(oris).most_common(1)[0][0] for idx, oris in by_part.items()}
    boxes = [(p.x, p.y, p.z, p.dx, p.dy, p.dz) for p in ps]
    uniform = 0
    stab = 0
    upper = 0
    for i, p in enumerate(ps):
        if (p.dx, p.dy, p.dz) == mode_ori[p.part.code or p.part.name]:
            uniform += 1
        if p.z > state.g2 + TOL:
            upper += 1
            stab += state.side_support_count(p.x, p.y, p.z, p.dx, p.dy, p.dz, boxes[:i])
    return (uniform / len(ps)) + 0.3 * (stab / upper if upper else 1.0)


def _better_state(cand: ContainerState, best: ContainerState) -> bool:
    vc, vb = cand.used_volume, best.used_volume
    # 装货量差异明显时以体积为主；接近时优先更规整、更稳的排布
    if abs(vc - vb) > 0.02 * max(vc, vb, 1.0):
        return vc > vb
    qc, qb = _quality_score(cand), _quality_score(best)
    if abs(qc - qb) > 1e-6:
        return qc > qb
    if vc != vb:
        return vc > vb
    return len(cand.placements) > len(best.placements)


def _make_placement(state: ContainerState, item: Item, pos, load_order: int) -> Placement:
    x, y, z, dx, dy, dz, depth, _ = pos
    return Placement(
        item_id=item.id, container_index=state.container_index,
        x=x, y=y, z=z, dx=dx, dy=dy, dz=dz,
        load_order=load_order, depth=depth, part=item.part,
    )


def _fill_one_container(
    ct: ContainerType,
    items: List[Item],
    options: CalculateOptions,
    strategies: List[Tuple[str, str]],
    deadline: float,
    container_index: int = 0,
    units: Optional[List[List[Item]]] = None,
) -> ContainerState:
    """用多种策略分别尝试装满一个柜，取装填体积最大的结果。"""
    best: Optional[ContainerState] = None
    for sort_rule, score_rule in strategies:
        if time.monotonic() > deadline:
            break
        state = ContainerState(ct, options, container_index)
        order = 0
        if units is not None:
            # 套装不拆分：按套逐个尝试，失败则整套回滚
            unit_key = _item_sort_key(sort_rule)
            unit_scores = [sum(unit_key(it) for it in u) / max(1, len(u)) for u in units]
            for u_idx in sorted(range(len(units)), key=lambda i: unit_scores[i]):
                if time.monotonic() > deadline:
                    break
                snap = state.snapshot()
                ok = True
                for it in sorted(units[u_idx], key=_item_sort_key(sort_rule)):
                    pos = state.find_best_position(it, score_rule)
                    if pos is None:
                        ok = False
                        break
                    state.add(it, _make_placement(state, it, pos, order + 1), pos[7])
                    order += 1
                if not ok:
                    state.restore(snap)
        else:
            for it in sorted(items, key=_item_sort_key(sort_rule)):
                if time.monotonic() > deadline:
                    break
                pos = state.find_best_position(it, score_rule)
                if pos is None:
                    continue
                state.add(it, _make_placement(state, it, pos, order + 1), pos[7])
                order += 1
        if best is None or _better_state(state, best):
            best = state
    return best or ContainerState(ct, options, container_index)


def _group_units(items: List[Item]) -> List[List[Item]]:
    groups: Dict[int, List[Item]] = {}
    for it in items:
        groups.setdefault(it.set_index, []).append(it)
    return list(groups.values())


def _solve_single_type(
    ct: ContainerType,
    items: List[Item],
    options: CalculateOptions,
    strategies: List[Tuple[str, str]],
    deadline: float,
) -> Optional[List[ContainerState]]:
    remaining = list(items)
    result: List[ContainerState] = []
    limit = options.max_per_type.get(ct.id) if options.max_per_type else None
    while remaining:
        if time.monotonic() > deadline:
            return None
        if limit is not None and len(result) >= int(limit):
            return None
        units = _group_units(remaining) if not options.allow_split_set else None
        state = _fill_one_container(
            ct, remaining, options, strategies, deadline,
            container_index=len(result), units=units,
        )
        if not state.placements:
            return None
        placed = {p.item_id for p in state.placements}
        remaining = [it for it in remaining if it.id not in placed]
        result.append(state)
    return result


def _solve_mixed(
    items: List[Item],
    options: CalculateOptions,
    fast_strategies: List[Tuple[str, str]],
    deadline: float,
    by_util: bool = False,
) -> Optional[List[Tuple[ContainerType, ContainerState]]]:
    """贪心组合多种柜型：默认每轮选装下体积最大，by_util 时选单柜利用率最高（更省小柜）。"""
    remaining = list(items)
    result: List[Tuple[ContainerType, ContainerState]] = []
    used_count: Dict[str, int] = {}
    while remaining:
        if time.monotonic() > deadline:
            return None
        best_pair = None
        best_state: Optional[ContainerState] = None
        best_score = -1.0
        for ct in options.container_types:
            limit = options.max_per_type.get(ct.id) if options.max_per_type else None
            if limit is not None and used_count.get(ct.id, 0) >= int(limit):
                continue
            units = _group_units(remaining) if not options.allow_split_set else None
            st = _fill_one_container(
                ct, remaining, options, fast_strategies, deadline,
                container_index=len(result), units=units,
            )
            if not st.placements:
                continue
            if by_util:
                score = st.used_volume / max(1.0, st.capacity_volume)
                if best_state is None or score > best_score:
                    best_score, best_state, best_pair = score, st, ct
            elif best_state is None or _better_state(st, best_state):
                best_state, best_pair = st, ct
        if best_state is None:
            return None
        placed = {p.item_id for p in best_state.placements}
        remaining = [it for it in remaining if it.id not in placed]
        result.append((best_pair, best_state))
        used_count[best_pair.id] = used_count.get(best_pair.id, 0) + 1
    return result


def _uniform_orientation_variants(items: List[Item]) -> List[List[Item]]:
    """按部件类型生成两种统一朝向方案：平放(最长边顺柜长X) 与 横放(最长边顺柜宽Y)。"""
    groups: Dict[int, List[Item]] = {}
    for it in items:
        groups.setdefault(it.part_index, []).append(it)
    variants = []
    for mode in ("length", "width"):
        out = []
        for group in groups.values():
            oris = group[0].part.orientations()
            if mode == "length":
                main = max(oris, key=lambda o: (o[0], -o[1], -o[2]))
            else:
                main = max(oris, key=lambda o: (o[1], -o[0], -o[2]))
            for it in group:
                cp = copy.copy(it)
                cp.orientations = [main]
                out.append(cp)
        variants.append(out)
    return variants
