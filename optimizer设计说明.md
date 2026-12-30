# optimizer.py 设计说明

## 1. 模块定位
纯 Python 三维长方体摆放位置计算核心。不依赖 Streamlit、Pandas 或 Plotly。只负责决定每件产品的最终坐标、方向及几何分组编号，不负责安装顺序。

## 2. 输入与输出契约
单柜输入 items 为列表，每项包含 `sku`、`label`、`dimensions_cm=[L,W,H]`；container 为内部长宽高三元组；allow_rotate 为布尔值。

单柜成功返回 placements 列表，每项包含 sku、label、box、original_dimensions_cm、row_index、column_index、layer_index。box 为 `(x,y,z,dx,dy,dz)`。
- `row_index`：按所有产品的 X 起点坐标从小到大动态编号，代表排 X。
- `column_index`：按所有产品的 Y 起点坐标从小到大动态编号，代表列 Y。
- `layer_index`：按所有产品的 Z 起点坐标从小到大动态编号，代表层 Z。
三种编号分别跨其他两个方向统一识别，不限定排数、列数或层数。无法找到完整摆放时返回 `None`。

多柜函数接口：
`find_multi_container_plan(items, container, allow_rotate=True, search_iterations=30, random_seed=42, progress_callback=None)`。

成功返回列表，每柜结构包含 `container_index`、`placements` 和 `summary`。placements 表示空间摆放结果，不承载安装顺序。所有柜的 placements 必须完整覆盖输入 items，每件只出现一次。

## 3. 函数职责
- `get_orientations(dimensions, allow_rotate)`：生成允许的轴向尺寸排列。
- `intersects(a,b)`：判断两个长方体是否发生体积重叠；边界相接不视为重叠。
- `_is_fully_supported(candidate, placed)`：检查候选件底面是否被同一高度的支撑顶面完整覆盖。当前实现要求由单件已放置产品的顶面矩形在 X、Y 两方向完整包含候选件底面；地面 Z=0 视为完整支撑。
- `_annotate_rows_and_layers(placements)`：根据最终坐标分别生成 X 排、Y 列、Z 层编号。
- `pack_items(items, container, allow_rotate)`：按候选摆放顺序寻找坐标。候选位置必须满足货柜边界、无碰撞和完整支撑。
- `_candidate_orders(items)`：按体积、最大边、高度、最短边、长度、宽度等规则生成去重排序。
- `find_loading_plan(items, container, allow_rotate)`：依次尝试候选排序，返回第一份完整单柜可行摆放方案。
- `find_multi_container_plan(...)`：尝试确定性候选排序及随机排序搜索，并报告进度。
- `calculate_volume(dimensions)`：计算长方体体积。
- `summarize_plan(placements, container)`：返回件数、货柜体积、已用包装体积和体积利用率。

## 4. 摆放约束
- 地面 Z=0 视为完整支撑。
- 任何 Z>0 的候选件，其整个底面必须完整落在同一高度的支撑平台范围内。
- 当前代码中的支撑平台由一件已放置产品的顶部矩形构成；不允许多个下层产品拼接支撑。
- 不允许局部重叠、悬空、搭边或支撑面高度不一致。
- 所有尺寸判断使用旋转后的实际 `dx,dy`。
- 大件放小件上属于软性评分惩罚，不是禁放条件；支撑完整性仍是硬约束。
- 当前输入无重量字段，不能声称已实现按重量排序或承重校验。

## 5. 坐标和动态编号
坐标原点位于货柜内部角点。X/Y/Z 分别对应货柜长/宽/高。货柜门口在 X=内部长度端。
编号只按坐标起点分组：X 起点生成排号，Y 起点生成列号，Z 起点生成层号。该编号不代表对包装占用区间做聚类；不同起点即不同编号。

## 6. 多轮搜索和进度回调
搜索包括确定性候选排序和 search_iterations 轮伪随机打乱。progress_callback 为可选函数；若提供，每次候选尝试开始前和完成后各调用一次，传入 `current`、`total`、`phase`、`best_container_count`、`status`。最后发送 phase/status=complete 的完成事件。

随机搜索是多起点启发式，不是穷举，也不保证全局最优。

## 7. 约束与异常
货柜长宽高必须大于 0。产品尺寸必须是三个大于 0 的数值。search_iterations 必须为正整数。当前未实现实际门洞尺寸、叉车/人工搬运轨迹、重量、承重、堆叠强度、绑扎和安全间隙。

## 8. 大小件堆叠评分
产品大小按原始包装体积比较。对有支撑的上层产品，若其体积大于支撑产品体积，则累计倒置程度和倒置件数。方案评分依次优先：货柜数量最少、倒置程度最小、倒置件数最少、最低货柜利用率较高、利用率方差较小。

## 9. 修改要求
改变数据契约、候选点规则、旋转策略、评分或搜索策略时，先更新本说明、总体接口说明和相关测试设计说明，再改代码。所有算法变化必须增加或调整自动化测试。
