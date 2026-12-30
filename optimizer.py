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
        row_positions = sorted({round(item["box"][1], 6) for item in layer_items})
        row_lookup = {position: index for index, position in enumerate(row_positions, start=1)}
        for item in layer_items:
            item["layer_index"] = layer_index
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


def pack_items(items, container, allow_rotate=True):
    """动态选择下一件产品：优先使用当前最高的完整支撑平台。

    每一步扫描所有尚未装入的产品，因此某件暂时无法放到上层时，
    可以先跳过它，选择另一件能够使用上层平台的产品。
    """
    length, width, height = (float(v) for v in container)
    if min(length, width, height) <= 0:
        raise ValueError("货柜尺寸必须大于 0")

    placed = []
    remaining = list(items)
    points = [(0.0, 0.0, 0.0)]

    while remaining:
        best = None
        for item_index, item in enumerate(remaining):
            dims = tuple(float(v) for v in item["dimensions_cm"])
            if len(dims) != 3 or min(dims) <= 0:
                raise ValueError(f"{item.get('sku', '产品')} 尺寸必须是三个大于 0 的数字")

            for x, y, z in sorted(set(points), key=lambda p: (-p[2], p[1], p[0])):
                for dx, dy, dz in get_orientations(dims, allow_rotate):
                    candidate = (x, y, z, dx, dy, dz)
                    if x + dx > length or y + dy > width or z + dz > height:
                        continue
                    if any(intersects(candidate, p["box"]) for p in placed):
                        continue
                    if not _is_fully_supported(candidate, placed):
                        continue
                    if not has_clear_door_path(candidate, placed, length):
                        continue

                    # 首先优先较高平台；同一高度按原输入顺序和位置评分。
                    score = (-z, item_index, y, x, -(dx * dy), dz)
                    if best is None or score < best[0]:
                        best = (score, item_index, item, candidate)

        if best is None:
            return None

        _, selected_index, item, box = best
        dims = tuple(float(v) for v in item["dimensions_cm"])
        placed.append({
            "sku": item["sku"],
            "label": item["label"],
            "box": box,
            "original_dimensions_cm": dims,
        })
        remaining.pop(selected_index)

        x, y, z, dx, dy, dz = box
        for point in ((x + dx, y, z), (x, y + dy, z), (x, y, z + dz)):
            if point[0] <= length and point[1] <= width and point[2] <= height:
                points.append(point)

        points = [
            p for p in set(points)
            if not any(
                b["box"][0] <= p[0] < b["box"][0] + b["box"][3]
                and b["box"][1] <= p[1] < b["box"][1] + b["box"][4]
                and b["box"][2] <= p[2] < b["box"][2] + b["box"][5]
                for b in placed
            )
        ]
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
    """按一个给定顺序贪心分柜；每个柜内的摆放位置由 pack_items 重新计算。"""
    bins = []
    current_items = []
    current_placements = []

    for item in ordered_items:
        trial_placements = pack_items(current_items + [item], container, allow_rotate)
        if trial_placements is not None:
            current_items.append(item)
            current_placements = trial_placements
            continue

        if not current_items:
            return None

        bins.append(current_placements)
        current_items = [item]
        current_placements = pack_items(current_items, container, allow_rotate)
        if current_placements is None:
            return None

    if current_items:
        bins.append(current_placements)

    return [
        {
            "container_index": index,
            "placements": placements,
            "summary": summarize_plan(placements, container),
        }
        for index, placements in enumerate(bins, start=1)
    ]


def find_multi_container_plan(
    items, container, allow_rotate=True, search_iterations=30, random_seed=42
):
    """多起点搜索多柜装载方案。

    先尝试确定性排序，再额外执行 search_iterations 轮随机排序。
    目标顺序：货柜数量最少、最低单柜体积利用率最高、各柜利用率方差最小。
    同一输入及相同 random_seed 会得到可复现结果，但不保证全局最优。
    """
    if not isinstance(search_iterations, int) or isinstance(search_iterations, bool) or search_iterations <= 0:
        raise ValueError("search_iterations 必须是大于 0 的整数")
    if not items:
        return []

    best_plan = None
    best_score = None
    seen_orders = set()

    def evaluate_order(ordered_items):
        nonlocal best_plan, best_score
        signature = tuple(item["label"] for item in ordered_items)
        if signature in seen_orders:
            return
        seen_orders.add(signature)

        candidate = _build_multi_container_candidate(
            ordered_items, container, allow_rotate
        )
        if candidate is None:
            return
        score = _plan_score(candidate)
        if best_score is None or score < best_score:
            best_plan = candidate
            best_score = score

    # 先保留原有确定性策略，保证随机搜索不会丢失此前找到的基线方案。
    for ordered_items in _candidate_orders(items):
        evaluate_order(ordered_items)

    # 多轮随机重排，探索固定排序策略之外的装柜组合。
    rng = random.Random(random_seed)
    for _ in range(search_iterations):
        ordered_items = list(items)
        rng.shuffle(ordered_items)
        evaluate_order(ordered_items)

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
