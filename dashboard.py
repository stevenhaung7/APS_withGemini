"""
APS 智慧排程決策系統 - 視覺化儀表板
================================================================================
技術棧：
- Streamlit: Web 框架
- Pandas: 數據處理  
- Plotly Express: 互動式圖表
================================================================================
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# ============================================================================
# 頁面基本設定
# ============================================================================
st.set_page_config(
    page_title="APS 智慧排程決策系統",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# 數據讀取函式
# ============================================================================
def load_data(simulation_file=None, optimization_file=None):
    """讀取模擬結果與優化結果數據"""
    simulation_df = None
    optimization_df = None
    
    # 讀取模擬結果
    if simulation_file is not None:
        simulation_df = pd.read_csv(simulation_file)
    else:
        default_sim_path = Path("simulation_results.csv")
        if default_sim_path.exists():
            simulation_df = pd.read_csv(default_sim_path)
    
    # 讀取優化結果
    if optimization_file is not None:
        optimization_df = pd.read_csv(optimization_file)
    else:
        default_opt_path = Path("optimization_results.csv")
        if default_opt_path.exists():
            optimization_df = pd.read_csv(default_opt_path)
    
    return simulation_df, optimization_df


# ============================================================================
# 主程式
# ============================================================================
def main():
    # 頁面標題
    st.title("📊 APS 智慧排程決策系統")
    st.markdown("---")
    st.markdown("""
    **Advanced Planning and Scheduling (APS) Decision Support System**
    
    本系統提供三層次數據分析：
    - 🎯 **戰略層 (Strategic View)**: 成本優化分析
    - 📈 **分析層 (Analytical View)**: 多維度權衡分析  
    - ⚙️ **執行層 (Operational View)**: 生產甘特圖與瓶頸分析
    """)
    st.markdown("---")
    
    # ========================================================================
    # 側邊欄：數據上傳與設定
    # ========================================================================
    st.sidebar.title("📁 數據來源")
    st.sidebar.markdown("---")
    
    # 檔案上傳區
    st.sidebar.subheader("上傳數據檔案")
    
    uploaded_simulation = st.sidebar.file_uploader(
        "上傳工單詳細記錄 (CSV)",
        type=["csv"],
        help="simulation_results.csv - 包含每筆工單的詳細執行記錄"
    )
    
    uploaded_optimization = st.sidebar.file_uploader(
        "上傳優化實驗結果 (CSV)",
        type=["csv"],
        help="optimization_results.csv - 包含 84 個實驗的成本與績效數據"
    )
    
    st.sidebar.markdown("---")
    st.sidebar.info("""
    💡 **提示**  
    如果未上傳檔案，系統會自動從專案目錄讀取：
    - `simulation_results.csv`
    - `optimization_results.csv`
    """)
    
    # ========================================================================
    # 讀取數據
    # ========================================================================
    simulation_df, optimization_df = load_data(
        simulation_file=uploaded_simulation,
        optimization_file=uploaded_optimization
    )
    
    # ========================================================================
    # 逐層遞進分析：Tabs 結構
    # ========================================================================
    if optimization_df is not None:
        # 建立 Tabs
        tab1, tab2, tab3 = st.tabs([
            "🎯 決策全覽 (Strategic View)",
            "📈 成本與時間權衡 (Trade-off Analysis)",
            "📋 數據預覽 (Data Preview)"
        ])
        
        # ====================================================================
        # Tab 1: 決策全覽 (Strategic View)
        # ====================================================================
        with tab1:
            st.header("🎯 決策全覽 - 找出最佳排程策略")
            st.markdown("---")
            
            # 計算真實總成本（含載具 CAPEX）
            CARRIER_COST = 5000
            optimization_df['real_total_cost'] = optimization_df['total_cost'] + (optimization_df['carrier_count'] * CARRIER_COST)
            
            # 找出最佳方案（最低成本）
            best_row = optimization_df.loc[optimization_df['real_total_cost'].idxmin()]
            
            # KPI 指標卡
            st.subheader("📊 關鍵績效指標 (KPIs)")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "最低年度總成本",
                    f"${best_row['real_total_cost']:,.0f}",
                    delta=f"含載具成本 ${best_row['carrier_count'] * CARRIER_COST:,.0f}",
                    delta_color="inverse"
                )
            
            with col2:
                st.metric(
                    "最佳批量大小",
                    f"{best_row['forced_batch_size']:,.0f} 個",
                    delta=f"實驗編號 {int(best_row['experiment_id'])}"
                )
            
            with col3:
                st.metric(
                    "最佳載具數量",
                    f"{int(best_row['carrier_count'])} 個",
                    delta=f"治具數 {int(best_row['jig_count'])}"
                )
            
            with col4:
                st.metric(
                    "平均製造週期",
                    f"{best_row['avg_lead_time_hours']:.1f} 小時",
                    delta=f"{best_row['avg_lead_time_hours']/24:.1f} 天"
                )
            
            st.markdown("---")
            
            # 互動折線圖：成本曲線（U 型曲線）
            st.subheader("📉 成本優化曲線 - 找出最佳批量")
            
            # 使用Plotly Express繪圖（避免titlefont問題）
            fig_strategic = px.line(
                optimization_df,
                x='forced_batch_size',
                y='real_total_cost',
                color='carrier_count',
                markers=True,
                labels={
                    'forced_batch_size': '批量大小 (Batch Size)',
                    'real_total_cost': '年度總成本 (NTD)',
                    'carrier_count': '載具數量'
                },
                title='批量大小 vs 年度總成本（含載具 CAPEX）'
            )
            
            # 標記最佳點
            fig_strategic.add_trace(go.Scatter(
                x=[best_row['forced_batch_size']],
                y=[best_row['real_total_cost']],
                mode='markers+text',
                name='最佳方案',
                marker=dict(size=20, color='red', symbol='star'),
                text=['⭐ 最佳'],
                textposition='top center'
            ))
            
            fig_strategic.update_layout(height=600)
            st.plotly_chart(fig_strategic)
            
            # 洞察說明
            st.info(f"""
            💡 **決策洞察**：
            - 最佳批量為 **{best_row['forced_batch_size']:,.0f} 個**，使用 **{int(best_row['carrier_count'])} 個載具**
            - 年度總成本：**${best_row['real_total_cost']:,.0f}**
            - 平均製造週期：**{best_row['avg_lead_time_hours']:.1f} 小時**
            """)
        
        # ====================================================================
        # Tab 2: 成本與時間權衡 (Trade-off Analysis)
        # ====================================================================
        with tab2:
            st.header("📈 成本與時間權衡分析")
            st.markdown("---")
            
            # 過濾器：選擇載具數量
            st.subheader("🔍 選擇分析條件")
            selected_carrier = st.selectbox(
                "選擇載具數量",
                options=sorted(optimization_df['carrier_count'].unique()),
                index=0,
                format_func=lambda x: f"{int(x)} 個載具"
            )
            
            # 篩選數據
            filtered_df = optimization_df[optimization_df['carrier_count'] == selected_carrier].copy()
            filtered_df = filtered_df.sort_values('forced_batch_size')
            
            st.markdown("---")
            
            # 雙軸圖
            st.subheader(f"⚖️ 批量權衡分析 - 載具數：{int(selected_carrier)} 個")
            
            fig_tradeoff = go.Figure()
            
            # 左Y軸：製造週期（柱狀圖）
            fig_tradeoff.add_trace(go.Bar(
                x=filtered_df['forced_batch_size'],
                y=filtered_df['avg_lead_time_hours'],
                name='平均製造週期 (小時)',
                marker=dict(color='lightblue'),
                yaxis='y'
            ))
            
            # 右Y軸：總成本（折線圖）
            fig_tradeoff.add_trace(go.Scatter(
                x=filtered_df['forced_batch_size'],
                y=filtered_df['real_total_cost'],
                name='年度總成本 (NTD)',
                mode='lines+markers',
                line=dict(color='red', width=3),
                yaxis='y2'
            ))
            
            fig_tradeoff.update_layout(
                title=f"批量大小 vs 成本 & 時間（載具數：{int(selected_carrier)} 個）",
                xaxis=dict(title="批量大小 (Batch Size)"),
                yaxis=dict(title="平均製造週期 (Hours)", side='left'),
                yaxis2=dict(title="年度總成本 (NTD)", overlaying='y', side='right', tickformat='$,.0f'),
                height=600,
                hovermode='x unified'
            )
            
            st.plotly_chart(fig_tradeoff)
        
        # ====================================================================
        # Tab 3: 數據預覽 (Data Preview)
        # ====================================================================
        with tab3:
            st.header("📋 數據預覽")
            
            # 顯示優化實驗結果
            st.subheader("優化實驗結果 (Optimization Results)")
            st.success(f"✅ 成功讀取：共 {len(optimization_df)} 筆實驗結果")
            st.dataframe(optimization_df.head(10), height=400)
            
            # 顯示工單詳細記錄  
            if simulation_df is not None:
                st.markdown("---")
                st.subheader("工單詳細記錄 (Simulation Results)")
                st.success(f"✅ 成功讀取：共 {len(simulation_df)} 筆工單記錄")
                st.dataframe(simulation_df.head(10), height=400)
    else:
        st.error("❌ 無法讀取優化實驗結果檔案")
        st.warning("請確認 `optimization_results.csv` 存在於專案目錄，或使用側邊欄上傳檔案")
    
    # ========================================================================
    # 底部資訊
    # ========================================================================
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: gray; font-size: 12px;'>
        <p>APS 智慧排程決策系統 v1.0 | 使用 Streamlit + Plotly + Pandas 構建</p>
    </div>
    """, unsafe_allow_html=True)


# ============================================================================
# 執行主程式
# ============================================================================
if __name__ == "__main__":
    main()
