# persistence/containers.md 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `persistence/containers.py` |
| 职责 | 货柜规格（预设与自定义）仓储 |
| 依赖 | `persistence/connection.py`、`domain/models.py`、`domain/presets.py` |

## 1. 职责与设计目标
封装 `container_types` 表的读写，对预设与自定义柜型一视同仁；对外提供简洁函数，隔离 SQL。

## 2. 函数一览

| 函数 | 说明 |
| --- | --- |
| `_row_to_container(row)` | 行转字典，附加 `builtin` 布尔与 `volume_m3` |
| `list_containers()` | 按内置优先、长度、名称排序列出全部柜型 |
| `get_container_map()` | 返回 `{id: ContainerType}` 供 `solver.calculate` 按 id 查柜型 |
| `save_container(d)` | 新增或按 id 更新柜型（不修改 `builtin` 标记） |
| `delete_container(cid)` | 按 id 删除柜型 |
| `reset_container_presets()` | 仅重建 `builtin=1` 的预设，不删自定义柜型 |

## 3. 实现要点
- `get_container_map()` 通过 `domain.models.dict_to_container` 转换；`reset_container_presets()` 引用 `domain.presets.DEFAULT_CONTAINERS`。

## 4. 依赖与被依赖
- 依赖：`persistence/connection.py`、`domain/models.py`、`domain/presets.py`。
- 被依赖：`persistence/__init__.py`、`api/http_server.py`、`api/routes.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `app/db.md` 柜型部分） |
| v2.0 | 2026-12-31 | 随 v2.0 从 `app/db.py` 拆为 `persistence/containers.py` |
