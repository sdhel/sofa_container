import unittest

from presentation import build_loading_order_dataframe


def placement(label, row, layer, box):
    return {
        "sku": "D1",
        "label": label,
        "row_index": row,
        "layer_index": layer,
        "box": box,
    }


class LoadingOrderTableTests(unittest.TestCase):
    def test_rows_follow_loading_order_exactly(self):
        loading_order = [
            placement("inside-bottom", 1, 1, (0, 0, 0, 50, 50, 50)),
            placement("inside-upper", 1, 2, (0, 0, 50, 50, 50, 50)),
            placement("near-door", 1, 1, (100, 0, 0, 50, 50, 50)),
        ]
        dataframe = build_loading_order_dataframe(loading_order)
        self.assertEqual(
            dataframe["产品"].tolist(),
            ["inside-bottom", "inside-upper", "near-door"],
        )
        self.assertEqual(dataframe["安装顺序"].tolist(), [1, 2, 3])

    def test_table_has_location_and_dimension_columns(self):
        loading_order = [
            placement("sofa", 2, 3, (10, 20, 30, 40, 50, 60)),
        ]
        dataframe = build_loading_order_dataframe(loading_order)
        self.assertEqual(
            dataframe.iloc[0][[
                "排号", "层号", "X位置(cm)", "Y位置(cm)", "Z位置(cm)",
                "摆放长度(cm)", "摆放宽度(cm)", "摆放高度(cm)",
            ]].tolist(),
            [2, 3, 10, 20, 30, 40, 50, 60],
        )

    def test_empty_order_keeps_table_columns(self):
        dataframe = build_loading_order_dataframe([])
        self.assertEqual(len(dataframe), 0)
        self.assertIn("安装顺序", dataframe.columns)
        self.assertIn("产品", dataframe.columns)

    def test_input_order_is_not_modified(self):
        loading_order = [
            placement("b", 1, 1, (50, 0, 0, 50, 50, 50)),
            placement("a", 1, 1, (0, 0, 0, 50, 50, 50)),
        ]
        before = [item["label"] for item in loading_order]
        build_loading_order_dataframe(loading_order)
        self.assertEqual([item["label"] for item in loading_order], before)


if __name__ == "__main__":
    unittest.main()
