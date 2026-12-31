# tests/test_packer.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `tests/test_packer.py` |
| 职责 | 装箱引擎单元测试与硬约束回归验证 |
| 依赖 | `packer/presets.py`、`packer/engine.py`、`pytest` |

## 1. 职责与设计目标
以固定柜型查表 `CT_MAP` 与默认示例 `SAMPLE_SOFA` 为基准，覆盖输入校验、硬约束自检、套装不拆分、多柜型、间隙/门端预留、朝向/承压、摆放质量选项等关键行为，防止算法改动引入回归。

## 2. 测试夹具
- `CT_MAP`：`get_default_containers()` 按 id 索引。
- `base_order(**overrides)`：统一的订单字典构造器，默认 10 套、预设示例、`40HQ`、间隙 10、门端预留 50、均衡策略。
- `_per_set_count()`：动态计算每套件数（随示例变化，避免硬编码）。

## 3. 用例清单（10 项）
| 用例 | 覆盖点 |
| --- | --- |
| `test_sample_sofa_basic` | 自检通过、件数展开正确、装货序号连续、位置说明齐全 |
| `test_no_split_set` | 套装不拆分：每套部件同柜 |
| `test_multiple_container_types` | 多柜型组合与件数守恒 |
| `test_gap_and_door_reserve` | 大间隙与大门端预留下仍满足自检 |
| `test_weight_limit_rejects_overweight_part` | 超重单件抛出 `NoSolutionError` |
| `test_oversized_part_rejected` | 超大单件抛出 `NoSolutionError` |
| `test_keep_upright_respected` | 此面朝上：Z 恒等于原始高 |
| `test_validation_errors` | 套数/部件/柜型缺失抛 `ValidationError` |
| `test_quality_options_and_explanations` | D1/D2/D3 场景下三种 `objective` 自检通过、说明存在、件数守恒 |
| `test_stack_and_load_constraints` | 可堆叠与承压上限约束 |

## 4. 运行方式
```bash
python -m pytest -q tests/test_packer.py
```

## 5. 依赖与被依赖
- 依赖：`packer/presets.py`、`packer/engine.py`、`pytest`。
- 被依赖：无（验证链末端）；变更流程要求代码改动后须回归本测试。

## 6. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明 |
| v1.1 | 2026-12-31 | 每套件数改为动态计算；新增装货序号/位置说明与质量选项用例 |
| v2.0 | 2026-12-31 | 导入路径改为 `domain.presets` 与 `solver`（`solver.calculate`/`ValidationError`/`NoSolutionError`），用例不变 |
