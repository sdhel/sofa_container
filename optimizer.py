"""纯 Python 三维长方体装箱计算模块，不依赖 Streamlit、Pandas 或 Plotly。"""
import random
from math import isfinite
from itertools import permutations

from support_geometry import annotate_support_layers, supporting_indices


DEFAULT_WEIGHT_PRIORITIES = {"D1": 1.0, "D2": 2.0, "D3": 3.0}
POSITION_STRATEGIES = ("LOWEST", "COMPACT", "WALL_FIRST")


def _weight_priority(item):
    """读取相对摆放优先级；该数值不是实际重量。"""
    value = item.get("weight_priority", DEFAULT_WEIGHT_PRIORITIES.get(item.get("sku"), 1.0))
    value = float(value)
    if value <= 0:
        raise ValueError(f"{item.get('sku', '产品')} weight_priority 必须大于 0")
    return value


def get_orientations(dimensions, allow_rotate=True):
    dims = tuple(float(v) for v in dimensions)
    if not allow_rotate:
        return [dims]
    return sorted(set(permutations(dims)), key=lambda d: (d[2], d[0] * d[1]), reverse=True)


def intersects(a, b):
    return not (
        a[0] + a[3] <= b[0] or b[0] + b[3] <= a[0]
        or a[1] + a[4] <= b[1] or b[1] + b[4] <= a[1]
        or a[2] + a[5] <= b[2] or b[2] + b[5] <= a[2]
    )


def _is_fully_supported(candidate, placed, tolerance=1e-9, overhang_cm=0.0):
    """检查底面内缩悬挑距离后的核心区域是否有连续支撑。"""
    x, y, z, dx, dy, dz = candidate
    if abs(z) <= tolerance:
        return True
    candidate_index = len(placed)
    support_items = list(placed) + [{"box": candidate}]
    return bool(supporting_indices(
        candidate_index, support_items, tolerance, overhang_cm
    ))


def _annotate_rows_and_layers(placements, overhang_cm=0.0):
    """按 X/Y 起点生成排号、列号，并按真实支撑依赖计算物理层级。"""
    xs = sorted({round(item["box"][0], 6) for item in placements})
    ys = sorted({round(item["box"][1], 6) for item in placements})
    x_lookup = {value: index for index, value in enumerate(xs, start=1)}
    y_lookup = {value: index for index, value in enumerate(ys, start=1)}
    for item in placements:
        item["row_index"] = x_lookup[round(item["box"][0], 6)]
        item["column_index"] = y_lookup[round(item["box"][1], 6)]
    placements[:] = annotate_support_layers(placements, overhang_cm=overhang_cm)
    return placements


def has_clear_door_path(candidate, placed, container_length):
    """检查候选件沿 +X 直线移到 X=container_length 门口是否畅通。

    只要已有包装件在候选件出口路径的 X 区间内，且 Y-Z 投影有正面积重叠，
    就视为阻挡。边界相接不视为阻挡。
    """
    x, y, z, dx, dy, dz = candidate
    path_start = x + dx
    for item in placed:
        ox, oy, oz, odx, ody, odz = item["box"]
        overlaps_y = y < oy + ody and oy < y + dy
        overlaps_z = z < oz + odz and oz < z + dz
        overlaps_path_x = ox < container_length and ox + odx > path_start
        if overlaps_y and overlaps_z and overlaps_path_x:
            return False
    return True


def _contact_metrics(candidate, placed, container, tolerance=1e-9):
    """返回候选件与货柜边界/已放置包装件的真实接触面积和边界接触面积。"""
    x, y, z, dx, dy, dz = candidate
    length, width, height = (float(v) for v in container)
    total = 0.0
    boundary = 0.0

    boundary_faces = (
        (abs(x) <= tolerance, dy * dz),
        (abs(x + dx - length) <= tolerance, dy * dz),
        (abs(y) <= tolerance, dx * dz),
        (abs(y + dy - width) <= tolerance, dx * dz),
        (abs(z) <= tolerance, dx * dy),
        (abs(z + dz - height) <= tolerance, dx * dy),
    )
    for touches, area in boundary_faces:
        if touches:
            total += area
            boundary += area

    for item in placed:
        ox, oy, oz, odx, ody, odz = item["box"]
        overlap_y = max(0.0, min(y + dy, oy + ody) - max(y, oy))
        overlap_z = max(0.0, min(z + dz, oz + odz) - max(z, oz))
        overlap_x = max(0.0, min(x + dx, ox + odx) - max(x, ox))
        if abs(x + dx - ox) <= tolerance or abs(x - (ox + odx)) <= tolerance:
            total += overlap_y * overlap_z
        if abs(y + dy - oy) <= tolerance or abs(y - (oy + ody)) <= tolerance:
            total += overlap_x * overlap_z
        if abs(z + dz - oz) <= tolerance or abs(z - (oz + odz)) <= tolerance:
            total += overlap_x * overlap_y

    return total, boundary


