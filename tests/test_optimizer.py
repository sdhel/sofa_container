import unittest

from optimizer import (
    _annotate_rows_and_layers,
    _find_position_for_item,
    _is_fully_supported,
    _plan_score,
    _candidate_orders,
    _contact_metrics,
    _position_score,
    POSITION_STRATEGIES,
    find_loading_plan,
    find_multi_container_plan,
    get_orientations,
    intersects,
    has_clear_door_path,
    pack_items,
)


class OptimizerTests(unittest.TestCase):
    def test_contact_metrics_counts_real_shared_face_and_container_boundary(self):
        placed = [{"box": (0, 0, 0, 50, 50, 50)}]
        candidate = (50, 0, 0, 50, 50, 50)
        total, boundary = _contact_metrics(candidate, placed, (150, 100, 100))
        self.assertEqual(total, 7500)
        self.assertEqual(boundary, 5000)

    def test_edge_only_touch_does_not_count_as_package_contact(self):
        placed = [{"box": (0, 0, 0, 50, 50, 50)}]
        candidate = (50, 50, 0, 50, 50, 50)
        total, boundary = _contact_metrics(candidate, placed, (100, 100, 50))
        self.assertEqual(total, boundary)

    def test_compact_strategy_prefers_more_real_contact_at_same_height(self):
        placed = [{"box": (0, 0, 0, 50, 50, 50)}]
        less_contact = (50, 20, 0, 50, 50, 50)
        more_contact = (0, 50, 0, 50, 50, 50)
        self.assertLess(
            _position_score(more_contact, placed, (100, 100, 50), "COMPACT"),
            _position_score(less_contact, placed, (100, 100, 50), "COMPACT"),
        )
        self.assertLess(
            _position_score(less_contact, placed, (100, 100, 50), "LOWEST"),
            _position_score(more_contact, placed, (100, 100, 50), "LOWEST"),
        )

    def test_all_position_strategies_prioritize_lower_z_first(self):
        self.assertEqual(POSITION_STRATEGIES, ("LOWEST", "COMPACT", "WALL_FIRST"))
        placed = []
        lower = (0, 0, 0, 20, 20, 20)
        upper = (0, 0, 20, 20, 20, 20)
        for strategy in POSITION_STRATEGIES:
            self.assertLess(
                _position_score(lower, placed, (100, 100, 100), strategy),
                _position_score(upper, placed, (100, 100, 100), strategy),
            )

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

    def test_candidate_orders_prioritize_d3_then_d2_then_d1(self):
        items = [
            {"sku": "D1", "label": "D1", "dimensions_cm": [10, 10, 10]},
            {"sku": "D2", "label": "D2", "dimensions_cm": [10, 10, 10]},
            {"sku": "D3", "label": "D3", "dimensions_cm": [10, 10, 10]},
        ]
        orders = _candidate_orders(items)
        self.assertEqual([item["sku"] for item in orders[0]], ["D3", "D2", "D1"])

    def test_loading_plan_places_d3_on_floor_before_d1_when_only_stacking_fits(self):
        items = [
            {"sku": "D1", "label": "D1", "dimensions_cm": [10, 10, 10]},
            {"sku": "D3", "label": "D3", "dimensions_cm": [10, 10, 10]},
        ]
        placements = find_loading_plan(items, (10, 10, 20), False)
        self.assertIsNotNone(placements)
        by_sku = {item["sku"]: item for item in placements}
        self.assertEqual(by_sku["D3"]["box"][2], 0)
        self.assertEqual(by_sku["D1"]["box"][2], 10)
        self.assertEqual(len(placements), len(items))

    def test_plan_score_prefers_d3_on_lower_physical_layer(self):
        d3_high = [{
            "placements": [
                {"sku": "D3", "weight_priority": 3, "layer_index": 2, "box": (0, 0, 10, 10, 10, 10)},
                {"sku": "D1", "weight_priority": 1, "layer_index": 1, "box": (0, 0, 0, 10, 10, 10)},
            ],
            "summary": {"volume_utilization": 0.9},
        }]
        d3_low = [{
            "placements": [
                {"sku": "D3", "weight_priority": 3, "layer_index": 1, "box": (0, 0, 0, 10, 10, 10)},
                {"sku": "D1", "weight_priority": 1, "layer_index": 2, "box": (0, 0, 10, 10, 10, 10)},
            ],
            "summary": {"volume_utilization": 0.4},
        }]
        self.assertLess(_plan_score(d3_low), _plan_score(d3_high))

    def test_container_count_remains_higher_priority_than_layer_preference(self):
        one_container = [{
            "placements": [
                {"sku": "D3", "weight_priority": 3, "layer_index": 2, "box": (0, 0, 10, 10, 10, 10)}
            ],
            "summary": {"volume_utilization": 0.2},
        }]
        two_containers = [
            {"placements": [{"sku": "D3", "weight_priority": 3, "layer_index": 1, "box": (0, 0, 0, 10, 10, 10)}], "summary": {"volume_utilization": 0.8}},
            {"placements": [], "summary": {"volume_utilization": 0.0}},
        ]
        self.assertLess(_plan_score(one_container), _plan_score(two_containers))

    def test_plan_score_prefers_fewer_containers(self):
        one_container = [{"summary": {"volume_utilization": 0.3}}]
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

    def test_plan_score_prefers_fewer_containers_even_with_size_inversion(self):
        one_container = [{
            "placements": [
                {"label": "small-base", "box": (0, 0, 0, 100, 100, 50), "original_dimensions_cm": (100, 100, 50)},
                {"label": "large-top", "box": (0, 0, 50, 90, 90, 100), "original_dimensions_cm": (90, 90, 100)},
            ],
            "summary": {"volume_utilization": 0.8},
        }]
        two_containers = [
            {"placements": [], "summary": {"volume_utilization": 0.4}},
            {"placements": [], "summary": {"volume_utilization": 0.4}},
        ]
        self.assertLess(_plan_score(one_container), _plan_score(two_containers))

    def test_d3_elevated_count_has_priority_over_d2_and_d1(self):
        d3_on_floor = [{
            "placements": [
                {"sku": "D3", "layer_index": 1, "box": (0, 0, 0, 10, 10, 10)},
                {"sku": "D2", "layer_index": 2, "box": (0, 0, 10, 10, 10, 10)},
                {"sku": "D1", "layer_index": 3, "box": (0, 0, 20, 10, 10, 10)},
            ],
            "summary": {"volume_utilization": 0.2},
        }]
        d3_elevated_but_others_lower = [{
            "placements": [
                {"sku": "D3", "layer_index": 2, "box": (0, 0, 10, 10, 10, 10)},
                {"sku": "D2", "layer_index": 1, "box": (10, 0, 0, 10, 10, 10)},
                {"sku": "D1", "layer_index": 1, "box": (20, 0, 0, 10, 10, 10)},
            ],
            "summary": {"volume_utilization": 0.99},
        }]
        self.assertLess(_plan_score(d3_on_floor), _plan_score(d3_elevated_but_others_lower))

    def test_d2_elevated_count_has_priority_over_d1_layer_and_utilization(self):
        d2_on_floor = [{
            "placements": [
                {"sku": "D2", "layer_index": 1, "box": (0, 0, 0, 10, 10, 10)},
                {"sku": "D1", "layer_index": 3, "box": (0, 0, 10, 10, 10, 10)},
            ],
            "summary": {"volume_utilization": 0.2},
        }]
        d2_elevated = [{
            "placements": [
                {"sku": "D2", "layer_index": 2, "box": (0, 0, 10, 10, 10, 10)},
                {"sku": "D1", "layer_index": 1, "box": (10, 0, 0, 10, 10, 10)},
            ],
            "summary": {"volume_utilization": 0.99},
        }]
        self.assertLess(_plan_score(d2_on_floor), _plan_score(d2_elevated))

    def test_d1_layer_cost_has_priority_over_space_utilization(self):
        d1_lower = [{
            "placements": [
                {"sku": "D1", "layer_index": 1, "box": (0, 0, 0, 10, 10, 10)},
            ],
            "summary": {"volume_utilization": 0.2},
        }]
        d1_higher = [{
            "placements": [
                {"sku": "D1", "layer_index": 2, "box": (0, 0, 10, 10, 10, 10)},
            ],
            "summary": {"volume_utilization": 0.99},
        }]
        self.assertLess(_plan_score(d1_lower), _plan_score(d1_higher))

    def test_door_path_rejects_box_behind_existing_box_in_same_yz_lane(self):
        candidate = (0, 0, 0, 50, 50, 50)
        placed = [{"box": (50, 0, 0, 50, 50, 50)}]
        self.assertFalse(has_clear_door_path(candidate, placed, 200))

    def test_door_path_allows_box_in_front_of_existing_box(self):
        candidate = (100, 0, 0, 50, 50, 50)
        placed = [{"box": (0, 0, 0, 50, 50, 50)}]
        self.assertTrue(has_clear_door_path(candidate, placed, 200))

    def test_pack_items_preserves_input_order_and_only_calculates_positions(self):
        items = [
            {"sku": "D1", "label": f"D1 #{i}", "dimensions_cm": [50, 50, 50]}
            for i in range(1, 4)
        ]
        placements = pack_items(items, (200, 50, 50), False)
        self.assertIsNotNone(placements)
        self.assertEqual([item["label"] for item in placements], [item["label"] for item in items])

    def test_ground_candidate_is_supported(self):
        self.assertTrue(_is_fully_supported((0, 0, 0, 50, 50, 50), []))

    def test_upper_candidate_without_platform_is_rejected(self):
        self.assertFalse(_is_fully_supported((0, 0, 50, 50, 50, 50), []))

    def test_single_platform_must_cover_entire_footprint(self):
        placed = [{"box": (0, 0, 0, 50, 50, 50)}]
        self.assertTrue(_is_fully_supported((0, 0, 50, 50, 50, 50), placed))
        self.assertFalse(_is_fully_supported((0, 0, 50, 60, 50, 50), placed))

    def test_multiple_products_can_form_one_continuous_support_platform(self):
        placed = [
            {"box": (0, 0, 0, 50, 50, 50)},
            {"box": (50, 0, 0, 50, 50, 50)},
        ]
        self.assertTrue(_is_fully_supported((0, 0, 50, 100, 50, 40), placed))

    def test_d3_sized_base_cannot_be_supported_by_d1_sized_base(self):
        # D1 顶面为 100 x 90；D3 底面为 210 x 90，长度明显超出。
        placed = [{"box": (0, 0, 0, 100, 90, 85)}]
        self.assertFalse(_is_fully_supported((0, 0, 85, 210, 90, 85), placed))

    def test_larger_single_platform_can_support_smaller_item(self):
        placed = [{"box": (0, 0, 0, 210, 90, 85)}]
        self.assertTrue(_is_fully_supported((0, 0, 85, 100, 90, 85), placed))

    def test_support_uses_rotated_candidate_footprint(self):
        # 候选件已经按旋转后的 dx=90, dy=210 传入；下层平台无法包含其 Y 尺寸。
        placed = [{"box": (0, 0, 0, 210, 100, 85)}]
        self.assertFalse(_is_fully_supported((0, 0, 85, 90, 210, 85), placed))

    def test_ten_cm_overhang_allows_sofa_15_next_to_sofa_8_without_collision(self):
        # #7 位于地面并支撑 #15 的内缩核心；#10 与 #15 的 Y 边界相接，#8 与 #15 的 X 边界相接。
        placed = [
            {"label": "#7", "box": (180, 90, 0, 160, 90, 85)},
            {"label": "#10", "box": (210, 0, 85, 90, 100, 85)},
            {"label": "#8", "box": (0, 90, 85, 210, 90, 85)},
        ]
        candidate = (210, 100, 85, 100, 90, 85)
        self.assertTrue(_is_fully_supported(candidate, placed, overhang_cm=10))
        self.assertFalse(_is_fully_supported(candidate, placed, overhang_cm=0))
        self.assertTrue(all(not intersects(candidate, item["box"]) for item in placed))

    def test_position_search_generates_overhang_offset_candidate(self):
        placed = [
            {"label": "#7", "box": (180, 90, 0, 160, 90, 85)},
            {"label": "#10", "box": (210, 0, 85, 90, 100, 85)},
            {"label": "#8", "box": (0, 90, 85, 210, 90, 85)},
        ]
        item = {"sku": "D1", "label": "#15", "dimensions_cm": [100, 90, 85]}
        box = _find_position_for_item(
            item, placed, [(210, 90, 85)], (500, 235, 269),
            allow_rotate=False, overhang_cm=10,
        )
        self.assertEqual(box, (210, 100, 85, 100, 90, 85))

    def test_support_gap_is_rejected(self):
        placed = [
            {"box": (0, 0, 0, 49, 50, 50)},
            {"box": (50, 0, 0, 50, 50, 50)},
        ]
        self.assertFalse(_is_fully_supported((0, 0, 50, 100, 50, 40), placed))

    def test_support_surfaces_at_different_heights_cannot_be_combined(self):
        placed = [
            {"box": (0, 0, 0, 50, 50, 50)},
            {"box": (50, 0, 10, 50, 50, 30)},
        ]
        self.assertFalse(_is_fully_supported((0, 0, 50, 100, 50, 40), placed))

    def test_upper_level_is_used_when_a_full_platform_is_available(self):
        items = [
            {"sku": "D1", "label": "bottom", "dimensions_cm": [50, 50, 50]},
            {"sku": "D1", "label": "top", "dimensions_cm": [50, 50, 50]},
        ]
        placements = pack_items(items, (50, 50, 100), False)
        self.assertIsNotNone(placements)
        self.assertEqual(placements[1]["box"][2], 50)
        self.assertEqual(placements[1]["layer_index"], 2)

    def test_row_count_is_dynamic_along_x_and_can_exceed_two(self):
        items = [
            {"sku": "D1", "label": f"row-{i}", "dimensions_cm": [50, 50, 50]}
            for i in range(1, 4)
        ]
        placements = pack_items(items, (150, 50, 50), False)
        self.assertIsNotNone(placements)
        self.assertEqual({item["row_index"] for item in placements}, {1, 2, 3})
        self.assertEqual({item["column_index"] for item in placements}, {1})
        self.assertEqual({item["layer_index"] for item in placements}, {1})

    def test_row_and_column_indices_follow_x_and_y_axes(self):
        placements = [
            {"box": (100, 50, 0, 10, 10, 10)},
            {"box": (0, 100, 0, 10, 10, 10)},
            {"box": (0, 0, 0, 10, 10, 10)},
            {"box": (50, 0, 0, 10, 10, 10)},
        ]
        _annotate_rows_and_layers(placements)
        self.assertEqual(
            [(p["row_index"], p["column_index"], p["layer_index"]) for p in placements],
            [(3, 2, 1), (1, 3, 1), (1, 1, 1), (2, 1, 1)],
        )

    def test_layer_index_uses_support_chain_not_absolute_z_height(self):
        placements = [
            {"label": "wide-ground", "box": (0, 0, 0, 100, 50, 210)},
            {"label": "upper-at-z210", "box": (0, 0, 210, 100, 50, 10)},
        ]
        _annotate_rows_and_layers(placements)
        self.assertEqual([item["layer_index"] for item in placements], [1, 2])

    def test_layer_index_increases_for_each_support_link(self):
        placements = [
            {"label": "ground", "box": (0, 0, 0, 50, 50, 50)},
            {"label": "middle", "box": (0, 0, 50, 50, 50, 100)},
            {"label": "top", "box": (0, 0, 150, 50, 50, 20)},
        ]
        _annotate_rows_and_layers(placements)
        self.assertEqual([item["layer_index"] for item in placements], [1, 2, 3])

    def test_combined_support_layer_uses_highest_required_support_layer_plus_one(self):
        placements = [
            {"label": "ground-left", "box": (0, 0, 0, 50, 50, 50)},
            {"label": "ground-right", "box": (50, 0, 0, 50, 50, 20)},
            {"label": "right-upper-support", "box": (50, 0, 20, 50, 50, 30)},
            {"label": "combined-upper", "box": (0, 0, 50, 100, 50, 10)},
        ]
        _annotate_rows_and_layers(placements)
        self.assertEqual(
            [item["layer_index"] for item in placements],
            [1, 1, 2, 3],
        )

    def test_search_progress_callback_reports_attempt_numbers(self):
        items = [
            {"sku": "D1", "label": f"D1 #{i}", "dimensions_cm": [30 + i, 30, 30]}
            for i in range(1, 5)
        ]
        events = []
        find_multi_container_plan(
            items, (100, 100, 100), True, search_iterations=3,
            progress_callback=events.append,
        )
        self.assertTrue(events)
        self.assertEqual(events[-1]["phase"], "complete")
        self.assertEqual(events[-1]["current"], events[-1]["total"])
        self.assertEqual(events[-1]["status"], "complete")
        completed = [event for event in events if event.get("status") == "completed"]
        running = [event for event in events if event.get("status") == "running"]
        self.assertEqual([event["current"] for event in completed], list(range(1, events[-1]["total"] + 1)))
        self.assertEqual([event["current"] for event in running], list(range(1, events[-1]["total"] + 1)))
        self.assertIn("best_container_count", events[0])
        self.assertIn(events[0]["position_strategy"], POSITION_STRATEGIES)
        expected_attempts = (len(_candidate_orders(items)) + 3) * len(POSITION_STRATEGIES)
        self.assertEqual(events[-1]["total"], expected_attempts)
        self.assertEqual(
            {event["position_strategy"] for event in completed},
            set(POSITION_STRATEGIES),
        )

    def test_search_iterations_must_be_positive_integer(self):
        items = [{"sku": "D1", "label": "D1 #1", "dimensions_cm": [20, 20, 20]}]
        with self.assertRaises(ValueError):
            find_multi_container_plan(items, (100, 100, 100), search_iterations=0)


if __name__ == "__main__":
    unittest.main()
