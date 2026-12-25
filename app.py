# -*- coding: utf-8 -*-
"""Python 数据分析小助手 —— Streamlit 版

功能：
- 导入 CSV / Excel（或使用内置示例数据）
- 数据概览：形状、字段类型、缺失值、重复行
- 数据清洗：缺失值处理、去重、重置索引、类型转换
- 分组聚合：按任意维度分组统计
- 可视化：柱状图 / 折线图 / 饼图 / 散点图 / 直方图（Plotly 交互图）
- 导出处理后的 CSV / Excel
"""
from __future__ import annotations

import io
import os

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Python 数据分析小助手", page_icon="📊", layout="wide")

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "sample_orders.csv")

# ---------------------------------------------------------------- 初始化
if "df" not in st.session_state:
    st.session_state.df = None
if "source" not in st.session_state:
    st.session_state.source = ""


def _numeric_cols(df: pd.DataFrame) -> list[str]:
    return [str(c) for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]


def _object_cols(df: pd.DataFrame) -> list[str]:
    out = []
    for c in df.columns:
        s = df[c]
        if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_datetime64_any_dtype(s):
            continue
        if s.nunique(dropna=True) <= 50:
            out.append(str(c))
    return out


def load_csv_bytes(data: bytes) -> pd.DataFrame:
    last_err = None
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk"):
        try:
            return pd.read_csv(io.BytesIO(data), encoding=enc)
        except Exception as e:  # noqa: BLE001
            last_err = e
    raise last_err


# ---------------------------------------------------------------- 侧边栏：数据来源
with st.sidebar:
    st.header("📂 数据来源")
    uploaded = st.file_uploader("上传 CSV / Excel 文件", type=["csv", "xlsx", "xls"])
    if st.button("加载内置示例数据", use_container_width=True):
        st.session_state.df = pd.read_csv(SAMPLE, encoding="utf-8-sig")
        st.session_state.source = "示例数据 sample_orders.csv"
        st.rerun()

    if uploaded is not None:
        raw = uploaded.getvalue()
        sheet = None
        if not uploaded.name.lower().endswith(".csv"):
            try:
                xls = pd.ExcelFile(io.BytesIO(raw))
                sheet = st.selectbox("选择工作表", xls.sheet_names) if len(xls.sheet_names) > 1 else xls.sheet_names[0]
            except Exception as e:  # noqa: BLE001
                st.error(f"读取 Excel 失败：{e}")
                sheet = None
        source_key = f"{uploaded.name}::{len(raw)}::{sheet or ''}"
        if st.session_state.source != source_key and sheet is not None or (
            uploaded.name.lower().endswith(".csv") and st.session_state.source != source_key
        ):
            try:
                if uploaded.name.lower().endswith(".csv"):
                    df = load_csv_bytes(raw)
                else:
                    df = pd.ExcelFile(io.BytesIO(raw)).parse(sheet)
                st.session_state.df = df
                st.session_state.source = source_key
                st.rerun()
            except Exception as e:  # noqa: BLE001
                st.error(f"读取文件失败：{e}")

    if st.session_state.df is not None:
        st.success(f"已加载：{st.session_state.source}")
        st.caption("提示：每次操作后页面顶部数据会同步更新。")
    else:
        st.info("请上传文件，或点击上方按钮加载示例数据。")

# ---------------------------------------------------------------- 主区域
st.title("📊 Python 数据分析小助手")
st.caption("上传 CSV / Excel，完成数据概览、清洗、分组聚合、可视化与导出。")

df: pd.DataFrame | None = st.session_state.df
if df is None:
    st.markdown("### 👋 开始使用")
    st.markdown(
        "- 左侧**上传 CSV / Excel**，或点击**加载内置示例数据**\n"
        "- 然后依次使用：**数据概览 → 数据清洗 → 分组聚合 → 可视化 → 导出**"
    )
    st.info("这是一个完全用 Python + Pandas + Streamlit 实现的数据分析 Web 应用，可直接部署到 Streamlit Community Cloud。")
    st.stop()

