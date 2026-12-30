"""Streamlit 网页入口：负责输入交互，并调用计算与展示子模块。"""
import json
from pathlib import Path

import streamlit as st

from optimizer import find_loading_plan, summarize_plan
from presentation import render_loading_results


st.set_page_config(page_title="Sofa Container Loading Optimizer", layout="wide")
st.title("🛋️ Sofa Container Loading Optimizer")
st.caption("D1 / D2 / D3 按需选择数量 · 模块化三维装柜计算")

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "sofa_dimensions.json"
CONTAINERS = {
    "20GP": (590, 235, 239),
    "40GP": (1203, 235, 239),
    "40HQ": (1203, 235, 269),
}


def load_sofa_config():
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        data = json.load(file)

    sofas = data.get("sofas", {})
    for code in ("D1", "D2", "D3"):
        if code not in sofas:
            raise ValueError(f"JSON 配置缺少 {code}")
        dimensions = sofas[code].get("dimensions_cm", [])
        if len(dimensions) != 3 or any(float(value) <= 0 for value in dimensions):
            raise ValueError(f"{code} 尺寸必须是三个大于 0 的数字")
    return data


try:
    config = load_sofa_config()
except Exception as error:
    st.error(f"读取 sofa_dimensions.json 失败：{error}")
    st.stop()

if config.get("data_status") == "SIMULATED":
    st.warning("当前 D1、D2、D3 尺寸均为模拟数据，仅用于测试程序。正式使用前请替换成实际包装尺寸。")

with st.sidebar:
    st.header("货柜设置")
    container_name = st.selectbox("货柜型号", list(CONTAINERS), index=2)
    default_dimensions = CONTAINERS[container_name]
    custom_container = st.checkbox("自定义货柜内部尺寸")
    if custom_container:
        container = (
            int(st.number_input("内部长度 (cm)", 100, 2000, default_dimensions[0])),
            int(st.number_input("内部宽度 (cm)", 100, 500, default_dimensions[1])),
            int(st.number_input("内部高度 (cm)", 100, 500, default_dimensions[2])),
        )
    else:
        container = default_dimensions

    allow_rotate = st.checkbox("允许包装件六面旋转", value=True)
    st.caption("货柜尺寸为参考值，装柜前请核对实际箱体和门洞尺寸。")

st.subheader("沙发型号与包装尺寸")
st.caption("尺寸由 sofa_dimensions.json 读取，顺序为长度 × 宽度 × 高度，单位 cm。")

sofa_columns = st.columns(3)
quantities = {}
for index, code in enumerate(("D1", "D2", "D3")):
    sofa = config["sofas"][code]
    dimensions = tuple(float(value) for value in sofa["dimensions_cm"])
    with sofa_columns[index]:
        st.markdown(f"**{code} · {sofa['name']}**")
        st.write(
            f"{dimensions[0]:g} × {dimensions[1]:g} × {dimensions[2]:g} cm"
        )
        quantities[code] = int(st.number_input(
            f"{code} 数量",
            min_value=0,
            max_value=100,
            value=0,
            step=1,
            key=f"quantity_{code}",
        ))

selected_items = []
for code in ("D1", "D2", "D3"):
    sofa = config["sofas"][code]
    for number in range(1, quantities[code] + 1):
        selected_items.append({
            "sku": code,
            "label": f"{code} {sofa['name']} #{number}",
            "dimensions_cm": sofa["dimensions_cm"],
        })

total_items = len(selected_items)
st.metric("本次选择沙发总件数", total_items)

if st.button("计算装柜方案", type="primary", disabled=(total_items == 0)):
    container_volume = container[0] * container[1] * container[2]
    selected_volume = sum(
        item["dimensions_cm"][0] * item["dimensions_cm"][1] * item["dimensions_cm"][2]
        for item in selected_items
    )
    left, right = st.columns(2)
    left.metric("货柜内部体积", f"{container_volume:,.0f} cm³")
    right.metric("沙发总体积", f"{selected_volume:,.0f} cm³")

    with st.spinner("正在计算三维摆放位置…"):
        placements = find_loading_plan(selected_items, container, allow_rotate)

    if placements is None:
        st.error("当前算法未能将所选沙发全部装入该货柜。")
        st.info("可尝试更大货柜、减少数量或允许旋转。启发式算法未找到方案，不代表数学上绝对装不下。")
    else:
        summary = summarize_plan(placements, container)
        metric_a, metric_b = st.columns(2)
        metric_a.metric("成功安排件数", summary["item_count"])
        metric_b.metric("包装体积利用率", f"{summary['volume_utilization']:.1%}")
        st.success(f"已生成 {summary['item_count']} 件沙发的可行摆放方案。")
        render_loading_results(placements, container)

st.divider()
st.caption(
    "当前按包装长方体计算，暂未考虑重量、承重、叠放强度、货柜门洞、装卸顺序、"
    "绑扎及安全间隙。结果为启发式可行方案，不保证全局最优；实际装柜前请复核。"
)
