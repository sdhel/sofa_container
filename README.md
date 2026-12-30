# Sofa Container Loading Optimizer

D1、D2、D3 标准沙发按需选择数量的三维装柜计算工具（Python + Streamlit）。

## 本地运行

```bash
python -m venv .venv

# Windows
.venv\\Scripts\\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

浏览器打开 Streamlit 提示的地址，通常是 http://localhost:8501。

## 项目结构

详细的项目总体设计、模块设计和强制开发规范统一保存在 `Doc/` 目录。后续所有代码改动必须遵循“先更新设计说明，再修改程序”的流程。


```text
sofa_container/
├── app.py                 # 网页入口：输入、交互、模块调用
├── optimizer.py           # 计算模块：三维装箱、旋转、碰撞检测
├── presentation.py        # 展示模块：3D 图、位置表格、CSV 导出
├── sofa_dimensions.json   # 产品数据：D1 / D2 / D3 包装尺寸
├── requirements.txt
├── Doc/                    # 总体设计、模块设计和开发规范
└── README.md
```

## 沙发尺寸配置

尺寸独立保存在 `sofa_dimensions.json`。字段 `dimensions_cm` 按 [长度, 宽度, 高度] 填写，单位为 cm。

**注意：仓库当前尺寸是模拟数据，不是工厂实测数据。** 页面会显示模拟数据提醒。正式使用前，请将三个型号的尺寸替换为实际包装外尺寸，并将 `data_status` 改为 `ACTUAL`。

## 当前功能

- D1、D2、D3 分别输入所需数量，可任意组合
- 20GP、40GP、40HQ 及自定义货柜内部尺寸
- 可选六面正交旋转
- 三维长方体碰撞检测与多种排序策略
- 显示成功安排件数、体积利用率和每件摆放坐标
- 三维装柜示意图、CSV 明细导出

## 模块扩展原则

- 增加产品型号：扩展 JSON 配置及页面型号列表，不需要重写装箱核心算法。
- 更换计算算法：在 `optimizer.py` 中增加算法实现，保持输入输出结构即可。
- 更换展示方式：在 `presentation.py` 中增加新的图表或报告输出，不影响计算模块。
- 后续可将不同算法做成可选策略，或增加重量、堆叠、门洞和装卸约束。

## 算法和使用限制

当前是启发式三维长方体装箱算法，返回算法搜索到的可行方案，不保证数学意义上的全局最优。未找到方案不代表数学上绝对装不下。

当前尚未处理包装重量和承重、叠放强度、货柜门洞限制、装卸顺序、绑扎/安全间隙、包装变形及产品实际外形。货柜尺寸是参考值，实际出货前必须按箱体和门洞实测尺寸复核。

## 运行基础测试

在项目根目录执行：

```bash
python -m unittest discover -s tests -v
```
