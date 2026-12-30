# optimizer.py 设计说明

## 1. 模块定位

纯 Python 三维长方体装箱计算核心。不得依赖 Streamlit、Pandas 或 Plotly，不负责页面、图表和文件下载。

## 2. 输入与输出契约

输入 items 为列表，每项包含 `sku`、`label`、`dimensions_cm=[L,W,H]`；container 为内部长宽高三元组；allow_rotate 为布尔值。

成功返回 placements 列表，每项包含 sku、label、box、original_dimensions_cm。box 为 `(x,y,z,dx,dy,dz)`。无法找到完整摆放时返回 `None`。非法或非正尺寸抛出 ValueError。

## 3. 函数职责

- `get_orientations(dimensions, allow_rotate)`：生成允许的轴向尺寸排列；禁止旋转时仅返回原始方向。
- `intersects(a,b)`：判断两个六元组长方体是否发生体积重叠；边界相接不视为重叠。
- `pack_items(items, container, allow_rotate)`：按给定顺序逐件放置，使用候选极点和碰撞检测；无法放入任何一件则返回 None。
- `_candidate_orders(items)`：按体积、最大边、高度、最短边、长度、宽度等规则生成去重排序。
- `find_loading_plan(items, container, allow_rotate)`：依次尝试候选排序，返回第一份完整可行方案，不保证最优。
- `calculate_volume(dimensions)`：计算长方体体积。
- `summarize_plan(placements, container)`：返回件数、货柜体积、已用包装体积和体积利用率。

## 4. 坐标与旋转

坐标原点位于货柜内部角点。X/Y/Z 分别对应长/宽/高。旋转仅枚举长宽高的六种正交排列，不允许斜放。

## 5. 当前算法行为

使用极点候选位置，按 z、y、x 顺序选择候选点，并以低高度、靠侧边等评分选择位置。每放置一件后，加入其三个正方向端点作为候选点，并剔除落入已放置箱体内部的点。多种排序中取第一份完整可行方案。

算法是启发式方法，不保证全局最优。搜索失败不能证明数学上无解。体积利用率不是装柜安全性指标。

## 6. 约束与异常

货柜长宽高必须大于 0。产品尺寸必须是三个大于 0 的数值。当前未实现重量、承重、堆叠强度、门洞、装卸顺序、绑扎/间隙和不规则几何。

## 7. 修改要求

改变数据契约、候选点规则、旋转策略、评分、搜索顺序或汇总字段时，先更新本说明、总体接口说明和相关测试设计说明，再改代码。所有算法变化必须增加或调整自动化测试。