def _position_score(candidate, placed, container, strategy="LOWEST"):
    """按指定策略评价已通过硬约束的候选位置；所有策略都先偏好较低 Z。"""
    if strategy not in POSITION_STRATEGIES:
        raise ValueError(f"未知位置策略: {strategy}")
    x, y, z, dx, dy, dz = candidate
    if strategy == "LOWEST":
        return (z, y, x, -(dx * dy), dz)

    contact_area, boundary_area = _contact_metrics(candidate, placed, container)
    if strategy == "COMPACT":
        return (z, -contact_area, -boundary_area, y, x, -(dx * dy), dz)
    return (z, -boundary_area, -contact_area, y, x, -(dx * dy), dz)


def _find_position_for_item(
    item, placed, points, container, allow_rotate=True, overhang_cm=0.0,
    position_strategy="LOWEST",
):
    """只为一件产品寻找坐标，不重新摆放已放置产品。"""
    length, width, height = (float(v) for v in container)
    dims = tuple(float(v) for v in item["dimensions_cm"])
    if len(dims) != 3 or min(dims) <= 0:
        raise ValueError(f"{item.get('sku', '产品')} 尺寸必须是三个大于 0 的数字")

    best = None
    candidate_points = set(points)
    overhang = float(overhang_cm)
    if overhang > 0:
        offsets = (-overhang, 0.0, overhang)
        for px, py, pz in points:
            for offset_x in offsets:
                for offset_y in offsets:
                    if offset_x == 0 and offset_y == 0:
                        continue
                    shifted = (px + offset_x, py + offset_y, pz)
                    if shifted[0] >= 0 and shifted[1] >= 0:
                        candidate_points.add(shifted)

    for x, y, z in sorted(candidate_points, key=lambda p: (p[2], p[1], p[0])):
        for dx, dy, dz in get_orientations(dims, allow_rotate):
            candidate = (x, y, z, dx, dy, dz)
            if x < 0 or y < 0 or z < 0:
                continue
            if x + dx > length or y + dy > width or z + dz > height:
                continue
            if any(intersects(candidate, p["box"]) for p in placed):
                continue
            if not _is_fully_supported(candidate, placed, overhang_cm=overhang_cm):
                continue

            score = _position_score(candidate, placed, container, position_strategy)
            if best is None or score < best[0]:
                best = (score, candidate)

    return best[1] if best else None


def _add_placement(item, box, placed, points, container):
    dims = tuple(float(v) for v in item["dimensions_cm"])
    placement = {
        "sku": item["sku"],
        "label": item["label"],
        "box": box,
        "original_dimensions_cm": dims,
        "weight_priority": _weight_priority(item),
    }
    placed.append(placement)

    length, width, height = (float(v) for v in container)
    x, y, z, dx, dy, dz = box
    for point in ((x + dx, y, z), (x, y + dy, z), (x, y, z + dz)):
        if point[0] <= length and point[1] <= width and point[2] <= height:
            points.append(point)

    occupied_points = set()
    for point in points:
        if not any(
            b["box"][0] <= point[0] < b["box"][0] + b["box"][3]
            and b["box"][1] <= point[1] < b["box"][1] + b["box"][4]
            and b["box"][2] <= point[2] < b["box"][2] + b["box"][5]
            for b in placed
        ):
            occupied_points.add(point)
    points[:] = sorted(occupied_points)


def pack_items(items, container, allow_rotate=True, overhang_cm=0.0, position_strategy="LOWEST"):
    """顺序摆放输入产品；每件只计算一次候选坐标，不反复重排已放置产品。"""
    if len(container) != 3 or min(float(v) for v in container) <= 0:
        raise ValueError("货柜尺寸必须是三个大于 0 的数字")

    overhang_cm = float(overhang_cm)
    if not isfinite(overhang_cm) or overhang_cm < 0:
        raise ValueError('overhang_cm 必须是大于或等于 0 的有限数值')

    placed = []
    points = [(0.0, 0.0, 0.0)]
    for item in items:
        box = _find_position_for_item(
            item, placed, points, container, allow_rotate, overhang_cm, position_strategy
        )
        if box is None:
            return None
        _add_placement(item, box, placed, points, container)
    return _annotate_rows_and_layers(placed, overhang_cm)


