"""独立安装顺序模块：只重排已计算的 placements，不改变空间坐标。"""


def _row_key(item):
    if item.get("row_index") is not None:
        return int(item["row_index"])
    return round(float(item["box"][1]), 6)


def generate_loading_order(placements):
    """按排优先；同一排按 X 位置，同一位置按 Z 从低到高。

    返回新的列表和新的字典对象，避免原地修改 optimizer 的摆放结果。
    """
    ordered = sorted(
        placements,
        key=lambda item: (
            _row_key(item),
            round(float(item["box"][0]), 6),
            round(float(item["box"][2]), 6),
            round(float(item["box"][1]), 6),
            str(item.get("label", "")),
        ),
    )
    return [dict(item) for item in ordered]
