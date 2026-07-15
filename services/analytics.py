import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models import Request, User, ApprovalHistory, AuditLog
from datetime import datetime
from utils.constants import SLA_HOURS

def get_summary_metrics(db: Session) -> dict:
    """Calculate key performance indicators (KPIs) for dashboards."""
    now = datetime.utcnow()
    
    total = db.query(Request).count()
    pending = db.query(Request).filter(Request.status == "Pending").count()
    approved = db.query(Request).filter(Request.status == "Approved").count()
    rejected = db.query(Request).filter(Request.status == "Rejected").count()
    clarification = db.query(Request).filter(Request.status == "Clarification Needed").count()
    
    # Calculate overdue requests
    # Overdue = (Pending/Clarification AND deadline passed) OR (Resolved AND resolved after deadline)
    overdue_count = 0
    all_requests = db.query(Request).all()
    
    for r in all_requests:
        is_overdue = False
        if r.status in ["Pending", "Clarification Needed"]:
            if r.sla_deadline < now:
                is_overdue = True
        else:
            # Find resolution history
            resolution = db.query(ApprovalHistory).filter(
                ApprovalHistory.request_id == r.id,
                ApprovalHistory.decision.in_(["Approved", "Rejected"])
            ).order_by(ApprovalHistory.timestamp.desc()).first()
            if resolution and resolution.timestamp > r.sla_deadline:
                is_overdue = True
        
        if is_overdue:
            overdue_count += 1
            
    sla_compliance = 100.0
    if total > 0:
        # Compliance = (Total - Overdue) / Total
        sla_compliance = ((total - overdue_count) / total) * 100.0
        
    return {
        "total": total,
        "pending": pending,
        "approved": approved,
        "rejected": rejected,
        "clarification": clarification,
        "overdue": overdue_count,
        "sla_compliance": round(sla_compliance, 1)
    }

def get_requests_dataframe(db: Session) -> pd.DataFrame:
    """Return all requests with detailed employee/manager info as a Pandas DataFrame."""
    requests = db.query(Request).all()
    data = []
    now = datetime.utcnow()
    
    for r in requests:
        # Determine actual SLA status
        is_overdue = False
        resolution_time = None
        
        if r.status in ["Pending", "Clarification Needed"]:
            if r.sla_deadline < now:
                is_overdue = True
        else:
            resolution = db.query(ApprovalHistory).filter(
                ApprovalHistory.request_id == r.id,
                ApprovalHistory.decision.in_(["Approved", "Rejected"])
            ).order_by(ApprovalHistory.timestamp.desc()).first()
            
            if resolution:
                resolution_time = resolution.timestamp
                if resolution.timestamp > r.sla_deadline:
                    is_overdue = True
                    
        sla_status = "Overdue" if is_overdue else "On Time"
        
        # Calculate remaining time (in hours)
        if r.status in ["Pending", "Clarification Needed"]:
            remaining_hours = (r.sla_deadline - now).total_seconds() / 3600.0
        else:
            remaining_hours = 0.0  # Already resolved
            
        data.append({
            "id": r.id,
            "title": r.title,
            "description": r.description,
            "category": r.category,
            "priority": r.priority,
            "status": r.status,
            "employee_id": r.employee_id,
            "employee_name": r.employee.name if r.employee else "System",
            "employee_dept": r.employee.department if r.employee else "General",
            "manager_id": r.assigned_manager_id,
            "manager_name": r.manager.name if r.manager else "Unassigned",
            "manager_dept": r.manager.department if r.manager else "N/A",
            "created_date": r.created_date,
            "updated_date": r.updated_date,
            "sla_deadline": r.sla_deadline,
            "sla_status": sla_status,
            "remaining_hours": round(remaining_hours, 1),
            "resolution_time": resolution_time
        })
        
    return pd.DataFrame(data)

def get_manager_stats_dataframe(db: Session) -> pd.DataFrame:
    """Return workload and average response times for all managers."""
    managers = db.query(User).filter(User.role == "Manager").all()
    data = []
    
    for m in managers:
        # Workload (pending requests)
        pending_workload = db.query(Request).filter(
            Request.assigned_manager_id == m.id,
            Request.status.in_(["Pending", "Clarification Needed"])
        ).count()
        
        # Total approvals/rejections
        resolved_count = db.query(ApprovalHistory).join(Request).filter(
            ApprovalHistory.approver_id == m.id,
            ApprovalHistory.decision.in_(["Approved", "Rejected"])
        ).count()
        
        # Average response time (in hours)
        history_entries = db.query(ApprovalHistory).join(Request).filter(
            ApprovalHistory.approver_id == m.id,
            ApprovalHistory.decision.in_(["Approved", "Rejected"])
        ).all()
        
        total_hours = 0.0
        valid_entries = 0
        for h in history_entries:
            req = h.request
            if req and req.created_date:
                diff_hours = (h.timestamp - req.created_date).total_seconds() / 3600.0
                if diff_hours > 0:
                    total_hours += diff_hours
                    valid_entries += 1
                    
        avg_response_hours = (total_hours / valid_entries) if valid_entries > 0 else 0.0
        
        data.append({
            "manager_id": m.id,
            "name": m.name,
            "department": m.department,
            "pending_workload": pending_workload,
            "resolved_count": resolved_count,
            "avg_response_hours": round(avg_response_hours, 2)
        })
        
    return pd.DataFrame(data)

def get_audit_logs_dataframe(db: Session) -> pd.DataFrame:
    """Return all audit logs for admin review."""
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).all()
    data = []
    
    for l in logs:
        data.append({
            "id": l.id,
            "timestamp": l.timestamp,
            "user_email": l.user.email if l.user else "System / Guest",
            "user_name": l.user.name if l.user else "System",
            "user_role": l.user.role if l.user else "System",
            "action": l.action,
            "entity": l.entity,
            "status_details": l.status
        })
        
    return pd.DataFrame(data)
