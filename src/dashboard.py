import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px
import os

# Path to our local logs db
DB_PATH = os.environ.get("RAGOPS_DB_PATH", "ragops_logs.db")

st.set_page_config(page_title="RAGOps Observability Dashboard", layout="wide")
st.title("🛡️ RAGOps Observability Dashboard")

def load_data():
    if not os.path.exists(DB_PATH):
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    
    conn = sqlite3.connect(DB_PATH)
    
    try:
        pipeline_df = pd.read_sql_query("SELECT * FROM pipeline_runs", conn)
        quality_df = pd.read_sql_query("SELECT * FROM quality_metrics", conn)
        logs_df = pd.read_sql_query("SELECT * FROM structured_logs ORDER BY timestamp DESC LIMIT 100", conn)
        
        # Merge quality with pipeline
        if not pipeline_df.empty and not quality_df.empty:
            merged_df = pd.merge(pipeline_df, quality_df, on="run_id", how="left")
            merged_df['timestamp'] = pd.to_datetime(merged_df['timestamp'])
            return merged_df, logs_df
        elif not pipeline_df.empty:
            pipeline_df['timestamp'] = pd.to_datetime(pipeline_df['timestamp'])
            return pipeline_df, logs_df
        return pd.DataFrame(), logs_df
    finally:
        conn.close()

merged_df, logs_df = load_data()

if merged_df.empty:
    st.warning(f"No data found in {DB_PATH}. Run the pipeline first!")
    st.stop()

# ======= High Level Metrics =======
st.markdown("### 📊 Pipeline Overview")
col1, col2, col3, col4 = st.columns(4)

total_runs = len(merged_df)
avg_faithfulness = merged_df['faithfulness'].mean() if 'faithfulness' in merged_df else 0
total_cost = merged_df['total_cost'].sum()
failure_rate = (merged_df['failure'].sum() / total_runs) * 100 if total_runs > 0 else 0

col1.metric("Total Requests", f"{total_runs}")
col2.metric("Failure Rate", f"{failure_rate:.1f}%")
col3.metric("Total Cost", f"${total_cost:.4f}")
col4.metric("Avg Faithfulness", f"{avg_faithfulness:.2f}")

st.divider()

# ======= Latency & Cost =======
col1, col2 = st.columns(2)

with col1:
    st.markdown("### ⏱️ Latency (P50 vs P95)")
    p50 = merged_df['latency_total'].quantile(0.50)
    p95 = merged_df['latency_total'].quantile(0.95)
    st.metric("P50 Latency", f"{p50:.2f} s")
    st.metric("P95 Latency", f"{p95:.2f} s")
    
    fig_lat = px.line(merged_df, x='timestamp', y='latency_total', title='Total Latency Over Time')
    st.plotly_chart(fig_lat, use_container_width=True)

with col2:
    st.markdown("### 💸 Cost Tracking")
    fig_cost = px.bar(merged_df, x='timestamp', y='total_cost', title='Cost per Request over Time')
    st.plotly_chart(fig_cost, use_container_width=True)

# ======= Quality Metrics =======
st.divider()
st.markdown("### 🎯 RAG Quality Metrics (RAGAS)")
if 'faithfulness' in merged_df and 'answer_relevance' in merged_df:
    metrics_melted = merged_df.melt(
        id_vars=['timestamp'], 
        value_vars=['faithfulness', 'answer_relevance', 'context_precision', 'citation_coverage'],
        var_name='Metric', value_name='Score'
    )
    fig_quality = px.line(metrics_melted, x='timestamp', y='Score', color='Metric', title='Quality Metrics Trend')
    st.plotly_chart(fig_quality, use_container_width=True)

# ======= Logs & Traces =======
st.divider()
st.markdown("### 📜 Recent Structured Logs")
st.dataframe(logs_df[['timestamp', 'level', 'message', 'trace_id']], use_container_width=True)

st.markdown("### 🔍 Raw Run Data (Last 10)")
st.dataframe(merged_df.sort_values(by="timestamp", ascending=False).head(10), use_container_width=True)
