# persistence/products.md 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `persistence/products.py` |
| 职责 | 沙发产品/部件模板仓储 |
| 依赖 | `persistence/connection.py` |

## 1. 职责与设计目标
封装 `products` 表读写，以 `parts_json` 保存部件清单 JSON，对外提供 CRUD 函数并负责 JSON 序列化/反序列化。

## 2. 函数一览

| 函数 | 说明 |
| --- | --- |
| `list_products()` | 按创建时间倒序列出产品，含解析后的 `parts` 列表 |
| `get_product(pid)` | 按 id 取单个产品（含 `parts`），不存在返回 `None` |
| `save_product(d)` | 新增或按 id 更新产品（名称、部件清单、备注、时间） |
| `delete_product(pid)` | 按 id 删除产品 |

## 3. 实现要点
- 入库时 `json.dumps(parts, ensure_ascii=False)`，读出时 `json.loads(d.pop("parts_json"))` 映射为 `parts` 字段。

## 4. 依赖与被依赖
- 依赖：`persistence/connection.py`。
- 被依赖：`persistence/__init__.py`、`api/routes.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `app/db.md` 产品部分） |
| v2.0 | 2026-12-31 | 随 v2.0 从 `app/db.py` 拆为 `persistence/products.py` |
