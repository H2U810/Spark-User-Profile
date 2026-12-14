import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# 页面配置
st.set_page_config(page_title="Spark SQL 电商用户画像大屏", layout="wide", page_icon="📊")

# 注入高级CSS样式（深色科技大屏风）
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
    div[data-testid="stMetricValue"] > div { color: #00f2fe !important; font-size: 2.5rem !important; }
    div[data-testid="stMetricLabel"] > div { color: #94a3b8 !important; font-size: 1.2rem !important; }
    </style>
""", unsafe_allow_html=True)

# 加载数据
@st.cache_data
def load_data():
    df_user = pd.read_csv("dim_user.csv")
    df_order = pd.read_csv("fact_order.csv")
    df_rfm = pd.read_csv("rfm_result.csv")
    # 合并地域信息
    df_rfm = df_rfm.merge(df_user[['user_id', 'city', 'gender']], on='user_id', how='left')
    return df_user, df_order, df_rfm

df_user, df_order, df_rfm = load_data()

# 大标题
st.title("📊 基于 Spark SQL 的电商用户画像大屏")
st.markdown("<p style='text-align:center; color:#94a3b8;'>多表关联 · 窗口函数 · RFM分群 · 实时洞察</p>", unsafe_allow_html=True)

st.divider()

# 核心指标卡 (KPI)
col1, col2, col3, col4 = st.columns(4)
total_users = len(df_user)
total_orders = len(df_order)
total_gmv = df_order['order_amount'].sum()
high_value_users = len(df_rfm[df_rfm['segment'] == '重要价值用户'])

col1.metric("👥 总用户数", f"{total_users} 人")
col2.metric("🛒 累计订单量", f"{total_orders} 单")
col3.metric("💰 总交易额 (GMV)", f"¥ {total_gmv:,.2f}")
col4.metric("👑 重要价值用户", f"{high_value_users} 人")

st.divider()

# 图表区域
row1_col1, row1_col2 = st.columns([1, 1])

with row1_col1:
    st.subheader("🎯 RFM 用户分群占比")
    # 饼图
    fig_pie = px.pie(df_rfm, names='segment', hole=0.5, 
                     color_discrete_sequence=px.colors.sequential.Teal)
    fig_pie.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                          font=dict(color='white'))
    st.plotly_chart(fig_pie, use_container_width=True)

with row1_col2:
    st.subheader("🌍 用户地域分布 (Top 8)")
    # 只取前 8 个国家，并把列名改为“国家/地区”
    city_counts = df_user['city'].value_counts().head(8).reset_index()
    city_counts.columns = ['国家/地区', '人数']
    
    fig_bar = px.bar(
        city_counts, x='国家/地区', y='人数', 
        text='人数', color='人数',
        color_continuous_scale='Teal'
    )
    fig_bar.update_layout(
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'), xaxis_tickangle=-30
    )
    st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

# 窗口函数复现展示区
st.subheader("🏆 核心功能复现：消费排名与累计曲线")

col_tab1, col_tab2 = st.columns(2)

with col_tab1:
    st.markdown("**Top 10 消费金额排名 (ROW_NUMBER)**")
    top10 = df_rfm.sort_values(by='monetary', ascending=False).head(10)
    st.dataframe(top10[['user_id', 'city', 'frequency', 'monetary']], 
                 use_container_width=True, hide_index=True)

with col_tab2:
    st.markdown("**用户累计消费曲线 (SUM OVER)**")
    # 选一个消费最高的用户，按时间展示他的累计消费
    top_user_id = top10.iloc[0]['user_id']
    user_orders = df_order[df_order['user_id'] == top_user_id].sort_values('order_date')
    user_orders['cumulative'] = user_orders['order_amount'].cumsum()
    
    fig_line = px.line(user_orders, x='order_date', y='cumulative', 
                       title=f"用户 {top_user_id} 的生命周期价值曲线",
                       color_discrete_sequence=['#00f2fe'])
    fig_line.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                           font=dict(color='white'))
    st.plotly_chart(fig_line, use_container_width=True)