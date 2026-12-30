# presentation.py 展示模块设计说明

- 模块：presentation.py
- 版本：1.0（当前实现基线）
- 类型：Streamlit 展示组件和 Plotly 三维可视化

## 1. 目的和职责

将 optimizer 返回的 placements 转换为用户可理解的装柜位置表、CSV 文件和 Plotly 3D 装柜示意图。

本模块不执行装箱搜索、不修改摆放坐标，也不负责读取产品配置。

## 2. 依赖关系

- pandas：构建位置 DataFrame 和 CSV；
- plotly.graph_objects：生成 Mesh3d 三维图；
- streamlit：页面标题、表格、下载按钮和图表呈现。

## 3. 输入数据接口

placements 为列表，每件包含：
- sku：型号编码；
- label：唯一显示名称；
- box：(x, y, z, dx, dy, dz)。

container 为 [内部长度, 内部宽度, 内部高度]，单位 cm。

## 4. 对外函数

### build_placement_dataframe(placements)

将每件产品转为一行，字段包括产品名称、X/Y/Z 位置及摆放后的长宽高。展示值四舍五入到 1 位小数。返回 Pandas DataFrame。

### build_3d_figure(placements, container)

将每件长方体转换为 8 个顶点及三角面，使用 Plotly Mesh3d 绘制。按 SKU 设置颜色，悬停时显示产品名称和摆放尺寸。坐标轴范围使用货柜内部尺寸，比例使用 data。

返回 Plotly Figure，不直接显示。

### render_loading_results(placements, container)

在 Streamlit 页面输出位置表格、CSV 下载按钮和三维装柜图。CSV 文件名为 sofa_loading_plan.csv，编码为 UTF-8 with BOM。

## 5. 展示规则

- D1、D2、D3 使用固定颜色映射。
- 坐标单位 cm。
- 图表只表达当前算法输出的几何摆放，不代表真实装载工艺可行性。
- 表格中的位置和摆放尺寸为便于阅读的 1 位小数。

## 6. 当前限制

- 当前使用长方体网格，不展示沙发真实外形。
- 当前不绘制货柜墙体、门洞、装卸方向、绑带或堆叠承重信息。
- 颜色映射当前显式定义 D1、D2、D3，扩展 SKU 时需增加映射或引入通用调色板。
- 当前输出 CSV，不生成 PDF 或 Excel 报告。

## 7. 变更要求

任何图形结构、颜色、坐标轴、表格字段、CSV 格式或报告输出变化前，必须先更新本文件。若改变 placements 数据结构，必须先更新 optimizer 设计说明，再同步更新本文件及其调用方。
