from sqlalchemy.orm import Session
from database.models import AuditLog
from datetime import datetime

def log_action(db: Session, user_id: int, action: str, entity: str = None, status: str = "Success") -> AuditLog:
    """
    Log an event into the audit log.
    
    Args:
        db: SQLAlchemy database session.
        user_id: The ID of the user performing the action (or None for system-level actions).
        action: The description of the action (e.g., 'User Login').
        entity: The affected entity (e.g., 'Request #5').
        status: The outcome or extra info ('Success', 'Failure', 'Info').
    """
    try:
        log_entry = AuditLog(
            user_id=user_id,
            action=action,
            entity=entity,
            timestamp=datetime.utcnow(),
            status=status
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)
        return log_entry
    except Exception as e:
        db.rollback()
        print(f"Failed to write audit log: {e}")
        return None
