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


def _supports(upper, lower, tolerance=1e-9):
    ux, uy, uz, udx, udy, _ = upper["box"]
    lx, ly, lz, ldx, ldy, ldz = lower["box"]
    return (
        abs((float(lz) + float(ldz)) - float(uz)) <= tolerance
        and float(lx) - tolerance <= float(ux)
        and float(ly) - tolerance <= float(uy)
        and float(lx) + float(ldx) + tolerance >= float(ux) + float(udx)
        and float(ly) + float(ldy) + tolerance >= float(uy) + float(udy)
    )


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

        supporters = [
            (index, lower)
            for index, lower in enumerate(items)
            if index != upper_index and _supports(upper, lower)
        ]
        if not supporters:
            raise ValueError(
                f"产品 {upper.get('label', upper_index)} 位于非地面但找不到完整支撑平台"
            )

        # 与 optimizer 的保守评价口径一致：多个完整支撑候选时选体积较小者。
        supporters.sort(
            key=lambda pair: (
                _placement_volume(pair[1]),
                _coordinate(pair[1], 0),
                _coordinate(pair[1], 1),
                _coordinate(pair[1], 2),
                str(pair[1].get("label", "")),
            )
        )
        dependencies[upper_index].add(supporters[0][0])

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
