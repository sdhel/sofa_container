import unittest

from loading_order import generate_loading_order


def item(label, row, x, z, y=0):
    return {
        "sku": "D1",
        "label": label,
        "row_index": row,
        "layer_index": int(z // 50) + 1,
        "box": (x, y, z, 50, 50, 50),
    }


class LoadingOrderTests(unittest.TestCase):
    def test_row_one_is_completed_before_row_two(self):
        placements = [
            item("row2-bottom", 2, 0, 0, 50),
            item("row1-bottom", 1, 0, 0, 0),
            item("row2-upper", 2, 0, 50, 50),
            item("row1-upper", 1, 0, 50, 0),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual(
            [entry["label"] for entry in ordered],
            ["row1-bottom", "row1-upper", "row2-bottom", "row2-upper"],
        )

    def test_same_row_positions_are_sorted_from_inside_to_door(self):
        placements = [
            item("x100", 1, 100, 0),
            item("x0", 1, 0, 0),
            item("x50", 1, 50, 0),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual([entry["label"] for entry in ordered], ["x0", "x50", "x100"])

    def test_same_row_and_x_are_sorted_bottom_to_top(self):
        placements = [
            item("top", 1, 0, 100),
            item("bottom", 1, 0, 0),
            item("middle", 1, 0, 50),
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual([entry["label"] for entry in ordered], ["bottom", "middle", "top"])

    def test_supports_more_than_two_rows(self):
        placements = [item(f"row-{row}", row, 0, 0, row * 50) for row in (3, 1, 4, 2)]
        ordered = generate_loading_order(placements)
        self.assertEqual([entry["row_index"] for entry in ordered], [1, 2, 3, 4])

    def test_every_item_is_preserved_once_and_coordinates_are_unchanged(self):
        placements = [
            item("a", 1, 0, 0),
            item("b", 1, 0, 50),
            item("c", 2, 0, 0, 50),
        ]
        original_boxes = {entry["label"]: entry["box"] for entry in placements}
        ordered = generate_loading_order(placements)
        self.assertCountEqual([entry["label"] for entry in ordered], ["a", "b", "c"])
        self.assertEqual({entry["label"]: entry["box"] for entry in ordered}, original_boxes)
        self.assertEqual([entry["label"] for entry in placements], ["a", "b", "c"])

    def test_can_derive_row_from_y_when_row_index_missing(self):
        placements = [
            {"label": "row2", "box": (0, 50, 0, 50, 50, 50)},
            {"label": "row1", "box": (0, 0, 0, 50, 50, 50)},
        ]
        ordered = generate_loading_order(placements)
        self.assertEqual([entry["label"] for entry in ordered], ["row1", "row2"])


if __name__ == "__main__":
    unittest.main()
