# solver/errors.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `solver/errors.py` |
| 职责 | 求解层异常类型 |
| 依赖 | 无 |

## 1. 职责与设计目标
集中定义求解过程中的业务异常，供 `solver` 内部抛出、`api/routes.py` 捕获并映射为 HTTP 400，避免异常类型散落。

## 2. 异常类型

| 异常 | 语义 |
| --- | --- |
| `ValidationError` | 输入非法：套数、部件数量/尺寸、间隙、柜型缺失等 |
| `NoSolutionError` | 单件尺寸/重量超限，或无法找到可行装货方案 |

## 3. 实现要点
- 均继承 `Exception`，无额外字段；错误信息为面向用户的中文提示。

## 4. 依赖与被依赖
- 依赖：无。
- 被依赖：`solver/geometry.py`（无）、`solver/verification.py`、`solver/strategies.py`（间接）、`solver/engine.py`、`solver/__init__.py`、`api/routes.py`、`tests/test_packer.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 随 v2.0 从 `packer/engine.py` 拆出独立异常模块 |
