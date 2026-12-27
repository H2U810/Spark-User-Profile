import streamlit as st
import pandas as pd
import plotly.express as px
from html import escape

st.set_page_config(page_title="Spark SQL 电商用户画像大屏", layout="wide", page_icon="📊")

# ============================================================
# 仅做视觉美化：数据来源、字段、统计口径与原脚本完全一致
# ============================================================
CUSTOM_CSS = """
<style>
:root, [data-testid="stAppViewContainer"] {
    --primary-color: #38bdf8;
    --background-color: #070b15;
    --secondary-background-color: #111a2e;
    --text-color: #e6edf7;
}
html, body, [class*="css"] {
    font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", sans-serif;
}
.stApp {
    background: radial-gradient(ellipse at 12% 0%, #122642 0%, #0a1224 45%, #070b15 100%);
    color: #e6edf7;
}
#MainMenu, footer { visibility: hidden; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stAppViewContainer"] > .main { padding-top: 1.5rem; }

/* 统一修复深色背景下的文字对比度 */
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp p, .stApp span, .stApp label,
[data-testid="stMarkdownContainer"],
[data-testid="stMetricLabel"] *, [data-testid="stMetricValue"] * {
    color: #e6edf7;
}

/* 顶部标题区 */
.hero {
    padding: 18px 26px 20px;
    border-radius: 16px;
    background: linear-gradient(120deg, rgba(56,189,248,0.12), rgba(129,140,248,0.06) 60%, rgba(17,26,46,0.35));
    border: 1px solid rgba(56,189,248,0.22);
    box-shadow: 0 10px 34px rgba(0,0,0,0.28);
    margin-bottom: 20px;
}
.hero-title {
    font-size: 2.05rem; font-weight: 700; letter-spacing: 1px;
    background: linear-gradient(90deg, #7dd3fc, #38bdf8 45%, #a5b4fc);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin: 0 0 8px 0;
}
.hero-sub { color: #94a3b8; font-size: 0.95rem; margin: 0; letter-spacing: 0.5px; }
.hero-line { height: 3px; width: 96px; border-radius: 3px; margin-top: 14px;
    background: linear-gradient(90deg, #38bdf8, #818cf8); }

/* KPI 指标卡片 */
.kpi-card {
    background: rgba(17, 26, 46, 0.78);
    border: 1px solid rgba(56, 189, 248, 0.20);
    border-top: 2px solid #38bdf8;
    border-radius: 14px;
    padding: 16px 18px 18px;
    box-shadow: 0 8px 26px rgba(0,0,0,0.25);
}
.kpi-label { color: #94a3b8; font-size: 0.88rem; letter-spacing: 0.5px; margin-bottom: 8px; }
.kpi-value { color: #7dd3fc; font-size: 2.05rem; font-weight: 700; line-height: 1.2; }
.kpi-unit { color: #94a3b8; font-size: 0.95rem; font-weight: 400; margin-left: 4px; }

/* 分区标题 */
.sec-head { display: flex; align-items: center; gap: 12px; margin: 22px 0 14px; }
.sec-num {
    display: inline-flex; align-items: center; justify-content: center;
    width: 34px; height: 34px; border-radius: 9px;
    background: linear-gradient(135deg, #38bdf8, #6366f1);
    color: #06101f; font-weight: 800; font-size: 0.9rem;
}
.sec-title { color: #e6edf7; font-size: 1.22rem; font-weight: 700; margin: 0; }
.sec-rule { flex: 1; height: 1px; background: linear-gradient(90deg, rgba(56,189,248,0.45), transparent); }

/* 卡片容器与子标题 */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(17, 26, 46, 0.72);
    border: 1px solid rgba(56, 189, 248, 0.16);
    border-radius: 14px;
    box-shadow: 0 8px 26px rgba(0,0,0,0.22);
}
.card-label { color: #cbd5e1; font-size: 0.98rem; font-weight: 600; margin: 4px 4px 2px; }

/* 深色表格 */
.table-wrap { overflow-x: auto; border-radius: 10px; border: 1px solid rgba(148,163,184,0.16); }
.dark-table { width: 100%; border-collapse: collapse; font-size: 0.86rem; color: #e2e8f0; }
.dark-table thead th {
    background: #16233c; color: #7dd3fc; font-weight: 600;
    padding: 10px 12px; text-align: left; white-space: nowrap;
    border-bottom: 1px solid rgba(56,189,248,0.28);
}
.dark-table tbody td { padding: 8px 12px; border-bottom: 1px solid rgba(148,163,184,0.10); white-space: nowrap; }
.dark-table tbody tr:nth-child(even) { background: rgba(255,255,255,0.025); }
.dark-table tbody tr:hover { background: rgba(56,189,248,0.10); }
.dark-table tbody tr:last-child td { border-bottom: none; }
</style>
"""

PALETTE = ["#38bdf8", "#818cf8", "#34d399", "#fbbf24", "#f472b6", "#22d3ee", "#a78bfa", "#fb923c"]
FONT = '"PingFang SC", "Microsoft YaHei", "Noto Sans SC", sans-serif'
PLOT_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family=FONT, color="#e6edf7", size=13),
    hoverlabel=dict(bgcolor="#111a2e", font_color="#e6edf7", bordercolor="#38bdf8"),
    margin=dict(l=16, r=16, t=24, b=16),
)
GRADIENT = [[0, "#0e4b63"], [0.5, "#1d8fb0"], [1, "#38bdf8"]]


def section_title(num, title):
    st.markdown(
        f'<div class="sec-head"><span class="sec-num">{num}</span>'
        f'<h2 class="sec-title">{title}</h2><span class="sec-rule"></span></div>',
        unsafe_allow_html=True,
    )


