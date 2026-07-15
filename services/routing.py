from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models import User, Request, ApprovalHistory
from datetime import datetime

def get_manager_workload(db: Session, manager_id: int) -> int:
    """Get the number of pending requests assigned to a manager."""
    return db.query(Request).filter(
        Request.assigned_manager_id == manager_id,
        Request.status.in_(["Pending", "Clarification Needed"])
    ).count()

def get_manager_avg_approval_time(db: Session, manager_id: int) -> float:
    """
    Calculate the average approval/rejection response time in seconds for a manager.
    If the manager has no historical approvals, returns 0.0.
    """
    # Query all history entries for this manager where they approved or rejected
    history_entries = db.query(ApprovalHistory).join(Request).filter(
        ApprovalHistory.approver_id == manager_id,
        ApprovalHistory.decision.in_(["Approved", "Rejected"])
    ).all()
    
    if not history_entries:
        return 0.0
        
    total_seconds = 0.0
    count = 0
    
    for history in history_entries:
        request = history.request
        # Calculate time elapsed between request creation and manager decision
        if request and request.created_date:
            elapsed = (history.timestamp - request.created_date).total_seconds()
            if elapsed > 0:
                total_seconds += elapsed
                count += 1
                
    return (total_seconds / count) if count > 0 else 0.0

def route_request(db: Session, target_department: str) -> User:
    """
    Intelligent routing algorithm:
    1. Find managers in the target department.
    2. Fall back to all managers in the system if none in the target department.
    3. Choose the manager with the fewest pending requests.
    4. Break ties by choosing the manager with the lowest average historical response time.
    """
    # 1. Query managers in the target department
    managers = db.query(User).filter(
        User.role == "Manager",
        User.department == target_department
    ).all()
    
    # Fallback to any manager if none in target department
    if not managers:
        managers = db.query(User).filter(User.role == "Manager").all()
        
    # If still no managers, check for Admin as final fallback
    if not managers:
        managers = db.query(User).filter(User.role == "Admin").all()
        if not managers:
            return None  # No available approvers at all
            
    # Calculate workloads and average times
    manager_metrics = []
    for manager in managers:
        workload = get_manager_workload(db, manager.id)
        avg_time = get_manager_avg_approval_time(db, manager.id)
        manager_metrics.append({
            "manager": manager,
            "workload": workload,
            "avg_time": avg_time
        })
        
    # Sort:
    # First: workload (ascending - fewer pending requests is preferred)
    # Second: avg_time (ascending - faster historical response time is preferred)
    # Note: A manager with no history (avg_time == 0.0) is treated as highly preferred for ties.
    manager_metrics.sort(key=lambda x: (x["workload"], x["avg_time"]))
    
    selected_manager = manager_metrics[0]["manager"]
    return selected_manager
