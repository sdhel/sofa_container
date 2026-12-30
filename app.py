import json
from itertools import permutations
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Sofa Container Loading Optimizer", layout="wide")
st.title("🛋️ Sofa Container Loading Optimizer")
st.caption("D1 / D2 / D3 按需选数量 · JSON 尺寸配置 · 三维装柜示意")

CONFIG_PATH = Path(__file__).with_name("sofa_dimensions.json")
CONTAINERS = {
    "20GP": (590, 235, 239),
    "40GP": (1203, 235, 239),
    "40HQ": (1203, 235, 269),
}


def load_sofa_config():
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)
    sofas = data.get("sofas", {})
    for code in ("D1", "D2", "D3"):
        item = sofas[code]
        dims = item["dimensions_cm"]
        if len(dims) != 3 or any(float(v) <= 0 for v in dims):
            raise ValueError(f"{code} 尺寸必须是三个大于 0 的数字")
    return data


def get_orientations(dims, allow_rotate):
    if not allow_rotate:
        return [dims]
    return sorted(set(permutations(dims)), key=lambda d: (d[2], d[0] * d[1]), reverse=True)


def intersects(a, b):
    return not (
        a[0] + a[3] <= b[0] or b[0] + b[3] <= a[0]
        or a[1] + a[4] <= b[1] or b[1] + b[4] <= a[1]
        or a[2] + a[5] <= b[2] or b[2] + b[5] <= a[2]
    )


def pack_items(items, container, allow_rotate=True):
    """启发式三维长方体装箱；返回可行摆放，不保证全局最优。"""
    L, W, H = container
    placed = []
    points = [(0, 0, 0)]

    for item in items:
        name, dims, serial = item
        best = None
        for x, y, z in sorted(set(points), key=lambda p: (p[2], p[1], p[0])):
            for dx, dy, dz in get_orientations(dims, allow_rotate):
                candidate = (x, y, z, dx, dy, dz)
                if x + dx > L or y + dy > W or z + dz > H:
                    continue
                if any(intersects(candidate, p["box"]) for p in placed):
                    continue
                score = (z, y, x, -(dx * dy), dz)
                if best is None or score < best[0]:
                    best = (score, candidate)
        if best is None:
            return None

        box = best[1]
        placed.append({"name": name, "serial": serial, "box": box})
        x, y, z, dx, dy, dz = box
        for point in ((x + dx, y, z), (x, y + dy, z), (x, y, z + dz)):
            if point[0] <= L and point[1] <= W and point[2] <= H:
                points.append(point)
        points = [
            p for p in set(points)
            if not any(
                b["box"][0] <= p[0] < b["box"][0] + b["box"][3]
                and b["box"][1] <= p[1] < b["box"][1] + b["box"][4]
                and b["box"][2] <= p[2] < b["box"][2] + b["box"][5]
                for b in placed
            )
        ]
    return placed


def build_orders(items):
    return [
        sorted(items, key=lambda a: a[1][0] * a[1][1] * a[1][2], reverse=True),
        sorted(items, key=lambda a: max(a[1]), reverse=True),
        sorted(items, key=lambda a: a[1][2], reverse=True),
        sorted(items, key=lambda a: min(a[1]), reverse=True),
        sorted(items, key=lambda a: a[1][0], reverse=True),
        sorted(items, key=lambda a: a[1][1], reverse=True),
    ]


def find_loading_plan(items, container, allow_rotate):
    for order in build_orders(items):
        result = pack_items(order, container, allow_rotate)
        if result is not None:
            return result
    return None


try:
    config = load_sofa_config()
except Exception as exc:
    st.error(f"读取 sofa_dimensions.json 失败：{exc}")
    st.stop()

with st.sidebar:
    st.header("货柜设置")
    container_name = st.selectbox("货柜型号", list(CONTAINERS), index=2)
    default_dims = CONTAINERS[container_name]
    use_custom = st.checkbox("自定义货柜内部尺寸")
    if use_custom:
        container = (
            int(st.number_input("内部长度 (cm)", 100, 2000, default_dims[0])),
            int(st.number_input("内部宽度 (cm)", 100, 500, default_dims[1])),
            int(st.number_input("内部高度 (cm)", 100, 500, default_dims[2])),
        )
    else:
        container = default_dims
    allow_rotate = st.checkbox("允许包装件六面旋转", value=True)
    st.caption("货柜尺寸为参考值，装柜前请核对实际箱体和门洞尺寸。")

