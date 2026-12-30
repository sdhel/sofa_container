# Sofa Container Loading Optimizer

标准 1+2+3 沙发套装的三维装柜优化工具（Python + Streamlit）。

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

## 当前范围（V1.0）

- 固定 1+2+3 标准沙发套装，不支持不同型号混装
- 20GP、40GP、40HQ 及自定义货柜内部尺寸
- 输入包装长、宽、高（cm）
- 可选六面正交旋转
- 三维长方体碰撞检测与启发式摆放
- 完整套数、体积利用率和每件摆放坐标
- 三维装柜示意图、CSV 明细导出

## 算法和使用限制

当前使用启发式极点装箱算法，返回算法搜索到的可行方案，不保证数学意义上的全局最优。产品被近似为长方体。

当前尚未处理：包装重量和承重、叠放强度、货柜门洞限制、装卸顺序、绑扎/安全间隙、包装变形及产品实际外形。货柜尺寸是参考值，实际出货前必须按箱体和门洞实测尺寸复核。

## 项目路线

后续可在不改变当前产品范围的前提下增强搜索策略、增加重量/叠放约束、完善摆放可视化和自动生成装柜报告。异型产品及混装暂不纳入 V1.0。
