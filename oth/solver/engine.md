# solver/engine.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `solver/engine.py` |
| 职责 | 计算主入口编排：校验 → 展开 → 多方案求解择优 → 自检 → 结构化结果 |
| 依赖 | `domain/models.py`、`solver/{errors,geometry,state,strategies,verification,report}.py` |

## 1. 职责与设计目标
系统算法门面：接收订单字典与柜型查表，编排各子模块输出最少柜数/最高空间利用率且满足全部硬约束的装货方案，并附装货顺序、位置说明与可解释性文案。纯计算、无 I/O。

## 2. 主函数 `calculate(raw, ct_lookup)`

1. **输入校验**：套数、部件、柜型、数量、尺寸、间隙/门端预留，非法抛 `ValidationError`。
2. **转换与展开**：`dict_to_options` → `apply_flat_only` → `expand_items` → `precheck_items`。
3. **策略选择**：按 `strategy` 与 `height_first` 过滤/收敛策略数（`HIGH` 规则受 `height_first` 控制），设定 `deadline`。
4. **朝向变体**：`uniform_orientation` 时用 `_uniform_orientation_variants` 生成「全平放/全横放」两组实例。
5. **多方案求解**：各单柜型 `_solve_single_type`、多柜型 `_solve_mixed`（默认与 `by_util`）；当前柜数高于理论下界时对最大柜型做精细重算。
6. **择优与自检**：按 `objective`（`balanced` / `fewest_containers` / `min_volume`）排序取最优，调用 `verify_solution`。
7. **结果编排**：`_assign_load_order` → `_position_desc` → 分柜明细、汇总统计、`build_warnings`、`build_explanations`。

## 3. 结果结构
```
{
  success, elapsed_seconds, explanations[], warnings[],
  self_check: {passed, violations[]},
  summary: {set_count, total_items, total_volume_m3, total_weight_kg,
            container_count, container_breakdown, volume_utilization, ...},
  containers: [{index, container, effective_length, item_count, set_ids,
                used_volume_m3, volume_utilization, used_weight_kg,
                placements: [{load_order, part_code, part_name, set_index,
                              color_index, position_desc, x/y/z, dx/dy/dz,
                              weight, depth}]}]
}
```

## 4. 依赖与被依赖
- 依赖：`domain/models.py`、`solver/errors.py`、`solver/geometry.py`、`solver/state.py`、`solver/strategies.py`、`solver/verification.py`、`solver/report.py`。
- 被依赖：`solver/__init__.py`（对外导出）、`api/routes.py`、`tests/test_packer.py`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `packer/engine.md`） |
| v1.1 | 2026-12-31 | 多柜型组合、下界触发精细重算、结果自检 |
| v1.2 | 2026-12-31 | 装货顺序与位置说明接入 |
| v1.3 | 2026-12-31 | 朝向规整/高层稳定/`objective` 择优接入 |
| v1.4 | 2026-12-31 | 统一朝向变体接入，`explanations` 可解释性输出 |
| v1.5 | 2026-12-31 | `HIGH` 策略、`apply_flat_only` 接入 |
| v2.0 | 2026-12-31 | 由 `packer/engine.py` 拆分重构为主编排模块 `solver/engine.py` |
