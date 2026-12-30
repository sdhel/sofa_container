"""装柜结果展示模块：位置表、Plotly 3D 图、安装顺序表和逐件装柜动画。"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


COLORS = {"D1": "#4C78A8", "D2": "#F58518", "D3": "#54A24B"}


def build_placement_dataframe(placements, loading_order=None):
    order_lookup = {item['label']: index for index, item in enumerate(loading_order or [], start=1)}
    rows = []
    for item in placements:
        x, y, z, dx, dy, dz = item["box"]
        rows.append({
            "安装顺序": order_lookup.get(item["label"], ""),
            "产品": item["label"],
            "排 X": item.get("row_index", ""),
            "列 Y": item.get("column_index", ""),
            "层 Z": item.get("layer_index", ""),
            "X位置(cm)": round(x, 1),
            "Y位置(cm)": round(y, 1),
            "Z位置(cm)": round(z, 1),
            "摆放长度(cm)": round(dx, 1),
            "摆放宽度(cm)": round(dy, 1),
            "摆放高度(cm)": round(dz, 1),
        })
    return pd.DataFrame(rows)



def build_placement_csv(placements, loading_order=None):
    """将位置明细导出为带 UTF-8 BOM 的 CSV 字节。"""
    return build_placement_dataframe(placements, loading_order).to_csv(index=False).encode("utf-8-sig")


def build_loading_order_dataframe(loading_order):
    """严格按传入的 loading_order 顺序生成独立安装顺序表。"""
    columns = [
        "安装顺序", "产品", "排 X", "列 Y", "层 Z",
        "X位置(cm)", "Y位置(cm)", "Z位置(cm)",
        "摆放长度(cm)", "摆放宽度(cm)", "摆放高度(cm)",
    ]
    rows = []
    for order_number, item in enumerate(loading_order, start=1):
        x, y, z, dx, dy, dz = item["box"]
        rows.append({
            "安装顺序": order_number,
            "产品": item["label"],
            "排 X": item.get("row_index", ""),
            "列 Y": item.get("column_index", ""),
            "层 Z": item.get("layer_index", ""),
            "X位置(cm)": round(x, 1),
            "Y位置(cm)": round(y, 1),
            "Z位置(cm)": round(z, 1),
            "摆放长度(cm)": round(dx, 1),
            "摆放宽度(cm)": round(dy, 1),
            "摆放高度(cm)": round(dz, 1),
        })
    return pd.DataFrame(rows, columns=columns)


def build_loading_order_csv(loading_order):
    """将安装顺序导出为带 UTF-8 BOM 的 CSV 字节，保持原始顺序。"""
    return build_loading_order_dataframe(loading_order).to_csv(index=False).encode("utf-8-sig")


def filter_placements_by_layer(placements, layer=None):
    """按实际支撑层级筛选三维图数据；layer=None 表示显示全部。"""
    if layer is None:
        return list(placements)
    return [item for item in placements if item.get("layer_index") == layer]


def build_3d_figure(placements, container, title="三维装柜示意图", loading_order=None):
    """绘制摆放结果，并按 loading_order 在每件产品顶部标注安装顺序编号。"""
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
            hovertext=f"{item['label']} · 排X{item.get('row_index', '?')} 列Y{item.get('column_index', '?')} 层Z{item.get('layer_index', '?')} · {dx:g}×{dy:g}×{dz:g} cm",
            hoverinfo="text",
        ))

    order_lookup = {item["label"]: number for number, item in enumerate(loading_order or [], start=1)}
    numbered_items = [item for item in placements if item["label"] in order_lookup]
    if numbered_items:
        fig.add_trace(go.Scatter3d(
            x=[item["box"][0] + item["box"][3] / 2 for item in numbered_items],
            y=[item["box"][1] + item["box"][4] / 2 for item in numbered_items],
            z=[item["box"][2] + item["box"][5] for item in numbered_items],
            mode="markers+text",
            text=[str(order_lookup[item["label"]]) for item in numbered_items],
            textposition="middle center",
            textfont=dict(size=13, color="#202020"),
            marker=dict(size=10, color="white", line=dict(color="#202020", width=2)),
            name="安装顺序编号",
            customdata=[[item["label"]] for item in numbered_items],
            hovertemplate="安装顺序 %{text}<br>%{customdata[0]}<extra></extra>",
        ))

    length, width, height = container
    door_y = [0, width, width, 0, 0]
    door_z = [0, 0, height, height, 0]
    fig.add_trace(go.Scatter3d(
        x=[length] * 5,
        y=door_y,
        z=door_z,
        mode="lines",
        line=dict(color="#E45756", width=7),
        name="货柜门口（X终点）",
        hoverinfo="name",
    ))
    fig.update_layout(
        title=title,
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


def render_loading_animation(loading_order, container, container_index=None):
    """每次点击按钮显示下一件已计算好的包装件，不改变其坐标。"""
    total = len(loading_order)
    container_suffix = str(container_index) if container_index is not None else "single"
    state_key = f"loading_animation_progress_{container_suffix}"
    progress = min(int(st.session_state.get(state_key, 0)), total)
    st.session_state[state_key] = progress

    st.subheader("逐件装柜动画")
    st.caption("动画按支撑依赖安排：先安装支撑平台，再安装上层；在可安装产品中按 X 排、实际支撑层级、Y 列排序。")
    button_col, reset_col = st.columns(2)
    with button_col:
        if st.button(
            "装入下一件",
            key=f"loading_animation_next_{container_suffix}",
            disabled=(progress >= total),
            type="primary",
        ):
            progress = min(progress + 1, total)
            st.session_state[state_key] = progress
    with reset_col:
        if st.button("重新开始动画", key=f"loading_animation_reset_{container_suffix}"):
            progress = 0
            st.session_state[state_key] = 0

    st.progress(progress / total if total else 0.0)
    st.write(f"已装入 **{progress} / {total}** 件")
    if total and progress == total:
        st.success("本柜装柜动画已完成。")
    elif total == 0:
        st.info("本柜没有需要装入的产品。")

    visible_placements = loading_order[:progress]
    title = f"装柜进度：{progress}/{total} 件"
    st.plotly_chart(
        build_3d_figure(visible_placements, container, title=title, loading_order=loading_order),
        use_container_width=True,
        key=f"loading_animation_3d_{container_suffix}",
    )


def render_loading_results(placements, loading_order, container, container_index=None):
    """在 Streamlit 中展示一个货柜的装载结果。"""
    dataframe = build_placement_dataframe(placements, loading_order)
    title = f"货柜 {container_index} · 装柜位置明细" if container_index is not None else "装柜位置明细"
    st.subheader(title)
    st.caption("层 Z 表示实际支撑层级：地板上的沙发为第 1 层，上层沙发按必要支撑件中的最高层级加 1；不是按 Z 坐标高度分档。")
    st.dataframe(dataframe, use_container_width=True, hide_index=True)
    container_suffix = f"_{container_index}" if container_index is not None else ""
    st.download_button(
        "下载位置明细 CSV",
        data=build_placement_csv(placements, loading_order),
        file_name=f"container{container_suffix}_placement_details.csv" if container_index is not None else "placement_details.csv",
        mime="text/csv",
        key=f"download_placements{container_suffix}",
    )
    st.subheader(f"货柜 {container_index} · 三维装柜图" if container_index is not None else "三维装柜图")
    layer_state_key = f"loading_3d_layer_{container_index}" if container_index is not None else "loading_3d_layer"
    selected_layer = st.session_state.get(layer_state_key)
    st.caption("选择物理支撑层级查看；层号按实际支撑关系计算。")
    layer_buttons = st.columns(4)
    layer_options = [("全部", None), ("1层", 1), ("2层", 2), ("3层", 3)]
    for column, (button_label, layer_value) in zip(layer_buttons, layer_options):
        with column:
            if st.button(
                button_label,
                key=f"{layer_state_key}_button_{'all' if layer_value is None else layer_value}",
                type="primary" if selected_layer == layer_value else "secondary",
                use_container_width=True,
            ):
                selected_layer = layer_value
                st.session_state[layer_state_key] = layer_value

    visible_placements = filter_placements_by_layer(placements, selected_layer)
    view_title = "三维装柜图" if selected_layer is None else f"三维装柜图 · 仅显示第 {selected_layer} 层"
    st.plotly_chart(
        build_3d_figure(visible_placements, container, title=view_title, loading_order=loading_order),
        use_container_width=True,
        key=f"loading_3d_{container_index}" if container_index is not None else "loading_3d",
    )

    st.subheader(f"货柜 {container_index} · 安装顺序表" if container_index is not None else "安装顺序表")
    st.caption("层 Z 按实际支撑关系计算；多件共同支撑时，取必要支撑件中最高层级再加 1。")
    loading_order_dataframe = build_loading_order_dataframe(loading_order)
    st.dataframe(loading_order_dataframe, use_container_width=True, hide_index=True)
    st.download_button(
        "下载安装顺序 CSV",
        data=build_loading_order_csv(loading_order),
        file_name=f"container{container_suffix}_loading_order.csv" if container_index is not None else "loading_order.csv",
        mime="text/csv",
        key=f"download_loading_order{container_suffix}",
    )

    render_loading_animation(loading_order, container, container_index)
