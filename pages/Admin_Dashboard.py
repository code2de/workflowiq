import streamlit as st
import pandas as pd
from database.database import SessionLocal
from database.models import User, Request, AuditLog
from services.analytics import get_summary_metrics, get_requests_dataframe, get_audit_logs_dataframe
from services.audit import log_action
from utils.helpers import hash_password, format_datetime, get_status_badge
from utils.constants import DEPARTMENTS

# Verify login and Admin role
if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please login to access this page.")
    st.stop()

if st.session_state.user.role != "Admin":
    st.error("Access Denied: You do not have administrator permissions.")
    st.stop()

db = SessionLocal()
try:
    st.markdown("<h1>System Administration Console 🛡️</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8;'>Manage system configurations, user directory, global approval requests, and view technical audit logs.</p>", unsafe_allow_html=True)

    # 1. Fetch Overview KPIs
    metrics = get_summary_metrics(db)
    
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Total Requests</div>
            <div class="metric-value">{metrics['total']}</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Pending Action</div>
            <div class="metric-value" style="color: #f59e0b;">{metrics['pending'] + metrics['clarification']}</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Approved</div>
            <div class="metric-value" style="color: #10b981;">{metrics['approved']}</div>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">SLA Compliance</div>
            <div class="metric-value" style="color: #22d3ee;">{metrics['sla_compliance']}%</div>
        </div>
        """, unsafe_allow_html=True)
    with col5:
        st.markdown(f"""
        <div class="premium-card" style="border: 1px solid {'rgba(239, 68, 68, 0.3)' if metrics['overdue'] > 0 else 'rgba(255,255,255,0.05)'};">
            <div class="metric-label">Overdue Count</div>
            <div class="metric-value" style="color: {'#ef4444' if metrics['overdue'] > 0 else '#94a3b8'};">{metrics['overdue']}</div>
        </div>
        """, unsafe_allow_html=True)

    st.write("---")

    # 2. Main Administration Tabs
    tab_users, tab_all_requests, tab_audit = st.tabs(["User Management", "Global Requests Log", "Audit Logs"])
    
    with tab_users:
        st.markdown("### 👥 User Directory")
        
        # Query and display users
        users = db.query(User).all()
        users_data = []
        for u in users:
            users_data.append({
                "User ID": u.id,
                "Name": u.name,
                "Email": u.email,
                "Department": u.department,
                "Role": u.role
            })
        df_users = pd.DataFrame(users_data)
        st.dataframe(df_users, use_container_width=True)
        
        # Add new user form
        st.markdown("#### ➕ Add New User")
        with st.form("add_user_form", clear_on_submit=True):
            col_u1, col_u2 = st.columns(2)
            with col_u1:
                new_name = st.text_input("Full Name", placeholder="e.g. Alice Cooper")
                new_email = st.text_input("Email Address", placeholder="e.g. alice.cooper@workflowiq.com")
                new_pass = st.text_input("Password", type="password", placeholder="Set a temporary password")
            with col_u2:
                new_role = st.selectbox("System Role", ["Employee", "Manager", "Admin"])
                new_dept = st.selectbox("Department", DEPARTMENTS)
                
            submit_user = st.form_submit_button("Create User Account")
            
        if submit_user:
            if not new_name.strip() or not new_email.strip() or not new_pass.strip():
                st.error("All user fields are required.")
            elif db.query(User).filter(User.email == new_email.strip().lower()).first():
                st.error("A user account with this email already exists.")
            else:
                try:
                    new_db_user = User(
                        name=new_name.strip(),
                        email=new_email.strip().lower(),
                        password_hash=hash_password(new_pass.strip()),
                        department=new_dept,
                        role=new_role
                    )
                    db.add(new_db_user)
                    db.commit()
                    
                    log_action(
                        db=db,
                        user_id=st.session_state.user.id,
                        action="Create User",
                        entity=f"User {new_email.strip().lower()}",
                        status=f"Created user with role: {new_role}"
                    )
                    st.success(f"Successfully created {new_role} account for {new_name}!")
                    st.rerun()
                except Exception as e:
                    db.rollback()
                    st.error(f"Error creating user account: {e}")
                    
    with tab_all_requests:
        st.markdown("### 📂 Global Request Registry")
        df_reqs = get_requests_dataframe(db)
        
        if df_reqs.empty:
            st.info("No requests exist in the system.")
        else:
            # Filters
            col_f1, col_f2, col_f3 = st.columns(3)
            with col_f1:
                status_filter = st.multiselect("Filter by Status", df_reqs["status"].unique(), default=df_reqs["status"].unique())
            with col_f2:
                priority_filter = st.multiselect("Filter by Priority", df_reqs["priority"].unique(), default=df_reqs["priority"].unique())
            with col_f3:
                dept_filter = st.multiselect("Filter by Department", df_reqs["employee_dept"].unique(), default=df_reqs["employee_dept"].unique())
                
            filtered_df = df_reqs[
                (df_reqs["status"].isin(status_filter)) &
                (df_reqs["priority"].isin(priority_filter)) &
                (df_reqs["employee_dept"].isin(dept_filter))
            ]
            
            # Format and display
            display_df = filtered_df[[
                "id", "title", "employee_name", "employee_dept", "category", "priority", "manager_name", "status", "sla_status", "created_date"
            ]].copy()
            
            display_df.columns = [
                "ID", "Title", "Requester", "Dept", "Category", "Priority", "Manager", "Status", "SLA Status", "Submitted Date"
            ]
            
            st.dataframe(display_df, use_container_width=True)

    with tab_audit:
        st.markdown("### 🔍 Technical Audit Logs")
        df_audit = get_audit_logs_dataframe(db)
        
        if df_audit.empty:
            st.info("No audit logs available.")
        else:
            # Action filters
            actions = list(df_audit["action"].unique())
            selected_action = st.multiselect("Filter by Logged Action", actions, default=actions)
            
            filtered_audit = df_audit[df_audit["action"].isin(selected_action)]
            
            display_audit = filtered_audit[[
                "timestamp", "user_name", "user_email", "user_role", "action", "entity", "status_details"
            ]].copy()
            
            display_audit.columns = [
                "Timestamp", "User", "Email", "Role", "Action Type", "Affected Entity", "Details"
            ]
            
            st.dataframe(display_audit, use_container_width=True)

finally:
    db.close()
