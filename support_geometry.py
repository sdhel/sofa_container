"""共享支撑几何与实际物理层级计算。"""


def rectangles_cover_footprint(x, y, dx, dy, rectangles, tolerance=1e-9):
    """判断多个矩形的并集能否无缝、完整覆盖指定矩形。"""
    x_end, y_end = float(x) + float(dx), float(y) + float(dy)
    clipped = []
    x_edges = {float(x), x_end}
    y_edges = {float(y), y_end}
    for rx, ry, rdx, rdy in rectangles:
        left, right = max(float(x), float(rx)), min(x_end, float(rx) + float(rdx))
        bottom, top = max(float(y), float(ry)), min(y_end, float(ry) + float(rdy))
        if right - left <= tolerance or top - bottom <= tolerance:
            continue
        clipped.append((left, bottom, right, top))
        x_edges.update((left, right))
        y_edges.update((bottom, top))
    if not clipped:
        return False
    sx, sy = sorted(x_edges), sorted(y_edges)
    for xi in range(len(sx) - 1):
        cx = (sx[xi] + sx[xi + 1]) / 2
        for yi in range(len(sy) - 1):
            cy = (sy[yi] + sy[yi + 1]) / 2
            if not any(l - tolerance <= cx <= r + tolerance and b - tolerance <= cy <= t + tolerance for l, b, r, t in clipped):
                return False
    return True


def _placement_volume(item):
    dimensions = item.get("original_dimensions_cm")
    if dimensions is not None:
        return float(dimensions[0]) * float(dimensions[1]) * float(dimensions[2])
    box = item["box"]
    return float(box[3]) * float(box[4]) * float(box[5])


def _coordinate(item, axis):
    return round(float(item["box"][axis]), 6)


def supporting_indices(upper_index, placements, tolerance=1e-9):
    """返回完整支撑上层产品底面的确定性必要支撑件索引集合。"""
    ux, uy, uz, udx, udy, _ = placements[upper_index]["box"]
    if abs(float(uz)) <= tolerance:
        return set()
    x_end, y_end = float(ux) + float(udx), float(uy) + float(udy)
    candidates = []
    x_edges, y_edges = {float(ux), x_end}, {float(uy), y_end}
    for index, lower in enumerate(placements):
        if index == upper_index:
            continue
        lx, ly, lz, ldx, ldy, ldz = lower["box"]
        if abs((float(lz) + float(ldz)) - float(uz)) > tolerance:
            continue
        left, right = max(float(ux), float(lx)), min(x_end, float(lx) + float(ldx))
        bottom, top = max(float(uy), float(ly)), min(y_end, float(ly) + float(ldy))
        if right - left <= tolerance or top - bottom <= tolerance:
            continue
        candidates.append((index, left, bottom, right, top, lower))
        x_edges.update((left, right))
        y_edges.update((bottom, top))
    if not candidates:
        return set()
    sx, sy = sorted(x_edges), sorted(y_edges)
    cells = []
    for xi in range(len(sx) - 1):
        for yi in range(len(sy) - 1):
            cx, cy = (sx[xi] + sx[xi + 1]) / 2, (sy[yi] + sy[yi + 1]) / 2
            covering = {idx for idx, l, b, r, t, _ in candidates if l - tolerance <= cx <= r + tolerance and b - tolerance <= cy <= t + tolerance}
            if not covering:
                return set()
            cells.append(covering)
    uncovered, selected = set(range(len(cells))), set()
    while uncovered:
        choices = []
        for idx, *_, lower in candidates:
            newly = sum(idx in cells[cell] for cell in uncovered)
            if newly:
                choices.append((-newly, _placement_volume(lower), _coordinate(lower, 0), _coordinate(lower, 1), _coordinate(lower, 2), str(lower.get("label", "")), idx))
        if not choices:
            return set()
        chosen = min(choices)[-1]
        selected.add(chosen)
        uncovered = {cell for cell in uncovered if chosen not in cells[cell]}
    return selected


def annotate_support_layers(placements, tolerance=1e-9):
    """复制 placements 并按支撑依赖计算 layer_index；无效支撑或循环时报错。"""
    items = [dict(item) for item in placements]
    dependencies = {}
    for index, item in enumerate(items):
        if abs(float(item["box"][2])) <= tolerance:
            dependencies[index] = set()
        else:
            supporters = supporting_indices(index, items, tolerance)
            if not supporters:
                raise ValueError(f"产品 {item.get('label', index)} 位于非地面但找不到连续完整支撑平台")
            dependencies[index] = supporters
    resolved = {}

    def resolve(index, visiting):
        if index in resolved:
            return resolved[index]
        if index in visiting:
            raise ValueError("支撑依赖存在循环，无法计算实际层级")
        if abs(float(items[index]["box"][2])) <= tolerance:
            resolved[index] = 1
            return 1
        visiting.add(index)
        levels = [resolve(parent, visiting) for parent in dependencies[index]]
        visiting.remove(index)
        resolved[index] = max(levels) + 1
        return resolved[index]

    for index, item in enumerate(items):
        item["layer_index"] = resolve(index, set())
    return items
