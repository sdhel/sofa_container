# presentation.py 设计说明

## 1. 模块定位

装柜结果的展示与导出模块。负责把 optimizer 返回的 placements 转成表格、CSV 和 Plotly 3D 图。不负责搜索摆放位置或改变计算结果。

## 2. 输入契约

- placements：单个货柜的空间摆放结果，每项含 sku、label、box、layer_index、row_index；列表顺序不代表安装顺序。
- loading_order：由 loading_order.py 生成的安装顺序列表，包含同一批产品，列表顺序就是建议安装顺序。
- container：货柜内部长宽高，单位 cm。

box 格式为 `(x,y,z,dx,dy,dz)`，其中位置和尺寸均以 cm 表示。

## 3. 函数职责

- `build_placement_dataframe(placements, loading_order)`：生成中文位置明细 DataFrame，包含安装顺序、产品标识、动态层号、动态排号、X/Y/Z 位置和摆放长宽高。
- `build_loading_order_dataframe(loading_order)`：按 loading_order 当前列表顺序生成独立安装顺序 DataFrame。必须逐行按安装顺序编号，不得再按坐标排序；列至少包括安装顺序、产品、排号、层号、X/Y/Z 位置和摆放长宽高。
- `build_3d_figure(placements, container)`：为每个包装长方体创建 Plotly Mesh3d，并设置货柜坐标轴范围、比例和图例；允许 placements 为空列表，用于显示空货柜；在 X=货柜长度端标示货柜门口。
- `render_loading_results(placements, loading_order, container, container_index=None)`：显示指定货柜编号、位置表、位置明细 CSV、独立安装顺序 CSV、完整三维装柜图，以及逐件装柜动画。

## 4. CSV 导出规则

每柜提供两个独立下载：
1. 位置明细 CSV：按空间 placements 顺序显示，包含“安装顺序”列，方便从空间位置反查安装序号。
2. 安装顺序 CSV：严格按 loading_order 顺序排列，一行一件，安装顺序从 1 连续编号；不得按 placements 顺序输出。使用 UTF-8 BOM，便于 Excel 识别中文。文件名为 `sofa_loading_order_N.csv`；单柜无编号时使用 `sofa_loading_order.csv`。

安装顺序 CSV 的顺序必须与逐件动画完全一致，不能在导出函数内重新生成或调整顺序。

## 5. 逐件装柜动画

动画使用 loading_order 列表，不直接使用 placements 原始顺序。动画从第 1 件开始逐件显示；该顺序不构成实际卸货路径验证。

- “装入下一件”按钮每点击一次，已装件数增加 1，最多到该柜总件数。
- “重新开始动画”将已装件数归零。
- 动画三维图只传入 loading_order 的前 N 件；未装入的产品不显示，货柜边界和坐标轴保持完整。
- 显示当前进度 N / 总件数；全部装完后提示动画完成，并禁用继续装入按钮。
- 不自动播放，不使用计时器；用户每次点击推进一件。不同货柜的进度键必须互相独立。
- 动画和原有完整三维图并存，静态完整图、位置表和 CSV 不受动画进度影响。

## 6. 展示规则

位置明细表和 CSV 显示动态层号、排号；层数和排数由计算结果决定，不预设两排。D1、D2、D3 使用固定颜色区分；未知型号使用默认灰色。三维坐标轴范围按货柜内部尺寸设置。货柜门口标记在 X=长度端。多柜页面由 app 逐柜调用本函数，每柜独立表格、CSV、完整 3D 图和动画。

## 7. 当前边界

图形是包装长方体的示意图，不代表真实沙发曲面或包装细节。动画按 loading_order 生成的顺序逐件显示；该顺序按几何排序规则生成，不模拟重力下落、碰撞物理或真实叉车动作。模块不重新计算摆放，不提供重量/承重或装柜安全结论。

## 8. 修改要求

增加视图、字段、导出格式或渲染依赖前，先更新本说明；若输入接口变化，先更新 optimizer 与 app 的接口说明，再修改相关程序。