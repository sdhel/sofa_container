"""装柜结果展示模块：表格、CSV 和 Plotly 3D 图。"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


COLORS = {"D1": "#4C78A8", "D2": "#F58518", "D3": "#54A24B"}


def build_placement_dataframe(placements):
    rows = []
    for item in placements:
        x, y, z, dx, dy, dz = item["box"]
        rows.append({
            "产品": item["label"],
            "X位置(cm)": round(x, 1),
            "Y位置(cm)": round(y, 1),
            "Z位置(cm)": round(z, 1),
            "摆放长度(cm)": round(dx, 1),
            "摆放宽度(cm)": round(dy, 1),
            "摆放高度(cm)": round(dz, 1),
        })
    return pd.DataFrame(rows)


def build_3d_figure(placements, container):
    fig = go.Figure()
    for item in placements:
        x, y, z, dx, dy, dz = item["box"]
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
            color=COLORS.get(item["sku"], "#888888"),
            opacity=0.68,
            name=item["label"],
            hovertext=f"{item['label']} · {dx:g}×{dy:g}×{dz:g} cm",
            hoverinfo="text",
        ))

    length, width, height = container
    fig.update_layout(
        title="三维装柜示意图",
        scene=dict(
            xaxis=dict(title="货柜长度 X (cm)", range=[0, length]),
            yaxis=dict(title="货柜宽度 Y (cm)", range=[0, width]),
            zaxis=dict(title="货柜高度 Z (cm)", range=[0, height]),
            aspectmode="data",
        ),
        height=700,
        legend_title="沙发型号",
    )
    return fig


def render_loading_results(placements, container, container_index=None):
    """在 Streamlit 中展示一个货柜的装载结果。"""
    dataframe = build_placement_dataframe(placements)
    title = f"货柜 {container_index} · 装柜位置明细" if container_index is not None else "装柜位置明细"
    st.subheader(title)
    st.dataframe(dataframe, use_container_width=True, hide_index=True)
    suffix = f"_{container_index}" if container_index is not None else ""
    st.download_button(
        "下载本柜 CSV 装柜明细",
        dataframe.to_csv(index=False).encode("utf-8-sig"),
        f"sofa_loading_plan{suffix}.csv",
        "text/csv",
        key=f"download_loading_plan{suffix}",
    )
    st.subheader(f"货柜 {container_index} · 三维装柜图" if container_index is not None else "三维装柜图")
    st.plotly_chart(
        build_3d_figure(placements, container),
        use_container_width=True,
        key=f"loading_3d_{container_index}" if container_index is not None else "loading_3d",
    )
