# domain/__init__.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `domain/__init__.py` |
| 职责 | 声明 `domain` 为 Python 包（领域层），汇总导出领域类型与转换函数 |

## 1. 职责与设计目标
将领域数据模型（`models.py`）与柜型/示例预设（`presets.py`）组织为独立包，与求解层 `solver`、持久化层 `persistence`、接口层 `api` 解耦；对外提供统一导入入口。

## 2. 实现要点
- 导出 `ContainerType`、`Part`、`Item`、`Placement`、`CalculateOptions`、`expand_items`、`apply_flat_only`、`dict_to_container`、`dict_to_part`、`dict_to_options`、`DEFAULT_CONTAINERS`、`SAMPLE_SOFA`、`get_default_containers`。
- 仅做重导出，无运行时逻辑。

## 3. 依赖与被依赖
- 依赖：`domain/models.py`、`domain/presets.py`。
- 被依赖：`solver/`、`persistence/`、`api/`、`tests/`。

## 4. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 随 v2.0 按业务功能重组建立（对应原 `packer/__init__.py` 与 `packer/models.py`、`packer/presets.py`） |
