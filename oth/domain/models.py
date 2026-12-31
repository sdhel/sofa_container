"""装箱领域数据模型（纯标准库，Python 3.8+）。"""
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any, Tuple
import itertools
import uuid

EPS = 1e-6  # 毫米级容差


def _uid(prefix: str) -> str:
    return prefix + "_" + uuid.uuid4().hex[:10]


@dataclass
class ContainerType:
    """货柜规格，单位 mm / kg。坐标系：X=长(门端方向), Y=宽, Z=高。"""
    id: str
    name: str
    length: float
    width: float
    height: float
    max_weight: float
    door_width: float = 2340.0
    door_height: float = 2280.0
    note: str = ""

    @property
    def volume_m3(self) -> float:
        return self.length * self.width * self.height / 1e9

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["volume_m3"] = round(self.volume_m3, 3)
        return d


@dataclass
class Part:
    """沙发的一个独立包装部件（每套中的定义）。"""
    code: str
    name: str
    qty_per_set: int
    length: float
    width: float
    height: float
    weight: float
    rotation_mode: str = "free6"          # free6 | horizontal4 | upright
    keep_upright: bool = False            # 此面朝上：禁止倒置（Z 轴必须对应原始 H）
    stackable: bool = True                # 是否允许上方叠放其他部件
    max_stack_layers: Optional[int] = None
    max_load_weight: Optional[float] = None
    note: str = ""
    flat_only: bool = False                # 仅平放（最小边作高度），禁止竖立

    @property
    def volume_m3(self) -> float:
        return self.length * self.width * self.height / 1e9

    def orientations(self) -> List[Tuple[float, float, float]]:
        """返回允许的去重朝向 (dx, dy, dz)，按底面积降序、高度升序排列。"""
        base = (float(self.length), float(self.width), float(self.height))
        mode = (self.rotation_mode or "free6").lower()
        if self.keep_upright or mode in ("horizontal4", "horizontal", "upright4"):
            cand = {(base[0], base[1], base[2]), (base[1], base[0], base[2])}
        elif mode == "upright" or mode == "fixed":
            cand = {base}
        else:
            cand = set(itertools.permutations(base))
        if self.flat_only:
            min_h = min(base)
            flat = {o for o in cand if abs(o[2] - min_h) < EPS}
            if flat:
                cand = flat
        # 去重（尺寸相同视为同一朝向）
        return sorted(cand, key=lambda o: (-o[0] * o[1], o[2]))

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["volume_m3"] = round(self.volume_m3, 5)
        return d


@dataclass
class Item:
    """展开后的单个包装件实例。"""
    id: str
    part_index: int
    part: Part
    set_index: int           # 从 1 开始
    copy_index: int          # 同一套内第几个（从 1 开始）
    orientations: List[Tuple[float, float, float]] = field(default_factory=list)

    def __post_init__(self):
        if not self.orientations:
            self.orientations = self.part.orientations()

    @property
    def volume(self) -> float:
        return self.part.length * self.part.width * self.part.height  # mm^3

    @property
    def weight(self) -> float:
        return self.part.weight


@dataclass
class Placement:
    """一个部件实例在某个柜内的摆放结果。"""
    item_id: str
    container_index: int
    x: float
    y: float
    z: float
    dx: float
    dy: float
    dz: float
    load_order: int
    depth: int = 1            # 自柜底起的堆叠层数
    supported_load: float = 0.0  # 本件已承载的上方重量(kg)，自检/承压用
    part: Any = None          # 对应 Part 引用（内部约束校验用）


@dataclass
class CalculateOptions:
    set_count: int
    parts: List[Part]
    container_types: List[ContainerType]
    gap: float = 0.0                      # 部件间及与柜壁的最小间隙(mm)
    door_reserve: float = 0.0             # 门端预留长度(mm)
    allow_split_set: bool = True          # 是否允许一套沙发拆分到多个柜
    enforce_weight: bool = True           # 是否启用载重约束
    enforce_stack: bool = True            # 是否启用堆叠/承压约束
    max_per_type: Optional[Dict[str, int]] = None  # 各柜型可用数量上限
    strategy: str = "balanced"            # fast | balanced | thorough
    objective: str = "balanced"           # balanced | fewest_containers | min_volume
    uniform_orientation: bool = True      # 朝向规整优先（统一主朝向，减少横竖混放）
    edge_stability: bool = True           # 高层侧向稳定（靠柜壁/邻件优先）
    height_first: bool = True             # 优先利用高度（同区域先叠高再横向展开）
    allow_vertical: bool = False          # 是否允许长边竖放（默认禁止，全部平放）
    max_runtime_seconds: float = 25.0


