import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from itertools import permutations

st.set_page_config(page_title="Sofa Container Loading Optimizer", layout="wide")
st.title("🛋️ Sofa Container Loading Optimizer")
st.caption("标准 1+2+3 沙发套装 · 三维长方体近似装箱 · V1.0")

# 参考内部尺寸，单位 cm；实际装柜前请核对箱体和门洞实测尺寸
CONTAINERS = {
    "20GP": (590, 235, 239),
    "40GP": (1203, 235, 239),
    "40HQ": (1203, 235, 269),
}

def get_orientations(dims, allow_rotate):
    return sorted(set(permutations(dims)), key=lambda d: (d[2], d[0] * d[1]), reverse=True) if allow_rotate else [dims]

def intersects(a, b):
    return not (
        a[0] + a[3] <= b[0] or b[0] + b[3] <= a[0] or
        a[1] + a[4] <= b[1] or b[1] + b[4] <= a[1] or
        a[2] + a[5] <= b[2] or b[2] + b[5] <= a[2]
    )

def pack_items(items, container, allow_rotate=True):
    """启发式极点装箱。返回可行摆放，不保证全局最优。"""
    L, W, H = container
    placed = []
    points = [(0, 0, 0)]

    for name, dims in items:
        best = None
        for x, y, z in sorted(set(points), key=lambda p: (p[2], p[1], p[0])):
            for dx, dy, dz in get_orientations(dims, allow_rotate):
                candidate = (x, y, z, dx, dy, dz)
                if x + dx > L or y + dy > W or z + dz > H:
                    continue
                if any(intersects(candidate, item["box"]) for item in placed):
                    continue
                score = (z, y, x, -(dx * dy), dz)
                if best is None or score < best[0]:
                    best = (score, candidate)
        if best is None:
            return None

        box = best[1]
        placed.append({"name": name, "box": box})
        x, y, z, dx, dy, dz = box
        for point in ((x + dx, y, z), (x, y + dy, z), (x, y, z + dz)):
            if point[0] <= L and point[1] <= W and point[2] <= H:
                points.append(point)
        points = [
            p for p in set(points)
            if not any(
                b["box"][0] <= p[0] < b["box"][0] + b["box"][3] and
                b["box"][1] <= p[1] < b["box"][1] + b["box"][4] and
                b["box"][2] <= p[2] < b["box"][2] + b["box"][5]
                for b in placed
            )
        ]
    return placed

def optimize(sofas, container, allow_rotate, max_sets):
    orderings = [
        sorted(sofas, key=lambda a: a[1][0] * a[1][1] * a[1][2], reverse=True),
        sorted(sofas, key=lambda a: max(a[1]), reverse=True),
        sorted(sofas, key=lambda a: a[1][2], reverse=True),
        sorted(sofas, key=lambda a: min(a[1]), reverse=True),
    ]
    for count in range(max_sets, 0, -1):
        for order in orderings:
            result = pack_items(order * count, container, allow_rotate)
            if result is not None:
                return count, result
    return 0, []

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
    max_sets = st.slider("最大搜索套数", 1, 100, 30)
    st.caption("货柜尺寸为参考值，需按实际箱体、门洞及装卸条件复核。")

st.subheader("标准沙发包装尺寸")
st.write("每套固定包含 1 件单人位、1 件双人位、1 件三人位。请填写包装后的外尺寸，单位 cm。")
defaults = [("单人位", 100, 90, 85), ("双人位", 160, 90, 85), ("三人位", 210, 90, 85)]
sofas = []
columns = st.columns(3)
for i, (name, dl, dw, dh) in enumerate(defaults):
    with columns[i]:
        st.markdown(f"**{name}沙发**")
        length = st.number_input(f"{name}长度 (cm)", min_value=1, value=dl, key=f"length_{i}")
        width = st.number_input(f"{name}宽度 (cm)", min_value=1, value=dw, key=f"width_{i}")
        height = st.number_input(f"{name}高度 (cm)", min_value=1, value=dh, key=f"height_{i}")
        sofas.append((name, (int(length), int(width), int(height))))

if st.button("开始优化装柜", type="primary"):
    container_volume = container[0] * container[1] * container[2]
    set_volume = sum(d[0] * d[1] * d[2] for _, d in sofas)
    volume_bound = container_volume // set_volume
    search_count = min(max_sets, max(1, int(volume_bound) + 2))

    with st.spinner("正在搜索摆放方案…"):
        set_count, placements = optimize(sofas, container, allow_rotate, search_count)

    used_volume = sum(p["box"][3] * p["box"][4] * p["box"][5] for p in placements)
    c1, c2, c3 = st.columns(3)
    c1.metric("找到的完整套数", set_count)
    c2.metric("沙发件数", len(placements))
    c3.metric("包装体积利用率", f"{used_volume / container_volume:.1%}")

    if set_count == 0:
        st.warning("当前算法没有找到可行摆放方案。请检查尺寸、旋转限制或货柜选择。")
    else:
        st.success(f"找到 {set_count} 套完整 1+2+3 沙发的可行方案。此结果是启发式算法找到的方案，不代表数学全局最优。")
        rows = []
        for p in placements:
            x, y, z, dx, dy, dz = p["box"]
            rows.append({"产品": p["name"], "X位置": x, "Y位置": y, "Z位置": z,
                         "摆放长度": dx, "摆放宽度": dy, "摆放高度": dz})
        df = pd.DataFrame(rows)
        st.subheader("装柜位置明细")
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("下载 CSV 装柜明细", df.to_csv(index=False).encode("utf-8-sig"),
                           "sofa_loading_plan.csv", "text/csv")

        fig = go.Figure()
        colors = {"单人位": "#4C78A8", "双人位": "#F58518", "三人位": "#54A24B"}
        for p in placements:
            x, y, z, dx, dy, dz = p["box"]
            vertices = [
                (x,y,z), (x+dx,y,z), (x+dx,y+dy,z), (x,y+dy,z),
                (x,y,z+dz), (x+dx,y,z+dz), (x+dx,y+dy,z+dz), (x,y+dy,z+dz)
            ]
            vx, vy, vz = zip(*vertices)
            fig.add_trace(go.Mesh3d(
                x=vx, y=vy, z=vz,
                i=[0,0,0,1,1,2,2,3,4,4,5,6],
                j=[1,2,3,2,5,3,6,7,5,7,6,7],
                k=[2,3,1,5,4,6,7,4,7,6,7,5],
                color=colors[p["name"]], opacity=0.62, name=p["name"],
                hovertext=f"{p['name']} {dx}×{dy}×{dz} cm", hoverinfo="text"
            ))
        fig.update_layout(
            title="三维装柜示意图",
            scene=dict(xaxis_title="长度 X (cm)", yaxis_title="宽度 Y (cm)",
                       zaxis_title="高度 Z (cm)", aspectmode="data"),
            height=680
        )
        st.plotly_chart(fig, use_container_width=True)
else:
    st.info("请确认三种沙发的包装尺寸，然后点击“开始优化装柜”。")
