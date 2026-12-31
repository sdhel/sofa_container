# persistence/connection.md 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `persistence/connection.py` |
| 职责 | SQLite 连接管理、数据库初始化与时间戳 |
| 依赖 | 标准库 `sqlite3`、`os`、`uuid`、`datetime`、`contextlib`；`domain/presets.py` |

## 1. 职责与设计目标
集中管理数据库路径与连接生命周期，负责建表及内置预设/示例数据的植入与同步，是持久化层的基础设施。

## 2. 路径常量
- `BASE_DIR`：项目根目录（由本文件上溯两级得到，与旧 `app/db.py` 一致，`data/app.db` 位置不变）。
- `DATA_DIR = BASE_DIR/data`、`DB_PATH = DATA_DIR/app.db`。

## 3. 实现要点

| 函数 | 说明 |
| --- | --- |
| `get_conn()` | 上下文管理器，自动创建 `data/`、设 `row_factory=sqlite3.Row`、异常回滚、正常提交、总是关闭 |
| `init_db()` | 建三张表 `container_types`/`products`/`calculations`；空库时写入 `DEFAULT_CONTAINERS` 与 `SAMPLE_SOFA`；每次启动同步内置示例产品的 `parts_json`（如 D2 高 900→850） |
| `_now()` | 返回 `YYYY-MM-DD HH:MM:SS` 时间戳 |

## 4. 依赖与被依赖
- 依赖：`domain/presets.py`（`DEFAULT_CONTAINERS`、`SAMPLE_SOFA`）。
- 被依赖：`persistence/{containers,products,history}.py`、`persistence/__init__.py`、`api/http_server.py`（`main()` 调 `init_db()`）。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `app/db.md` 连接与初始化部分） |
| v1.1 | 2026-12-31 | `init_db()` 启动时同步内置示例产品尺寸 |
| v2.0 | 2026-12-31 | 随 v2.0 从 `app/db.py` 拆为 `persistence/connection.py` |
