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


def _rectangles_cover_footprint(x, y, dx, dy, rectangles, tolerance=1e-9):
    """判断同一高度的多个矩形并集能否无缝覆盖指定矩形。"""
    x_end, y_end = x + dx, y + dy
    clipped = []
    x_edges = {x, x_end}
    y_edges = {y, y_end}

    for rx, ry, rdx, rdy in rectangles:
        left = max(x, rx)
        right = min(x_end, rx + rdx)
        bottom = max(y, ry)
        top = min(y_end, ry + rdy)
        if right - left <= tolerance or top - bottom <= tolerance:
            continue
        clipped.append((left, bottom, right, top))
        x_edges.update((left, right))
        y_edges.update((bottom, top))

    if not clipped:
        return False

    sorted_x = sorted(x_edges)
    sorted_y = sorted(y_edges)
    for x_index in range(len(sorted_x) - 1):
        cell_x = (sorted_x[x_index] + sorted_x[x_index + 1]) / 2
        for y_index in range(len(sorted_y) - 1):
            cell_y = (sorted_y[y_index] + sorted_y[y_index + 1]) / 2
            if not any(
                left - tolerance <= cell_x <= right + tolerance
                and bottom - tolerance <= cell_y <= top + tolerance
                for left, bottom, right, top in clipped
            ):
                return False
    return True


def _is_fully_supported(candidate, placed, tolerance=1e-9):
    """候选件底面必须被同一高度的一件或多件下层产品顶部完整覆盖。"""
    x, y, z, dx, dy, dz = candidate
    if abs(z) <= tolerance:
        return True

    support_rectangles = []
    for item in placed:
        ox, oy, oz, odx, ody, odz = item["box"]
        if abs((oz + odz) - z) <= tolerance:
            support_rectangles.append((ox, oy, odx, ody))

    return _rectangles_cover_footprint(
        x, y, dx, dy, support_rectangles, tolerance
    )


def _annotate_rows_and_layers(placements):
    """按坐标起点分别生成 X 排、Y 列、Z 层编号，不限定数量。"""
    axis_fields = (
        (0, "row_index"),       # 排：X 货柜长度方向
        (1, "column_index"),    # 列：Y 货柜宽度方向
        (2, "layer_index"),     # 层：Z 货柜高度方向
    )
    for axis, field in axis_fields:
        positions = sorted({round(item["box"][axis], 6) for item in placements})
        lookup = {position: index for index, position in enumerate(positions, start=1)}
        for item in placements:
            item[field] = lookup[round(item["box"][axis], 6)]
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


def _plan_score(plan):
    """字典序评分：柜数优先，其次减少大件压小件，再比较利用率。"""
    if not plan:
        return (0, 0.0, 0, 0.0, 0.0)

    inversion_severity, inversion_count = _stacking_inversion_metrics(plan)
    utilizations = [entry["summary"]["volume_utilization"] for entry in plan]
    average = sum(utilizations) / len(utilizations)
    variance = sum((value - average) ** 2 for value in utilizations) / len(utilizations)
    return (
        len(plan),
        inversion_severity,
        inversion_count,
        -min(utilizations),
        variance,
    )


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
