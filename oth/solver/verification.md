# solver/verification.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `solver/verification.py` |
| 职责 | 单件可容纳性预检与结果独立自检 |
| 依赖 | `domain/models.py`、`solver/errors.py`、`solver/geometry.py`、`solver/state.py` |

## 1. 职责与设计目标
在求解前拦截单件超限（尺寸/重量）并给出明确原因；在求解后独立重放全部摆放，逐条复核硬约束，保证输出 100% 合法。

## 2. 函数一览

| 函数 | 说明 |
| --- | --- |
| `precheck_items(items, options)` | 检查每件是否可被至少一个所选柜型容纳（尺寸需匹配某允许朝向 + 不超重），否则抛 `NoSolutionError` 并列出各柜原因 |
| `verify_solution(solution, items, options)` | 独立重放所有柜的摆放，复核超重、未知件、重复装载、朝向合法、越界、重叠、悬空/支撑、承压与堆码上限、漏装；返回违规描述列表 |

## 3. 实现要点
- `verify_solution` 复用 `ContainerState._supporters_and_coverage` 与 `geometry._overlap_3d`，但基于结果独立重算，不信任求解过程中的中间判断。
- 返回空列表表示自检通过；`solver/engine.py` 将其写入结果 `self_check`。

## 4. 依赖与被依赖
- 依赖：`domain/models.py`、`solver/errors.py`、`solver/geometry.py`、`solver/state.py`。
- 被依赖：`solver/engine.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `packer/engine.md` 自检部分） |
| v2.0 | 2026-12-31 | 随 v2.0 从 `packer/engine.py` 拆为独立模块 `solver/verification.py` |
