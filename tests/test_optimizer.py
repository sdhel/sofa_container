import unittest

from optimizer import find_loading_plan, get_orientations, intersects


class OptimizerTests(unittest.TestCase):
    def test_rotation_generates_six_unique_orientations(self):
        self.assertEqual(len(get_orientations((100, 80, 60), True)), 6)

    def test_two_items_fit_without_overlap(self):
        items = [
            {"sku": "D1", "label": "D1 #1", "dimensions_cm": [50, 50, 50]},
            {"sku": "D1", "label": "D1 #2", "dimensions_cm": [50, 50, 50]},
        ]
        placements = find_loading_plan(items, (100, 100, 100), False)
        self.assertIsNotNone(placements)
        self.assertEqual(len(placements), 2)
        self.assertFalse(intersects(placements[0]["box"], placements[1]["box"]))

    def test_item_too_large_returns_no_plan(self):
        items = [
            {"sku": "D3", "label": "D3 #1", "dimensions_cm": [120, 50, 50]}
        ]
        self.assertIsNone(find_loading_plan(items, (100, 100, 100), False))

    def test_rotation_can_make_item_fit(self):
        items = [
            {"sku": "D2", "label": "D2 #1", "dimensions_cm": [110, 50, 50]}
        ]
        self.assertIsNotNone(find_loading_plan(items, (50, 110, 50), True))


if __name__ == "__main__":
    unittest.main()
