# optimizer.py 计算模块设计说明

- 模块：optimizer.py
- 版本：1.0（当前实现基线）
- 类型：纯 Python 三维长方体装箱计算

## 1. 目的和职责

根据产品包装尺寸、数量展开后的逐件列表和货柜内部尺寸，搜索一份不越界、不相互重叠的三维摆放方案。

本模块只负责计算，不依赖 Streamlit、Pandas 或 Plotly，不读取 JSON、不显示界面。

## 2. 输入数据契约

### 产品列表 items

列表中每个元素包含：
- sku：产品型号编码；
- label：每件产品的唯一显示名称；
- dimensions_cm：三个正数，顺序为 [长度, 宽度, 高度]。

### 货柜 container

三元素序列 [内部长度, 内部宽度, 内部高度]，单位 cm，均须大于 0。

### allow_rotate

布尔值。True 表示允许三个轴向的正交旋转；False 表示只使用输入尺寸方向。

## 3. 对外函数

### get_orientations(dimensions, allow_rotate=True)

返回产品允许使用的方向列表。开启旋转时，对三个边长做全排列并去重，最多六种。

### intersects(a, b)

判断两个六元素盒体记录是否相交。盒体结构为 (x, y, z, dx, dy, dz)。边界恰好接触不视为重叠。

### pack_items(items, container, allow_rotate=True)

按给定顺序执行一次极点启发式摆放：
- 初始候选点为原点 (0,0,0)；
- 每放置一件产品，生成其右侧、后侧和上方候选点；
- 过滤已落入现有盒体内部的候选点；
- 对候选位置和允许方向检查货柜边界及碰撞；
- 使用评分 (z, y, x, -底面积, dz) 选取当前最优位置。

全部放入时返回 placements；任何一件无法放入时返回 None。

每个 placement 包含：
- sku；
- label；
- box：(x, y, z, dx, dy, dz)；
- original_dimensions_cm：原始输入尺寸。

### find_loading_plan(items, container, allow_rotate=True)

生成多种排序顺序（体积、最大边、Z、最小边、X、Y），逐一调用 pack_items，返回第一份完整可行方案。空列表输入返回空列表。全部顺序失败返回 None。

### calculate_volume(dimensions)

计算三边乘积，返回体积。

### summarize_plan(placements, container)

返回统计字典：
- item_count；
- container_volume_cm3；
- used_volume_cm3；
- volume_utilization。

## 4. 算法性质

- 属于启发式可行性搜索，不是全局最优算法。
- 返回第一份找到的可行方案，不对多份方案做利用率最优比较。
- 搜索结果受产品排序、候选点生成和评分规则影响。
- 搜索失败不构成数学上的不可装载证明。
- 当前仅把产品视为轴对齐长方体。

## 5. 异常与边界

- 货柜尺寸非正数时抛出 ValueError。
- 产品尺寸不是三个正数时抛出 ValueError。
- 当前不做重量、堆叠承重、门洞路径、装卸顺序或安全间隙约束。
- 当前未定义产品数量上限；上限由 app 页面控制。

## 6. 输出坐标约定

原点位于货柜内部一个角点；X、Y、Z 分别对应货柜长度、宽度、高度。box 的后三个值表示摆放后的长、宽、高。

## 7. 变更要求

算法策略、候选点规则、旋转规则、碰撞判断、输入输出字段或统计指标变化前，必须先更新本文件。随后更新 tests/test_optimizer.py，必要时同步更新总体设计说明和展示模块接口说明。
