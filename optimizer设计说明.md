# optimizer.py 设计说明

## 1. 模块定位
纯 Python 三维长方体摆放位置计算核心。不依赖 Streamlit、Pandas 或 Plotly。只负责决定每件产品的最终坐标、方向及几何分组编号，不负责安装顺序。支撑几何与层级计算统一委托给 support_geometry.py。

## 2. 输入与输出契约
单柜输入 items 为列表，每项包含 `sku`、`label`、`dimensions_cm=[L,W,H]`；container 为内部长宽高三元组；allow_rotate 为布尔值。

单柜成功返回 placements 列表，每项包含 sku、label、box、original_dimensions_cm、row_index、column_index、layer_index。box 为 `(x,y,z,dx,dy,dz)`。
- `row_index`：按所有产品的 X 起点坐标从小到大动态编号，代表排 X。
- `column_index`：按所有产品的 Y 起点坐标从小到大动态编号，代表列 Y。
- `layer_index`：按支撑依赖递归计算实际物理层级；地板产品为第 1 层，非地面产品为必要支撑件最高层级加 1。
排号和列号分别跨其他两个方向统一识别，不限定排数或列数；层级由支撑关系递归计算。无法找到完整摆放时返回 `None`。

## 3. 函数职责
- `get_orientations(dimensions, allow_rotate)`：生成允许的轴向尺寸排列。
- `intersects(a,b)`：判断两个长方体是否发生体积重叠；边界相接不视为重叠。
- `_is_fully_supported(candidate, placed)`：调用 support_geometry.py 检查候选件底面是否被同一高度的一件或多件已放置产品顶部完整覆盖。
- `_annotate_rows_and_layers(placements)`：按 X/Y 坐标生成排号和列号；调用 support_geometry.py 按完整支撑依赖计算实际物理层级。
- `pack_items(items, container, allow_rotate)`：按候选摆放顺序寻找坐标。候选位置必须满足货柜边界、无碰撞和完整支撑。
- `_candidate_orders(items)`：按体积、最大边、高度、最短边、长度、宽度等规则生成去重排序。
- `find_loading_plan(items, container, allow_rotate)`：依次尝试候选排序，返回第一份完整单柜可行摆放方案。
- `find_multi_container_plan(...)`：尝试确定性候选排序及随机排序搜索，并报告进度。
- `calculate_volume(dimensions)`：计算长方体体积。
- `summarize_plan(placements, container)`：返回件数、货柜体积、已用包装体积和体积利用率。

## 4. 支撑约束
- 地面 Z=0 视为完整支撑。
- 任何 Z>0 的候选件，其整个底面必须由同一 Z 高度的下层支撑顶面完整覆盖。
- 支撑平台可以由一件或多件下层产品组成；以所有支撑顶面矩形的并集判断覆盖，不要求必须由单件独立覆盖。
- 多件组合支撑时，各矩形之间不得有缝隙；不得局部覆盖、悬空、搭边或使用不同高度的顶面拼接。
- 覆盖判断使用旋转后的实际 `dx,dy`，不能使用旋转前底面尺寸。
- 大件放小件上属于软性评分惩罚，不是禁放条件；支撑完整性仍是硬约束。
- 当前输入无重量字段，不能声称已实现按重量排序或承重校验。

## 5. 坐标和动态编号
坐标原点位于货柜内部角点。X/Y/Z 分别对应货柜长/宽/高。货柜门口在 X=内部长度端。
排号按 X 起点从小到大编号，列号按 Y 起点从小到大编号；排数和列数动态变化。层号不按 Z 起点分档，而按真实支撑关系递归计算：地板产品为第 1 层；上层产品的层级为其必要支撑件最高层级加 1。若多件产品共同组成完整平台，则使用确定性支撑选择结果中的全部必要支撑件，取其中最高层级加 1。Z 高度只用于识别接触支撑面，不直接决定层号。

## 6. 多轮搜索和进度回调
搜索包括确定性候选排序和 search_iterations 轮伪随机打乱。progress_callback 为可选函数；若提供，每次候选尝试开始前和完成后各调用一次，传入 `current`、`total`、`phase`、`best_container_count`、`status`。最后发送 phase/status=complete 的完成事件。
随机搜索是多起点启发式，不是穷举，也不保证全局最优。

## 7. 大小件堆叠评分
产品大小按原始包装体积比较。对有支撑的上层产品，若其体积大于支撑产品体积，则累计倒置程度和倒置件数。方案评分依次优先：货柜数量最少、倒置程度最小、倒置件数最少、最低货柜利用率较高、利用率方差较小。

## 8. 修改要求
改变数据契约、候选点规则、旋转策略、评分、搜索策略或支撑层级规则时，先更新本说明、总体接口说明、support_geometry.py 设计说明和相关测试设计说明，再改代码。所有算法变化必须增加或调整自动化测试。
