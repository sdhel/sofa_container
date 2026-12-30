import unittest

from loading_order import generate_loading_order


def item(label, x, y, z, row=None, column=None, layer=None, size=(50, 50, 50)):
    result = {
        "sku": "D1",
        "label": label,
        "box": (x, y, z, *size),
    }
    if row is not None:
        result["row_index"] = row
    if column is not None:
        result["column_index"] = column
    if layer is not None:
        result["layer_index"] = layer
    return result


class LoadingOrderTests(unittest.TestCase):
    def test_support_platform_is_installed_before_upper_sofa(self):
        placements = [
            item("upper-y1", 0, 0, 50, 1, 1, 2),
            item("bottom-y2", 0, 50, 0, 1, 2, 1),
            item("bottom-y1", 0, 0, 0, 1, 1, 1),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual(
            [entry["label"] for entry in ordered],
            ["bottom-y1", "bottom-y2", "upper-y1"],
        )

    def test_same_row_lower_layer_then_columns_in_y_order(self):
        placements = [
            item("upper-y1", 0, 0, 50, 1, 1, 2),
            item("bottom-y2", 0, 50, 0, 1, 2, 1),
            item("bottom-y1", 0, 0, 0, 1, 1, 1),
            item("bottom-y3", 0, 100, 0, 1, 3, 1),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual(
            [entry["label"] for entry in ordered],
            ["bottom-y1", "bottom-y2", "bottom-y3", "upper-y1"],
        )

    def test_all_parts_of_combined_platform_precede_upper_sofa(self):
        placements = [
            item("upper", 0, 0, 50, 1, 1, 2, (100, 50, 50)),
            item("base-right", 50, 0, 0, 1, 2, 1),
            item("base-left", 0, 0, 0, 1, 1, 1),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual(
            [entry["label"] for entry in ordered],
            ["base-left", "base-right", "upper"],
        )

    def test_loading_order_uses_ten_cm_overhang_support_core(self):
        placements = [
            item("#15", 210, 100, 85, size=(100, 90, 85)),
            item("#7", 180, 90, 0, size=(160, 90, 85)),
        ]
        ordered = generate_loading_order(placements, overhang_cm=10)
        self.assertEqual([entry["label"] for entry in ordered], ["#7", "#15"])
        self.assertEqual([entry["layer_index"] for entry in ordered], [1, 2])

    def test_platform_with_gap_cannot_support_upper_sofa(self):
        placements = [
            item("upper", 0, 0, 50, 1, 1, 2, (100, 50, 50)),
            item("base-left", 0, 0, 0, 1, 1, 1, (49, 50, 50)),
            item("base-right", 50, 0, 0, 1, 2, 1),
        ]
        with self.assertRaises(ValueError):
            generate_loading_order(placements)

    def test_stale_layer_indices_are_recalculated_from_support_geometry(self):
        placements = [
            item("upper-at-z210", 0, 0, 210, 1, 1, 4, (100, 50, 10)),
            item("wide-ground", 0, 0, 0, 1, 1, 1, (100, 50, 210)),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual(
            [(entry["label"], entry["layer_index"]) for entry in ordered],
            [("wide-ground", 1), ("upper-at-z210", 2)],
        )

    def test_support_chain_is_installed_from_ground_up(self):
        placements = [
            item("top", 0, 0, 100, 1, 1, 3),
            item("middle", 0, 0, 50, 1, 1, 2),
            item("ground", 0, 0, 0, 1, 1, 1),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual([entry["label"] for entry in ordered], ["ground", "middle", "top"])

    def test_rows_are_ordered_by_x_and_can_exceed_two(self):
        placements = [
            item("x100", 100, 0, 0),
            item("x0", 0, 0, 0),
            item("x50", 50, 0, 0),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual([entry["label"] for entry in ordered], ["x0", "x50", "x100"])

    def test_upper_without_support_is_rejected(self):
        placements = [item("floating", 0, 0, 50)]
        with self.assertRaises(ValueError):
            generate_loading_order(placements)

    def test_missing_indices_are_derived_from_x_y_z(self):
        placements = [
            item("x1-y2-z1", 0, 50, 0),
            item("x2-y1-z1", 50, 0, 0),
            item("x1-y1-z1", 0, 0, 0),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual(
            [entry["label"] for entry in ordered],
            ["x1-y1-z1", "x1-y2-z1", "x2-y1-z1"],
        )

    def test_every_item_is_preserved_once_and_coordinates_are_unchanged(self):
        placements = [
            item("upper", 0, 0, 50, 1, 1, 2),
            item("base", 0, 0, 0, 1, 1, 1),
        ]
        original_boxes = {entry["label"]: entry["box"] for entry in placements}
        original_order = [entry["label"] for entry in placements]
        ordered = generate_loading_order(placements)
        self.assertCountEqual([entry["label"] for entry in ordered], original_order)
        self.assertEqual({entry["label"]: entry["box"] for entry in ordered}, original_boxes)
        self.assertEqual([entry["label"] for entry in placements], original_order)
        self.assertIsNot(ordered[0], placements[1])


if __name__ == "__main__":
    unittest.main()
