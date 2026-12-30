import unittest

from support_geometry import annotate_support_layers, rectangles_cover_footprint


class SupportGeometryTests(unittest.TestCase):
    def test_ground_products_are_first_layer(self):
        placements = [{"label": "ground", "box": (0, 0, 0, 100, 50, 210)}]
        result = annotate_support_layers(placements)
        self.assertEqual(result[0]["layer_index"], 1)
        self.assertNotIn("layer_index", placements[0])

    def test_high_z_supported_directly_by_ground_product_is_second_layer(self):
        placements = [
            {"label": "ground", "box": (0, 0, 0, 100, 50, 210)},
            {"label": "upper", "box": (0, 0, 210, 100, 50, 10)},
        ]
        result = annotate_support_layers(placements)
        self.assertEqual([item["layer_index"] for item in result], [1, 2])

    def test_support_chain_counts_actual_links(self):
        placements = [
            {"label": "base", "box": (0, 0, 0, 50, 50, 50)},
            {"label": "middle", "box": (0, 0, 50, 50, 50, 100)},
            {"label": "top", "box": (0, 0, 150, 50, 50, 20)},
        ]
        result = annotate_support_layers(placements)
        self.assertEqual([item["layer_index"] for item in result], [1, 2, 3])

    def test_combined_support_uses_highest_support_layer_plus_one(self):
        placements = [
            {"label": "ground-left", "box": (0, 0, 0, 50, 50, 50)},
            {"label": "ground-right", "box": (50, 0, 0, 50, 50, 20)},
            {"label": "right-second-layer", "box": (50, 0, 20, 50, 50, 30)},
            {"label": "upper", "box": (0, 0, 50, 100, 50, 10)},
        ]
        result = annotate_support_layers(placements)
        self.assertEqual([item["layer_index"] for item in result], [1, 1, 2, 3])

    def test_ten_cm_overhang_is_allowed_on_all_four_edges(self):
        placements = [
            {"label": "support", "box": (10, 10, 0, 80, 80, 50)},
            {"label": "upper", "box": (0, 0, 50, 100, 100, 20)},
        ]
        result = annotate_support_layers(placements, overhang_cm=10)
        self.assertEqual([item["layer_index"] for item in result], [1, 2])

    def test_overhang_beyond_any_edge_limit_is_rejected(self):
        placements = [
            {"label": "support", "box": (11, 10, 0, 79, 80, 50)},
            {"label": "upper", "box": (0, 0, 50, 100, 100, 20)},
        ]
        with self.assertRaises(ValueError):
            annotate_support_layers(placements, overhang_cm=10)

    def test_overhang_must_leave_a_positive_support_core(self):
        placements = [
            {"label": "support", "box": (0, 0, 0, 100, 100, 50)},
            {"label": "upper", "box": (0, 0, 50, 100, 100, 20)},
        ]
        with self.assertRaises(ValueError):
            annotate_support_layers(placements, overhang_cm=50)

    def test_gap_in_combined_support_is_rejected(self):
        self.assertFalse(rectangles_cover_footprint(
            0, 0, 100, 50, [(0, 0, 49, 50), (50, 0, 50, 50)]
        ))
        placements = [
            {"label": "left", "box": (0, 0, 0, 49, 50, 50)},
            {"label": "right", "box": (50, 0, 0, 50, 50, 50)},
            {"label": "unsupported", "box": (0, 0, 50, 100, 50, 10)},
        ]
        with self.assertRaises(ValueError):
            annotate_support_layers(placements)


if __name__ == "__main__":
    unittest.main()