def apply_flat_only(options: "CalculateOptions"):
    """禁止竖放时，将各部件朝向限制为最小边作高度（平放）。"""
    if not options.allow_vertical:
        for p in options.parts:
            p.flat_only = True


def expand_items(set_count: int, parts: List[Part]) -> List[Item]:
    """按套数展开全部部件实例。"""
    items: List[Item] = []
    for set_idx in range(1, set_count + 1):
        for part_idx, part in enumerate(parts):
            for copy_idx in range(1, part.qty_per_set + 1):
                items.append(Item(
                    id=_uid("it"),
                    part_index=part_idx,
                    part=part,
                    set_index=set_idx,
                    copy_index=copy_idx,
                ))
    return items


def dict_to_container(d: Dict[str, Any], default_id: bool = False) -> ContainerType:
    return ContainerType(
        id=str(d.get("id") or (_uid("ct") if default_id else "")),
        name=str(d.get("name", "自定义柜型")),
        length=float(d["length"]),
        width=float(d["width"]),
        height=float(d["height"]),
        max_weight=float(d["max_weight"]),
        door_width=float(d.get("door_width", 2340.0) or 2340.0),
        door_height=float(d.get("door_height", 2280.0) or 2280.0),
        note=str(d.get("note", "")),
    )


def dict_to_part(d: Dict[str, Any]) -> Part:
    max_layers = d.get("max_stack_layers")
    max_load = d.get("max_load_weight")
    return Part(
        code=str(d.get("code", "")),
        name=str(d.get("name", "")),
        qty_per_set=int(d["qty_per_set"]),
        length=float(d["length"]),
        width=float(d["width"]),
        height=float(d["height"]),
        weight=float(d.get("weight", 0.0) or 0.0),
        rotation_mode=str(d.get("rotation_mode", "free6") or "free6"),
        keep_upright=bool(d.get("keep_upright", False)),
        stackable=bool(d.get("stackable", True)),
        max_stack_layers=int(max_layers) if max_layers not in (None, "") else None,
        max_load_weight=float(max_load) if max_load not in (None, "") else None,
        note=str(d.get("note", "")),
        flat_only=bool(d.get("flat_only", False)),
    )


def dict_to_options(d: Dict[str, Any], ct_lookup: Dict[str, ContainerType]) -> CalculateOptions:
    raw_types = d.get("container_types") or []
    cts: List[ContainerType] = []
    for item in raw_types:
        if isinstance(item, str):
            if item in ct_lookup:
                cts.append(ct_lookup[item])
        elif isinstance(item, dict):
            cts.append(dict_to_container(item, default_id=True))
    parts = [dict_to_part(p) for p in d.get("parts", [])]
    return CalculateOptions(
        set_count=int(d["set_count"]),
        parts=parts,
        container_types=cts,
        gap=float(d.get("gap", 0.0) or 0.0),
        door_reserve=float(d.get("door_reserve", 0.0) or 0.0),
        allow_split_set=bool(d.get("allow_split_set", True)),
        enforce_weight=bool(d.get("enforce_weight", True)),
        enforce_stack=bool(d.get("enforce_stack", True)),
        max_per_type=d.get("max_per_type") or {},
        strategy=str(d.get("strategy", "balanced")),
        objective=str(d.get("objective", "balanced") or "balanced"),
        uniform_orientation=bool(d.get("uniform_orientation", True)),
        edge_stability=bool(d.get("edge_stability", True)),
        height_first=bool(d.get("height_first", True)),
        allow_vertical=bool(d.get("allow_vertical", False)),
        max_runtime_seconds=float(d.get("max_runtime_seconds", 25.0) or 25.0),
    )
