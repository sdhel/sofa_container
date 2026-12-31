# domain/presets.py 设计说明

| 项目 | 内容 |
| --- | --- |
| 对应源码 | `domain/presets.py` |
| 职责 | 市场常用货柜规格预设与默认沙发示例数据 |
| 依赖 | `domain/models.py`（`ContainerType`） |

## 1. 职责与设计目标
集中维护行业通用柜型参数与开箱即用的默认示例，避免尺寸散落在代码各处；预设明确标注「以实际箱体为准」，支持在系统内修改/扩充。

## 2. 关键数据

### 2.1 常用柜型 `DEFAULT_CONTAINERS`（mm / kg）
| 柜型 | 内长 | 内宽 | 内高 | 限重 | 门洞宽×高 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20'GP | 5898 | 2352 | 2393 | 21700 | 2340×2280 |
| 40'GP | 12032 | 2352 | 2393 | 26500 | 2340×2280 |
| 40'HQ | 12032 | 2352 | 2698 | 26500 | 2340×2560 |
| 45'HQ | 13556 | 2352 | 2698 | 27500 | 2340×2560 |

### 2.2 默认示例 `SAMPLE_SOFA`（每套 3 部件，cm 换算为 mm）
| 编码 | 名称 | 每套数量 | 包装 L×W×H (mm) | 毛重 |
| --- | --- | ---: | --- | ---: |
| D1 | 单人位 | 1 | 1000×900×850 | 35 |
| D2 | 双人位 | 1 | 1600×900×850 | 55 |
| D3 | 三人位 | 1 | 2100×900×850 | 75 |

默认约束：`horizontal4`（仅水平旋转）、`keep_upright=True`、`stackable=True`、`max_load_weight=80`。

## 3. 实现要点
- `get_default_containers()` 由 `DEFAULT_CONTAINERS` 构造 `ContainerType` 列表（供测试/独立使用；Web 端预设由 `persistence/connection.py` 的 `init_db()` 写入 SQLite）。
- `api/http_server.py` 首屏内嵌与 `persistence/connection.py` 示例产品同步均引用 `SAMPLE_SOFA`，保证默认数据单一来源。

## 4. 依赖与被依赖
- 依赖：`domain/models.py`。
- 被依赖：`persistence/`、`api/`、`tests/`。

## 5. 变更记录
| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v1.0 | 2026-12-31 | 初始设计说明（原 `packer/presets.md`） |
| v1.1 | 2026-12-31 | 默认示例改为用户提供的 D1/D2/D3 |
| v1.2 | 2026-12-31 | D2 双人位默认高由 900mm 改为 850mm（160×90×85 cm） |
| v2.0 | 2026-12-31 | 随 v2.0 重组由 `packer/presets.py` 迁入 `domain/presets.py` |