# 顶部指标
nums = _numeric_cols(df)
objs = _object_cols(df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("行数", f"{len(df):,}")
c2.metric("列数", f"{df.shape[1]}")
c3.metric("缺失单元格", f"{int(df.isna().sum().sum()):,}")
c4.metric("重复行", f"{int(df.duplicated().sum()):,}")

tab_overview, tab_clean, tab_group, tab_chart, tab_export = st.tabs(
    ["数据概览", "数据清洗", "分组聚合", "可视化", "导出"]
)

# ---------------------------------------------------------------- 概览
with tab_overview:
    st.subheader("字段信息")
    info = pd.DataFrame({
        "字段": [str(c) for c in df.columns],
        "类型": [str(t) for t in df.dtypes],
        "非空数": [int(df[c].notna().sum()) for c in df.columns],
        "缺失数": [int(df[c].isna().sum()) for c in df.columns],
        "缺失率": [f"{df[c].isna().mean():.1%}" for c in df.columns],
        "唯一值": [int(df[c].nunique(dropna=True)) for c in df.columns],
    })
    st.dataframe(info, use_container_width=True, hide_index=True)
    st.subheader("数据预览（前 20 行）")
    st.dataframe(df.head(20), use_container_width=True)
    if nums:
        st.subheader("数值列描述统计")
        st.dataframe(df[nums].describe().T.round(2), use_container_width=True)

# ---------------------------------------------------------------- 清洗
with tab_clean:
    st.subheader("缺失值")
    miss = df.isna().sum()
    miss_df = pd.DataFrame({"字段": miss.index, "缺失数": miss.values,
                            "缺失率": [f"{v:.1%}" for v in (miss / max(1, len(df)))]})
    miss_df = miss_df[miss_df["缺失数"] > 0]
    if miss_df.empty:
        st.success("当前数据没有缺失值 ✅")
    else:
        st.dataframe(miss_df, use_container_width=True, hide_index=True)

    st.markdown("#### 处理缺失值")
    strategy = st.selectbox(
        "选择处理方式",
        ["删除含缺失值的行", "删除含缺失值的列", "数值列用中位数填充",
         "数值列用均值填充", "类别列用众数填充"],
    )
    if st.button("应用缺失值处理", use_container_width=True):
        before = len(df)
        if strategy == "删除含缺失值的行":
            new_df = df.dropna()
        elif strategy == "删除含缺失值的列":
            new_df = df.dropna(axis=1)
        elif strategy == "数值列用中位数填充":
            new_df = df.copy()
            for c in _numeric_cols(new_df):
                if new_df[c].isna().any():
                    new_df[c] = new_df[c].fillna(new_df[c].median())
        elif strategy == "数值列用均值填充":
            new_df = df.copy()
            for c in _numeric_cols(new_df):
                if new_df[c].isna().any():
                    new_df[c] = new_df[c].fillna(new_df[c].mean())
        else:  # 类别列用众数填充
            new_df = df.copy()
            for c in _object_cols(new_df):
                if new_df[c].isna().any():
                    mode = new_df[c].mode(dropna=True)
                    if not mode.empty:
                        new_df[c] = new_df[c].fillna(mode.iloc[0])
        st.session_state.df = new_df.reset_index(drop=True)
        st.success(f"处理完成：{before:,} 行 → {len(new_df):,} 行")
        st.rerun()

    st.markdown("#### 去重与索引")
    d1, d2, d3 = st.columns(3)
    if d1.button("删除重复行", use_container_width=True):
        before = len(df)
        st.session_state.df = df.drop_duplicates().reset_index(drop=True)
        st.success(f"删除 {before - len(st.session_state.df)} 行重复记录")
        st.rerun()
    if d2.button("重置索引", use_container_width=True):
        st.session_state.df = df.reset_index(drop=True)
        st.success("索引已重置")
        st.rerun()
    if d3.button("恢复原始状态", use_container_width=True):
        st.session_state.df = None
        st.session_state.source = ""
        st.rerun()

    if objs:
        st.markdown("#### 剔除前后空格")
        col = st.selectbox("选择文本列", objs, key="strip_col")
        if st.button("去除该列首尾空格", use_container_width=True):
            new_df = df.copy()
            new_df[col] = new_df[col].astype("string").str.strip()
            st.session_state.df = new_df
            st.success(f"已清洗列「{col}」")
            st.rerun()

# ---------------------------------------------------------------- 分组聚合
with tab_group:
    st.subheader("按维度汇总")
    if not objs:
        st.warning("当前数据没有可用的分组维度（类别列）。")
    else:
        g1, g2, g3 = st.columns([2, 2, 2])
        group_col = g1.selectbox("分组列", objs)
        value_col = g2.selectbox("数值列", nums) if nums else None
        agg_label = g3.selectbox("聚合方式", ["求和", "平均值", "计数", "最大值", "最小值"])
        agg_map = {"求和": "sum", "平均值": "mean", "计数": "count", "最大值": "max", "最小值": "min"}
        if st.button("开始汇总", use_container_width=True):
            if value_col:
                result = df.groupby(group_col)[value_col].agg(agg_map[agg_label]).reset_index()
                result = result.rename(columns={value_col: f"{value_col}_{agg_label}"})
            else:
                result = df.groupby(group_col).size().reset_index(name="行数")
            result = result.sort_values(result.columns[-1], ascending=False)
            st.dataframe(result, use_container_width=True, hide_index=True)
            fig = px.bar(result, x=group_col, y=result.columns[-1], title=f"按 {group_col} 的{agg_label}")
            st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------- 可视化
with tab_chart:
    st.subheader("画图")
    chart_type = st.selectbox("图表类型", ["柱状图", "折线图", "饼图", "散点图", "直方图"])
    if chart_type in ("柱状图", "折线图", "饼图"):
        if not objs:
            st.warning("没有类别列可用。")
        else:
            x_col = st.selectbox("横轴（类别/维度）", objs)
            y_col = st.selectbox("纵轴（数值）", nums) if nums else None
            if y_col:
                agg = df.groupby(x_col)[y_col].sum().reset_index().sort_values(y_col, ascending=False).head(20)
                if chart_type == "柱状图":
                    fig = px.bar(agg, x=x_col, y=y_col, title=f"{x_col} 的 {y_col} 合计")
                elif chart_type == "折线图":
                    fig = px.line(agg.sort_values(x_col), x=x_col, y=y_col, markers=True, title=f"{x_col} 的 {y_col} 趋势")
                else:
                    fig = px.pie(agg, names=x_col, values=y_col, title=f"{x_col} 的 {y_col} 构成")
                st.plotly_chart(fig, use_container_width=True)
    elif chart_type == "散点图":
        if len(nums) < 2:
            st.warning("散点图需要至少 2 个数值列。")
        else:
            x_col = st.selectbox("X 轴", nums, index=0)
            y_col = st.selectbox("Y 轴", nums, index=min(1, len(nums) - 1))
            color = st.selectbox("颜色分组（可选）", ["无"] + objs) if objs else "无"
            fig = px.scatter(df, x=x_col, y=y_col, color=None if color == "无" else color, title=f"{x_col} 与 {y_col} 的关系")
            st.plotly_chart(fig, use_container_width=True)
    else:
        if not nums:
            st.warning("直方图需要一个数值列。")
        else:
            x_col = st.selectbox("数值列", nums)
            fig = px.histogram(df, x=x_col, title=f"{x_col} 的分布")
            st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------- 导出
with tab_export:
    st.subheader("导出当前数据")
    st.caption("导出的是经过上面清洗/聚合前的当前表格（清洗结果会同步保存）。")
    csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
    st.download_button("下载 CSV", csv_bytes, file_name="processed_data.csv", mime="text/csv", use_container_width=True)
    try:
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="data")
        st.download_button("下载 Excel", buf.getvalue(), file_name="processed_data.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           use_container_width=True)
    except Exception as e:  # noqa: BLE001
        st.warning(f"导出 Excel 失败：{e}")

st.divider()
st.caption("Python 数据分析小助手 · pandas + plotly + Streamlit")
