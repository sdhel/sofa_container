"""Streamlit 网页入口：负责输入交互，并调用计算与展示子模块。"""
import json
from pathlib import Path

import streamlit as st

from optimizer import find_multi_container_plan
from loading_order import generate_loading_order
from presentation import render_loading_results


st.set_page_config(page_title="Sofa Container Loading Optimizer", layout="wide")
st.title("🛋️ Sofa Container Loading Optimizer")
st.caption("用户自定义每套 D1 / D2 / D3 组合与总套数 · 自动估算货柜数量")

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "sofa_dimensions.json"
CONTAINERS = {
    "20GP": (590, 235, 239),
    "40GP": (1203, 235, 239),
    "40HQ": (1203, 235, 269),
}
RESULT_STATE_KEY = "loading_result"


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
        if float(sofas[code].get("weight_priority", {"D1": 1, "D2": 2, "D3": 3}[code])) <= 0:
            raise ValueError(f"{code} weight_priority 必须大于 0")
    return data


try:
    config = load_sofa_config()
except Exception as error:
    st.error(f"读取 sofa_dimensions.json 失败：{error}")
    st.stop()

if config.get("data_status") == "SIMULATED":
    st.warning("当前 D1、D2、D3 尺寸均为模拟数据，仅用于测试程序。正式使用前请替换成实际包装尺寸。")
st.caption("摆放偏好：D3 优先放低层，其次 D2、D1。该优先级是相对排序，不代表实际重量或承重数据。")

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
    search_iterations = st.slider(
        "多轮搜索次数", min_value=10, max_value=100, value=30, step=10,
        help="程序会尝试不同的沙发装柜顺序。次数越多，通常越有机会找到更均衡的方案，但计算时间也会增加。",
    )
    min_package_side = min(
        float(value)
        for sofa in config["sofas"].values()
        for value in sofa["dimensions_cm"]
    )
    max_overhang_cm = max(0.0, min_package_side / 2 - 0.1)
    overhang_cm = float(st.number_input(
        "底面四边最大悬挑距离 (cm)",
        min_value=0.0,
        max_value=max_overhang_cm,
        value=min(10.0, max_overhang_cm),
        step=1.0,
        help="沙发底面前、后、左、右四边分别允许突出下方支撑范围的最大距离。设为 0 表示底面必须全部有支撑；悬挑不允许沙发实体互相碰撞。",
    ))
    st.caption("货柜尺寸为参考值，装柜前请核对实际箱体和门洞尺寸。")

st.subheader("每套沙发组合")
st.caption("请填写一套中各型号的件数；例如 D1=2、D2=1、D3=1，表示每套共 4 件。")
sofa_columns = st.columns(3)
per_set_quantities = {}
for index, code in enumerate(("D1", "D2", "D3")):
    sofa = config["sofas"][code]
    dimensions = tuple(float(value) for value in sofa["dimensions_cm"])
    with sofa_columns[index]:
        st.markdown(f"**{code} · {sofa['name']}**")
        st.write(f"包装尺寸：{dimensions[0]:g} × {dimensions[1]:g} × {dimensions[2]:g} cm")
        per_set_quantities[code] = int(st.number_input(
            f"每套 {code} 数量",
            min_value=0,
            max_value=100,
            value={"D1": 2, "D2": 1, "D3": 1}[code],
            step=1,
            key=f"per_set_{code}",
        ))

total_sets = int(st.number_input(
    "总套数",
    min_value=1,
    max_value=10000,
    value=10,
    step=1,
))
per_set_total = sum(per_set_quantities.values())
total_items = per_set_total * total_sets

summary_columns = st.columns(3)
summary_columns[0].metric("每套沙发件数", per_set_total)
summary_columns[1].metric("总套数", total_sets)
summary_columns[2].metric("沙发总件数", total_items)