st.subheader("沙发型号与包装尺寸")
st.caption("尺寸从 sofa_dimensions.json 读取，单位 cm。修改实际尺寸时，编辑该 JSON 文件后重新运行页面。")

sofa_rows = []
cols = st.columns(3)
for idx, code in enumerate(("D1", "D2", "D3")):
    sofa = config["sofas"][code]
    dims = tuple(int(round(float(v))) for v in sofa["dimensions_cm"])
    with cols[idx]:
        st.markdown(f"**{code} · {sofa['name']}**")
        st.write(f"长 × 宽 × 高：{dims[0]} × {dims[1]} × {dims[2]} cm")
        qty = st.number_input(f"{code} 数量", min_value=0, max_value=100, value=0, step=1, key=f"qty_{code}")
        sofa_rows.append((code, sofa["name"], dims, int(qty)))

selected_items = []
for code, name, dims, qty in sofa_rows:
    for n in range(1, qty + 1):
        selected_items.append((f"{code} {name} #{n}", dims, n))

total_qty = len(selected_items)
st.metric("本次选择沙发总件数", total_qty)

if st.button("计算装柜方案", type="primary", disabled=(total_qty == 0)):
    container_volume = container[0] * container[1] * container[2]
    item_volume = sum(d[0] * d[1] * d[2] for _, d, _ in selected_items)
    c1, c2 = st.columns(2)
    c1.metric("货柜内部体积", f"{container_volume:,} cm³")
    c2.metric("所选沙发总体积", f"{item_volume:,} cm³")

    with st.spinner("正在计算三维摆放位置…"):
        placements = find_loading_plan(selected_items, container, allow_rotate)

    if placements is None:
        st.error("当前算法未能将所选数量全部装入该货柜。可尝试更大货柜、减少数量或调整旋转设置。")
        st.info("这是启发式装箱算法，未找到方案不代表数学上绝对装不下。")
    else:
        used_volume = sum(p["box"][3] * p["box"][4] * p["box"][5] for p in placements)
        a, b = st.columns(2)
        a.metric("成功安排件数", len(placements))
        b.metric("包装体积利用率", f"{used_volume / container_volume:.1%}")
        st.success(f"已为 {len(placements)} 件沙发生成一份可行装柜方案。算法不保证全局最优。")

        rows = []
        for p in placements:
            x, y, z, dx, dy, dz = p["box"]
            rows.append({
                "产品": p["name"], "X位置(cm)": x, "Y位置(cm)": y, "Z位置(cm)": z,
                "摆放长度(cm)": dx, "摆放宽度(cm)": dy, "摆放高度(cm)": dz,
            })
        df = pd.DataFrame(rows)
        st.subheader("装柜位置明细")
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            "下载 CSV 装柜明细", df.to_csv(index=False).encode("utf-8-sig"),
            "sofa_loading_plan.csv", "text/csv"
        )

        fig = go.Figure()
        colors = {"D1": "#4C78A8", "D2": "#F58518", "D3": "#54A24B"}
        for p in placements:
            x, y, z, dx, dy, dz = p["box"]
            vertices = [
                (x, y, z), (x + dx, y, z), (x + dx, y + dy, z), (x, y + dy, z),
                (x, y, z + dz), (x + dx, y, z + dz),
                (x + dx, y + dy, z + dz), (x, y + dy, z + dz),
            ]
            vx, vy, vz = zip(*vertices)
            fig.add_trace(go.Mesh3d(
                x=vx, y=vy, z=vz,
                i=[0, 0, 4, 4, 0, 0, 1, 1, 2, 2, 3, 3],
                j=[1, 2, 5, 6, 1, 5, 2, 6, 3, 7, 0, 4],
                k=[2, 3, 6, 7, 5, 4, 6, 5, 7, 6, 4, 7],
                color=colors[p["name"].split()[0]], opacity=0.62,
                name=p["name"], hovertext=f"{p['name']} · {dx}×{dy}×{dz} cm",
                hoverinfo="text",
            ))
        fig.update_layout(
            title="三维装柜示意图",
            scene=dict(
                xaxis_title="货柜长度 X (cm)", yaxis_title="货柜宽度 Y (cm)",
                zaxis_title="货柜高度 Z (cm)", aspectmode="data",
            ),
            height=700,
        )
        st.plotly_chart(fig, use_container_width=True)
else:
    st.info("请分别选择 D1、D2、D3 的数量，再点击“计算装柜方案”。")

st.divider()
st.caption("模型假设：每件沙发按包装后的长方体计算；暂未考虑重量、承重、堆叠强度、门洞、装卸顺序、绑扎及安全间隙。实际装柜前请复核。")
