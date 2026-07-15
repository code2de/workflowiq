from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    department = Column(String(50), nullable=False)  # e.g., 'IT', 'HR', 'Finance', 'Facilities', 'General'
    role = Column(String(20), nullable=False)         # 'Employee', 'Manager', 'Admin'

    # Relationships
    requests = relationship('Request', back_populates='employee', foreign_keys='Request.employee_id')
    assigned_requests = relationship('Request', back_populates='manager', foreign_keys='Request.assigned_manager_id')
    audit_logs = relationship('AuditLog', back_populates='user')

    def __repr__(self):
        return f"<User(name='{self.name}', email='{self.email}', role='{self.role}')>"


class Request(Base):
    __tablename__ = 'requests'

    id = Column(Integer, primary_key=True, autoincrement=True)
    employee_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(50), nullable=False)     # e.g., 'IT Support', 'Leave Request', 'Purchase Request', 'General'
    priority = Column(String(20), nullable=False)     # 'Low', 'Medium', 'High', 'Urgent'
    status = Column(String(30), default='Pending')    # 'Pending', 'Approved', 'Rejected', 'Clarification Needed'
    assigned_manager_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    created_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    sla_deadline = Column(DateTime, nullable=False)

    # Relationships
    employee = relationship('User', back_populates='requests', foreign_keys=[employee_id])
    manager = relationship('User', back_populates='assigned_requests', foreign_keys=[assigned_manager_id])
    history = relationship('ApprovalHistory', back_populates='request', cascade='all, delete-orphan')

    def __repr__(self):
        return f"<Request(title='{self.title}', status='{self.status}', priority='{self.priority}')>"


class ApprovalHistory(Base):
    __tablename__ = 'approval_histories'

    id = Column(Integer, primary_key=True, autoincrement=True)
    request_id = Column(Integer, ForeignKey('requests.id'), nullable=False)
    approver_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    decision = Column(String(50), nullable=False)     # 'Approved', 'Rejected', 'Clarification Requested'
    comments = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    request = relationship('Request', back_populates='history')
    approver = relationship('User')

    def __repr__(self):
        return f"<ApprovalHistory(request_id={self.request_id}, decision='{self.decision}', timestamp={self.timestamp})>"


class AuditLog(Base):
    __tablename__ = 'audit_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)  # System actions might not have user_id
    action = Column(String(100), nullable=False)     # e.g., 'User Login', 'Request Created', 'Request Assigned', etc.
    entity = Column(String(100), nullable=True)      # e.g., 'Request #5', 'User #3'
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(50), nullable=True)       # 'Success', 'Failure', Info details

    # Relationships
    user = relationship('User', back_populates='audit_logs')

    def __repr__(self):
        return f"<AuditLog(action='{self.action}', entity='{self.entity}', timestamp={self.timestamp})>"
