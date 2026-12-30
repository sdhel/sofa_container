# app.py 设计说明

## 1. 模块定位

Streamlit 页面入口层，负责用户交互和模块协调。页面层不实现三维装箱算法，不生成 Plotly 图形细节。

## 2. 输入

- 产品配置文件：同目录 `sofa_dimensions.json`。
- 货柜选择：20GP、40GP、40HQ，或用户自定义内部长宽高。
- 每套配置：D1、D2、D3 分别输入非负整数，表示一套中各型号包装件数。**页面初始默认值为 D1=2、D2=1、D3=1。**
- 总套数：用户输入正整数。**页面初始默认值为 10 套。**
- 旋转开关：是否允许包装件六面正交旋转。
- 多轮搜索次数：用户可调的正整数，默认 30，页面允许 10 到 100 轮。
- 底面悬挑距离：用户可调，单位 cm，页面默认 10cm；该值表示沙发底面四边各自允许超出下方支撑范围的最大距离。

默认组合表示每套共 4 件沙发；默认总需求为 10 套，共 40 件（D1 20 件、D2 10 件、D3 10 件）。这些只是页面初始输入，用户仍可修改各数量。

## 3. 配置读取与校验

通过脚本所在目录定位 JSON。当前页面要求 D1、D2、D3 均存在；每个 dimensions_cm 必须含三个大于 0 的数值。若读取或校验失败，页面显示错误并停止后续流程。若 data_status=SIMULATED，页面必须显示模拟数据警告。

## 4. 需求展开

每套数量分别记为 per_set_quantities。按总套数展开为逐件 items 列表，件数为每套各型号数量乘以总套数。每项包含 sku、唯一 label、dimensions_cm 和从产品配置复制的 weight_priority。若每套三种型号数量全为 0，禁止开始计算。

## 5. 计算结果会话状态

计算按钮执行时，页面将完整计算结果及其展示所需元数据保存到 st.session_state["loading_result"]，至少包括 container_plans（每柜同时含 placements 和 loading_order）、container、container_name、total_sets、total_items、search_iterations、search_attempts、container_volume、selected_volume。计算失败时清除旧结果，避免继续展示过期方案。

结果展示必须放在计算按钮代码块之外，从 session_state 读取。这样 Streamlit 因动画按钮触发 rerun 时，计算结果仍然存在，不必重复计算。

用户再次点击计算按钮时，用新结果替换旧结果。页面刷新/会话结束后允许结果丢失；不要求跨浏览器会话持久保存。

## 6. 调用关系

1. 调用 optimizer.find_multi_container_plan(items, container, allow_rotate, search_iterations, progress_callback, overhang_cm)；回调在每轮开始前显示“正在计算第 X/Y 次”，完成后更新进度条，并显示当前最佳柜数。悬挑参数必须传入摆放算法。
2. 若返回 None，展示未能安排全部产品的提示，并清除之前的结果。
3. optimizer 只返回空间摆放结果及汇总；摆放搜索优先尝试高 weight_priority 型号，并在柜数相同时优先选择高优先级产品物理层级较低的方案。随后调用 loading_order.generate_loading_order(placements, overhang_cm)，传入与摆放时相同的悬挑距离，生成单独的 loading_order 列表。保存结果时同时保存 placements 与 loading_order。每个 placement 除产品标识和 box 外，还包含 optimizer 根据坐标和悬挑参数生成的 layer_index、row_index。
4. 从会话状态读取结果，将每柜 placements、loading_order 和 container 逐柜传给 presentation.render_loading_results。

## 7. 页面输出

页面提示 D3、D2、D1 的相对低层摆放偏好；展示总套数、每套组合、沙发总件数、实际搜索次数、所需货柜总数；逐柜展示件数、体积利用率、位置明细表、位置明细 CSV、独立安装顺序 CSV、完整三维装柜图和逐件装柜动画。独立安装顺序 CSV 必须与动画使用完全相同的 loading_order，按安装顺序连续编号，便于用 Excel 审核先后次序。

逐件动画由 presentation 模块管理：每柜独立进度，点击一次“装入下一件”只显示该柜下一件，点击“重新开始动画”回到空柜；不自动播放。动画只使用 loading_order，不触发 optimizer 或重新计算坐标。计算时在每轮开始前使用进度条显示“正在计算第 X/Y 次”，完成后推进进度，并显示当前最佳货柜数。动画按钮触发页面 rerun 后，app 必须仍从会话状态恢复计算结果。

## 8. 当前边界

不负责编辑或保存产品 JSON；多轮随机搜索不保证货柜数量全局最少。optimizer 只计算包装长方体的几何位置和悬挑核心支撑，并使用产品配置中的 weight_priority（默认 D3=3、D2=2、D1=1）作为相对轻重偏好；该数字不是 kg。loading_order 只根据已计算坐标安排顺序，不模拟实际门洞尺寸、叉车/人工搬运轨迹，也不判断实际重量、承重、堆叠强度、绑扎、安全间隙和异型产品。货柜预设尺寸是参考值。每柜分配可能跨越不同套装，不保证一套产品全部位于同一柜。

## 9. 修改要求

新增型号、改变配置结构、数量规则、货柜输入或调用接口时，先更新本说明及受影响模块说明，再修改代码。页面交互变化需手工验证。
