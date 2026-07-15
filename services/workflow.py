from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from database.models import Request, ApprovalHistory, User
from utils.constants import SLA_HOURS
from services.routing import route_request
from services.audit import log_action

def submit_request(
    db: Session,
    employee_id: int,
    title: str,
    description: str,
    category: str,
    priority: str,
    suggested_department: str
) -> Request:
    """
    Creates a new request, calculates SLA, runs routing, and logs audit events.
    """
    try:
        # Calculate SLA deadline
        sla_hours = SLA_HOURS.get(category, 48)  # default 48h
        created_time = datetime.utcnow()
        sla_deadline = created_time + timedelta(hours=sla_hours)
        
        # Route to manager
        assigned_manager = route_request(db, suggested_department)
        assigned_manager_id = assigned_manager.id if assigned_manager else None
        
        # Create request
        request = Request(
            employee_id=employee_id,
            title=title,
            description=description,
            category=category,
            priority=priority,
            status="Pending",
            assigned_manager_id=assigned_manager_id,
            created_date=created_time,
            updated_date=created_time,
            sla_deadline=sla_deadline
        )
        
        db.add(request)
        db.commit()
        db.refresh(request)
        
        # Audit log: request created
        log_action(
            db=db,
            user_id=employee_id,
            action="Request Created",
            entity=f"Request #{request.id}",
            status=f"Title: {title[:30]}... | Category: {category}"
        )
        
        # Audit log: request assigned
        if assigned_manager:
            log_action(
                db=db,
                user_id=None,  # System action
                action="Request Assigned",
                entity=f"Request #{request.id}",
                status=f"Assigned to: {assigned_manager.name} ({assigned_manager.department})"
            )
        else:
            log_action(
                db=db,
                user_id=None,
                action="Request Assignment Failed",
                entity=f"Request #{request.id}",
                status="No managers available in the system."
            )
            
        return request
        
    except Exception as e:
        db.rollback()
        print(f"Error submitting request: {e}")
        return None

def process_approval(
    db: Session,
    request_id: int,
    approver_id: int,
    decision: str,  # 'Approved', 'Rejected', 'Clarification Requested'
    comments: str
) -> Request:
    """
    Processes a manager's decision on a request, records history, updates status, and logs audit events.
    """
    try:
        # Load request
        request = db.query(Request).filter(Request.id == request_id).first()
        if not request:
            raise ValueError(f"Request with ID {request_id} not found.")
            
        # Update request status
        new_status = "Pending"
        audit_action = ""
        
        if decision == "Approved":
            new_status = "Approved"
            audit_action = "Request Approved"
        elif decision == "Rejected":
            new_status = "Rejected"
            audit_action = "Request Rejected"
        elif decision == "Clarification Requested":
            new_status = "Clarification Needed"
            audit_action = "Clarification Requested"
        else:
            raise ValueError(f"Invalid decision type: {decision}")
            
        request.status = new_status
        request.updated_date = datetime.utcnow()
        
        # Create approval history record
        history = ApprovalHistory(
            request_id=request_id,
            approver_id=approver_id,
            decision=decision,
            comments=comments,
            timestamp=datetime.utcnow()
        )
        db.add(history)
        
        db.commit()
        db.refresh(request)
        
        # Audit log
        approver = db.query(User).filter(User.id == approver_id).first()
        approver_name = approver.name if approver else f"User #{approver_id}"
        log_action(
            db=db,
            user_id=approver_id,
            action=audit_action,
            entity=f"Request #{request_id}",
            status=f"Decision by: {approver_name} | Comments: {comments[:40]}..."
        )
        
        return request
        
    except Exception as e:
        db.rollback()
        print(f"Error processing approval: {e}")
        raise e
