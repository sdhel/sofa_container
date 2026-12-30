# optimizer.py 设计说明

## 1. 模块定位

纯 Python 三维长方体装箱计算核心。不得依赖 Streamlit、Pandas 或 Plotly，不负责页面、图表和文件下载。

## 2. 输入与输出契约

单柜输入 items 为列表，每项包含 `sku`、`label`、`dimensions_cm=[L,W,H]`；container 为内部长宽高三元组；allow_rotate 为布尔值。

单柜成功返回 placements 列表，每项包含 sku、label、box、original_dimensions_cm。box 为 `(x,y,z,dx,dy,dz)`。无法找到完整摆放时返回 `None`。非法或非正尺寸抛出 ValueError。

多柜函数接口：
`find_multi_container_plan(items, container, allow_rotate=True, search_iterations=30, random_seed=42)`。

成功返回列表，每柜结构为：
- `container_index`：从 1 开始的整数柜号。
- `placements`：该柜 placements 列表，顺序同时代表装柜顺序。
- `summary`：由 `summarize_plan` 生成的该柜汇总。

多柜全部 placements 必须完整覆盖输入 items，每件只出现一次。多柜搜索失败返回 `None`；空 items 返回空列表。search_iterations 是随机搜索轮数，必须是正整数；random_seed 用于复现相同搜索结果。

## 3. 函数职责

- `get_orientations(dimensions, allow_rotate)`：生成允许的轴向尺寸排列。
- `intersects(a,b)`：判断两个长方体是否发生体积重叠；边界相接不视为重叠。
- `has_clear_door_path(candidate, placed, container_length)`：检查新包装件沿 +X 方向直线移动到货柜门口时，是否与已放置包装件发生阻挡。货柜门口固定在 X=货柜长度端；检查候选件的 Y-Z 投影范围与路径前方已放置件的 Y-Z 投影是否有正面积重叠。
- `pack_items(items, container, allow_rotate)`：按给定顺序逐件放置；候选位置必须同时满足货柜边界、无碰撞和门口直线通道畅通。无法放入时返回 None。
- `_candidate_orders(items)`：按体积、最大边、高度、最短边、长度、宽度等规则生成去重排序。
- `find_loading_plan(items, container, allow_rotate)`：依次尝试候选排序，返回第一份完整单柜可行方案。
- `find_multi_container_plan(..., search_iterations, random_seed)`：先尝试确定性排序，再按固定随机种子生成多轮随机顺序；每轮按顺序逐件贪心装柜，保留完整可行方案。比较目标依次为：货柜数量更少、最低单柜体积利用率更高、各柜利用率差异更小。
- `calculate_volume(dimensions)`：计算长方体体积。
- `summarize_plan(placements, container)`：返回件数、货柜体积、已用包装体积和体积利用率。

## 4. 门口通道与装卸顺序约束

货柜门口约定在 X=货柜长度（坐标终点），产品从货柜内部沿 +X 方向直线进出；假设门洞覆盖完整内部 Y-Z 截面。算法按装柜顺序逐件放置。每件新放入的产品，其从自身 X 正方向端面到货柜门口的直线路径不得与此前已放置产品的 Y-Z 投影发生正面积重叠。

该规则使已生成的装柜顺序具有逆序卸货的直接通道：最后装入的产品先取出，随后依次取出前面的产品。若新件会挡住此前产品的出口，或自身出口已被此前产品挡住，则候选位置被拒绝。只允许直线沿 X 方向移动，不规划侧移、抬升、倾斜或叉车转向。

门口通道约束可能减少可装件数、增加货柜数量或导致启发式搜索找不到方案；这不代表数学上绝对无解。若实际门洞宽高小于货柜内部截面、存在门框/设备、包装不可沿直线移动，仍需增加门洞和搬运设备模型。当前不计算重量、承重、堆叠强度、绑扎、安全间隙或包装变形。

## 5. 多轮搜索和方案评分

搜索包括现有确定性排序和 search_iterations 轮伪随机打乱。随机数由 random_seed 控制，保证相同输入和参数可重复。随机搜索是启发式多起点搜索，不是穷举，也不保证全局最优。

方案按以下优先级评分：
1. 货柜数量最少。
2. 在货柜数量相同时，优先提高所有货柜中的最低体积利用率。
3. 最低利用率相同时，优先降低各柜利用率方差。

体积利用率不等同于空间可装性、安全性或重量利用率。

## 6. 坐标与旋转

坐标原点位于货柜内部角点。X/Y/Z 分别对应长/宽/高。货柜门口在 X=内部长度端。旋转仅枚举三个尺寸轴的六种正交排列，不允许斜放。

## 7. 约束与异常

货柜长宽高必须大于 0。产品尺寸必须是三个大于 0 的数值。search_iterations 必须为正整数。当前门口路径假设为完整 Y-Z 截面上的 +X 直线通道；未实现实际门洞尺寸、叉车/人工搬运轨迹、重量、承重、堆叠强度、绑扎和安全间隙。

## 8. 修改要求

改变数据契约、候选点规则、旋转策略、评分、搜索顺序或装卸约束时，先更新本说明、总体接口说明和相关测试设计说明，再改代码。所有算法变化必须增加或调整自动化测试。