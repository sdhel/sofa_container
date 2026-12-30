"""独立安装顺序模块：按支撑依赖重排 placements，不改变空间坐标。"""


def _coordinate(item, axis):
    return round(float(item["box"][axis]), 6)


def _axis_order_key(item, index_field, axis):
    value = item.get(index_field)
    return int(value) if value is not None else _coordinate(item, axis)


def _placement_volume(item):
    dimensions = item.get("original_dimensions_cm")
    if dimensions is not None:
        return float(dimensions[0]) * float(dimensions[1]) * float(dimensions[2])
    box = item["box"]
    return float(box[3]) * float(box[4]) * float(box[5])


def _supporting_indices(upper, items, tolerance=1e-9):
    """找出一组确定性的必要支撑件，其顶面并集完整覆盖 upper 底面。"""
    ux, uy, uz, udx, udy, _ = upper["box"]
    x_end, y_end = float(ux) + float(udx), float(uy) + float(udy)
    candidates = []
    x_edges = {float(ux), x_end}
    y_edges = {float(uy), y_end}

    for index, lower in enumerate(items):
        lx, ly, lz, ldx, ldy, ldz = lower["box"]
        if abs((float(lz) + float(ldz)) - float(uz)) > tolerance:
            continue
        left = max(float(ux), float(lx))
        right = min(x_end, float(lx) + float(ldx))
        bottom = max(float(uy), float(ly))
        top = min(y_end, float(ly) + float(ldy))
        if right - left <= tolerance or top - bottom <= tolerance:
            continue
        candidates.append((index, left, bottom, right, top, lower))
        x_edges.update((left, right))
        y_edges.update((bottom, top))

    if not candidates:
        return set()

    sorted_x = sorted(x_edges)
    sorted_y = sorted(y_edges)
    cells = []
    for xi in range(len(sorted_x) - 1):
        for yi in range(len(sorted_y) - 1):
            cx = (sorted_x[xi] + sorted_x[xi + 1]) / 2
            cy = (sorted_y[yi] + sorted_y[yi + 1]) / 2
            covering = {
                index for index, left, bottom, right, top, _ in candidates
                if left - tolerance <= cx <= right + tolerance
                and bottom - tolerance <= cy <= top + tolerance
            }
            if not covering:
                return set()
            cells.append(covering)

    # 贪心选择覆盖单元最多的支撑件；并列时按体积、坐标、label 稳定决策。
    uncovered = set(range(len(cells)))
    selected = set()
    while uncovered:
        choices = []
        for index, *_, lower in candidates:
            newly_covered = sum(index in cells[cell] for cell in uncovered)
            if newly_covered:
                choices.append((
                    -newly_covered,
                    _placement_volume(lower),
                    _coordinate(lower, 0),
                    _coordinate(lower, 1),
                    _coordinate(lower, 2),
                    str(lower.get("label", "")),
                    index,
                ))
        if not choices:
            return set()
        chosen = min(choices)[-1]
        selected.add(chosen)
        uncovered = {
            cell for cell in uncovered if chosen not in cells[cell]
        }

    return selected


def _sort_key(item):
    x, y, z, _, _, _ = item["box"]
    return (
        _axis_order_key(item, "row_index", 0),
        _axis_order_key(item, "layer_index", 2),
        _axis_order_key(item, "column_index", 1),
        _coordinate(item, 0),
        _coordinate(item, 1),
        _coordinate(item, 2),
        str(item.get("label", "")),
    )


def generate_loading_order(placements):
    """先满足支撑依赖，再按 X 排、Z 层、Y 列生成安装顺序。

    上层产品必须等待完整承托它的下层产品安装。每次只从当前依赖已满足
    的产品中选择排序最靠前的一件，因而不会让上层越过尚未安装的平台。
    返回新的列表和新的字典对象，不修改输入及 box 坐标。
    """
    items = list(placements)
    dependencies = {index: set() for index in range(len(items))}

    for upper_index, upper in enumerate(items):
        ux, uy, uz, _, _, _ = upper["box"]
        if float(uz) <= 1e-9:
            continue

        support_indices = _supporting_indices(upper, items)
        support_indices.discard(upper_index)
        if not support_indices:
            raise ValueError(
                f"产品 {upper.get('label', upper_index)} 位于非地面但找不到连续完整支撑平台"
            )
        dependencies[upper_index].update(support_indices)

    remaining = set(range(len(items)))
    installed = set()
    ordered = []

    while remaining:
        available = [
            index for index in remaining
            if dependencies[index].issubset(installed)
        ]
        if not available:
            raise ValueError("安装支撑依赖存在循环，无法生成安全安装顺序")

        next_index = min(available, key=lambda index: _sort_key(items[index]))
        ordered.append(dict(items[next_index]))
        installed.add(next_index)
        remaining.remove(next_index)

    return ordered
