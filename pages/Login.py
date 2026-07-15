import streamlit as st
from database.database import SessionLocal
from database.models import User
from utils.helpers import verify_password
from services.audit import log_action

class SessionUser:
    def __init__(self, db_user):
        self.id = db_user.id
        self.name = db_user.name
        self.email = db_user.email
        self.department = db_user.department
        self.role = db_user.role

st.markdown("<h1 style='text-align: center;'>⚡ WorkflowIQ</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #94a3b8;'>AI-Augmented Enterprise Approval & Resource Routing System</p>", unsafe_allow_html=True)

# Centered container layout
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.markdown("""
    <div class="premium-card">
        <h3 style="margin-top: 0; text-align: center; color: #f8fafc;">Sign In</h3>
        <p style="text-align: center; font-size: 0.85em; color: #64748b; margin-bottom: 20px;">
            Enter your organization credentials below to access your workflow dashboard.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # login form
    with st.form("login_form", clear_on_submit=False):
        email = st.text_input("Email Address", placeholder="e.g. employee@workflowiq.com")
        password = st.text_input("Password", type="password", placeholder="••••••••")
        submit_button = st.form_submit_button("Authenticate", use_container_width=True)
        
    if submit_button:
        if not email or not password:
            st.error("Please fill in both Email and Password fields.")
        else:
            db = SessionLocal()
            try:
                # Find user
                user = db.query(User).filter(User.email == email.strip().lower()).first()
                
                if user and verify_password(password, user.password_hash):
                    # Audit log login success
                    log_action(db, user.id, "User Login Success", f"User {user.email}")
                    
                    # Store session user
                    st.session_state.user = SessionUser(user)
                    st.success(f"Welcome back, {user.name}!")
                    
                    # Rerun to let st.navigation pick up the correct page list
                    st.rerun()
                else:
                    # Log failure
                    log_action(db, None, "User Login Failed", f"Attempted Email: {email}", status="Failure")
                    st.error("Invalid email or password. Please try again.")
            except Exception as e:
                st.error(f"Database error during authentication: {e}")
            finally:
                db.close()

    # Helpful credentials card for demonstration purposes
    st.markdown("""
    <div style="background: rgba(30, 41, 59, 0.4); border-radius: 8px; padding: 15px; font-size: 0.85em; color: #94a3b8; border: 1px dashed rgba(255,255,255,0.1); margin-top: 20px;">
        <div style="font-weight: 600; margin-bottom: 5px; color: #f8fafc;">💡 MVP Testing Credentials:</div>
        <div>• <b>Employee:</b> employee@workflowiq.com / employee123</div>
        <div>• <b>IT Manager 1:</b> it.manager1@workflowiq.com / manager123</div>
        <div>• <b>HR Manager:</b> hr.manager@workflowiq.com / manager123</div>
        <div>• <b>Finance Manager:</b> finance.manager@workflowiq.com / manager123</div>
        <div>• <b>Admin:</b> admin@workflowiq.com / admin123</div>
    </div>
    """, unsafe_allow_html=True)
