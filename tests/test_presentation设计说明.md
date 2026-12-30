# test_presentation.py 设计说明

## 1. 模块定位
验证 presentation.py 的页面内安装顺序表和 CSV 导出数据构造规则，不启动 Streamlit 页面。

## 2. 测试范围
- 安装顺序 DataFrame 行顺序严格等于传入 loading_order。
- 安装顺序从 1 开始连续编号。
- 位置明细表和安装顺序表均包含排号、列号、层号以及 X/Y/Z 位置。
- 三维图按 loading_order 为每件产品显示从 1 开始的安装顺序编号；编号位置位于产品顶部中心，且与安装顺序表逐件对应。
- 三维图在完整显示和逐件动画场景中均保持编号稳定，不因 placements 的传入顺序变化而改变编号。
- 排号和列号分别对应 X、Y 坐标分组；层号对应按实际支撑依赖计算的物理层级，而不是 Z 起点坐标分组。
- 每件产品只出现一次，产品标识与输入一致。
- 空安装顺序返回空 DataFrame，且保留约定列。
- 表格构造函数不重新排序、不修改输入 loading_order。
- 位置明细 CSV 导出内容与位置明细 DataFrame 一致，使用 UTF-8 BOM 编码。
- 安装顺序 CSV 导出内容与安装顺序 DataFrame 一致，保留原始安装顺序和全部字段，使用 UTF-8 BOM 编码。

## 3. 运行方式
```bash
python -m unittest discover -s tests -v
```

## 4. 修改要求
安装顺序表字段、行序、层级字段含义或 CSV 导出规则变化时，先更新本说明，再修改测试程序。