def card_label(text):
    st.markdown(f'<div class="card-label">{text}</div>', unsafe_allow_html=True)


def dark_table(df):
    """仅渲染样式，行、列、数值与顺序均与原 st.dataframe 一致"""
    head = "".join(f"<th>{escape(str(c))}</th>" for c in df.columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>"
        for row in df.itertuples(index=False, name=None)
    )
    return (
        f'<div class="table-wrap"><table class="dark-table">'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

@st.cache_data
def load_data():
    df_user = pd.read_csv("dim_user.csv")
    df_order = pd.read_csv("fact_order.csv")
    df_rfm = pd.read_csv("rfm_result.csv")
    df_prod = pd.read_csv("dim_product.csv")
    df_beh = pd.read_csv("fact_behavior.csv")
    return df_user, df_order, df_rfm, df_prod, df_beh

df_user, df_order, df_rfm, df_prod, df_beh = load_data()

# 顶部标题区
st.markdown(
    '<div class="hero">'
    '<div class="hero-title">基于 Spark SQL 的电商用户画像大屏</div>'
    '<p class="hero-sub">真实国内评论数据 · 多品牌多品类 · RFM分群 · 窗口函数</p>'
    '<div class="hero-line"></div></div>',
    unsafe_allow_html=True,
)

# 核心指标（数值计算与原脚本一致）
kpi_items = [
    ("评论样本总数", f"{len(df_user):,}", "条"),
    ("覆盖品牌数", f"{df_prod['brand'].nunique()}", "个"),
    ("覆盖品类数", f"{df_prod['category'].nunique()}", "类"),
    ("平均评分(5分制)", f"{df_user['avg_score'].mean():.2f}", ""),
]
for col, (label, value, unit) in zip(st.columns(4), kpi_items):
    with col:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}<span class="kpi-unit">{unit}</span></div></div>',
            unsafe_allow_html=True,
        )

section_title("01", "分群结构与品牌分布")

row1_col1, row1_col2 = st.columns([1, 1.2])

with row1_col1:
    with st.container(border=True):
        card_label("商品价值分群占比")
        seg_counts = df_rfm["segment"].value_counts().reset_index()
        seg_counts.columns = ["分群", "数量"]
        fig_pie = px.pie(
            seg_counts, names="分群", values="数量", hole=0.55,
            color_discrete_sequence=PALETTE,
        )
        fig_pie.update_traces(
            textfont=dict(color="#e6edf7", size=13),
            marker=dict(line=dict(color="#0a1224", width=2)),
        )
        fig_pie.update_layout(
            **PLOT_LAYOUT,
            legend=dict(orientation="h", y=-0.14, x=0.5, xanchor="center",
                        font=dict(color="#cbd5e1", size=12)),
            height=400,
        )
        st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})

with row1_col2:
    with st.container(border=True):
        card_label("品牌 / 商品型号分布")
        dist = df_user["city"].value_counts().head(8).reset_index()
        dist.columns = ["品牌", "评论数"]
        fig_bar = px.bar(
            dist, x="品牌", y="评论数", text="评论数",
            color="评论数", color_continuous_scale=GRADIENT,
        )
        fig_bar.update_traces(
            textposition="outside",
            textfont=dict(color="#e6edf7", size=13),
            marker=dict(cornerradius=6),
            showscale=False,
        )
        fig_bar.update_layout(
            **PLOT_LAYOUT,
            xaxis=dict(tickfont=dict(color="#cbd5e1"), title_font=dict(color="#94a3b8"),
                       showgrid=False, zeroline=False),
            yaxis=dict(tickfont=dict(color="#94a3b8"), title_font=dict(color="#94a3b8"),
                       gridcolor="rgba(255,255,255,0.08)", zeroline=False),
            height=400,
        )
        st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})

section_title("02", "核心功能：商品热度排名与评分表现")

col_a, col_b = st.columns(2)

with col_a:
    with st.container(border=True):
        card_label("Top 10 商品评论量排名 (ROW_NUMBER)")
        top10 = df_rfm.sort_values(by="frequency", ascending=False).head(10)
        top10_view = top10[["user_id", "frequency", "avg_score", "monetary", "segment"]].rename(
            columns={
                "user_id": "商品型号",
                "frequency": "评论数",
                "avg_score": "平均评分",
                "monetary": "热度价值分",
                "segment": "分群",
            }
        )
        st.markdown(dark_table(top10_view), unsafe_allow_html=True)

with col_b:
    with st.container(border=True):
        card_label("各品类平均评分对比")
        cat_score = df_prod.groupby("category")["avg_score"].mean().reset_index()
        cat_score.columns = ["品类", "平均评分"]
        cat_score["平均评分"] = cat_score["平均评分"].round(2)
        fig_cat = px.bar(
            cat_score, x="品类", y="平均评分", text="平均评分",
            color="平均评分", color_continuous_scale=GRADIENT,
        )
        fig_cat.update_traces(
            textposition="outside",
            textfont=dict(color="#e6edf7", size=13),
            marker=dict(cornerradius=6),
            showscale=False,
        )
        fig_cat.update_layout(
            **PLOT_LAYOUT,
            yaxis=dict(range=[0, float(cat_score["平均评分"].max()) * 1.25],
                       tickfont=dict(color="#94a3b8"), gridcolor="rgba(255,255,255,0.08)",
                       zeroline=False),
            xaxis=dict(tickfont=dict(color="#cbd5e1"), showgrid=False),
            height=340,
        )
        st.plotly_chart(fig_cat, use_container_width=True, config={"displayModeBar": False})

section_title("03", "行为明细（好评/中评/差评 + 晒图）")

with st.container(border=True):
    st.markdown(dark_table(df_beh.head(50)), unsafe_allow_html=True)
