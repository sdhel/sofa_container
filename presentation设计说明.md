# presentation.py 设计说明

## 1. 模块定位
装柜结果展示模块。负责把 optimizer 返回的 placements 转成位置明细表、Plotly 3D 图、页面内安装顺序表及 CSV 导出。不负责搜索摆放位置或改变计算结果。

## 2. 输入契约
- placements：单个货柜的空间摆放结果，每项含 sku、label、box、row_index（X排）、column_index（Y列）、layer_index（实际支撑层级）；列表顺序不代表安装顺序。
- loading_order：由 loading_order.py 生成的安装顺序列表，包含同一批产品，列表顺序就是建议安装顺序。
- container：货柜内部长宽高，单位 cm。
- box 格式为 `(x,y,z,dx,dy,dz)`，其中位置和尺寸均以 cm 表示。

## 3. 函数职责
- `build_placement_dataframe(placements, loading_order)`：生成中文位置明细 DataFrame，包含安装顺序、产品标识、排号、列号、层号、X/Y/Z 位置和摆放长宽高。
- `build_loading_order_dataframe(loading_order)`：按 loading_order 当前列表顺序生成页面内安装顺序 DataFrame。必须逐行按安装顺序编号；列至少包括安装顺序、产品、排号、列号、层号、X/Y/Z 位置和摆放长宽高。
- `build_3d_figure(placements, container, loading_order=None)`：创建 Plotly Mesh3d，并设置货柜坐标轴范围、比例和图例；悬浮信息显示排 X、列 Y、按实际支撑关系计算的层 Z；在 X=货柜长度端标示门口。若传入 loading_order，在每件沙发顶部中心显示其安装顺序编号，编号从 1 开始且与完整安装顺序表一致。调用方可传入经过层号筛选的 placements；loading_order 必须仍传入完整顺序，以保证筛选视图中的编号不重新排序。
- `render_loading_results(...)`：依次显示位置明细表及其 CSV 下载、完整三维装柜图、安装顺序表及其 CSV 下载，以及逐件装柜动画。三维图上方提供“全部、1层、2层、3层”视图按钮；选择某层时只显示该实际支撑层级的产品，选择“全部”恢复完整图。筛选仅影响图形显示，不修改 placements、loading_order、表格或 CSV。每个货柜的视图选择状态独立。

## 4. 页面内表格与 CSV 导出
位置明细表在三维图之前，保留“下载位置明细 CSV”。每柜完整三维装柜图下方直接显示安装顺序表，保留“下载安装顺序 CSV”。两个 CSV 分别导出对应 DataFrame 的全部列，使用 UTF-8 BOM 编码。多柜页面每柜独立显示表格和下载按钮。导出不得重新排序或修改 placements/loading_order。

两张表统一显示“排 X”“列 Y”“层 Z”对应字段；排号来自 row_index，列号来自 column_index，层号来自 layer_index。这里的“层 Z”表示按实际支撑依赖计算的物理层级，不是 Z 坐标分档；地板产品为第 1 层，上层产品为必要支撑件最高层级加 1。表格、3D 悬浮信息和 CSV 使用同一层级值。

## 5. 逐件装柜动画
完整三维图按 loading_order 显示每件产品的安装顺序编号。动画使用 loading_order 列表，每次点击显示下一件，已显示产品仍保留其原安装顺序编号。动画顺序必须已经满足支撑平台先安装的依赖规则。动画不改变坐标，不自动播放；重新开始将进度归零，各货柜进度独立。

## 6. 当前边界
图形是包装长方体示意图，不代表真实沙发曲面或包装细节。动画顺序是支撑依赖约束下的建议顺序，不模拟重力下落、碰撞物理、叉车动作或真实搬运路径。模块不重新计算摆放，不提供重量/承重或装柜安全结论。

## 7. 修改要求
增加视图、字段、编号显示、导出格式或渲染依赖前，先更新本说明；若输入接口变化，先更新 optimizer 与 app 的接口说明，再修改相关程序。
