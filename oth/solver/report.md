# solver/report.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `solver/report.py` |
| 职责 | 装货顺序编排、通俗位置说明、柜型统计与结果解释文案 |
| 依赖 | `domain/models.py`、`solver/state.py` |

## 1. 职责与设计目标
把求解得到的坐标/朝向转换为现场装货工可读的顺序、位置说明与可解释性提示，使结果可直接指导装柜；与算法求解解耦。

## 2. 函数一览

| 函数 | 说明 |
| --- | --- |
| `_assign_load_order(state)` | 按 `(round(x/50), z, y, x)` 编排装货序号：先里后外、同排先下后上、先左后右 |
| `_position_desc(p, ct, options)` | 生成通俗位置说明（柜内最里侧/中部/门端侧 · 靠左/居中/靠右 · 底层/第 N 层） |
| `_breakdown(containers_out)` | 汇总柜型组合，如 `1×40'HQ + 1×20'GP` |
| `build_warnings(options, violations)` | 依据套装不拆分、载重/堆叠开关、预留大小与自检违规生成告警列表 |
| `build_explanations(options, solution, containers_out, max_depth)` | 解释层数差异、统一朝向、高层稳定、堆高优先、全部平放与柜型组合依据 |

## 3. 实现要点
- `_position_desc` 约定从门端朝柜内看，Y 小为左、Y 大为右。
- 层数解释按 `int(柜内高 // 部件高) + 1` 计算该高度实际超限层数，避免不合理估算。

## 4. 依赖与被依赖
- 依赖：`domain/models.py`（`CalculateOptions`、`ContainerType`、`Placement`）、`solver/state.py`（`ContainerState`）。
- 被依赖：`solver/engine.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `packer/engine.md` 装货顺序与解释部分） |
| v1.1 | 2026-12-31 | 修正层数超限解释公式，补充多层/朝向/稳定/柜型说明 |
| v2.0 | 2026-12-31 | 随 v2.0 从 `packer/engine.py` 拆为独立模块 `solver/report.py` |
