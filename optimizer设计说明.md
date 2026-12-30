# optimizer.py 设计说明

## 1. 模块定位

纯 Python 三维长方体摆放位置计算核心。不依赖 Streamlit、Pandas 或 Plotly。只负责决定每件产品的最终坐标和方向，不负责安装顺序。

## 2. 输入与输出契约

单柜输入 items 为列表，每项包含 `sku`、`label`、`dimensions_cm=[L,W,H]`；container 为内部长宽高三元组；allow_rotate 为布尔值。

单柜成功返回 placements 列表，每项包含 sku、label、box、original_dimensions_cm、layer_index、row_index。box 为 `(x,y,z,dx,dy,dz)`。layer_index 从底层 1 开始；row_index 根据所有产品的 Y 坐标由小到大动态识别。无法找到完整摆放时返回 `None`。

多柜函数接口：
`find_multi_container_plan(items, container, allow_rotate=True, search_iterations=30, random_seed=42, progress_callback=None)`。

成功返回列表，每柜结构包含 `container_index`、`placements` 和 `summary`。placements 表示空间摆放结果，不承载安装顺序。所有柜的 placements 必须完整覆盖输入 items，每件只出现一次。

## 3. 函数职责

- `get_orientations(dimensions, allow_rotate)`：生成允许的轴向尺寸排列。
- `intersects(a,b)`：判断两个长方体是否发生体积重叠；边界相接不视为重叠。
- `_is_fully_supported(candidate, placed)`：检查候选件底面是否被已放置产品顶部在同一高度完整覆盖。地面 Z=0 视为完整支撑；高于地面的候选件必须由一张或多张同高度顶面共同完整覆盖。
- `_annotate_rows_and_layers(placements)`：根据最终几何坐标动态识别层和排，不预设固定排数；层按 Z 高度排序，排按 Y 坐标排序。
- `pack_items(items, container, allow_rotate)`：按确定的候选摆放顺序寻找坐标。候选位置必须满足货柜边界、无碰撞和完整几何支撑。不得为生成安装顺序而重复计算或修改摆放坐标。
- `_candidate_orders(items)`：按体积、最大边、高度、最短边、长度、宽度等规则生成去重排序。
- `find_loading_plan(items, container, allow_rotate)`：依次尝试候选排序，返回第一份完整单柜可行摆放方案。
- `find_multi_container_plan(..., search_iterations, random_seed, progress_callback)`：尝试确定性候选排序及随机排序搜索；每次尝试只生成一份候选空间摆放结果。通过 progress_callback 在每轮开始前和完成后分别报告 status=running/completed，并提供阶段、当前尝试次数、总尝试次数及当前最佳货柜数。
- `calculate_volume(dimensions)`：计算长方体体积。
- `summarize_plan(placements, container)`：返回件数、货柜体积、已用包装体积和体积利用率。

## 4. 摆放约束

货柜地板作为底层支撑。任何 Z>0 的候选件，其整个底面矩形必须由此前已放置产品的顶面共同覆盖，且所有参与支撑的顶面必须处于候选件底面同一 Z 高度。采用矩形区域覆盖检查，不能仅检查中心点或支撑面积比例。该规则允许多件下层产品共同组成平台，但不允许悬空、局部搭边或跨越空隙。

层数由实际放置高度动态产生，排数由实际 Y 坐标动态识别，不限定为两排。完整几何支撑只代表包装长方体的几何承托关系，不代表承重安全。

摆放位置搜索不执行安装顺序排序，也不以候选件 +X 门口路径决定候选选择。安装顺序由独立的 `loading_order.py` 在坐标确定后计算。

## 5. 多轮搜索和进度回调

搜索包括确定性候选排序和 search_iterations 轮伪随机打乱。progress_callback 为可选函数；若提供，每次候选尝试开始前和完成后各调用一次，传入 `current`、`total`、`phase`、`best_container_count`、`status`。status 为 running 或 completed；最后额外发送 phase/status=complete 的完成事件。current 从 1 开始；phase 为 deterministic 或 random；尚无方案时 best_container_count 为 None。

随机搜索是多起点启发式，不是穷举，也不保证全局最优。候选排序去重后，实际尝试次数可能少于预计总次数；进度显示以实际执行次数为准，并在结束时补齐完成状态。

## 6. 坐标与旋转

坐标原点位于货柜内部角点。X/Y/Z 分别对应长/宽/高。货柜门口在 X=内部长度端。旋转仅枚举三个尺寸轴的六种正交排列，不允许斜放。

## 7. 约束与异常

货柜长宽高必须大于 0。产品尺寸必须是三个大于 0 的数值。search_iterations 必须为正整数。当前未实现实际门洞尺寸、叉车/人工搬运轨迹、重量、承重、堆叠强度、绑扎和安全间隙。

## 8. 修改要求

改变数据契约、候选点规则、旋转策略、评分或搜索策略时，先更新本说明、总体接口说明和相关测试设计说明，再改代码。所有算法变化必须增加或调整自动化测试。
