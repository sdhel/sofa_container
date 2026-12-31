"""装箱引擎单元测试与约束校验。"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from domain.presets import get_default_containers, SAMPLE_SOFA
from solver import calculate, ValidationError, NoSolutionError

CT_MAP = {c.id: c for c in get_default_containers()}


def base_order(**overrides):
    order = {
        "set_count": 10,
        "parts": SAMPLE_SOFA["parts"],
        "container_types": ["40HQ"],
        "gap": 10,
        "door_reserve": 50,
        "allow_split_set": True,
        "enforce_weight": True,
        "enforce_stack": True,
        "strategy": "balanced",
    }
    order.update(overrides)
    return order


def _per_set_count():
    return sum(p["qty_per_set"] for p in SAMPLE_SOFA["parts"])


def test_sample_sofa_basic():
    res = calculate(base_order(), CT_MAP)
    assert res["success"]
    assert res["self_check"]["passed"], res["self_check"]["violations"]
    assert res["summary"]["total_items"] == 10 * _per_set_count()
    total_placed = sum(c["item_count"] for c in res["containers"])
    assert total_placed == res["summary"]["total_items"]
    assert res["summary"]["container_count"] == len(res["containers"])
    assert res["summary"]["volume_utilization"] > 0
    for c in res["containers"]:
        orders = [p["load_order"] for p in c["placements"]]
        assert orders == list(range(1, len(orders) + 1))
        assert all(p.get("position_desc") for p in c["placements"])


def test_no_split_set():
    res = calculate(base_order(set_count=12, allow_split_set=False), CT_MAP)
    assert res["self_check"]["passed"], res["self_check"]["violations"]
    for c in res["containers"]:
        placed_sets = {p["set_index"] for p in c["placements"]}
        for s in placed_sets:
            in_this = sum(1 for p in c["placements"] if p["set_index"] == s)
            assert in_this == _per_set_count()


def test_multiple_container_types():
    res = calculate(base_order(set_count=25, container_types=["20GP", "40GP", "40HQ"]), CT_MAP)
    assert res["self_check"]["passed"], res["self_check"]["violations"]
    assert sum(c["item_count"] for c in res["containers"]) == res["summary"]["total_items"]


def test_gap_and_door_reserve():
    res = calculate(base_order(set_count=5, gap=25, door_reserve=150), CT_MAP)
    assert res["self_check"]["passed"], res["self_check"]["violations"]


def test_weight_limit_rejects_overweight_part():
    parts = [{
        "code": "X", "name": "超重部件", "qty_per_set": 1,
        "length": 500, "width": 500, "height": 500, "weight": 30000,
    }]
    with pytest.raises(NoSolutionError, match="超重"):
        calculate(base_order(set_count=1, parts=parts), CT_MAP)


def test_oversized_part_rejected():
    parts = [{
        "code": "X", "name": "超大部件", "qty_per_set": 1,
        "length": 9000, "width": 3000, "height": 500, "weight": 10,
    }]
    with pytest.raises(NoSolutionError, match="无法放入"):
        calculate(base_order(set_count=1, parts=parts, container_types=["40HQ"]), CT_MAP)


def test_keep_upright_respected():
    parts = [{
        "code": "U", "name": "不可倒置", "qty_per_set": 1,
        "length": 800, "width": 600, "height": 1800, "weight": 20,
        "keep_upright": True, "rotation_mode": "free6",
    }]
    res = calculate(base_order(set_count=4, parts=parts), CT_MAP)
    assert res["self_check"]["passed"], res["self_check"]["violations"]
    for c in res["containers"]:
        for p in c["placements"]:
            assert abs(p["dz"] - 1800) < 1e-3


def test_validation_errors():
    with pytest.raises(ValidationError):
        calculate(base_order(set_count=0), CT_MAP)
    with pytest.raises(ValidationError):
        calculate(base_order(parts=[]), CT_MAP)
    with pytest.raises(ValidationError):
        calculate(base_order(container_types=[]), CT_MAP)


def test_quality_options_and_explanations():
    parts = [
        {"code": "D1", "name": "单人位", "qty_per_set": 4,
         "length": 1000, "width": 900, "height": 850, "weight": 35,
         "rotation_mode": "free6", "keep_upright": False, "stackable": True, "max_load_weight": 80},
        {"code": "D2", "name": "双人位", "qty_per_set": 1,
         "length": 1600, "width": 900, "height": 900, "weight": 55,
         "rotation_mode": "free6", "keep_upright": False, "stackable": True, "max_load_weight": 80},
        {"code": "D3", "name": "三人位", "qty_per_set": 1,
         "length": 2100, "width": 900, "height": 850, "weight": 75,
         "rotation_mode": "free6", "keep_upright": False, "stackable": True, "max_load_weight": 80},
    ]
    for obj in ("balanced", "fewest_containers", "min_volume"):
        res = calculate(base_order(set_count=10, parts=parts,
                                   container_types=["20GP", "40HQ"], objective=obj), CT_MAP)
        assert res["self_check"]["passed"], res["self_check"]["violations"]
        assert isinstance(res.get("explanations"), list) and res["explanations"]
        assert sum(c["item_count"] for c in res["containers"]) == 60


def test_stack_and_load_constraints():
    parts = [
        {"code": "B", "name": "底箱", "qty_per_set": 1,
         "length": 1000, "width": 1000, "height": 600, "weight": 40,
         "keep_upright": True, "stackable": True, "max_load_weight": 50},
        {"code": "T", "name": "顶箱", "qty_per_set": 2,
         "length": 1000, "width": 1000, "height": 400, "weight": 20,
         "stackable": True},
    ]
    res = calculate(base_order(set_count=2, parts=parts, container_types=["20GP"]), CT_MAP)
    assert res["self_check"]["passed"], res["self_check"]["violations"]
