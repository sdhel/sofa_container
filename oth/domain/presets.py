"""市场常用标准货柜内部尺寸预设（mm / kg），以实际箱体为准。"""
from typing import List, Dict
from .models import ContainerType

DEFAULT_CONTAINERS: List[Dict] = [
    {
        "id": "20GP", "name": "20'GP 20尺普柜",
        "length": 5898, "width": 2352, "height": 2393,
        "max_weight": 21700, "door_width": 2340, "door_height": 2280,
        "note": "容积约33.2m³，载重以船公司实际限重为准",
    },
    {
        "id": "40GP", "name": "40'GP 40尺普柜",
        "length": 12032, "width": 2352, "height": 2393,
        "max_weight": 26500, "door_width": 2340, "door_height": 2280,
        "note": "容积约67.7m³，载重以船公司实际限重为准",
    },
    {
        "id": "40HQ", "name": "40'HQ 40尺高柜",
        "length": 12032, "width": 2352, "height": 2698,
        "max_weight": 26500, "door_width": 2340, "door_height": 2560,
        "note": "容积约76.4m³，沙发出口最常用",
    },
    {
        "id": "45HQ", "name": "45'HQ 45尺高柜",
        "length": 13556, "width": 2352, "height": 2698,
        "max_weight": 27500, "door_width": 2340, "door_height": 2560,
        "note": "容积约86.1m³，载重以船公司实际限重为准",
    },
]

# 默认示例沙发：用户提供的 D1/D2/D3 三个独立包装部件（cm -> mm）
SAMPLE_SOFA = {
    "name": "示例：D1/D2/D3 组合沙发（3部件/套）",
    "parts": [
        {"code": "D1", "name": "单人位", "qty_per_set": 1,
         "length": 1000, "width": 900, "height": 850, "weight": 35,
         "rotation_mode": "horizontal4", "keep_upright": True, "stackable": True,
         "max_load_weight": 80, "note": "100×90×85 cm"},
        {"code": "D2", "name": "双人位", "qty_per_set": 1,
         "length": 1600, "width": 900, "height": 850, "weight": 55,
         "rotation_mode": "horizontal4", "keep_upright": True, "stackable": True,
         "max_load_weight": 80, "note": "160×90×85 cm"},
        {"code": "D3", "name": "三人位", "qty_per_set": 1,
         "length": 2100, "width": 900, "height": 850, "weight": 75,
         "rotation_mode": "horizontal4", "keep_upright": True, "stackable": True,
         "max_load_weight": 80, "note": "210×90×85 cm"},
    ],
}


def get_default_containers() -> List[ContainerType]:
    return [ContainerType(**c) for c in DEFAULT_CONTAINERS]
