"""单个货柜的实时装载状态与放置可行性判定。"""
from typing import List, Dict, Any, Optional, Tuple, Set

from domain.models import EPS, CalculateOptions, ContainerType, Item, Placement
from .geometry import TOL, _point_score, _contact_area, _overlap_3d


class ContainerState:
    """单个货柜的实时装载状态。"""

    def __init__(self, ct: ContainerType, options: CalculateOptions, container_index: int = 0):
        self.ct = ct
        self.options = options
        self.container_index = container_index
        self.gap = max(0.0, options.gap)
        self.g2 = self.gap / 2.0
        self.L = ct.length - max(0.0, options.door_reserve)
        self.W = ct.width
        self.H = ct.height
        self.placements: List[Placement] = []
        self.points: Set[Tuple[float, float, float]] = {(self.g2, self.g2, self.g2)}
        self.total_weight = 0.0

    def snapshot(self):
        return (
            list(self.placements),
            set(self.points),
            self.total_weight,
        )

    def restore(self, snap):
        self.placements, self.points, self.total_weight = (
            list(snap[0]), set(snap[1]), snap[2]
        )

    @property
    def used_volume(self) -> float:
        return sum(p.dx * p.dy * p.dz for p in self.placements)

    @property
    def capacity_volume(self) -> float:
        return self.L * self.W * self.H

    def _supporters_and_coverage(self, x, y, dx, dy, z):
        """返回 (支撑盒列表, 支撑盒->覆盖面积, 覆盖总面积)。None 表示无有效支撑。"""
        on_floor = z <= self.g2 + TOL
        supporters = [
            p for p in self.placements
            if abs((p.z + p.dz + self.gap) - z) <= TOL
        ]
        if on_floor and not supporters:
            return [], {}, dx * dy
        if not supporters:
            return None
        if not self.options.enforce_stack:
            return supporters, {}, dx * dy

        # 覆盖判定：支撑盒 XY 向外扩展 gap 视为连续支撑
        pad = self.gap
        xs = {x, x + dx}
        ys = {y, y + dy}
        for p in supporters:
            xs.add(max(x, min(x + dx, p.x - pad)))
            xs.add(max(x, min(x + dx, p.x + p.dx + pad)))
            ys.add(max(y, min(y + dy, p.y - pad)))
            ys.add(max(y, min(y + dy, p.y + p.dy + pad)))
        xs_sorted = sorted(xs)
        ys_sorted = sorted(ys)
        area_by_pid: Dict[str, float] = {}
        covered = 0.0
        for i in range(len(xs_sorted) - 1):
            x0, x1 = xs_sorted[i], xs_sorted[i + 1]
            if x1 - x0 <= EPS:
                continue
            cx = (x0 + x1) / 2.0
            for j in range(len(ys_sorted) - 1):
                y0, y1 = ys_sorted[j], ys_sorted[j + 1]
                if y1 - y0 <= EPS:
                    continue
                cy = (y0 + y1) / 2.0
                for p in supporters:
                    if (p.x - pad <= cx <= p.x + p.dx + pad and
                            p.y - pad <= cy <= p.y + p.dy + pad):
                        cell = (x1 - x0) * (y1 - y0)
                        covered += cell
                        area_by_pid[p.item_id] = area_by_pid.get(p.item_id, 0.0) + cell
                        break
        if covered < dx * dy - max(1.0, 0.001 * dx * dy):
            return None
        return supporters, area_by_pid, covered

    def can_place(self, item: Item, x, y, z, dx, dy, dz,
                  boxes=None) -> Optional[Tuple[int, Dict[str, float]]]:
        """检查是否合法，合法返回 (depth, 需分摊到各支撑盒的重量)。"""
        if (x < self.g2 - TOL or y < self.g2 - TOL or z < self.g2 - TOL or
                x + dx + self.g2 > self.L + TOL or
                y + dy + self.g2 > self.W + TOL or
                z + dz + self.g2 > self.H + TOL):
            return None
        if self.options.enforce_weight and self.total_weight + item.weight > self.ct.max_weight + TOL:
            return None
        box = (x, y, z, dx, dy, dz)
        if boxes is None:
            boxes = [(p.x, p.y, p.z, p.dx, p.dy, p.dz) for p in self.placements]
        for b in boxes:
            if _overlap_3d(box, b, self.gap):
                return None
        info = self._supporters_and_coverage(x, y, dx, dy, z)
        if info is None:
            return None
        supporters, area_by_pid, covered = info
        if not supporters:
            return 1, {}

        by_id = {p.item_id: p for p in supporters}
        depth = max(by_id[pid].depth for pid in area_by_pid) + 1 if area_by_pid else (
            max(p.depth for p in supporters) + 1
        )
        shares: Dict[str, float] = {}
        for pid, area in area_by_pid.items():
            sup = by_id[pid]
            share = item.weight * (area / (dx * dy)) if (dx * dy) > 0 else 0.0
            shares[pid] = share
            if self.options.enforce_stack:
                if (sup.part.max_load_weight is not None and
                        sup.supported_load + share > sup.part.max_load_weight + TOL):
                    return None
                if (sup.part.max_stack_layers is not None and
                        (depth - sup.depth) > sup.part.max_stack_layers):
                    return None
            else:
                shares[pid] = 0.0
        return depth, shares

    def side_support_count(self, x, y, z, dx, dy, dz, boxes) -> int:
        """统计水平四方向上紧贴柜壁或相邻货物的数量（侧向限位，越多越稳）。"""
        g, g2, L, W = self.gap, self.g2, self.L, self.W
        cnt = 0
        if x <= g2 + TOL:
            cnt += 1
        if y <= g2 + TOL:
            cnt += 1
        if x + dx + g2 >= L - TOL:
            cnt += 1
        if y + dy + g2 >= W - TOL:
            cnt += 1
        z0, z1 = z, z + dz
        for (bx, by, bz, bdx, bdy, bdz) in boxes:
            if z1 <= bz + TOL or bz + bdz <= z0 + TOL:
                continue
            if (abs((x - g) - (bx + bdx)) <= TOL or abs((bx - g) - (x + dx)) <= TOL):
                if min(y + dy, by + bdy) - max(y, by) > TOL:
                    cnt += 1
            if (abs((y - g) - (by + bdy)) <= TOL or abs((by - g) - (y + dy)) <= TOL):
                if min(x + dx, bx + bdx) - max(x, bx) > TOL:
                    cnt += 1
        return min(4, cnt)

    def add(self, item: Item, placement: Placement, shares: Dict[str, float]):
        self.placements.append(placement)
        self.total_weight += item.weight
        for pid, share in shares.items():
            for p in self.placements:
                if p.item_id == pid:
                    p.supported_load += share
                    break
        g = self.gap
        x, y, z, dx, dy, dz = placement.x, placement.y, placement.z, placement.dx, placement.dy, placement.dz
        self.points = {
            pt for pt in self.points
            if not (
                pt[0] >= x - self.g2 - TOL and pt[0] <= x + dx + self.g2 + TOL and
                pt[1] >= y - self.g2 - TOL and pt[1] <= y + dy + self.g2 + TOL and
                pt[2] >= z - self.g2 - TOL and pt[2] <= z + dz + self.g2 + TOL
            )
        }
        candidates = [
            (x + dx + g, y, z), (x, y + dy + g, z), (x, y, z + dz + g),
            (x + dx + g, y + dy + g, z), (x + dx + g, y, z + dz + g),
            (x, y + dy + g, z + dz + g), (x + dx + g, y + dy + g, z + dz + g),
        ]
        for pt in candidates:
            if (pt[0] + self.g2 > self.L + TOL or
                    pt[1] + self.g2 > self.W + TOL or
                    pt[2] + self.g2 > self.H + TOL):
                continue
            if any(
                pt[0] >= p.x - self.g2 - TOL and pt[0] <= p.x + p.dx + self.g2 + TOL and
                pt[1] >= p.y - self.g2 - TOL and pt[1] <= p.y + p.dy + self.g2 + TOL and
                pt[2] >= p.z - self.g2 - TOL and pt[2] <= p.z + p.dz + self.g2 + TOL
                for p in self.placements
            ):
                continue
            self.points.add(pt)

    def find_best_position(self, item: Item, score_rule: str, max_points: int = 100):
        """为部件寻找最佳可行摆放位置，返回 (x,y,z,dx,dy,dz,depth,shares)。"""
        order_key = "BL" if score_rule == "COMPACT" else score_rule
        orients = item.orientations  # 第 0 个为主朝向（底面积最大）
        g2, L, W, H = self.g2, self.L, self.W, self.H
        usable = []
        for pt in self.points:
            x, y, z = pt
            for dx, dy, dz in orients:
                if (x + dx + g2 <= L + TOL and y + dy + g2 <= W + TOL
                        and z + dz + g2 <= H + TOL):
                    usable.append(pt)
                    break
        cap = 32 if score_rule == "COMPACT" else max_points
        ordered = sorted(usable, key=lambda p: _point_score(order_key, p))[:cap]
        boxes = [(p.x, p.y, p.z, p.dx, p.dy, p.dz) for p in self.placements]
        uniform = self.options.uniform_orientation
        stability = self.options.edge_stability
        best = None
        best_key = None
        for (x, y, z) in ordered:
            pt_key = _point_score(order_key, (x, y, z))
            is_upper = z > g2 + TOL
            for oi, (dx, dy, dz) in enumerate(orients):
                # 朝向规整：非主朝向施加惩罚，仅在必要时才旋转
                ori_pen = (0 if oi == 0 else 1) if uniform else 0
                res = self.can_place(item, x, y, z, dx, dy, dz, boxes)
                if res is None:
                    continue
                depth, shares = res
                # 高层侧向稳定：靠柜壁/邻件的支撑数越多越优先，避免孤悬中间
                stab_pen = (4 - self.side_support_count(x, y, z, dx, dy, dz, boxes)) \
                    if (is_upper and stability) else 0
                if score_rule == "COMPACT":
                    contact = _contact_area(self, x, y, z, dx, dy, dz, self.gap, L, W, H)
                    key = (-contact, stab_pen, ori_pen, z, x, y)
                else:
                    key = (stab_pen, ori_pen, pt_key, -(dx * dy))
                if best_key is None or key < best_key:
                    best_key = key
                    best = (x, y, z, dx, dy, dz, depth, shares)
        return best
