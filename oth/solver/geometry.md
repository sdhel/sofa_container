# solver/geometry.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `solver/geometry.py` |
| 职责 | 求解规则常量与几何/评分原语 |
| 依赖 | `solver/errors.py`（无，纯几何）、Python 标准库 `typing` |

## 1. 职责与设计目标
集中管理多策略规则常量与纯几何计算函数，供 `ContainerState` 与策略模块复用；无对象状态、无 I/O。

## 2. 常量

| 常量 | 说明 |
| --- | --- |
| `TOL = 1e-3` | 支撑面/接触判定容差(mm) |
| `SORT_RULES` | `vol_desc`/`base_desc`/`long_desc`/`height_desc`/`weight_desc`/`vol_weight` |
| `SCORE_RULES` | `BL`/`LAYER`/`LBH`/`COMPACT`/`HIGH` |
| `STRATEGIES` | `fast` / `balanced` / `thorough`（排序 × 评分组合） |

## 3. 函数一览

| 函数 | 说明 |
| --- | --- |
| `_item_sort_key(rule)` | 返回部件排序键（体积/底面积/最长边/高度/重量/体积×重量） |
| `_point_score(rule, p)` | 极值点字典序比较键；`HIGH` 返回 `(x, y, -z)` 实现优先堆高 |
| `_contact_area(...)` | 估算候选位与柜壁/已放盒子的贴合面积，越大越紧凑 |
| `_overlap_3d(a, b, gap)` | 带间隙要求的三维包围盒冲突判定 |

## 4. 依赖与被依赖
- 依赖：仅类型注解引用 `solver/state.py` 的 `ContainerState`（运行时不导入，避免循环）。
- 被依赖：`solver/state.py`、`solver/strategies.py`、`solver/verification.py`、`solver/engine.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 随 v2.0 从 `packer/engine.py` 拆出规则常量与几何原语 |
