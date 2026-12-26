import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Spark SQL 电商用户画像大屏", layout="wide", page_icon="📊")

st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #0b1021 0%, #1a1a3a 100%);
        color: #e2e8f0;
    }
    h1, h2, h3 { color: #00f2fe !important; text-align: center; font-weight: bold; }
    div[data-testid="metric-container"] {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(0, 242, 254, 0.3);
        border-radius: 15px;
        padding: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        text-align: center;
    }
    div[data-testid="stMetricValue"] > div { color: #00f2fe !important; font-size: 2.2rem !important; }
    div[data-testid="stMetricLabel"] > div { color: #94a3b8 !important; font-size: 1.05rem !important; }
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    df_user = pd.read_csv("dim_user.csv")
    df_order = pd.read_csv("fact_order.csv")
    df_rfm = pd.read_csv("rfm_result.csv")
    df_prod = pd.read_csv("dim_product.csv")
    df_beh = pd.read_csv("fact_behavior.csv")
    return df_user, df_order, df_rfm, df_prod, df_beh

df_user, df_order, df_rfm, df_prod, df_beh = load_data()

st.title("📊 基于 Spark SQL 的电商用户画像大屏")
st.markdown("<p style='text-align:center; color:#94a3b8;'>真实国内评论数据 · 多品牌多品类 · RFM分群 · 窗口函数</p>", unsafe_allow_html=True)
st.divider()

# 核心指标（修正版）
col1, col2, col3, col4 = st.columns(4)
col1.metric("📝 评论样本总数", f"{len(df_user):,} 条")
col2.metric("🏷️ 覆盖品牌数", f"{df_prod['brand'].nunique()} 个")
col3.metric("📱 覆盖品类数", f"{df_prod['category'].nunique()} 类")
col4.metric("⭐ 平均评分(5分制)", f"{df_user['avg_score'].mean():.2f}")

st.divider()

row1_col1, row1_col2 = st.columns([1, 1.2])

with row1_col1:
    st.subheader("🎯 商品价值分群占比")
    seg_counts = df_rfm["segment"].value_counts().reset_index()
    seg_counts.columns = ["分群", "数量"]
    fig_pie = px.pie(
        seg_counts, names="分群", values="数量", hole=0.5,
        color_discrete_sequence=px.colors.sequential.Teal
    )
    fig_pie.update_traces(textfont=dict(color="white", size=13))
    fig_pie.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e2e8f0", size=13),
        legend=dict(orientation="h", y=-0.2, x=0.5, xanchor="center", font=dict(color="#e2e8f0")),
        margin=dict(l=20, r=20, t=40, b=80), height=400
    )
    st.plotly_chart(fig_pie, use_container_width=True)

with row1_col2:
    st.subheader("📱 品牌/商品型号分布")
    dist = df_user["city"].value_counts().head(8).reset_index()
    dist.columns = ["品牌", "评论数"]
    fig_bar = px.bar(
        dist, x="品牌", y="评论数", text="评论数",
        color="评论数", color_continuous_scale="Teal"
    )
    fig_bar.update_traces(textposition="outside", textfont=dict(color="white", size=13))
    fig_bar.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e2e8f0", size=14),
        xaxis=dict(tickfont=dict(color="#e2e8f0"), title_font=dict(color="#e2e8f0"), gridcolor="rgba(255,255,255,0.08)"),
        yaxis=dict(tickfont=dict(color="#e2e8f0"), title_font=dict(color="#e2e8f0"), gridcolor="rgba(255,255,255,0.12)"),
        coloraxis_colorbar=dict(title="评论数", title_font=dict(color="#e2e8f0"), tickfont=dict(color="#e2e8f0")),
        margin=dict(l=40, r=40, t=40, b=60), height=400
    )
    st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

st.subheader("🏆 核心功能：商品热度排名与评分表现")
col_a, col_b = st.columns(2)

with col_a:
    st.markdown("**Top 10 商品评论量排名 (ROW_NUMBER)**")
    top10 = df_rfm.sort_values(by="frequency", ascending=False).head(10)
    st.dataframe(
        top10[["user_id", "frequency", "avg_score", "monetary", "segment"]].rename(
            columns={
                "user_id": "商品型号",
                "frequency": "评论数",
                "avg_score": "平均评分",
                "monetary": "热度价值分",
                "segment": "分群"
            }
        ),
        use_container_width=True, hide_index=True
    )

with col_b:
    st.markdown("**各品类平均评分对比**")
    cat_score = df_prod.groupby("category")["avg_score"].mean().reset_index()
    cat_score.columns = ["品类", "平均评分"]
    cat_score["平均评分"] = cat_score["平均评分"].round(2)
    fig_cat = px.bar(
        cat_score, x="品类", y="平均评分", text="平均评分",
        color="平均评分", color_continuous_scale="Teal"
    )
    fig_cat.update_traces(textposition="outside", textfont=dict(color="white"))
    fig_cat.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e2e8f0"),
        xaxis=dict(tickfont=dict(color="#e2e8f0"), gridcolor="rgba(255,255,255,0.08)"),
        yaxis=dict(tickfont=dict(color="#e2e8f0"), gridcolor="rgba(255,255,255,0.12)"),
        height=320, margin=dict(l=20, r=20, t=30, b=30)
    )
    st.plotly_chart(fig_cat, use_container_width=True)

st.divider()
st.subheader("📋 行为明细（好评/中评/差评 + 晒图）")
st.dataframe(df_beh.head(50), use_container_width=True, hide_index=True)