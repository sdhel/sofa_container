"""求解规则常量与几何/评分原语（纯函数，无对象状态）。"""
from typing import Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from .state import ContainerState

TOL = 1e-3  # 支撑面/接触判定容差(mm)

SORT_RULES = ["vol_desc", "base_desc", "long_desc", "height_desc", "weight_desc", "vol_weight"]
SCORE_RULES = ["BL", "LAYER", "LBH", "COMPACT", "HIGH"]

STRATEGIES = {
    "fast": [("vol_desc", "BL"), ("base_desc", "HIGH")],
    "balanced": [
        ("vol_desc", "BL"), ("base_desc", "HIGH"),
        ("long_desc", "BL"), ("base_desc", "LAYER"),
    ],
    "thorough": [(s, c) for s in SORT_RULES for c in SCORE_RULES],
}


def _item_sort_key(rule: str):
    if rule == "vol_desc":
        return lambda it: -it.volume
    if rule == "base_desc":
        return lambda it: -max(o[0] * o[1] for o in it.orientations)
    if rule == "long_desc":
        return lambda it: -max(it.part.length, it.part.width, it.part.height)
    if rule == "height_desc":
        return lambda it: -min(o[2] for o in it.orientations)
    if rule == "weight_desc":
        return lambda it: -it.weight
    return lambda it: -(it.volume * (1.0 + it.weight / 100.0))


def _point_score(rule: str, p: Tuple[float, float, float]):
    """返回字典序比较键，避免用大系数加权导致跨轴权重失真。"""
    x, y, z = p
    if rule == "BL":
        return (z, x, y)
    if rule == "LAYER":
        return (z, y, x)
    if rule == "LBH":
        return (x, y, z)
    if rule == "HIGH":
        # 优先利用高度：同区域优先往上叠满层数，再向水平扩展
        return (x, y, -z)
    return (x + y + z, z, x, y)  # COMPACT 排序用的粗略键


def _contact_area(state: "ContainerState", x, y, z, dx, dy, dz, gap, L, W, H) -> float:
    """估算候选位置与柜壁/已放盒子的接触面积，越大越紧凑。"""
    g2 = gap / 2.0
    c = 0.0
    if z <= g2 + TOL:
        c += dx * dy
    if x <= g2 + TOL:
        c += dy * dz
    if y <= g2 + TOL:
        c += dx * dz
    if x + dx + g2 >= L - TOL:
        c += dy * dz
    if y + dy + g2 >= W - TOL:
        c += dx * dz
    for p in state.placements:
        if abs((x - gap) - (p.x + p.dx)) <= TOL or abs((p.x - gap) - (x + dx)) <= TOL:
            oy = max(0.0, min(y + dy, p.y + p.dy) - max(y, p.y))
            oz = max(0.0, min(z + dz, p.z + p.dz) - max(z, p.z))
            c += oy * oz
        if abs((y - gap) - (p.y + p.dy)) <= TOL or abs((p.y - gap) - (y + dy)) <= TOL:
            ox = max(0.0, min(x + dx, p.x + p.dx) - max(x, p.x))
            oz = max(0.0, min(z + dz, p.z + p.dz) - max(z, p.z))
            c += ox * oz
        if abs((z - gap) - (p.z + p.dz)) <= TOL:
            ox = max(0.0, min(x + dx, p.x + p.dx) - max(x, p.x))
            oy = max(0.0, min(y + dy, p.y + p.dy) - max(y, p.y))
            c += ox * oy
    return c


def _overlap_3d(a: Tuple[float, ...], b: Tuple[float, ...], gap: float) -> bool:
    """判断两包围盒在留间隙要求下是否冲突。a/b = (x,y,z,dx,dy,dz)。"""
    g = gap
    return (
        (a[0] - g < b[0] + b[3] - TOL) and (b[0] - g < a[0] + a[3] - TOL) and
        (a[1] - g < b[1] + b[4] - TOL) and (b[1] - g < a[1] + a[4] - TOL) and
        (a[2] - g < b[2] + b[5] - TOL) and (b[2] - g < a[2] + a[5] - TOL)
    )
