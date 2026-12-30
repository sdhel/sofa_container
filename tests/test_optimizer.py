import unittest

from optimizer import find_loading_plan, find_multi_container_plan, get_orientations, intersects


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

    def test_multi_container_plan_assigns_every_item_once(self):
        items = [
            {"sku": "D1", "label": "D1 #1", "dimensions_cm": [60, 60, 60]},
            {"sku": "D2", "label": "D2 #1", "dimensions_cm": [60, 60, 60]},
            {"sku": "D3", "label": "D3 #1", "dimensions_cm": [60, 60, 60]},
        ]
        plans = find_multi_container_plan(items, (100, 60, 60), False)
        self.assertIsNotNone(plans)
        self.assertEqual(sum(len(plan["placements"]) for plan in plans), 3)
        labels = [p["label"] for plan in plans for p in plan["placements"]]
        self.assertCountEqual(labels, [item["label"] for item in items])
        self.assertEqual([p["container_index"] for p in plans], list(range(1, len(plans) + 1)))

    def test_multi_container_plan_empty_input(self):
        self.assertEqual(find_multi_container_plan([], (100, 100, 100)), [])

    def test_multi_container_plan_does_not_exceed_container_bounds(self):
        items = [
            {"sku": "D1", "label": f"D1 #{i}", "dimensions_cm": [60, 60, 60]}
            for i in range(1, 4)
        ]
        plans = find_multi_container_plan(items, (100, 60, 60), False)
        self.assertIsNotNone(plans)
        for plan in plans:
            boxes = [item["box"] for item in plan["placements"]]
            for box in boxes:
                x, y, z, dx, dy, dz = box
                self.assertLessEqual(x + dx, 100)
                self.assertLessEqual(y + dy, 60)
                self.assertLessEqual(z + dz, 60)
            for i, box in enumerate(boxes):
                for other in boxes[i + 1:]:
                    self.assertFalse(intersects(box, other))


if __name__ == "__main__":
    unittest.main()
