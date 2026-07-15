import streamlit as st
from database.database import SessionLocal
from services.classification import classify_request
from services.workflow import submit_request
from utils.constants import CATEGORIES, DEPARTMENTS, PRIORITIES

# Verify login
if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please login to access this page.")
    st.stop()

st.markdown("<h1>📝 Submit a New Request</h1>", unsafe_allow_html=True)
st.markdown("<p style='color: #94a3b8;'>Describe your request below. You can write in natural language and use AI Assist to automatically fill the form.</p>", unsafe_allow_html=True)

# Initialize form session states for pre-filling
if "form_title" not in st.session_state:
    st.session_state.form_title = ""
if "form_desc" not in st.session_state:
    st.session_state.form_desc = ""
if "form_category" not in st.session_state:
    st.session_state.form_category = "General"
if "form_priority" not in st.session_state:
    st.session_state.form_priority = "Medium"
if "form_dept" not in st.session_state:
    st.session_state.form_dept = "General"
if "ai_results" not in st.session_state:
    st.session_state.ai_results = None

# Two-column layout: AI Assist on Left, Main Submit Form on Right
col_left, col_right = st.columns([1, 1.2])

with col_left:
    st.markdown("""
    <div class="premium-card" style="border-left: 4px solid #6366f1;">
        <h4 style="margin-top: 0; color: #f8fafc;">✨ Step 1: AI Assistant (Optional)</h4>
        <p style="font-size: 0.85em; color: #94a3b8;">
            Type your request in plain English (e.g. <i>"I need two days off next week for medical checkups"</i>). 
            Our Gemini AI model will automatically extract details and populate the form fields.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    raw_text = st.text_area(
        "Describe your request in natural language:",
        value=st.session_state.form_desc,
        height=150,
        placeholder="Type here..."
    )
    
    if st.button("⚡ Run AI Assist Analyzer", use_container_width=True):
        if not raw_text.strip():
            st.error("Please enter some description first.")
        else:
            with st.spinner("AI is analyzing request details..."):
                classification = classify_request(raw_text)
                st.session_state.ai_results = classification
                
                # Update form states
                st.session_state.form_desc = raw_text
                st.session_state.form_title = classification.get("suggested_summary", "")
                st.session_state.form_category = classification.get("category", "General")
                st.session_state.form_priority = classification.get("priority", "Medium")
                st.session_state.form_dept = classification.get("suggested_department", "General")
                st.rerun()
                
    # Display AI analysis output if available
    if st.session_state.ai_results:
        res = st.session_state.ai_results
        is_mock = res.get("is_mock", False)
        
        # Warning if mock fallback was triggered
        if is_mock:
            st.sidebar.warning(f"⚠️ Mock AI active: {res.get('mock_reason', 'Check API key')}")
            badge_title = "🤖 Local Keyword Assist"
            badge_color = "#3b82f6"
        else:
            badge_title = "♊ Gemini AI Classified"
            badge_color = "#818cf8"
            
        st.markdown(f"""
        <div class="gemini-assist-box">
            <div style="font-size: 0.85em; font-weight: 700; color: {badge_color}; margin-bottom: 8px;">{badge_title}</div>
            <table style="width: 100%; border: none; font-size: 0.9em; line-height: 1.4;">
                <tr style="background: none;">
                    <td style="border: none; padding: 2px; color: #94a3b8; width: 45%;">Category:</td>
                    <td style="border: none; padding: 2px; font-weight: 600;">{res.get('category')}</td>
                </tr>
                <tr style="background: none;">
                    <td style="border: none; padding: 2px; color: #94a3b8;">Priority:</td>
                    <td style="border: none; padding: 2px; font-weight: 600;">{res.get('priority')}</td>
                </tr>
                <tr style="background: none;">
                    <td style="border: none; padding: 2px; color: #94a3b8;">Suggested Dept:</td>
                    <td style="border: none; padding: 2px; font-weight: 600;">{res.get('suggested_department')}</td>
                </tr>
                <tr style="background: none;">
                    <td style="border: none; padding: 2px; color: #94a3b8;">Summary Title:</td>
                    <td style="border: none; padding: 2px; font-weight: 600;">{res.get('suggested_summary')}</td>
                </tr>
                <tr style="background: none;">
                    <td style="border: none; padding: 2px; color: #94a3b8;">Confidence Score:</td>
                    <td style="border: none; padding: 2px; font-weight: 600; color: #10b981;">{int(res.get('confidence_score', 0) * 100)}%</td>
                </tr>
            </table>
            <div style="font-size: 0.8em; color: #64748b; margin-top: 10px; text-align: center;">
                Form values on the right have been pre-filled. You can modify them before submitting.
            </div>
        </div>
        """, unsafe_allow_html=True)

with col_right:
    st.markdown("""
    <div class="premium-card">
        <h4 style="margin-top: 0; color: #f8fafc;">📝 Step 2: Review and Submit Request</h4>
    </div>
    """, unsafe_allow_html=True)
    
    with st.form("request_submit_form"):
        # Read default values from session state (which may be filled by AI Assist)
        title = st.text_input(
            "Request Title",
            value=st.session_state.form_title,
            placeholder="e.g. Laptop Keyboard replacement"
        )
        
        description = st.text_area(
            "Detailed Description",
            value=st.session_state.form_desc,
            height=120,
            placeholder="Provide a detailed explanation of the issue or request..."
        )
        
        # Select boxes with defaults matched to session state
        cat_index = CATEGORIES.index(st.session_state.form_category) if st.session_state.form_category in CATEGORIES else 0
        category = st.selectbox("Category", CATEGORIES, index=cat_index)
        
        priority_index = PRIORITIES.index(st.session_state.form_priority) if st.session_state.form_priority in PRIORITIES else 0
        priority = st.selectbox("Priority Level", PRIORITIES, index=priority_index)
        
        dept_index = DEPARTMENTS.index(st.session_state.form_dept) if st.session_state.form_dept in DEPARTMENTS else 0
        suggested_department = st.selectbox("Assign to Department", DEPARTMENTS, index=dept_index)
        
        # Attachment placeholder
        st.file_uploader("Upload Attachment (Optional)", type=["png", "jpg", "pdf", "docx", "xlsx"])
        
        st.markdown(f"<small style='color: #64748b;'>Submission Date: {st.session_state.user.department} - {st.session_state.user.name} - Today</small>", unsafe_allow_html=True)
        
        submitted = st.form_submit_button("Submit Request to Routing Engine", use_container_width=True)
        
    if submitted:
        if not title.strip() or not description.strip():
            st.error("Title and Description fields are required.")
        else:
            db = SessionLocal()
            try:
                # Submit request
                new_request = submit_request(
                    db=db,
                    employee_id=st.session_state.user.id,
                    title=title.strip(),
                    description=description.strip(),
                    category=category,
                    priority=priority,
                    suggested_department=suggested_department
                )
                
                if new_request:
                    st.success(f"🎉 Request submitted successfully! Routed to Manager: {new_request.manager.name if new_request.manager else 'Unassigned'}")
                    
                    # Clear form states
                    st.session_state.form_title = ""
                    st.session_state.form_desc = ""
                    st.session_state.form_category = "General"
                    st.session_state.form_priority = "Medium"
                    st.session_state.form_dept = "General"
                    st.session_state.ai_results = None
                    
                    # Rerun to Employee Dashboard
                    # We can use javascript/redirect or just prompt them. Wait, rerun is fine, the user can click in sidebar. Or we can notify them.
                else:
                    st.error("Failed to submit request. Please try again.")
            except Exception as e:
                st.error(f"Error saving request: {e}")
            finally:
                db.close()
