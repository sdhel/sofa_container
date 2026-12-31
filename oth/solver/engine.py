"""计算主入口：校验 -> 展开 -> 多方案求解择优 -> 自检 -> 结构化结果。"""
import math
import time
from typing import List, Dict, Any, Tuple

from domain.models import (
    CalculateOptions, ContainerType, Item, expand_items, apply_flat_only, dict_to_options,
)
from .errors import ValidationError, NoSolutionError
from .geometry import STRATEGIES
from .strategies import (
    _solve_single_type, _solve_mixed, _uniform_orientation_variants,
)
from .verification import precheck_items, verify_solution
from .report import (
    _assign_load_order, _position_desc, _breakdown, build_warnings, build_explanations,
)


def calculate(raw: Dict[str, Any], ct_lookup: Dict[str, ContainerType]) -> Dict[str, Any]:
    """主入口：校验 -> 展开 -> 求解 -> 自检 -> 结构化结果。"""
    start = time.monotonic()
    set_count = int(raw.get("set_count", 0))
    parts_raw = raw.get("parts") or []
    if set_count <= 0:
        raise ValidationError("沙发套数须为大于 0 的整数")
    if not parts_raw:
        raise ValidationError("请至少录入一个沙发部件")

    options = dict_to_options(raw, ct_lookup)
    apply_flat_only(options)
    if any(p.qty_per_set <= 0 for p in options.parts):
        raise ValidationError("每套部件数量须为正整数")
    if any(min(p.length, p.width, p.height) <= 0 for p in options.parts):
        raise ValidationError("包装尺寸须大于 0")
    if options.gap < 0 or options.door_reserve < 0:
        raise ValidationError("间隙与门端预留不能为负数")

    base_items = expand_items(set_count, options.parts)
    precheck_items(base_items, options)

    strategies = STRATEGIES.get(options.strategy, STRATEGIES["balanced"])
    if not options.height_first:
        strategies = [(s, c) for (s, c) in strategies if c != "HIGH"] or strategies
    # 规模较大时自动收敛策略数，保证响应时间
    if len(base_items) > 180 and len(strategies) > 4:
        strategies = strategies[:4]
    if len(base_items) > 350 and len(strategies) > 2:
        strategies = strategies[:2]
    fast_strategies = STRATEGIES["fast"] if options.height_first else [
        (s, c) for (s, c) in STRATEGIES["fast"] if c != "HIGH"
    ] or STRATEGIES["fast"]
    deadline = start + max(3.0, min(options.max_runtime_seconds, 120.0))

    # 朝向规整时，按型号生成「全平放 / 全横放」两种统一朝向方案参与择优，消除个别突兀旋转
    variants = _uniform_orientation_variants(base_items) if options.uniform_orientation else [base_items]

    # candidates 元素为 (方案, 对应的部件实例集合)，以便自检使用与方案一致的朝向约束
    candidates: List[Tuple[List[Tuple[ContainerType, Any]], List[Item]]] = []
    for variant in variants:
        if len(options.container_types) >= 2:
            for ct in options.container_types:
                res = _solve_single_type(ct, variant, options, strategies, deadline)
                if res:
                    candidates.append(([(ct, st) for st in res], variant))
            mixed = _solve_mixed(variant, options, fast_strategies, deadline)
            if mixed:
                candidates.append((mixed, variant))
            mixed_util = _solve_mixed(variant, options, fast_strategies, deadline, by_util=True)
            if mixed_util:
                candidates.append((mixed_util, variant))
        else:
            ct = options.container_types[0]
            res = _solve_single_type(ct, variant, options, strategies, deadline)
            if res:
                candidates.append(([(ct, st) for st in res], variant))

    if not candidates:
        raise NoSolutionError(
            "未能找到可行装货方案。可尝试：允许套装跨柜拆分、增大可用柜型/数量、"
            "放宽承压或堆叠限制、减小预留间隙，或改用更大货柜。"
        )

    # 若当前柜数高于理论下界，对最大柜型做一次更精细的重算，争取进一步减少柜数
    total_vol = sum(it.volume for it in base_items) / 1e9
    total_wt = sum(it.weight for it in base_items)
    max_ct = max(options.container_types, key=lambda c: c.volume_m3)
    lb = max(1, math.ceil(total_vol / max_ct.volume_m3 - 1e-9))
    if options.enforce_weight and max_ct.max_weight > 0:
        lb = max(lb, math.ceil(total_wt / max_ct.max_weight - 1e-9))
    if (min(len(c) for c, _ in candidates) > lb and len(base_items) <= 300
            and time.monotonic() < deadline):
        refine_deadline = min(deadline, time.monotonic() + 6.0)
        for variant in variants:
            refined = _solve_single_type(max_ct, variant, options, STRATEGIES["thorough"][:8], refine_deadline)
            if refined:
                candidates.append(([(max_ct, st) for st in refined], variant))

    def rank(entry):
        cand = entry[0]
        total_v = sum(ct.volume_m3 for ct, _ in cand)
        used_v = sum(st.used_volume for _, st in cand) / 1e9
        util = used_v / total_v if total_v else 0.0
        if options.objective == "min_volume":
            return (total_v, len(cand), -util)
        return (len(cand), total_v, -util)

    solution, items = min(candidates, key=rank)
    violations = verify_solution(solution, items, options)

    by_id = {it.id: it for it in items}
    containers_out = []
    total_used_volume = 0.0
    total_used_weight = 0.0
    total_capacity_volume = 0.0
    color_map: Dict[int, int] = {}
    for c_idx, (ct, state) in enumerate(solution, start=1):
        total_capacity_volume += ct.length * ct.width * ct.height / 1e9
        _assign_load_order(state)
        placements_out = []
        for p in sorted(state.placements, key=lambda x: x.load_order):
            it = by_id[p.item_id]
            total_used_volume += p.dx * p.dy * p.dz / 1e9
            total_used_weight += it.weight
            if it.part_index not in color_map:
                color_map[it.part_index] = len(color_map)
            placements_out.append({
                "position_desc": _position_desc(p, ct, options),
                "item_id": p.item_id,
                "part_index": it.part_index,
                "part_code": it.part.code,
                "part_name": it.part.name,
                "set_index": it.set_index,
                "copy_index": it.copy_index,
                "color_index": color_map[it.part_index],
                "x": round(p.x, 1), "y": round(p.y, 1), "z": round(p.z, 1),
                "dx": round(p.dx, 1), "dy": round(p.dy, 1), "dz": round(p.dz, 1),
                "weight": it.weight,
                "depth": p.depth,
                "load_order": p.load_order,
            })
        used_v = state.used_volume / 1e9
        used_w = state.total_weight
        containers_out.append({
            "index": c_idx,
            "container": ct.to_dict(),
            "effective_length": round(state.L, 1),
            "item_count": len(placements_out),
            "set_ids": sorted({by_id[p.item_id].set_index for p in state.placements}),
            "used_volume_m3": round(used_v, 3),
            "volume_utilization": round(used_v / (ct.length * ct.width * ct.height / 1e9) * 100, 2),
            "used_weight_kg": round(used_w, 2),
            "weight_utilization": round(used_w / ct.max_weight * 100, 2) if ct.max_weight else 0,
            "placements": placements_out,
        })

    total_item_volume = sum(it.volume for it in items) / 1e9
    warnings = build_warnings(options, violations)
    depths = sorted({p["depth"] for c in containers_out for p in c["placements"]})
    max_depth = max(depths) if depths else 1
    explanations = build_explanations(options, solution, containers_out, max_depth)

    return {
        "success": True,
        "elapsed_seconds": round(time.monotonic() - start, 2),
        "explanations": explanations,
        "summary": {
            "set_count": set_count,
            "total_items": len(items),
            "total_volume_m3": round(total_item_volume, 3),
            "total_weight_kg": round(sum(it.weight for it in items), 2),
            "container_count": len(containers_out),
            "container_breakdown": _breakdown(containers_out),
            "total_capacity_volume_m3": round(total_capacity_volume, 3),
            "total_used_volume_m3": round(total_used_volume, 3),
            "volume_utilization": round(total_used_volume / total_capacity_volume * 100, 2) if total_capacity_volume else 0,
            "total_used_weight_kg": round(total_used_weight, 2),
            "weight_utilization": round(total_used_weight / sum(ct.max_weight for ct, _ in solution) * 100, 2),
            "strategy": options.strategy,
        },
        "containers": containers_out,
        "self_check": {"passed": len(violations) == 0, "violations": violations},
        "warnings": warnings,
    }
