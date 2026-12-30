import unittest

from optimizer import (
    _plan_score,
    find_loading_plan,
    find_multi_container_plan,
    get_orientations,
    intersects,
    has_clear_door_path,
    pack_items,
)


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
        plans = find_multi_container_plan(items, (100, 60, 60), False, 10)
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
        plans = find_multi_container_plan(items, (100, 60, 60), False, 10)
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

    def test_multi_start_search_is_reproducible(self):
        items = [
            {"sku": "D1", "label": f"D1 #{i}", "dimensions_cm": [40 + i, 50, 60]}
            for i in range(1, 8)
        ]
        first = find_multi_container_plan(items, (120, 100, 100), True, 20, 123)
        second = find_multi_container_plan(items, (120, 100, 100), True, 20, 123)
        self.assertEqual(first, second)

    def test_more_search_rounds_never_discards_deterministic_baseline(self):
        items = [
            {"sku": "D1", "label": f"D1 #{i}", "dimensions_cm": [60, 50 + i, 60]}
            for i in range(1, 9)
        ]
        baseline = find_multi_container_plan(items, (150, 100, 100), True, 1, 42)
        expanded = find_multi_container_plan(items, (150, 100, 100), True, 30, 42)
        self.assertIsNotNone(baseline)
        self.assertIsNotNone(expanded)
        self.assertLessEqual(len(expanded), len(baseline))

    def test_plan_score_prefers_fewer_containers(self):
        one_container = [{
            "summary": {"volume_utilization": 0.3}
        }]
        two_containers = [
            {"summary": {"volume_utilization": 0.9}},
            {"summary": {"volume_utilization": 0.9}},
        ]
        self.assertLess(_plan_score(one_container), _plan_score(two_containers))

    def test_plan_score_prefers_higher_minimum_utilization(self):
        balanced = [
            {"summary": {"volume_utilization": 0.6}},
            {"summary": {"volume_utilization": 0.6}},
        ]
        unbalanced = [
            {"summary": {"volume_utilization": 0.9}},
            {"summary": {"volume_utilization": 0.3}},
        ]
        self.assertLess(_plan_score(balanced), _plan_score(unbalanced))


    def test_door_path_rejects_box_behind_existing_box_in_same_yz_lane(self):
        # Door is at X=200; the candidate's exit path is blocked by an existing box.
        candidate = (0, 0, 0, 50, 50, 50)
        placed = [{"box": (50, 0, 0, 50, 50, 50)}]
        self.assertFalse(has_clear_door_path(candidate, placed, 200))

    def test_door_path_allows_box_in_front_of_existing_box(self):
        candidate = (100, 0, 0, 50, 50, 50)
        placed = [{"box": (0, 0, 0, 50, 50, 50)}]
        self.assertTrue(has_clear_door_path(candidate, placed, 200))

    def test_pack_items_keeps_reverse_unloading_path_clear(self):
        items = [
            {"sku": "D1", "label": "D1 #1", "dimensions_cm": [50, 50, 50]},
            {"sku": "D1", "label": "D1 #2", "dimensions_cm": [50, 50, 50]},
            {"sku": "D1", "label": "D1 #3", "dimensions_cm": [50, 50, 50]},
        ]
        placements = pack_items(items, (200, 50, 50), False)
        self.assertIsNotNone(placements)
        for index in range(len(placements) - 1, -1, -1):
            current = placements[index]["box"]
            earlier = placements[:index]
            self.assertTrue(
                has_clear_door_path(current, earlier, 200),
                msg=f"{placements[index]['label']} 的卸货通道被阻挡",
            )

    def test_search_iterations_must_be_positive_integer(self):
        items = [
            {"sku": "D1", "label": "D1 #1", "dimensions_cm": [20, 20, 20]}
        ]
        with self.assertRaises(ValueError):
            find_multi_container_plan(items, (100, 100, 100), search_iterations=0)


if __name__ == "__main__":
    unittest.main()
