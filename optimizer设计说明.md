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
- `_is_fully_supported(candidate, placed)`：检查候选件底面是否被**同一件**已放置产品的顶面完整覆盖。地面 Z=0 视为完整支撑；高于地面的候选件必须存在至少一件顶面高度与候选底面 Z 相同，且该件顶面矩形在 X、Y 两方向完整包含候选件底面矩形。不得合并多件支撑面，不得以支撑面积比例、中心点或部分重叠代替完整包含。
- `_annotate_rows_and_layers(placements)`：根据最终几何坐标动态识别层和排，不预设固定排数；层按 Z 高度排序，排按 Y 坐标排序。
- `pack_items(items, container, allow_rotate)`：按确定的候选摆放顺序寻找坐标。候选位置必须满足货柜边界、无碰撞和单件完整支撑。不得为生成安装顺序而重复计算或修改摆放坐标。
- `_candidate_orders(items)`：按体积、最大边、高度、最短边、长度、宽度等规则生成去重排序。
- `find_loading_plan(items, container, allow_rotate)`：依次尝试候选排序，返回第一份完整单柜可行摆放方案。
- `find_multi_container_plan(..., search_iterations, random_seed, progress_callback)`：尝试确定性候选排序及随机排序搜索；每次尝试只生成一份候选空间摆放结果。通过 progress_callback 在每轮开始前和完成后分别报告 status=running/completed，并提供阶段、当前尝试次数、总尝试次数及当前最佳货柜数。
- `calculate_volume(dimensions)`：计算长方体体积。
- `summarize_plan(placements, container)`：返回件数、货柜体积、已用包装体积和体积利用率。

## 4. 摆放约束

- 地面 Z=0 视为完整支撑。
- 任何 Z>0 的候选件，其整个底面必须完全落在**一件**已放置产品的顶部矩形范围内，且该支撑产品的顶面高度必须与候选件底面高度相同。
- 不允许多个下层产品拼接成支撑平台；不允许局部重叠、悬空、搭边或支撑面高度不一致。
- 所有尺寸判断使用旋转后的实际 `dx,dy`，因此只有下层单件顶部在 X、Y 两方向均足以包含上层底面时才允许堆叠。
- 该规则自然阻止较大底面产品放到较小底面产品上；算法不得为提高装柜率而放宽规则。
- 该规则只代表单件几何承托，不代表实际包装强度或重量承载能力。当前输入无重量字段，不能据此声称已实现按重量排序或承重校验。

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


## 4.1 大小件堆叠评分

- 产品大小按原始包装体积（原始长 × 宽 × 高）比较，避免旋转影响体积判断。
- 对每件非地面产品，识别实际完整承托它的单件下层产品；若上层产品体积大于支撑产品体积，则记为一次倒置堆叠。
- 倒置程度按每组（上层体积 / 支撑产品体积 - 1）累计；同时记录倒置堆叠件数。
- `_plan_score(plan)` 采用字典序：货柜数量最少优先；柜数相同时倒置程度最小优先，其次倒置件数最少；最后比较最低货柜利用率和利用率方差。
- 大件放小件上是软性评分惩罚，不是禁放条件；单件完整支撑仍是硬性几何条件。
