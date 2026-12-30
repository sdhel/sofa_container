# test_loading_order.py 设计说明

## 1. 模块定位
使用 unittest 验证 loading_order.py 的独立安装顺序生成规则。

## 2. 测试覆盖
- 第一排所有安装顺序均先于第二排，排数可超过两排。
- 同一排按 X 坐标由小到大。
- 同一排同一 X 位置按 Z 坐标由低到高，实现底层第 1 件、上层第 1 件、更上层第 1 件的顺序。
- 输出件数、标识与输入一致，不遗漏不重复。
- 输入 placements 不被原地修改。
- box 坐标和尺寸在排序前后完全一致。
- 缺少 row_index/layer_index 时可以从 box 的 Y/Z 坐标推导。

## 3. 运行方式
```bash
python -m unittest discover -s tests -v
```

## 4. 修改要求
排序规则变化时，先更新本说明，再改测试程序。
