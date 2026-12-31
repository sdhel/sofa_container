# solver/__init__.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `solver/__init__.py` |
| 职责 | 声明 `solver` 为 Python 包（装箱求解层），对外统一导出计算入口与异常 |

## 1. 职责与设计目标
将三维装箱求解相关子模块按单一职责组织为独立包，对外提供稳定门面 `from solver import calculate, ValidationError, NoSolutionError`，使调用方无需关心内部分拆细节。

## 2. 实现要点
- 重导出 `engine.calculate`、`errors.ValidationError`、`errors.NoSolutionError`。
- 仅做导出，无运行时逻辑、无第三方依赖。

## 3. 依赖与被依赖
- 依赖：`solver/engine.py`、`solver/errors.py`。
- 被依赖：`api/routes.py`、`tests/test_packer.py`。

## 4. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 随 v2.0 拆分 `packer/engine.py` 建立求解包并统一导出 |
