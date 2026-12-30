# app.py 设计说明

## 1. 模块定位

Streamlit 页面入口层，负责用户交互和模块协调。页面层不实现三维装箱算法，不生成 Plotly 图形细节。

## 2. 输入

- 产品配置文件：同目录 `sofa_dimensions.json`。
- 货柜选择：20GP、40GP、40HQ，或用户自定义内部长宽高。
- 产品数量：D1、D2、D3 分别输入非负整数。
- 旋转开关：是否允许包装件六面正交旋转。

## 3. 配置读取与校验

通过脚本所在目录定位 JSON。当前页面要求 D1、D2、D3 均存在；每个 `dimensions_cm` 必须含三个大于 0 的数值。若读取或校验失败，页面显示错误并停止后续流程。若 `data_status=SIMULATED`，页面必须显示模拟数据警告。

## 4. 数据组织

按型号数量展开为逐件 items 列表，每项包含：
- `sku`：型号代码。
- `label`：包含型号、名称和序号的显示标识。
- `dimensions_cm`：JSON 中的原始长宽高。

货柜尺寸按 `(长度, 宽度, 高度)` 传递，单位 cm。

## 5. 调用关系

1. 调用 `optimizer.find_loading_plan(items, container, allow_rotate)`。
2. 若返回 `None`，展示未找到完整可行方案的提示，并说明启发式搜索限制。
3. 若成功，调用 `optimizer.summarize_plan(placements, container)` 计算汇总。
4. 将 placements 和 container 传给 `presentation.render_loading_results`。

## 6. 页面输出

展示所选总件数、货柜/产品总体积、成功安排件数、包装体积利用率，以及展示模块提供的 3D 图、位置表格和 CSV 下载。

## 7. 当前边界

不负责编辑或保存产品 JSON；不保证全局最优；不处理重量、承重、门洞、装卸顺序、安全间隙和异型产品。货柜预设尺寸是参考值。

## 8. 修改要求

新增型号、改变配置结构、数量规则、货柜输入或调用接口时，先更新本说明及受影响模块说明，再修改代码。页面交互变化需手工验证。
