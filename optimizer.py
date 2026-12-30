"""纯 Python 三维长方体装箱计算模块，不依赖 Streamlit、Pandas 或 Plotly。"""
import random
from itertools import permutations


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


def _is_fully_supported(candidate, placed, tolerance=1e-9):
    """候选件底面必须由同一高度的已放置产品顶面完整覆盖。"""
    x, y, z, dx, dy, dz = candidate
    if abs(z) <= tolerance:
        return True

    x_end, y_end = x + dx, y + dy
    support_rectangles = []
    x_edges = {x, x_end}
    y_edges = {y, y_end}

    for item in placed:
        ox, oy, oz, odx, ody, odz = item["box"]
        if abs((oz + odz) - z) > tolerance:
            continue
        left, right = max(x, ox), min(x_end, ox + odx)
        front, back = max(y, oy), min(y_end, oy + ody)
        if right - left <= tolerance or back - front <= tolerance:
            continue
        support_rectangles.append((left, front, right, back))
        x_edges.update((left, right))
        y_edges.update((front, back))

    if not support_rectangles:
        return False

    sorted_x = sorted(x_edges)
    sorted_y = sorted(y_edges)
    for x0, x1 in zip(sorted_x, sorted_x[1:]):
        if x1 - x0 <= tolerance:
            continue
        for y0, y1 in zip(sorted_y, sorted_y[1:]):
            if y1 - y0 <= tolerance:
                continue
            mid_x = (x0 + x1) / 2
            mid_y = (y0 + y1) / 2
            if not any(
                left - tolerance <= mid_x <= right + tolerance
                and front - tolerance <= mid_y <= back + tolerance
                for left, front, right, back in support_rectangles
            ):
                return False
    return True


def _annotate_rows_and_layers(placements):
    """按实际 Z 高度和 Y 位置动态生成层号、排号，不限定排数。"""
    layer_heights = sorted({round(item["box"][2], 6) for item in placements})
    for layer_index, layer_z in enumerate(layer_heights, start=1):
        layer_items = [
            item for item in placements
            if round(item["box"][2], 6) == layer_z
        ]
        for item in layer_items:
            item["layer_index"] = layer_index
    # 排号跨所有层统一识别，保证同一物理排的上下层使用相同排号。
    row_positions = sorted({round(item["box"][1], 6) for item in placements})
    row_lookup = {position: index for index, position in enumerate(row_positions, start=1)}
    for item in placements:
        item["row_index"] = row_lookup[round(item["box"][1], 6)]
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


def _find_position_for_item(item, placed, points, container, allow_rotate=True):
    """只为一件产品寻找坐标，不重新摆放已放置产品。"""
    length, width, height = (float(v) for v in container)
    dims = tuple(float(v) for v in item["dimensions_cm"])
    if len(dims) != 3 or min(dims) <= 0:
        raise ValueError(f"{item.get('sku', '产品')} 尺寸必须是三个大于 0 的数字")

    best = None
    for x, y, z in sorted(set(points), key=lambda p: (p[2], p[1], p[0])):
        for dx, dy, dz in get_orientations(dims, allow_rotate):
            candidate = (x, y, z, dx, dy, dz)
            if x + dx > length or y + dy > width or z + dz > height:
                continue
            if any(intersects(candidate, p["box"]) for p in placed):
                continue
            if not _is_fully_supported(candidate, placed):
                continue

            score = (z, y, x, -(dx * dy), dz)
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


def pack_items(items, container, allow_rotate=True):
    """顺序摆放输入产品；每件只计算一次候选坐标，不反复重排已放置产品。"""
    if len(container) != 3 or min(float(v) for v in container) <= 0:
        raise ValueError("货柜尺寸必须是三个大于 0 的数字")

    placed = []
    points = [(0.0, 0.0, 0.0)]
    for item in items:
        box = _find_position_for_item(item, placed, points, container, allow_rotate)
        if box is None:
            return None
        _add_placement(item, box, placed, points, container)
    return _annotate_rows_and_layers(placed)


def _candidate_orders(items):
    sorters = (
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


def find_loading_plan(items, container, allow_rotate=True):
    """尝试多种候选排序，返回第一份完整单柜可行方案；不保证全局最优。"""
    if not items:
        return []
    for ordered_items in _candidate_orders(items):
        result = pack_items(ordered_items, container, allow_rotate)
        if result is not None:
            return result
    return None


def _plan_score(plan):
    """分数越小越好：先减少柜数，再提高最低利用率，最后均衡各柜利用率。"""
    if not plan:
        return (0, 0.0, 0.0)
    utilizations = [entry["summary"]["volume_utilization"] for entry in plan]
    average = sum(utilizations) / len(utilizations)
    variance = sum((value - average) ** 2 for value in utilizations) / len(utilizations)
    return (len(plan), -min(utilizations), variance)


def _build_multi_container_candidate(ordered_items, container, allow_rotate):
    """增量分柜：每件只尝试放入当前柜一次，不因新增产品而重算已放产品坐标。"""
    bins = []
    current_placements = []
    current_points = [(0.0, 0.0, 0.0)]

    for item in ordered_items:
        box = _find_position_for_item(
            item, current_placements, current_points, container, allow_rotate
        )
        if box is None:
            if not current_placements:
                return None
            bins.append(_annotate_rows_and_layers(current_placements))
            current_placements = []
            current_points = [(0.0, 0.0, 0.0)]
            box = _find_position_for_item(
                item, current_placements, current_points, container, allow_rotate
            )
            if box is None:
                return None

        _add_placement(item, box, current_placements, current_points, container)

    if current_placements:
        bins.append(_annotate_rows_and_layers(current_placements))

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
    progress_callback=None,
):
    """多起点增量搜索多柜摆放方案，并报告每轮进度。"""
    if not isinstance(search_iterations, int) or isinstance(search_iterations, bool) or search_iterations <= 0:
        raise ValueError("search_iterations 必须是大于 0 的整数")
    if not items:
        if progress_callback:
            progress_callback({
                "current": 0, "total": 0, "phase": "complete",
                "status": "complete",
                "best_container_count": 0,
            })
        return []

    deterministic_orders = _candidate_orders(items)
    total_attempts = len(deterministic_orders) + search_iterations
    current_attempt = 0
    best_plan = None
    best_score = None
    seen_orders = set()

    def evaluate_order(ordered_items, phase):
        nonlocal best_plan, best_score, current_attempt
        current_attempt += 1
        signature = tuple(item["label"] for item in ordered_items)

        if progress_callback:
            progress_callback({
                "current": current_attempt,
                "total": total_attempts,
                "phase": phase,
                "status": "running",
                "best_container_count": len(best_plan) if best_plan is not None else None,
            })

        if signature not in seen_orders:
            seen_orders.add(signature)
            candidate = _build_multi_container_candidate(
                ordered_items, container, allow_rotate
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
                "status": "completed",
                "best_container_count": len(best_plan) if best_plan is not None else None,
            })

    for ordered_items in deterministic_orders:
        evaluate_order(ordered_items, "deterministic")

    rng = random.Random(random_seed)
    for _ in range(search_iterations):
        ordered_items = list(items)
        rng.shuffle(ordered_items)
        evaluate_order(ordered_items, "random")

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
