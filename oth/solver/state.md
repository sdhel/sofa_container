# solver/state.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `solver/state.py` |
| 职责 | 单柜实时装载状态与放置可行性判定 |
| 依赖 | `domain/models.py`、`solver/geometry.py` |

## 1. 职责与设计目标
封装单个货柜在填充过程中的全部状态（极值点、已放件、载重、承压分摊），提供合法性与择优位置选择，是极值点启发式的核心载体。

## 2. 核心类 `ContainerState`

| 成员 | 说明 |
| --- | --- |
| `__init__` | 由 `ContainerType` + `CalculateOptions` 初始化有效空间 `L/W/H`（扣门端预留）、间隙 `g2`、初始极值点、载重 |
| `snapshot()` / `restore()` | 状态快照与回滚（套装不拆分失败时回退整套） |
| `used_volume` / `capacity_volume` | 已用体积 / 柜有效容积 |
| `_supporters_and_coverage()` | 用坐标压缩精确计算下层支撑盒对本件的覆盖面积与分摊重量；`None` 表示无有效支撑 |
| `can_place()` | 校验边界、载重、三维不重叠、支撑覆盖、承压与堆码层数；合法返回 `(depth, shares)` |
| `side_support_count()` | 统计水平四方向紧贴柜壁/邻件数量（侧向限位，用于稳定性评分） |
| `add()` | 写入摆放、累加载重与承压、增量更新极值点集合 |
| `find_best_position()` | 边界预筛候选点，按评分键（稳定性、朝向规整、点位、贴合）枚举允许朝向择优 |

## 3. 实现要点
- 评分键综合 `stab_pen`（高层侧向稳定）、`ori_pen`（朝向规整）、点位评分 `_point_score` 与贴合面积 `_contact_area`。
- `COMPACT` 规则以贴合面积最大优先；其余规则以稳定/规整优先。

## 4. 依赖与被依赖
- 依赖：`domain/models.py`（`EPS`、`CalculateOptions`、`ContainerType`、`Item`、`Placement`）、`solver/geometry.py`（`TOL`、`_point_score`、`_contact_area`、`_overlap_3d`）。
- 被依赖：`solver/strategies.py`、`solver/verification.py`、`solver/report.py`、`solver/engine.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `packer/engine.md` 中 `ContainerState` 部分） |
| v1.1 | 2026-12-31 | 增加 `side_support_count` 与 `find_best_position` 稳定/规整评分 |
| v2.0 | 2026-12-31 | 随 v2.0 从 `packer/engine.py` 拆为独立模块 `solver/state.py` |
