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

## 沙发尺寸配置

沙发尺寸独立保存在项目根目录的 `sofa_dimensions.json`：

- D1：单人位
- D2：双人位
- D3：三人位

`dimensions_cm` 按 [长度, 宽度, 高度] 填写，单位为 cm。仓库中的数字目前只是示例值，请在正式计算前替换成实际包装尺寸。修改 JSON 后，重新运行或刷新应用即可读取新尺寸。

## 当前功能

- D1、D2、D3 分别输入所需数量，可任意组合
- 20GP、40GP、40HQ 及自定义货柜内部尺寸
- 可选六面正交旋转
- 三维长方体碰撞检测与启发式摆放
- 显示成功安排件数、体积利用率和每件摆放坐标
- 三维装柜示意图、CSV 明细导出

## 算法和使用限制

当前使用多种排序策略的启发式三维装箱算法，返回算法搜索到的可行方案，不保证数学意义上的全局最优。未找到方案不代表数学上绝对装不下。产品被近似为长方体。

当前尚未处理：包装重量和承重、叠放强度、货柜门洞限制、装卸顺序、绑扎/安全间隙、包装变形及产品实际外形。货柜尺寸是参考值，实际出货前必须按箱体和门洞实测尺寸复核。

异型产品及更复杂的混装约束暂不纳入当前版本。
