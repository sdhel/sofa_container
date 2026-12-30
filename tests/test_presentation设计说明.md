# test_presentation.py 设计说明

## 1. 模块定位
验证 presentation.py 的安装顺序 CSV 数据构造规则，不启动 Streamlit 页面。

## 2. 测试范围
- CSV DataFrame 行顺序严格等于传入 loading_order。
- 安装顺序从 1 开始连续编号。
- 每件产品只出现一次，产品标识与输入一致。
- CSV 包含排号、层号、X/Y/Z 位置和摆放长宽高，坐标与 placements 相符。
- 空安装顺序返回空 DataFrame，且保留约定列。
- 导出函数不重新排序、不修改输入 loading_order。

## 3. 运行方式
```bash
python -m unittest discover -s tests -v
```

## 4. 修改要求
CSV 字段或行序变化时，先更新本说明，再修改测试程序。