if st.button("计算所需货柜及摆放方案", type="primary", disabled=(per_set_total == 0)):
    selected_items = []
    for set_number in range(1, total_sets + 1):
        for code in ("D1", "D2", "D3"):
            sofa = config["sofas"][code]
            for item_number in range(1, per_set_quantities[code] + 1):
                selected_items.append({
                    "sku": code,
                    "label": f"第{set_number}套 {code} {sofa['name']} #{item_number}",
                    "dimensions_cm": sofa["dimensions_cm"],
                    "weight_priority": sofa.get("weight_priority", {"D1": 1, "D2": 2, "D3": 3}[code]),
                })

    container_volume = container[0] * container[1] * container[2]
    selected_volume = sum(
        item["dimensions_cm"][0] * item["dimensions_cm"][1] * item["dimensions_cm"][2]
        for item in selected_items
    )
    progress_bar = st.progress(0.0, text="正在准备摆放搜索…")
    progress_detail = st.empty()
    progress_info = {"current": 0, "total": 0}

    def update_search_progress(event):
        current = event["current"]
        total = event["total"]
        phase = event["phase"]
        best_count = event["best_container_count"]
        progress_info["current"] = current
        progress_info["total"] = total
        phase_text = {
            "deterministic": "固定排序测试",
            "random": "随机排序搜索",
            "complete": "计算完成",
        }.get(phase, "搜索中")
        status = event.get("status", "completed")
        if status == "running":
            ratio = (current - 1) / total if total else 0.0
            progress_text = f"正在计算第 {current}/{total} 次 · {phase_text}"
        else:
            ratio = current / total if total else 1.0
            progress_text = f"已完成第 {current}/{total} 次 · {phase_text}"
        progress_bar.progress(ratio, text=progress_text)
        best_text = f"{best_count} 个货柜" if best_count is not None else "尚未找到完整方案"
        progress_detail.caption(f"{progress_text}；目前最佳结果：{best_text}")

    container_plans = find_multi_container_plan(
        selected_items,
        container,
        allow_rotate,
        search_iterations=search_iterations,
        progress_callback=update_search_progress,
        overhang_cm=overhang_cm,
    )

    if container_plans is None:
        st.session_state.pop(RESULT_STATE_KEY, None)
        st.error("当前算法未能将全部沙发安排到货柜。")
        st.info("可尝试更大货柜或允许旋转。启发式算法未找到方案，不代表数学上绝对装不下。")
    else:
        # 摆放坐标完成后，独立生成安装顺序；此步骤不重新计算坐标。
        for plan in container_plans:
            plan["loading_order"] = generate_loading_order(
                plan["placements"], overhang_cm=overhang_cm
            )

        # 保存结果，确保动画按钮触发 Streamlit rerun 时不会丢失计算方案。
        st.session_state[RESULT_STATE_KEY] = {
            "container_plans": container_plans,
            "container": tuple(container),
            "container_name": container_name,
            "total_sets": total_sets,
            "total_items": total_items,
            "search_iterations": search_iterations,
            "overhang_cm": overhang_cm,
            "search_attempts": progress_info["current"],
            "container_volume": container_volume,
            "selected_volume": selected_volume,
        }

# 结果渲染必须位于计算按钮之外：动画每次点击都会触发页面 rerun。
saved_result = st.session_state.get(RESULT_STATE_KEY)
if saved_result:
    container_plans = saved_result["container_plans"]
    saved_container = saved_result["container"]
    saved_container_name = saved_result["container_name"]
    saved_total_sets = saved_result["total_sets"]
    saved_total_items = saved_result["total_items"]
    saved_search_iterations = saved_result["search_iterations"]

    volume_columns = st.columns(2)
    volume_columns[0].metric("单个货柜内部体积", f"{saved_result['container_volume']:,.0f} cm³")
    volume_columns[1].metric("全部沙发包装总体积", f"{saved_result['selected_volume']:,.0f} cm³")

    total_containers = len(container_plans)
    utilizations = [plan["summary"]["volume_utilization"] for plan in container_plans]
    average_utilization = sum(utilizations) / len(utilizations) if utilizations else 0
    lowest_utilization = min(utilizations) if utilizations else 0
    st.success(
        f"计算完成：共 {saved_total_sets} 套、{saved_total_items} 件沙发，"
        f"估算需要 {total_containers} 个 {saved_container_name} 货柜。"
    )
    result_columns = st.columns(4)
    result_columns[0].metric("所需货柜总数", total_containers)
    result_columns[1].metric("实际搜索次数", saved_result.get("search_attempts", saved_search_iterations))
    result_columns[2].metric("最低单柜利用率", f"{lowest_utilization:.1%}")
    result_columns[3].metric("平均单柜利用率", f"{average_utilization:.1%}")
    st.caption(
        f"当前展示的是多轮搜索找到的较优方案：优先减少货柜数量；柜数相同时，优先降低 D3、D2 等高优先级产品的物理层级。"
        f"底面四边最大悬挑距离：{saved_result.get('overhang_cm', 0):g} cm。不保证数学意义上的全局最优。"
    )
    st.info("装载规则：摆放程序先确定所有沙发坐标；安装顺序程序再按排安排，先完成第一排，同一排按 X 位置从里向外，同一位置按底层到上层。层数和排数由实际摆放结果决定。")

    for plan in container_plans:
        index = plan["container_index"]
        placements = plan["placements"]
        summary = plan["summary"]
        with st.expander(
            f"货柜 {index} · {summary['item_count']} 件 · 体积利用率 {summary['volume_utilization']:.1%}",
            expanded=(index == 1),
        ):
            render_loading_results(placements, plan["loading_order"], saved_container, container_index=index)

st.divider()
st.caption(
    "当前按包装长方体计算几何支撑，底面四边可按设定距离悬挑；悬挑参数不代表包装结构已通过承重或稳定性验证。安装顺序是基于排、位置和层高的简化规则，"
    "暂未模拟实际门洞尺寸、叉车/人工搬运轨迹、重量承重、叠放强度、绑扎及安全间隙。"
    "多柜数量由启发式算法估算，不保证货柜数量绝对最少；实际装柜前请使用真实包装尺寸并复核。"
)
