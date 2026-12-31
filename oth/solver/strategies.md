# solver/strategies.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `solver/strategies.py` |
| 职责 | 多策略单柜填充、单/多柜型求解与统一朝向变体 |
| 依赖 | `domain/models.py`、`solver/geometry.py`、`solver/state.py` |

## 1. 职责与设计目标
基于 `ContainerState` 实现「多策略填一柜 → 逐柜填充/多柜型贪心组合」的求解过程，并以质量评分在接近解间择优；按型号生成统一朝向变体纳入全局比较。

## 2. 函数一览

| 函数 | 说明 |
| --- | --- |
| `_quality_score(state)` | 规整度与稳定性评分：各型号众数朝向占比 + 高层侧向支撑度 |
| `_better_state(cand, best)` | 多策略择优：体积差 ≤2% 时优先更规整、更稳的排布 |
| `_make_placement(state, item, pos, load_order)` | 由位置元组构造 `Placement` |
| `_fill_one_container(...)` | 用多种策略分别尝试装满一柜，取最优；`units` 非空时按套尝试、失败整套回滚 |
| `_group_units(items)` | 按 `set_index` 将部件实例分组为「套」 |
| `_solve_single_type(...)` | 单一柜型逐柜填充，受 `max_per_type` 与 `deadline` 约束 |
| `_solve_mixed(...)` | 贪心组合多种柜型：默认选装下体积最大，`by_util=True` 选单柜利用率最高 |
| `_uniform_orientation_variants(items)` | 按型号生成「全平放（最长边顺 X）/ 全横放（最长边顺 Y）」两种统一朝向实例集 |

## 3. 实现要点
- 所有求解函数接受 `deadline`（`time.monotonic()` 绝对时刻），保证在 `max_runtime_seconds` 内返回。
- 套装不拆分通过 `_group_units` + `state.snapshot()/restore()` 实现整套原子提交。

## 4. 依赖与被依赖
- 依赖：`domain/models.py`、`solver/geometry.py`、`solver/state.py`。
- 被依赖：`solver/engine.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `packer/engine.md` 求解函数部分） |
| v1.1 | 2026-12-31 | `_quality_score` 改为按众数朝向占比 + 侧向支撑；`_solve_mixed` 增加 `by_util` |
| v1.2 | 2026-12-31 | 新增 `_uniform_orientation_variants` 同型号统一朝向变体 |
| v2.0 | 2026-12-31 | 随 v2.0 从 `packer/engine.py` 拆为独立模块 `solver/strategies.py` |
