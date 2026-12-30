import csv
import io
import unittest

from presentation import (
    build_loading_order_dataframe,
    build_loading_order_csv,
    build_3d_figure,
    build_placement_csv,
    build_placement_dataframe,
    filter_placements_by_layer,
)


def placement(label, row, column, layer, box):
    return {
        "sku": "D1",
        "label": label,
        "row_index": row,
        "column_index": column,
        "layer_index": layer,
        "box": box,
    }


class LoadingOrderTableTests(unittest.TestCase):
    def test_rows_follow_loading_order_exactly(self):
        loading_order = [
            placement("inside-bottom", 1, 1, 1, (0, 0, 0, 50, 50, 50)),
            placement("inside-column2", 1, 2, 1, (0, 50, 0, 50, 50, 50)),
            placement("inside-upper", 1, 1, 2, (0, 0, 50, 50, 50, 50)),
        ]
        dataframe = build_loading_order_dataframe(loading_order)
        self.assertEqual(
            dataframe["产品"].tolist(),
            ["inside-bottom", "inside-column2", "inside-upper"],
        )
        self.assertEqual(dataframe["安装顺序"].tolist(), [1, 2, 3])

    def test_table_has_row_column_layer_and_coordinate_columns(self):
        loading_order = [
            placement("sofa", 2, 3, 4, (10, 20, 30, 40, 50, 60)),
        ]
        dataframe = build_loading_order_dataframe(loading_order)
        self.assertEqual(
            dataframe.iloc[0][[
                "排 X", "列 Y", "层 Z", "X位置(cm)", "Y位置(cm)", "Z位置(cm)",
                "摆放长度(cm)", "摆放宽度(cm)", "摆放高度(cm)",
            ]].tolist(),
            [2, 3, 4, 10, 20, 30, 40, 50, 60],
        )

    def test_placement_table_has_same_axis_labels(self):
        placements = [placement("sofa", 2, 3, 4, (10, 20, 30, 40, 50, 60))]
        dataframe = build_placement_dataframe(placements)
        self.assertEqual(dataframe.iloc[0][["排 X", "列 Y", "层 Z"]].tolist(), [2, 3, 4])

    def test_empty_order_keeps_table_columns(self):
        dataframe = build_loading_order_dataframe([])
        self.assertEqual(len(dataframe), 0)
        self.assertIn("安装顺序", dataframe.columns)
        self.assertIn("列 Y", dataframe.columns)

    def test_input_order_is_not_modified(self):
        loading_order = [
            placement("b", 1, 1, 1, (50, 0, 0, 50, 50, 50)),
            placement("a", 1, 1, 1, (0, 0, 0, 50, 50, 50)),
        ]
        before = [item["label"] for item in loading_order]
        build_loading_order_dataframe(loading_order)
        self.assertEqual([item["label"] for item in loading_order], before)

    def test_loading_order_csv_keeps_order_and_utf8_bom(self):
        loading_order = [
            placement("里侧底层", 1, 1, 1, (0, 0, 0, 50, 50, 50)),
            placement("靠门上层", 1, 1, 2, (100, 0, 50, 50, 50, 50)),
        ]
        csv_bytes = build_loading_order_csv(loading_order)
        self.assertTrue(csv_bytes.startswith(b"\xef\xbb\xbf"))
        rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
        self.assertEqual([row["产品"] for row in rows], ["里侧底层", "靠门上层"])
        self.assertEqual([row["安装顺序"] for row in rows], ["1", "2"])
        self.assertIn("列 Y", rows[0])

    def test_placement_csv_exports_axis_columns_with_utf8_bom(self):
        placements = [
            placement("沙发D1", 2, 3, 1, (10, 20, 0, 50, 60, 70)),
        ]
        csv_bytes = build_placement_csv(placements)
        self.assertTrue(csv_bytes.startswith(b"\xef\xbb\xbf"))
        rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["产品"], "沙发D1")
        self.assertEqual(rows[0]["排 X"], "2")
        self.assertEqual(rows[0]["列 Y"], "3")
        self.assertEqual(rows[0]["X位置(cm)"], "10")


    def test_3d_figure_shows_installation_numbers_from_loading_order(self):
        placements = [
            placement("sofa-a", 1, 1, 1, (0, 0, 0, 50, 50, 50)),
            placement("sofa-b", 1, 2, 1, (0, 50, 0, 50, 50, 50)),
        ]
        loading_order = [placements[1], placements[0]]
        figure = build_3d_figure(placements, (200, 100, 100), loading_order=loading_order)
        number_trace = next(trace for trace in figure.data if trace.name == "安装顺序编号")
        self.assertEqual(list(number_trace.text), ["2", "1"])
        self.assertEqual(list(number_trace.x), [25, 25])
        self.assertEqual(list(number_trace.y), [25, 75])
        self.assertEqual(list(number_trace.z), [50, 50])

    def test_3d_figure_without_loading_order_remains_compatible(self):
        figure = build_3d_figure([], (200, 100, 100))
        self.assertFalse(any(trace.name == "安装顺序编号" for trace in figure.data))

    def test_layer_filter_only_returns_requested_physical_layer(self):
        placements = [
            placement("ground", 1, 1, 1, (0, 0, 0, 50, 50, 50)),
            placement("upper", 1, 1, 2, (0, 0, 50, 50, 50, 50)),
            placement("top", 1, 1, 3, (0, 0, 100, 50, 50, 50)),
        ]
        self.assertEqual([item["label"] for item in filter_placements_by_layer(placements, 1)], ["ground"])
        self.assertEqual([item["label"] for item in filter_placements_by_layer(placements, 2)], ["upper"])
        self.assertEqual([item["label"] for item in filter_placements_by_layer(placements, 3)], ["top"])

    def test_all_layers_filter_preserves_all_placements(self):
        placements = [
            placement("ground", 1, 1, 1, (0, 0, 0, 50, 50, 50)),
            placement("upper", 1, 1, 2, (0, 0, 50, 50, 50, 50)),
            placement("top", 1, 1, 3, (0, 0, 100, 50, 50, 50)),
        ]
        self.assertEqual(
            [item["label"] for item in filter_placements_by_layer(placements)],
            ["ground", "upper", "top"],
        )

    def test_filtered_figure_keeps_original_installation_numbers(self):
        placements = [
            placement("ground", 1, 1, 1, (0, 0, 0, 50, 50, 50)),
            placement("upper", 1, 1, 2, (0, 0, 50, 50, 50, 50)),
            placement("top", 1, 1, 3, (0, 0, 100, 50, 50, 50)),
        ]
        loading_order = [placements[0], placements[1], placements[2]]
        visible = filter_placements_by_layer(placements, 2)
        figure = build_3d_figure(visible, (200, 100, 200), loading_order=loading_order)
        number_trace = next(trace for trace in figure.data if trace.name == "安装顺序编号")
        self.assertEqual(list(number_trace.text), ["2"])

if __name__ == "__main__":
    unittest.main()
