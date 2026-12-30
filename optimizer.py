"""纯 Python 三维装箱计算模块，不依赖 Streamlit、Pandas 或 Plotly。"""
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


def pack_items(items, container, allow_rotate=True):
    """计算给定顺序的摆放；成功返回 placements，失败返回 None。

    items: [{"sku": "D1", "label": "D1 单人位 #1", "dimensions_cm": [L,W,H]}]
    container: [内部长度, 内部宽度, 内部高度]，单位 cm
    """
    length, width, height = (float(v) for v in container)
    if min(length, width, height) <= 0:
        raise ValueError("货柜尺寸必须大于 0")

    placed = []
    points = [(0.0, 0.0, 0.0)]

    for item in items:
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
                score = (z, y, x, -(dx * dy), dz)
                if best is None or score < best[0]:
                    best = (score, candidate)

        if best is None:
            return None

        box = best[1]
        placed.append({
            "sku": item["sku"],
            "label": item["label"],
            "box": box,
            "original_dimensions_cm": dims,
        })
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
    return placed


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
    """尝试多种摆放顺序，返回第一份完整可行方案；不保证全局最优。"""
    if not items:
        return []
    for ordered_items in _candidate_orders(items):
        result = pack_items(ordered_items, container, allow_rotate)
        if result is not None:
            return result
    return None


def find_multi_container_plan(items, container, allow_rotate=True):
    """将全部产品分配到多个相同货柜，返回柜数较少的启发式可行方案。

    每种候选排序均采用逐件装柜策略；当前柜无法容纳下一件时开启新柜。
    返回 [{"container_index": 1, "placements": [...], "summary": {...}}, ...]。
    """
    if not items:
        return []

    best_plan = None
    for ordered_items in _candidate_orders(items):
        bins = []
        current_items = []
        current_placements = []

        for item in ordered_items:
            trial_items = current_items + [item]
            trial_placements = find_loading_plan(trial_items, container, allow_rotate)
            if trial_placements is not None:
                current_items = trial_items
                current_placements = trial_placements
                continue

            if not current_items:
                current_placements = None
                break

            bins.append(current_placements)
            current_items = [item]
            current_placements = find_loading_plan(current_items, container, allow_rotate)
            if current_placements is None:
                break

        if current_placements is None:
            continue
        if current_items:
            bins.append(current_placements)

        candidate_plan = [
            {
                "container_index": index,
                "placements": placements,
                "summary": summarize_plan(placements, container),
            }
            for index, placements in enumerate(bins, start=1)
        ]
        if best_plan is None or len(candidate_plan) < len(best_plan):
            best_plan = candidate_plan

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
