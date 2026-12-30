# Sofa Container Loading Optimizer

沙发按用户自定义的每套 D1、D2、D3 组合与总套数，自动估算所需货柜数量，并计算每个货柜内每件包装的三维摆放位置（Python + Streamlit）。

## 本地运行

```bash
python -m venv .venv

# Windows
.venv\\Scripts\\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
streamlit run app.py --logger.level=debug
```

浏览器打开 Streamlit 提示的地址，通常是 http://localhost:8501。

## 项目结构

项目级说明放在 `Doc/`；每个程序/配置/测试文件的设计说明必须放在对应文件的同一目录，文件名采用“文件名+设计说明.md”。

```text
sofa_container/
├── app.py
├── app设计说明.md
├── optimizer.py
├── optimizer设计说明.md
├── loading_order.py
├── loading_order设计说明.md
├── presentation.py
├── presentation设计说明.md
├── sofa_dimensions.json
├── sofa_dimensions设计说明.md
├── requirements.txt
├── README.md
├── Doc/
│   ├── 项目总体说明.md
│   └── 开发变更规范.md
└── tests/
    ├── test_optimizer.py
    ├── test_optimizer设计说明.md
    ├── test_loading_order.py
    └── test_loading_order设计说明.md
```

## 强制开发流程

**任何程序改动必须先更新对应设计说明，再修改程序。** 如果涉及模块接口、架构、数据结构或跨模块行为，必须先更新所有受影响模块的设计说明及 `Doc/项目总体说明.md`。修改完成后运行测试，并核对设计文档与最终代码一致。详细流程见 `Doc/开发变更规范.md`。

## 沙发尺寸配置

尺寸独立保存在 `sofa_dimensions.json`。字段 `dimensions_cm` 按 [长度, 宽度, 高度] 填写，单位为 cm。

**注意：仓库当前尺寸是模拟数据，不是工厂实测数据。** 页面会显示模拟数据提醒。正式使用前，请将三个型号的尺寸替换为实际包装外尺寸，并将 `data_status` 改为 `ACTUAL`。字段规范见同目录的 `sofa_dimensions设计说明.md`。

## 当前功能

- 用户分别设置每套包含多少件 D1、D2、D3，并输入总套数
- 自动展开总需求，估算需要的货柜总数
- 20GP、40GP、40HQ 及自定义货柜内部尺寸
- 可选六面正交旋转
- 三维长方体碰撞检测、完整支撑平台检查与多种摆放排序策略
- 摆放坐标与安装顺序独立计算：先确定所有坐标，再按第一排、第二排等顺序安装；同一排按 X 位置从里向外，同一位置按底层到上层
- 搜索时显示当前第几次尝试、总尝试次数及当前最佳货柜数
- 支持 10–100 轮多起点随机搜索，优先减少货柜数、提高最低单柜利用率并均衡各柜装载
- 逐柜展示装载件数、体积利用率、每件摆放坐标和摆放尺寸
- 每个货柜独立显示完整三维装柜示意图，并可下载该柜 CSV 明细
- 提供逐件装柜动画：每点击一次“装入下一件”显示一件沙发，可重新开始；每个货柜动画进度独立

## 模块扩展原则

- 增加产品型号：按开发规范先更新 JSON 设计说明、app 设计说明和总体说明，再更新配置及页面逻辑。
- 更换装柜算法：先更新 `optimizer设计说明.md`，再修改 `optimizer.py`。
- 更换展示方式：先更新 `presentation设计说明.md`，再修改 `presentation.py`。
- 后续可将不同算法做成可选策略，或增加重量、堆叠、门洞和装卸约束。

## 算法和使用限制

当前是启发式三维长方体装箱算法。多柜算法先尝试确定性排序，再进行多轮随机排序搜索；优先减少货柜数，其次提高最低单柜体积利用率，并尽量均衡各柜装载。页面可设置搜索轮数，轮数越多通常计算时间越长。该方法不是穷举，不保证数学意义上的货柜数量最少或全局最优。未找到方案不代表数学上绝对装不下。

当前尚未模拟真实货柜门洞、叉车/人工搬运轨迹、重量和承重、叠放强度、绑扎/安全间隙、包装变形及产品实际外形。安装顺序为基于排、X 位置和层高的简化排序，不等于真实现场装卸验证。货柜尺寸是参考值，实际出货前必须按箱体和门洞实测尺寸复核。

## 运行基础测试

在项目根目录执行：

```bash
python -m unittest discover -s tests -v
```


