import csv
import io
import unittest

from presentation import (
    build_loading_order_dataframe,
    build_loading_order_csv,
    build_placement_csv,
)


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

    def test_loading_order_csv_keeps_order_and_utf8_bom(self):
        loading_order = [
            placement("里侧底层", 1, 1, (0, 0, 0, 50, 50, 50)),
            placement("靠门上层", 1, 2, (100, 0, 50, 50, 50, 50)),
        ]
        csv_bytes = build_loading_order_csv(loading_order)
        self.assertTrue(csv_bytes.startswith(b"\\xef\\xbb\\xbf"))
        rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
        self.assertEqual([row["产品"] for row in rows], ["里侧底层", "靠门上层"])
        self.assertEqual([row["安装顺序"] for row in rows], ["1", "2"])

    def test_placement_csv_exports_position_rows_with_utf8_bom(self):
        placements = [
            placement("沙发D1", 2, 1, (10, 20, 0, 50, 60, 70)),
        ]
        csv_bytes = build_placement_csv(placements)
        self.assertTrue(csv_bytes.startswith(b"\\xef\\xbb\\xbf"))
        rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["产品"], "沙发D1")
        self.assertEqual(rows[0]["排号"], "2")
        self.assertEqual(rows[0]["X位置(cm)"], "10")


if __name__ == "__main__":
    unittest.main()
