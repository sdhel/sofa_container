"""单件可容纳性预检与结果独立自检。"""
from typing import List, Set, Tuple

from domain.models import CalculateOptions, ContainerType, Item
from .errors import ValidationError, NoSolutionError
from .geometry import TOL, _overlap_3d
from .state import ContainerState


def precheck_items(items: List[Item], options: CalculateOptions):
    """检查单件是否可被至少一个可用柜型容纳。"""
    if not options.container_types:
        raise ValidationError("请至少选择一种货柜类型")
    g2 = max(0.0, options.gap) / 2.0
    for it in items:
        feasible = False
        reasons = []
        for ct in options.container_types:
            L = ct.length - max(0.0, options.door_reserve)
            W, H = ct.width, ct.height
            fits = any(
                dx + 2 * g2 <= L + TOL and dy + 2 * g2 <= W + TOL and dz + 2 * g2 <= H + TOL
                for (dx, dy, dz) in it.orientations
            )
            if fits and (not options.enforce_weight or it.weight <= ct.max_weight + TOL):
                feasible = True
                break
            if not fits:
                reasons.append(f"{ct.name}内尺寸不足")
            elif options.enforce_weight and it.weight > ct.max_weight + TOL:
                reasons.append(f"{ct.name}超重({it.weight}kg>{ct.max_weight}kg)")
        if not feasible:
            raise NoSolutionError(
                f"部件「{it.part.name}」无法放入任何所选柜型：{'；'.join(reasons)}。"
                "请更换/新增更大柜型，或减小间隙与门端预留。"
            )


def verify_solution(solution: List[Tuple[ContainerType, ContainerState]], items: List[Item],
                    options: CalculateOptions) -> List[str]:
    """独立自检：重放每个柜内所有摆放，验证全部硬约束。"""
    by_id = {it.id: it for it in items}
    violations: List[str] = []
    seen: Set[str] = set()
    g = max(0.0, options.gap)
    g2 = g / 2.0
    for c_idx, (ct, state) in enumerate(solution, start=1):
        ps = state.placements
        if options.enforce_weight and sum(by_id[p.item_id].weight for p in ps) > ct.max_weight + TOL:
            violations.append(f"第{c_idx}柜超重")
        for i, p in enumerate(ps):
            it = by_id.get(p.item_id)
            if it is None:
                violations.append(f"第{c_idx}柜存在未知部件 {p.item_id}")
                continue
            if p.item_id in seen:
                violations.append(f"部件「{it.part.name}」被重复装载")
            seen.add(p.item_id)
            dims = (p.dx, p.dy, p.dz)
            if dims not in it.orientations:
                violations.append(f"第{c_idx}柜「{it.part.name}」朝向不合法")
            L = ct.length - max(0.0, options.door_reserve)
            if (p.x < g2 - TOL or p.y < g2 - TOL or p.z < g2 - TOL or
                    p.x + p.dx + g2 > L + TOL or p.y + p.dy + g2 > ct.width + TOL or
                    p.z + p.dz + g2 > ct.height + TOL):
                violations.append(f"第{c_idx}柜「{it.part.name}」越界")
            for q in ps[i + 1:]:
                if _overlap_3d((p.x, p.y, p.z, p.dx, p.dy, p.dz),
                               (q.x, q.y, q.z, q.dx, q.dy, q.dz), g):
                    violations.append(f"第{c_idx}柜「{it.part.name}」与其他部件重叠")
            if options.enforce_stack:
                # 校验支撑与承压
                check = ContainerState(ct, options, c_idx - 1)
                check.placements = [r for r in ps[:i]]
                info = check._supporters_and_coverage(p.x, p.y, p.dx, p.dy, p.z)
                if info is None:
                    violations.append(f"第{c_idx}柜「{it.part.name}」悬空/支撑不足")
                else:
                    supporters, area_by_pid, _ = info
                    for sp in supporters:
                        if sp.part.max_load_weight is not None and sp.supported_load > sp.part.max_load_weight + TOL:
                            violations.append(f"第{c_idx}柜「{sp.part.name}」超过承压上限")
                        if sp.part.max_stack_layers is not None and (p.depth - sp.depth) > sp.part.max_stack_layers:
                            violations.append(f"第{c_idx}柜「{sp.part.name}」超过堆码层数上限")
    if len(seen) != len(items):
        violations.append(f"存在未装下的部件：{len(items) - len(seen)} 件")
    return violations
