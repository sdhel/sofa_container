"""独立安装顺序模块：按支撑依赖重排 placements，不改变空间坐标。"""

from support_geometry import annotate_support_layers, supporting_indices


def _coordinate(item, axis):
    return round(float(item["box"][axis]), 6)


def _axis_order_key(item, index_field, axis):
    value = item.get(index_field)
    return int(value) if value is not None else _coordinate(item, axis)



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


def generate_loading_order(placements, overhang_cm=0.0):
    """先满足支撑依赖，再按 X 排、实际支撑层级、Y 列生成安装顺序。

    上层产品必须等待完整承托它的下层产品安装。每次只从当前依赖已满足
    的产品中选择排序最靠前的一件，因而不会让上层越过尚未安装的平台。
    返回新的列表和新的字典对象，不修改输入及 box 坐标。
    """
    items = annotate_support_layers(placements, overhang_cm=overhang_cm)
    dependencies = {index: set() for index in range(len(items))}

    for upper_index, upper in enumerate(items):
        if float(upper["box"][2]) <= 1e-9:
            continue
        support_indices = supporting_indices(upper_index, items, overhang_cm=overhang_cm)
        if not support_indices:
            raise ValueError(
                f"产品 {upper.get('label', upper_index)} 位于非地面但找不到有效支撑核心平台"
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