def _candidate_orders(items):
    sorters = (
        lambda item: (_weight_priority(item), item["dimensions_cm"][0] * item["dimensions_cm"][1] * item["dimensions_cm"][2]),
        lambda item: item["dimensions_cm"][0] * item["dimensions_cm"][1] * item["dimensions_cm"][2],
        lambda item: max(item["dimensions_cm"]),
        lambda item: item["dimensions_cm"][2],
        lambda item: min(item["dimensions_cm"]),
        lambda item: item["dimensions_cm"][0],
        lambda item: item["dimensions_cm"][1],
    )
    orders = []
    seen = set()
    for sorter in sorters:
        ordered = sorted(items, key=sorter, reverse=True)
        signature = tuple(item["label"] for item in ordered)
        if signature not in seen:
            seen.add(signature)
            orders.append(ordered)
    return orders


def find_loading_plan(items, container, allow_rotate=True, overhang_cm=0.0):
    """尝试多种候选排序，返回第一份完整单柜可行方案；不保证全局最优。"""
    if not items:
        return []
    for position_strategy in POSITION_STRATEGIES:
        for ordered_items in _candidate_orders(items):
            result = pack_items(
                ordered_items, container, allow_rotate, overhang_cm, position_strategy
            )
            if result is not None:
                return result
    return None


def _placement_volume(placement):
    """优先使用原始包装尺寸计算体积；缺失时回退到摆放尺寸。"""
    dimensions = placement.get("original_dimensions_cm")
    if dimensions is None:
        box = placement["box"]
        dimensions = box[3:6]
    return calculate_volume(dimensions)


def _stacking_inversion_metrics(plan, tolerance=1e-9):
    """统计大体积产品压在小体积产品上的程度和件数。"""
    total_severity = 0.0
    inversion_count = 0

    for container_entry in plan:
        placements = container_entry.get("placements", [])
        for upper in placements:
            ux, uy, uz, udx, udy, udz = upper["box"]
            if uz <= tolerance:
                continue

            supporters = []
            for lower in placements:
                if lower is upper:
                    continue
                lx, ly, lz, ldx, ldy, ldz = lower["box"]
                if abs((lz + ldz) - uz) > tolerance:
                    continue
                if (
                    lx - tolerance <= ux
                    and ly - tolerance <= uy
                    and lx + ldx + tolerance >= ux + udx
                    and ly + ldy + tolerance >= uy + udy
                ):
                    supporters.append(lower)

            if not supporters:
                continue

            # 单件完整支撑约束下通常只有一个支撑件；如有多个几何候选，
            # 选体积最小者作为保守的倒置评价基准。
            supporter = min(supporters, key=_placement_volume)
            upper_volume = _placement_volume(upper)
            lower_volume = _placement_volume(supporter)
            if upper_volume > lower_volume:
                inversion_count += 1
                total_severity += upper_volume / lower_volume - 1.0

    return total_severity, inversion_count


def _placement_layer(placement):
    """读取实际支撑层级；兼容旧测试/旧数据的最小回退。"""
    if "layer_index" in placement:
        return int(placement["layer_index"])
    return 1 if placement.get("box", (0, 0, 0))[2] <= 1e-9 else 2


def _count_elevated_items(plan, sku):
    """统计指定型号中处于第二层及以上的产品件数。"""
    return sum(
        1
        for container_entry in plan
        for placement in container_entry.get("placements", [])
        if placement.get("sku") == sku and _placement_layer(placement) >= 2
    )


def _d1_layer_cost(plan):
    """汇总 D1 的实际支撑层级；数值越低表示 D1 整体越靠下。"""
    return sum(
        _placement_layer(placement)
        for container_entry in plan
        for placement in container_entry.get("placements", [])
        if placement.get("sku") == "D1"
    )


def _plan_score(plan):
    """严格按柜数、D3上层件数、D2上层件数、D1层级、空间利用率评分。"""
    if not plan:
        return (0, 0, 0, 0, 0.0, 0.0)

    utilizations = [
        entry["summary"]["volume_utilization"]
        for entry in plan
    ]
    average = sum(utilizations) / len(utilizations)
    variance = sum((value - average) ** 2 for value in utilizations) / len(utilizations)

    return (
        len(plan),
        _count_elevated_items(plan, "D3"),
        _count_elevated_items(plan, "D2"),
        _d1_layer_cost(plan),
        -min(utilizations),
        variance,
    )

