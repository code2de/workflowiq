import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from database.database import SessionLocal
from services.analytics import get_requests_dataframe, get_manager_stats_dataframe, get_summary_metrics

# Verify login and permissions (only Manager and Admin see Analytics)
if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please login to access this page.")
    st.stop()

if st.session_state.user.role not in ["Manager", "Admin"]:
    st.error("Access Denied: You do not have permissions to view system analytics.")
    st.stop()

db = SessionLocal()
try:
    st.markdown("<h1>📊 Business Analytics Dashboard</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8;'>Real-time metrics, SLA compliance audits, and workload distributions across all departments.</p>", unsafe_allow_html=True)

    # 1. Fetch data
    df_reqs = get_requests_dataframe(db)
    df_managers = get_manager_stats_dataframe(db)
    metrics = get_summary_metrics(db)

    # If database is empty
    if df_reqs.empty:
        st.info("No request data is available to analyze yet. Submit a few requests first.")
        st.stop()

    # 2. Key Performance Indicators Row
    k_col1, k_col2, k_col3, k_col4 = st.columns(4)
    with k_col1:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Global SLA Compliance</div>
            <div class="metric-value" style="color: #10b981;">{metrics['sla_compliance']}%</div>
        </div>
        """, unsafe_allow_html=True)
    with k_col2:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Average Workload</div>
            <div class="metric-value" style="color: #6366f1;">{round(df_managers['pending_workload'].mean(), 1) if not df_managers.empty else 0}</div>
            <small style="color:#64748b;">Pending requests / manager</small>
        </div>
        """, unsafe_allow_html=True)
    with k_col3:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Avg response time</div>
            <div class="metric-value" style="color: #22d3ee;">{round(df_managers['avg_response_hours'].mean(), 1) if not df_managers.empty else 0}h</div>
            <small style="color:#64748b;">Resolved time average</small>
        </div>
        """, unsafe_allow_html=True)
    with k_col4:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Active Backlog</div>
            <div class="metric-value" style="color: #f59e0b;">{metrics['pending'] + metrics['clarification']}</div>
            <small style="color:#64748b;">Unresolved requests</small>
        </div>
        """, unsafe_allow_html=True)

    st.write("---")

    # 3. Chart Layouts
    col_c1, col_c2 = st.columns(2)
    
    with col_c1:
        # Request Status Distribution
        status_counts = df_reqs["status"].value_counts().reset_index()
        status_counts.columns = ["Status", "Count"]
        
        # Color mapping matching status badges
        color_map = {
            "Pending": "#f59e0b",
            "Approved": "#10b981",
            "Rejected": "#ef4444",
            "Clarification Needed": "#06b6d4"
        }
        
        fig_status = px.pie(
            status_counts, 
            values="Count", 
            names="Status",
            title="Requests by Approval Status",
            color="Status",
            color_discrete_map=color_map,
            hole=0.4
        )
        fig_status.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Outfit")
        )
        st.plotly_chart(fig_status, use_container_width=True)

    with col_c2:
        # Category breakdown
        cat_counts = df_reqs["category"].value_counts().reset_index()
        cat_counts.columns = ["Category", "Count"]
        
        fig_cat = px.bar(
            cat_counts,
            x="Category",
            y="Count",
            title="Requests by Category Type",
            color="Category",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_cat.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Outfit"),
            showlegend=False
        )
        st.plotly_chart(fig_cat, use_container_width=True)

    st.write("---")
    
    col_c3, col_c4 = st.columns(2)
    
    with col_c3:
        # Department Wise requests
        dept_counts = df_reqs["employee_dept"].value_counts().reset_index()
        dept_counts.columns = ["Department", "Count"]
        
        fig_dept = px.bar(
            dept_counts,
            y="Department",
            x="Count",
            orientation="h",
            title="Submitted Requests by Department",
            color="Department",
            color_discrete_sequence=px.colors.qualitative.Safe
        )
        fig_dept.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Outfit"),
            showlegend=False
        )
        st.plotly_chart(fig_dept, use_container_width=True)

    with col_c4:
        # SLA compliance status
        sla_counts = df_reqs["sla_status"].value_counts().reset_index()
        sla_counts.columns = ["SLA Status", "Count"]
        
        fig_sla = px.pie(
            sla_counts,
            values="Count",
            names="SLA Status",
            title="SLA Compliance Distribution",
            color="SLA Status",
            color_discrete_map={"On Time": "#10b981", "Overdue": "#ef4444"},
            hole=0.4
        )
        fig_sla.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Outfit")
        )
        st.plotly_chart(fig_sla, use_container_width=True)

    st.write("---")

    col_c5, col_c6 = st.columns(2)
    
    with col_c5:
        # Manager workload
        if not df_managers.empty:
            fig_workload = px.bar(
                df_managers,
                x="pending_workload",
                y="name",
                orientation="h",
                title="Active Manager Workload (Pending Queue)",
                color="pending_workload",
                color_continuous_scale="Viridis",
                labels={"pending_workload": "Pending Requests", "name": "Manager"}
            )
            fig_workload.update_layout(
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Outfit"),
                coloraxis_showscale=False
            )
            st.plotly_chart(fig_workload, use_container_width=True)
        else:
            st.info("No manager stats available.")

    with col_c6:
        # Manager Average Response time
        if not df_managers.empty:
            resolved_only = df_managers[df_managers["resolved_count"] > 0]
            if not resolved_only.empty:
                fig_time = px.bar(
                    resolved_only,
                    x="name",
                    y="avg_response_hours",
                    title="Manager Average Approval Response Time (Hours)",
                    color="avg_response_hours",
                    color_continuous_scale="Sunsetdark",
                    labels={"avg_response_hours": "Avg Hours", "name": "Manager"}
                )
                fig_time.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Outfit"),
                    coloraxis_showscale=False
                )
                st.plotly_chart(fig_time, use_container_width=True)
            else:
                st.info("No managers have historical approval decisions to measure response times.")
        else:
            st.info("No manager stats available.")

    st.write("---")
    
    # Monthly Approval Trend
    st.markdown("### 📈 Monthly Submission Trend")
    df_reqs["month_year"] = pd.to_datetime(df_reqs["created_date"]).dt.to_period("M").astype(str)
    trend_counts = df_reqs.groupby("month_year").size().reset_index(name="Volume")
    
    fig_trend = px.line(
        trend_counts,
        x="month_year",
        y="Volume",
        title="Monthly Request Submission Volume Trends",
        markers=True
    )
    fig_trend.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Outfit"),
        xaxis_title="Month",
        yaxis_title="Count"
    )
    st.plotly_chart(fig_trend, use_container_width=True)

finally:
    db.close()
