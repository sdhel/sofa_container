"""装货顺序编排、通俗位置说明、柜型统计与结果解释文案。"""
from typing import List, Dict, Tuple

from domain.models import CalculateOptions, ContainerType, Placement
from .state import ContainerState


def _assign_load_order(state: ContainerState) -> List[Placement]:
    """按现场装柜可行性编排装货序号：先里后外(x升序)、同排先下后上(z升序)、先左后右(y升序)。"""
    ordered = sorted(state.placements, key=lambda p: (round(p.x / 50.0), p.z, p.y, p.x))
    for idx, p in enumerate(ordered, start=1):
        p.load_order = idx
    return ordered


def _position_desc(p: Placement, ct: ContainerType, options: CalculateOptions) -> str:
    """生成装货工可读的通俗位置说明。约定从门端朝柜内看，Y小为左、Y大为右。"""
    L = ct.length - max(0.0, options.door_reserve)
    W = ct.width
    cx, cy = p.x + p.dx / 2.0, p.y + p.dy / 2.0
    depth_txt = "底层" if p.depth <= 1 else f"第{p.depth}层(叠放)"
    x_txt = "最里侧" if cx < L / 3.0 else ("门端侧" if cx > 2.0 * L / 3.0 else "中部")
    y_txt = "靠左" if cy < W / 3.0 else ("靠右" if cy > 2.0 * W / 3.0 else "居中")
    return f"柜内{x_txt} · {y_txt} · {depth_txt}"


def _breakdown(containers_out) -> str:
    counts: Dict[str, int] = {}
    for c in containers_out:
        name = c["container"]["name"]
        counts[name] = counts.get(name, 0) + 1
    return " + ".join(f"{n}×{name}" for name, n in counts.items())


def build_warnings(options: CalculateOptions, violations: List[str]) -> List[str]:
    """依据约束开关、预留大小与自检违规生成告警列表。"""
    warnings = []
    if not options.allow_split_set:
        warnings.append("已启用「套装不拆分」：同一套沙发各部件均在同一货柜，可能产生更多空隙。")
    if not options.enforce_weight:
        warnings.append("未启用载重约束：请人工核对各柜实际重量是否超过限重。")
    if not options.enforce_stack:
        warnings.append("未启用堆叠/承压约束：请现场确认叠放安全。")
    if options.gap >= 20 or options.door_reserve >= 200:
        warnings.append("预留间隙或门端预留较大，空间利用率会相应降低。")
    if violations:
        warnings.append("结果自检发现问题，请复核方案：" + "；".join(violations[:5]))
    return warnings


def build_explanations(options: CalculateOptions,
                       solution: List[Tuple[ContainerType, ContainerState]],
                       containers_out, max_depth: int) -> List[str]:
    """生成层数差异、朝向、稳定性、高度利用与柜型组合的可解释性说明。"""
    explanations = []
    depths = sorted({p["depth"] for c in containers_out for p in c["placements"]})
    if len(depths) > 1:
        hs = sorted({round(p["dz"]) for c in containers_out for p in c["placements"]}, reverse=True)
        max_h = round(max(ct.height for ct, _ in solution))
        over = sorted(((int(max_h // max(1, h)) + 1, h) for h in hs),
                      key=lambda t: (t[0], -t[1]))
        ex = (f"例如 {over[0][1]}mm 叠 {over[0][0]} 层 = {over[0][0] * over[0][1]}mm 超过柜内高 {max_h}mm"
              if over else "部分叠放还受每件承压上限限制")
        explanations.append(
            f"层数为何不同：柜内高 {max_h}mm，部件摆放高度有 {'/'.join(str(h) for h in hs[:4])}mm，"
            f"叠加层数受「柜内高」与「承压上限」共同限制（{ex}），"
            f"因此堆叠 {depths[0]}～{max_depth} 层不等，均满足安全约束。"
        )
    if options.uniform_orientation:
        explanations.append("同型号部件已统一朝向，系统自动比较「全平放」与「全横放」后选用更省空间的一种，避免个别横竖混放。")
    if options.edge_stability and max_depth >= 2:
        explanations.append("第 2 层及以上优先靠柜壁或紧邻已放货物，避免悬在中间，运输更稳。")
    if options.height_first:
        explanations.append("已优先利用柜内高度：同一区域先向上叠满再横向展开，减少平铺浪费。")
    if not options.allow_vertical:
        explanations.append("全部平放（最小边作高度、不竖立），更省空间且叠放更稳。")
    if len(options.container_types) >= 2:
        short_cts = [c.name for c in options.container_types if c.height < 2500]
        if short_cts and any(ct.height >= 2500 for ct, _ in solution):
            obj_txt = {"balanced": "兼顾柜数与空间", "fewest_containers": "最少柜数",
                       "min_volume": "最省空间"}.get(options.objective, "兼顾柜数与空间")
            explanations.append(
                f"柜型说明：{'、'.join(short_cts)} 内高较低（一般只能叠 2 层）且内长较短，"
                f"单独使用往往需更多货柜；系统已按「{obj_txt}」目标择优组合。"
            )
    return explanations