def _build_multi_container_candidate(ordered_items, container, allow_rotate, overhang_cm=0.0, position_strategy="LOWEST"):
    """增量分柜：每件只尝试放入当前柜一次，不因新增产品而重算已放产品坐标。"""
    bins = []
    current_placements = []
    current_points = [(0.0, 0.0, 0.0)]

    for item in ordered_items:
        box = _find_position_for_item(
            item, current_placements, current_points, container, allow_rotate, overhang_cm,
            position_strategy,
        )
        if box is None:
            if not current_placements:
                return None
            bins.append(_annotate_rows_and_layers(current_placements, overhang_cm))
            current_placements = []
            current_points = [(0.0, 0.0, 0.0)]
            box = _find_position_for_item(
                item, current_placements, current_points, container, allow_rotate, overhang_cm,
                position_strategy,
            )
            if box is None:
                return None

        _add_placement(item, box, current_placements, current_points, container)

    if current_placements:
        bins.append(_annotate_rows_and_layers(current_placements, overhang_cm))

    return [
        {
            "container_index": index,
            "placements": placements,
            "summary": summarize_plan(placements, container),
        }
        for index, placements in enumerate(bins, start=1)
    ]


def find_multi_container_plan(
    items, container, allow_rotate=True, search_iterations=30, random_seed=42,
    progress_callback=None, overhang_cm=0.0,
):
    """多起点增量搜索多柜摆放方案，并报告每轮进度。"""
    if not isinstance(search_iterations, int) or isinstance(search_iterations, bool) or search_iterations <= 0:
        raise ValueError("search_iterations 必须是大于 0 的整数")
    overhang_cm = float(overhang_cm)
    if not isfinite(overhang_cm) or overhang_cm < 0:
        raise ValueError("overhang_cm 必须是大于或等于 0 的有限数值")
    if not items:
        if progress_callback:
            progress_callback({
                "current": 0, "total": 0, "phase": "complete",
                "status": "complete",
                "best_container_count": 0,
            })
        return []

    deterministic_orders = _candidate_orders(items)
    total_attempts = (len(deterministic_orders) + search_iterations) * len(POSITION_STRATEGIES)
    current_attempt = 0
    best_plan = None
    best_score = None
    seen_orders = set()

    def evaluate_order(ordered_items, phase, position_strategy):
        nonlocal best_plan, best_score, current_attempt
        current_attempt += 1
        signature = (tuple(item["label"] for item in ordered_items), position_strategy)

        if progress_callback:
            progress_callback({
                "current": current_attempt,
                "total": total_attempts,
                "phase": phase,
                "position_strategy": position_strategy,
                "status": "running",
                "best_container_count": len(best_plan) if best_plan is not None else None,
            })

        if signature not in seen_orders:
            seen_orders.add(signature)
            candidate = _build_multi_container_candidate(
                ordered_items, container, allow_rotate, overhang_cm, position_strategy
            )
            if candidate is not None:
                score = _plan_score(candidate)
                if best_score is None or score < best_score:
                    best_plan = candidate
                    best_score = score

        if progress_callback:
            progress_callback({
                "current": current_attempt,
                "total": total_attempts,
                "phase": phase,
                "position_strategy": position_strategy,
                "status": "completed",
                "best_container_count": len(best_plan) if best_plan is not None else None,
            })

    rng = random.Random(random_seed)
    random_orders = []
    for _ in range(search_iterations):
        ordered_items = list(items)
        rng.shuffle(ordered_items)
        random_orders.append(ordered_items)

    for position_strategy in POSITION_STRATEGIES:
        for ordered_items in deterministic_orders:
            evaluate_order(ordered_items, "deterministic", position_strategy)
        for ordered_items in random_orders:
            evaluate_order(ordered_items, "random", position_strategy)

    if progress_callback:
        progress_callback({
            "current": total_attempts, "total": total_attempts,
            "phase": "complete",
            "status": "complete",
            "best_container_count": len(best_plan) if best_plan is not None else None,
        })
    return best_plan


def calculate_volume(dimensions):
    return float(dimensions[0]) * float(dimensions[1]) * float(dimensions[2])


def summarize_plan(placements, container):
    container_volume = calculate_volume(container)
    used_volume = sum(
        box["box"][3] * box["box"][4] * box["box"][5]
        for box in placements
    )
    return {
        "item_count": len(placements),
        "container_volume_cm3": container_volume,
        "used_volume_cm3": used_volume,
        "volume_utilization": used_volume / container_volume if container_volume else 0,
    }
