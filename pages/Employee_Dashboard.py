import streamlit as st
from database.database import SessionLocal
from database.models import Request, ApprovalHistory, User
from utils.helpers import get_status_badge, get_priority_badge, format_datetime
from services.audit import log_action
from datetime import datetime

# Double check that user is logged in
if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please login to access this page.")
    st.stop()

db = SessionLocal()
try:
    employee_id = st.session_state.user.id
    
    st.markdown(f"<h1>Welcome back, {st.session_state.user.name} 👋</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8;'>Monitor and manage your submitted requests below.</p>", unsafe_allow_html=True)
    
    # 1. Fetch employee requests
    requests = db.query(Request).filter(Request.employee_id == employee_id).order_by(Request.created_date.desc()).all()
    
    pending_count = sum(1 for r in requests if r.status == "Pending")
    approved_count = sum(1 for r in requests if r.status == "Approved")
    rejected_count = sum(1 for r in requests if r.status == "Rejected")
    clarify_count = sum(1 for r in requests if r.status == "Clarification Needed")
    
    # 2. Key Metrics Row
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    with m_col1:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Pending Reviews</div>
            <div class="metric-value">{pending_count}</div>
        </div>
        """, unsafe_allow_html=True)
    with m_col2:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Approved</div>
            <div class="metric-value">{approved_count}</div>
        </div>
        """, unsafe_allow_html=True)
    with m_col3:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Rejected</div>
            <div class="metric-value">{rejected_count}</div>
        </div>
        """, unsafe_allow_html=True)
    with m_col4:
        st.markdown(f"""
        <div class="premium-card" style="border: 1px solid rgba(6, 182, 212, 0.3);">
            <div class="metric-label" style="color: #22d3ee;">Clarification Requests</div>
            <div class="metric-value" style="background: linear-gradient(135deg, #22d3ee 0%, #3b82f6 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">{clarify_count}</div>
        </div>
        """, unsafe_allow_html=True)

    st.write("---")

    # 3. Create tabs for organization
    tab_active, tab_history = st.tabs(["Active Requests", "Approval History"])
    
    with tab_active:
        active_reqs = [r for r in requests if r.status in ["Pending", "Clarification Needed"]]
        if not active_reqs:
            st.info("You don't have any active pending requests.")
        else:
            for req in active_reqs:
                manager_name = req.manager.name if req.manager else "Unassigned"
                manager_dept = req.manager.department if req.manager else "N/A"
                
                # Check if overdue
                now = datetime.utcnow()
                is_overdue = req.sla_deadline < now
                sla_class = "color: #ef4444;" if is_overdue else "color: #10b981;"
                sla_label = "OVERDUE" if is_overdue else "On Time"
                
                # Format remaining time
                if not is_overdue:
                    diff = req.sla_deadline - now
                    hours = int(diff.total_seconds() // 3600)
                    mins = int((diff.total_seconds() % 3600) // 60)
                    time_remaining = f"{hours}h {mins}m remaining"
                else:
                    diff = now - req.sla_deadline
                    hours = int(diff.total_seconds() // 3600)
                    time_remaining = f"Expired by {hours}h"
                
                # Card Container
                with st.expander(f"📌 {req.title} — Status: {req.status}", expanded=(req.status == "Clarification Needed")):
                    st.markdown(f"""
                    <div style="padding: 10px; border-radius: 8px; background: rgba(30, 41, 59, 0.3); border: 1px solid rgba(255,255,255,0.05); margin-bottom: 15px;">
                        <table style="width: 100%; border: none;">
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8; width: 25%;"><b>Category:</b></td>
                                <td style="border: none; padding: 4px;">{req.category}</td>
                                <td style="border: none; padding: 4px; color: #94a3b8; width: 25%;"><b>Priority:</b></td>
                                <td style="border: none; padding: 4px;">{get_priority_badge(req.priority)}</td>
                            </tr>
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Assigned Manager:</b></td>
                                <td style="border: none; padding: 4px;">{manager_name} ({manager_dept})</td>
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>SLA Deadline:</b></td>
                                <td style="border: none; padding: 4px; {sla_class}"><b>{format_datetime(req.sla_deadline)} ({sla_label})</b><br><small>{time_remaining}</small></td>
                            </tr>
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Submitted On:</b></td>
                                <td style="border: none; padding: 4px;" colspan="3">{format_datetime(req.created_date)}</td>
                            </tr>
                        </table>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.markdown("##### Request Description:")
                    st.write(req.description)
                    
                    # Fetch approval history comments
                    history_entries = db.query(ApprovalHistory).filter(ApprovalHistory.request_id == req.id).order_by(ApprovalHistory.timestamp.desc()).all()
                    
                    if history_entries:
                        st.markdown("##### History & Comments:")
                        for entry in history_entries:
                            approver_name = entry.approver.name if entry.approver else "System"
                            st.markdown(f"""
                            <div style="margin-left: 20px; padding: 8px; border-left: 3px solid #6366f1; background: rgba(99,102,241,0.05); margin-bottom: 8px; border-radius: 0 8px 8px 0;">
                                <small style="color: #94a3b8;"><b>{approver_name}</b> ({entry.decision}) — {format_datetime(entry.timestamp)}</small>
                                <p style="margin: 4px 0 0 0; font-size: 0.95em;">{entry.comments}</p>
                            </div>
                            """, unsafe_allow_html=True)

                    # Interactivity: Respond to Clarification
                    if req.status == "Clarification Needed":
                        st.markdown("---")
                        st.warning("⚠️ Manager requires clarification. Please reply below to resubmit for review.")
                        
                        # Form for resubmission
                        with st.form(key=f"clarify_form_{req.id}"):
                            reply_text = st.text_area("Provide requested details:", placeholder="Add the additional info here...")
                            submit_reply = st.form_submit_button("Submit Clarification Details")
                            
                        if submit_reply:
                            if not reply_text.strip():
                                st.error("Please enter a response before submitting.")
                            else:
                                # Append clarification reply to description
                                new_description = f"{req.description}\n\n--- Employee Clarification ({datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}):\n{reply_text.strip()}"
                                req.description = new_description
                                req.status = "Pending"
                                req.updated_date = datetime.utcnow()
                                
                                # Add history record
                                hist = ApprovalHistory(
                                    request_id=req.id,
                                    approver_id=employee_id,
                                    decision="Clarification Provided",
                                    comments=f"Employee responded: {reply_text[:50]}...",
                                    timestamp=datetime.utcnow()
                                )
                                db.add(hist)
                                
                                # Audit logging
                                log_action(
                                    db=db,
                                    user_id=employee_id,
                                    action="Clarification Submitted",
                                    entity=f"Request #{req.id}",
                                    status="Status updated back to Pending"
                                )
                                db.commit()
                                st.success("Clarification details submitted. Request status is now Pending review.")
                                st.rerun()

    with tab_history:
        resolved_reqs = [r for r in requests if r.status in ["Approved", "Rejected"]]
        if not resolved_reqs:
            st.info("You don't have any resolved requests.")
        else:
            for req in resolved_reqs:
                manager_name = req.manager.name if req.manager else "Unassigned"
                status_html = get_status_badge(req.status)
                priority_html = get_priority_badge(req.priority)
                
                with st.expander(f"📄 {req.title} — Status: {req.status}", expanded=False):
                    st.markdown(f"""
                    <div style="padding: 10px; border-radius: 8px; background: rgba(30, 41, 59, 0.3); border: 1px solid rgba(255,255,255,0.05); margin-bottom: 15px;">
                        <table style="width: 100%; border: none;">
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8; width: 25%;"><b>Category:</b></td>
                                <td style="border: none; padding: 4px;">{req.category}</td>
                                <td style="border: none; padding: 4px; color: #94a3b8; width: 25%;"><b>Priority:</b></td>
                                <td style="border: none; padding: 4px;">{priority_html}</td>
                            </tr>
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Approver:</b></td>
                                <td style="border: none; padding: 4px;">{manager_name}</td>
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>SLA Deadline:</b></td>
                                <td style="border: none; padding: 4px;">{format_datetime(req.sla_deadline)}</td>
                            </tr>
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Decision:</b></td>
                                <td style="border: none; padding: 4px;">{status_html}</td>
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Submitted On:</b></td>
                                <td style="border: none; padding: 4px;">{format_datetime(req.created_date)}</td>
                            </tr>
                        </table>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.markdown("##### Request Description:")
                    st.write(req.description)
                    
                    # Fetch approval comments
                    history_entries = db.query(ApprovalHistory).filter(ApprovalHistory.request_id == req.id).order_by(ApprovalHistory.timestamp.desc()).all()
                    if history_entries:
                        st.markdown("##### Decision History:")
                        for entry in history_entries:
                            approver_name = entry.approver.name if entry.approver else "System"
                            st.markdown(f"""
                            <div style="margin-left: 20px; padding: 8px; border-left: 3px solid #10b981; background: rgba(16,185,129,0.05); margin-bottom: 8px; border-radius: 0 8px 8px 0;">
                                <small style="color: #94a3b8;"><b>{approver_name}</b> ({entry.decision}) — {format_datetime(entry.timestamp)}</small>
                                <p style="margin: 4px 0 0 0; font-size: 0.95em;">{entry.comments}</p>
                            </div>
                            """, unsafe_allow_html=True)

finally:
    db.close()
