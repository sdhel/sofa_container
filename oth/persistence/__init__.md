# persistence/__init__.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `persistence/__init__.py` |
| 职责 | 声明 `persistence` 为 Python 包（持久化层），汇总导出仓储函数 |

## 1. 职责与设计目标
将 SQLite 持久化按「连接与初始化 / 柜型 / 产品 / 历史」拆分为高内聚子模块，对外通过本包统一导出全部公共函数，使接口层以 `from persistence import <函数>` 方式调用，隔离内部分工与 SQL 细节。

## 2. 实现要点
- 重导出 `connection`、`containers`、`products`、`history` 的全部公共函数（`init_db`、`get_conn`、`list_containers`、`get_container_map`、`save_container`、`delete_container`、`reset_container_presets`、`list_products`、`get_product`、`save_product`、`delete_product`、`save_calculation`、`list_calculations`、`get_calculation`、`delete_calculation`）。
- 仅做导出，无运行时逻辑。

## 3. 依赖与被依赖
- 依赖：`persistence/{connection,containers,products,history}.py`。
- 被依赖：`api/http_server.py`、`api/routes.py`、`api/importer.py`、`api/exporter.py`。

## 4. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 随 v2.0 拆分 `app/db.py` 建立持久化包并汇总导出 |
