import streamlit as st
from database.database import init_db, SessionLocal
from services.audit import log_action
from utils.helpers import inject_custom_css
from dotenv import load_dotenv

# 1. Page Configuration (MUST be first)
st.set_page_config(
    page_title="WorkflowIQ - AI Approval Routing",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Load environment variables & initialize SQLite
load_dotenv()
init_db()

# 3. Inject CSS styling
inject_custom_css()

# 4. Check & Initialize Session States
if "user" not in st.session_state:
    st.session_state.user = None

# 5. Define programmatically routed pages
login_page = st.Page("pages/Login.py", title="Login", icon="🔒")
employee_dashboard = st.Page("pages/Employee_Dashboard.py", title="Employee Dashboard", icon="📋")
create_request = st.Page("pages/Create_Request.py", title="Submit Request", icon="📝")
manager_dashboard = st.Page("pages/Manager_Dashboard.py", title="Manager Dashboard", icon="📥")
admin_dashboard = st.Page("pages/Admin_Dashboard.py", title="Admin Dashboard", icon="🛡️")
analytics_page = st.Page("pages/Analytics.py", title="System Analytics", icon="📊")

# 6. Set routing navigation based on role
if st.session_state.user is None:
    # Force login page only
    pg = st.navigation([login_page], position="hidden")
else:
    role = st.session_state.user.role
    name = st.session_state.user.name
    dept = st.session_state.user.department
    
    # Custom Sidebar profile
    st.sidebar.markdown(f"""
    <div class="premium-card" style="padding: 15px; margin-bottom: 15px; background: rgba(30, 41, 59, 0.4);">
        <div style="font-size: 0.8em; color: #94a3b8; text-transform: uppercase;">Profile</div>
        <div style="font-size: 1.1em; font-weight: 700; color: #f8fafc;">{name}</div>
        <div style="font-size: 0.85em; color: #22d3ee;">Role: {role}</div>
        <div style="font-size: 0.85em; color: #94a3b8;">Dept: {dept}</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Define navigation options by role
    if role == "Employee":
        pg = st.navigation({
            "Workspace": [employee_dashboard, create_request]
        })
    elif role == "Manager":
        pg = st.navigation({
            "Approver Suite": [manager_dashboard],
            "Insights": [analytics_page]
        })
    elif role == "Admin":
        pg = st.navigation({
            "Admin Console": [admin_dashboard],
            "Insights": [analytics_page]
        })
        
    # Standard Sidebar Logout Action
    if st.sidebar.button("Logout", use_container_width=True, type="secondary"):
        db = SessionLocal()
        log_action(db, st.session_state.user.id, "User Logout", f"User {st.session_state.user.email}")
        db.close()
        
        st.session_state.user = None
        st.rerun()

# 7. Execute page script
pg.run()
