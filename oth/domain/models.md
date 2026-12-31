# domain/models.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `domain/models.py` |
| 职责 | 装箱领域数据模型、朝向生成与输入字典转换 |
| 依赖 | Python 标准库（`dataclasses`、`typing`、`itertools`、`uuid`） |

## 1. 职责与设计目标
定义全系统统一的领域对象，使 `solver` 只面向强类型数据结构工作，与 HTTP/JSON、SQLite 解耦；同时提供把前端/API 字典转为领域对象的转换函数与实例展开入口。

## 2. 关键数据结构

| 类 | 说明 |
| --- | --- |
| `ContainerType` | 货柜规格：`id/name`、内长宽高 `length/width/height`、限重 `max_weight`、门洞 `door_width/door_height`、`note`；属性 `volume_m3`、`to_dict()` |
| `Part` | 每套中的部件定义：编码/名称、`qty_per_set`、包装 `length/width/height`、`weight`、`rotation_mode`、`keep_upright`、`stackable`、`max_stack_layers`、`max_load_weight`、`note`、`flat_only`；`orientations()` 返回去重合法朝向 |
| `Item` | 展开后的单个包装件实例：`id`、`part_index`、`part`、`set_index`、`copy_index`、`orientations`；属性 `volume`、`weight` |
| `Placement` | 某部件实例在某柜的摆放结果：坐标 `x/y/z`、朝向尺寸 `dx/dy/dz`、`load_order`、`depth`、`supported_load`、`part` 引用 |
| `CalculateOptions` | 计算参数：套数、部件列表、柜型列表、`gap`、`door_reserve`、`allow_split_set`、`enforce_weight`、`enforce_stack`、`max_per_type`、`strategy`、`objective`、`uniform_orientation`、`edge_stability`、`height_first`、`allow_vertical`、`max_runtime_seconds` |

## 3. 实现要点
- **朝向生成 `Part.orientations()`**：按 `rotation_mode`（`free6`/`horizontal4`/`upright`）与 `keep_upright` 生成排列集合；`flat_only=True` 时仅保留「最小边作高度」的平放朝向（禁止竖立）；按底面积降序、高度升序排序去重。
- **`apply_flat_only(options)`**：`allow_vertical=False` 时把各部件 `flat_only` 置真，实现默认全部平放。
- **`expand_items(set_count, parts)`**：按 `套数 × 每套数量` 展开为 `Item` 列表，用短 UUID 生成唯一 `item_id`。
- **转换函数**：`dict_to_container`、`dict_to_part`、`dict_to_options` 将 API 字典（含柜型 id 查表 `ct_lookup`）安全转为领域对象，处理空值与默认值。
- 常量 `EPS = 1e-6` 为毫米级浮点容差；`_uid()` 生成短唯一 id。

## 4. 依赖与被依赖
- 依赖：无跨包依赖。
- 被依赖：`domain/presets.py`、`solver/`、`persistence/`、`api/`、`tests/`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `packer/models.md`） |
| v1.1 | 2026-12-31 | 补充 `objective`/`uniform_orientation`/`edge_stability` 选项 |
| v1.2 | 2026-12-31 | 补充 `height_first`/`allow_vertical` 与 `flat_only`、`apply_flat_only()` |
| v2.0 | 2026-12-31 | 随 v2.0 重组由 `packer/models.py` 迁入 `domain/models.py` |
