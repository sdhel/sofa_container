# presentation.py 设计说明

## 1. 模块定位

装柜结果的展示与导出模块。负责把 optimizer 返回的 placements 转成表格、CSV 和 Plotly 3D 图。不负责搜索摆放位置或改变计算结果。

## 2. 输入契约

- placements：单个货柜计算成功返回的放置列表，每项含 sku、label、box。
- container：货柜内部长宽高，单位 cm。

box 格式为 `(x,y,z,dx,dy,dz)`，其中位置和尺寸均以 cm 表示。

## 3. 函数职责

- `build_placement_dataframe(placements)`：生成中文位置明细 DataFrame，包含产品标识、X/Y/Z 位置和摆放长宽高。
- `build_3d_figure(placements, container)`：为每个包装长方体创建 Plotly Mesh3d，并设置货柜坐标轴范围、比例和图例。
- `render_loading_results(placements, container, container_index=None)`：显示指定货柜编号、位置表、CSV 下载和三维图；未传柜号时兼容单柜标题。

## 4. 展示规则

D1、D2、D3 使用固定颜色区分；未知型号使用默认灰色。三维坐标轴范围按货柜内部尺寸设置。CSV 使用 UTF-8 BOM，便于常见电子表格软件识别中文。多柜页面由 app 逐柜调用本函数，每柜独立表格、CSV 和 3D 图。

## 5. 当前边界

图形是包装长方体的示意图，不代表真实沙发曲面或包装细节。模块不校验碰撞、不重新计算摆放，不提供重量/承重或装卸安全结论。

## 6. 修改要求

增加视图、图层、标签、字段、导出格式或渲染依赖前，先更新本说明；若输入接口变化，先更新 optimizer 与 app 的接口说明，再修改相关程序。