"""领域层：数据模型、输入转换与柜型/示例预设。"""
from .models import (
    EPS, ContainerType, Part, Item, Placement, CalculateOptions,
    expand_items, apply_flat_only, dict_to_container, dict_to_part, dict_to_options,
)
from .presets import DEFAULT_CONTAINERS, SAMPLE_SOFA, get_default_containers

__all__ = [
    "EPS", "ContainerType", "Part", "Item", "Placement", "CalculateOptions",
    "expand_items", "apply_flat_only", "dict_to_container", "dict_to_part", "dict_to_options",
    "DEFAULT_CONTAINERS", "SAMPLE_SOFA", "get_default_containers",
]
