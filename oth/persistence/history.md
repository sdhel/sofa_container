# persistence/history.md 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `persistence/history.py` |
| 职责 | 历史计算方案仓储 |
| 依赖 | `persistence/connection.py` |

## 1. 职责与设计目标
封装 `calculations` 表读写，保存每次计算的完整输入与结果 JSON，支持摘要列表、详情回放与删除。

## 2. 函数一览

| 函数 | 说明 |
| --- | --- |
| `save_calculation(title, input_data, result)` | 生成短 id 写入完整输入/结果 JSON，返回 `calc_id` |
| `list_calculations()` | 最近 100 条摘要（标题、时间、套数、柜数、柜型组合、利用率），避免加载大结果 JSON |
| `get_calculation(cid)` | 返回 `{id, title, created_at, input, result}`，不存在返回 `None` |
| `delete_calculation(cid)` | 按 id 删除历史记录 |

## 3. 实现要点
- 摘要字段从 `result_json` 的 `summary` 中提取；导出与历史回放通过 `calc_id` 取完整结果。

## 4. 依赖与被依赖
- 依赖：`persistence/connection.py`。
- 被依赖：`persistence/__init__.py`、`api/routes.py`、`api/exporter.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `app/db.md` 历史部分） |
| v2.0 | 2026-12-31 | 随 v2.0 从 `app/db.py` 拆为 `persistence/history.py` |
