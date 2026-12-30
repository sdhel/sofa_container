# presentation.py 设计说明

## 1. 模块定位

装柜结果的展示与导出模块。负责把 optimizer 返回的 placements 转成表格、CSV 和 Plotly 3D 图。不负责搜索摆放位置或改变计算结果。

## 2. 输入契约

- placements：单个货柜的空间摆放结果，每项含 sku、label、box、layer_index、row_index；列表顺序不代表安装顺序。
- loading_order：由 loading_order.py 生成的安装顺序列表，包含 placements 中的同一批产品引用，不重新计算坐标。
- container：货柜内部长宽高，单位 cm。

box 格式为 `(x,y,z,dx,dy,dz)`，其中位置和尺寸均以 cm 表示。

## 3. 函数职责

- `build_placement_dataframe(placements, loading_order)`：生成中文位置明细 DataFrame，包含安装顺序、产品标识、动态层号、动态排号、X/Y/Z 位置和摆放长宽高。
- `build_3d_figure(placements, container)`：为每个包装长方体创建 Plotly Mesh3d，并设置货柜坐标轴范围、比例和图例；允许 placements 为空列表，用于显示空货柜；在 X=货柜长度端标示货柜门口。
- `render_loading_results(placements, loading_order, container, container_index=None)`：显示指定货柜编号、位置表、CSV 下载、完整三维装柜图，以及逐件装柜动画。

## 4. 逐件装柜动画

动画使用 loading_order 列表，不直接使用 placements 原始顺序。货柜门在 X=货柜长度端，动画从第 1 件开始逐件显示；建议卸货顺序为动画顺序的反向。

- “装入下一件”按钮每点击一次，已装件数增加 1，最多到该柜总件数。
- “重新开始动画”将已装件数归零。
- 动画三维图只传入 loading_order 的前 N 件；未装入的产品不显示，货柜边界和坐标轴保持完整。
- 显示当前进度 N / 总件数；全部装完后提示动画完成，并禁用继续装入按钮。
- 不自动播放，不使用计时器；用户每次点击推进一件。不同货柜的进度键必须互相独立。
- 动画和原有完整三维图并存，静态完整图、位置表和 CSV 不受动画进度影响。

## 5. 展示规则

位置明细表和 CSV 显示动态层号、排号；层数和排数由计算结果决定，不预设两排。D1、D2、D3 使用固定颜色区分；未知型号使用默认灰色。三维坐标轴范围按货柜内部尺寸设置。货柜门口标记在 X=长度端。CSV 使用 UTF-8 BOM，便于常见电子表格软件识别中文。多柜页面由 app 逐柜调用本函数，每柜独立表格、CSV、完整 3D 图和动画。

## 6. 当前边界

图形是包装长方体的示意图，不代表真实沙发曲面或包装细节。动画按 loading_order 生成的顺序逐件显示；该顺序按排优先、排内按 X 位置、同位置由低到高安排，不模拟重力下落、碰撞物理或真实叉车动作。模块不重新计算摆放，不提供重量/承重或装柜安全结论。

## 7. 修改要求

增加视图、图层、标签、字段、导出格式或渲染依赖前，先更新本说明；若输入接口变化，先更新 optimizer 与 app 的接口说明，再修改相关程序。