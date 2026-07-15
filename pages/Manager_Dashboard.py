import streamlit as st
from database.database import SessionLocal
from database.models import Request, ApprovalHistory, User
from utils.helpers import get_status_badge, get_priority_badge, format_datetime
from services.workflow import process_approval
from services.analytics import get_manager_stats_dataframe
from datetime import datetime

# Verify login and manager role
if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please login to access this page.")
    st.stop()

if st.session_state.user.role not in ["Manager", "Admin"]:
    st.error("Access Denied: You do not have manager permissions.")
    st.stop()

db = SessionLocal()
try:
    manager_id = st.session_state.user.id
    
    st.markdown(f"<h1>Manager Approvals Desk 💼</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color: #94a3b8;'>Review and route requests assigned to your queue. Logged in as <b>{st.session_state.user.name}</b></p>", unsafe_allow_html=True)

    # 1. Fetch Manager Requests
    assigned_requests = db.query(Request).filter(Request.assigned_manager_id == manager_id).order_by(Request.created_date.desc()).all()
    
    pending_action = [r for r in assigned_requests if r.status == "Pending"]
    awaiting_clarify = [r for r in assigned_requests if r.status == "Clarification Needed"]
    past_decisions = [r for r in assigned_requests if r.status in ["Approved", "Rejected"]]
    
    # 2. Compute Manager Specific KPIs
    now = datetime.utcnow()
    overdue_count = 0
    total_resolved = len(past_decisions)
    on_time_resolved = 0
    
    for r in assigned_requests:
        is_overdue = False
        if r.status in ["Pending", "Clarification Needed"]:
            if r.sla_deadline < now:
                is_overdue = True
        else:
            # Resolution time from history
            res = db.query(ApprovalHistory).filter(
                ApprovalHistory.request_id == r.id,
                ApprovalHistory.decision.in_(["Approved", "Rejected"])
            ).order_by(ApprovalHistory.timestamp.desc()).first()
            if res:
                if res.timestamp > r.sla_deadline:
                    is_overdue = True
                else:
                    on_time_resolved += 1
            else:
                if r.updated_date > r.sla_deadline:
                    is_overdue = True
                else:
                    on_time_resolved += 1
                    
        if is_overdue:
            overdue_count += 1
            
    sla_compliance = 100.0
    if (total_resolved) > 0:
        sla_compliance = (on_time_resolved / total_resolved) * 100.0
        
    # 3. Render Metric Cards
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    with m_col1:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Needs My Action</div>
            <div class="metric-value" style="color: #f59e0b;">{len(pending_action)}</div>
        </div>
        """, unsafe_allow_html=True)
    with m_col2:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Pending Clarification</div>
            <div class="metric-value">{len(awaiting_clarify)}</div>
        </div>
        """, unsafe_allow_html=True)
    with m_col3:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Resolved Decisions</div>
            <div class="metric-value" style="color: #10b981;">{total_resolved}</div>
        </div>
        """, unsafe_allow_html=True)
    with m_col4:
        st.markdown(f"""
        <div class="premium-card" style="border: 1px solid {'rgba(239, 68, 68, 0.3)' if overdue_count > 0 else 'rgba(16, 185, 129, 0.3)'};">
            <div class="metric-label">Overdue & Warning</div>
            <div class="metric-value" style="color: {'#ef4444' if overdue_count > 0 else '#10b981'};">{overdue_count}</div>
        </div>
        """, unsafe_allow_html=True)

    st.write("---")

    # 4. Display Tabs
    tab_action, tab_clarify, tab_resolved = st.tabs([
        f"Needs Action ({len(pending_action)})", 
        f"Awaiting Clarification ({len(awaiting_clarify)})", 
        f"Past Decisions ({len(past_decisions)})"
    ])
    
    with tab_action:
        if not pending_action:
            st.info("No pending requests require your approval action.")
        else:
            for req in pending_action:
                # Check overdue status
                is_overdue = req.sla_deadline < now
                sla_class = "color: #ef4444;" if is_overdue else "color: #10b981;"
                sla_label = "OVERDUE" if is_overdue else "On Time"
                
                if not is_overdue:
                    diff = req.sla_deadline - now
                    hours = int(diff.total_seconds() // 3600)
                    time_remaining = f"{hours}h remaining"
                else:
                    diff = now - req.sla_deadline
                    hours = int(diff.total_seconds() // 3600)
                    time_remaining = f"Expired by {hours}h"
                
                with st.expander(f"⚠️ Action Required: {req.title} (From: {req.employee.name})"):
                    st.markdown(f"""
                    <div style="padding: 10px; border-radius: 8px; background: rgba(30, 41, 59, 0.3); border: 1px solid rgba(255,255,255,0.05); margin-bottom: 15px;">
                        <table style="width: 100%; border: none; font-size: 0.9em;">
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8; width: 25%;"><b>Requester:</b></td>
                                <td style="border: none; padding: 4px;">{req.employee.name} ({req.employee.email})</td>
                                <td style="border: none; padding: 4px; color: #94a3b8; width: 25%;"><b>Department:</b></td>
                                <td style="border: none; padding: 4px;">{req.employee.department}</td>
                            </tr>
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Category:</b></td>
                                <td style="border: none; padding: 4px;">{req.category}</td>
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Priority:</b></td>
                                <td style="border: none; padding: 4px;">{get_priority_badge(req.priority)}</td>
                            </tr>
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>SLA Deadline:</b></td>
                                <td style="border: none; padding: 4px; {sla_class}"><b>{format_datetime(req.sla_deadline)} ({sla_label})</b> - <small>{time_remaining}</small></td>
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Submitted On:</b></td>
                                <td style="border: none; padding: 4px;">{format_datetime(req.created_date)}</td>
                            </tr>
                        </table>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.markdown("##### Request Details:")
                    st.write(req.description)
                    
                    # Display history (if employee has already clarified)
                    history_entries = db.query(ApprovalHistory).filter(ApprovalHistory.request_id == req.id).order_by(ApprovalHistory.timestamp.desc()).all()
                    if history_entries:
                        st.markdown("##### History & Trail:")
                        for entry in history_entries:
                            actor_name = entry.approver.name if entry.approver else "System"
                            border_color = "#3b82f6" if entry.decision == "Clarification Provided" else "#6366f1"
                            st.markdown(f"""
                            <div style="margin-left: 20px; padding: 8px; border-left: 3px solid {border_color}; background: rgba(255,255,255,0.02); margin-bottom: 8px; border-radius: 0 8px 8px 0;">
                                <small style="color: #94a3b8;"><b>{actor_name}</b> ({entry.decision}) — {format_datetime(entry.timestamp)}</small>
                                <p style="margin: 4px 0 0 0; font-size: 0.95em;">{entry.comments}</p>
                            </div>
                            """, unsafe_allow_html=True)

                    # Decision Form
                    st.markdown("##### Action Dashboard Decision:")
                    with st.form(key=f"decision_form_{req.id}"):
                        decision_choice = st.radio(
                            "Select Action",
                            ["Approved", "Rejected", "Clarification Requested"],
                            horizontal=True,
                            key=f"choice_{req.id}"
                        )
                        comments_text = st.text_area(
                            "Reasoning / Comments:",
                            placeholder="Provide details about your decision...",
                            key=f"comments_{req.id}"
                        )
                        submit_decision = st.form_submit_button("Submit Decision Outcome")
                        
                    if submit_decision:
                        if not comments_text.strip():
                            st.error("Please add review comments explaining your decision.")
                        else:
                            # Process approval
                            process_approval(
                                db=db,
                                request_id=req.id,
                                approver_id=manager_id,
                                decision=decision_choice,
                                comments=comments_text.strip()
                            )
                            st.success(f"Outcome submitted successfully: {decision_choice}")
                            st.rerun()

    with tab_clarify:
        if not awaiting_clarify:
            st.info("No requests in your queue are currently awaiting clarification.")
        else:
            for req in awaiting_clarify:
                with st.expander(f"⏳ Clarification Needed: {req.title} (Requester: {req.employee.name})"):
                    st.markdown(f"**Submitted On:** {format_datetime(req.created_date)}")
                    st.markdown(f"**Category:** {req.category} | **Priority:** {get_priority_badge(req.priority)}")
                    st.markdown("**Request Details:**")
                    st.write(req.description)
                    
                    # Fetch comments
                    history_entries = db.query(ApprovalHistory).filter(ApprovalHistory.request_id == req.id).order_by(ApprovalHistory.timestamp.desc()).all()
                    if history_entries:
                        st.markdown("**Comments History:**")
                        for entry in history_entries:
                            actor_name = entry.approver.name if entry.approver else "System"
                            st.markdown(f"""
                            <div style="margin-left: 20px; padding: 8px; border-left: 3px solid #eab308; background: rgba(234,179,8,0.05); margin-bottom: 8px; border-radius: 0 8px 8px 0;">
                                <small style="color: #94a3b8;"><b>{actor_name}</b> ({entry.decision}) — {format_datetime(entry.timestamp)}</small>
                                <p style="margin: 4px 0 0 0; font-size: 0.95em;">{entry.comments}</p>
                            </div>
                            """, unsafe_allow_html=True)

    with tab_resolved:
        if not past_decisions:
            st.info("You haven't resolved any requests yet.")
        else:
            for req in past_decisions:
                status_badge = get_status_badge(req.status)
                priority_badge = get_priority_badge(req.priority)
                with st.expander(f"📄 {req.title} — Requester: {req.employee.name} | {req.status}"):
                    st.markdown(f"""
                    <div style="padding: 10px; border-radius: 8px; background: rgba(30, 41, 59, 0.3); border: 1px solid rgba(255,255,255,0.05); margin-bottom: 15px;">
                        <table style="width: 100%; border: none; font-size: 0.9em;">
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8; width: 25%;"><b>Requester:</b></td>
                                <td style="border: none; padding: 4px;">{req.employee.name}</td>
                                <td style="border: none; padding: 4px; color: #94a3b8; width: 25%;"><b>Category:</b></td>
                                <td style="border: none; padding: 4px;">{req.category}</td>
                            </tr>
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Decision Outcome:</b></td>
                                <td style="border: none; padding: 4px;">{status_badge}</td>
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Priority:</b></td>
                                <td style="border: none; padding: 4px;">{priority_badge}</td>
                            </tr>
                            <tr style="background: none;">
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>SLA Deadline:</b></td>
                                <td style="border: none; padding: 4px;">{format_datetime(req.sla_deadline)}</td>
                                <td style="border: none; padding: 4px; color: #94a3b8;"><b>Submitted On:</b></td>
                                <td style="border: none; padding: 4px;">{format_datetime(req.created_date)}</td>
                            </tr>
                        </table>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.markdown("**Request Description:**")
                    st.write(req.description)
                    
                    # Decisional comments
                    history_entries = db.query(ApprovalHistory).filter(ApprovalHistory.request_id == req.id).order_by(ApprovalHistory.timestamp.desc()).all()
                    if history_entries:
                        st.markdown("**Comments & History:**")
                        for entry in history_entries:
                            actor_name = entry.approver.name if entry.approver else "System"
                            st.markdown(f"""
                            <div style="margin-left: 20px; padding: 8px; border-left: 3px solid #10b981; background: rgba(16,185,129,0.05); margin-bottom: 8px; border-radius: 0 8px 8px 0;">
                                <small style="color: #94a3b8;"><b>{actor_name}</b> ({entry.decision}) — {format_datetime(entry.timestamp)}</small>
                                <p style="margin: 4px 0 0 0; font-size: 0.95em;">{entry.comments}</p>
                            </div>
                            """, unsafe_allow_html=True)

finally:
    db.close()
