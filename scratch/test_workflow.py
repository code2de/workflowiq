import sys
import os
from datetime import datetime, timedelta

# Adjust path to import from workspace root
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from database.models import Base, User, Request, ApprovalHistory, AuditLog
from utils.helpers import hash_password, verify_password
from services.classification import classify_request
from services.routing import route_request, get_manager_workload, get_manager_avg_approval_time
from services.workflow import submit_request, process_approval
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DATABASE_URL = "sqlite:///test_workflowiq.db"
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

def test_hashing():
    print("Running Hashing tests...")
    pw = "secret123"
    hashed = hash_password(pw)
    assert verify_password(pw, hashed) is True
    assert verify_password("wrong", hashed) is False
    print("[OK] Hashing tests passed.")

def test_classification():
    print("\nRunning AI Fallback Classification tests...")
    
    # IT Support test
    res1 = classify_request("My laptop keyboard is broken and I cannot log in.")
    print(f"Text 1 -> Category: {res1['category']}, Priority: {res1['priority']}, Dept: {res1['suggested_department']}")
    assert res1['category'] == "IT Support"
    assert res1['suggested_department'] == "IT"
    
    # Leave Request test
    res2 = classify_request("I need to request medical leave for surgery next Tuesday.")
    print(f"Text 2 -> Category: {res2['category']}, Priority: {res2['priority']}, Dept: {res2['suggested_department']}")
    assert res2['category'] == "Leave Request"
    assert res2['suggested_department'] == "HR"
    
    print("[OK] Classification tests passed.")

def test_routing_and_workflow():
    print("\nRunning Routing & Workflow Engine tests...")
    db = TestSessionLocal()
    
    try:
        # Reset database tables for clean test run
        Base.metadata.drop_all(bind=test_engine)
        Base.metadata.create_all(bind=test_engine)
        
        # 1. Seed test users
        employee = User(name="John Employee", email="employee@workflowiq.com", password_hash=hash_password("emp123"), department="IT", role="Employee")
        mgr_it1 = User(name="Sarah IT-Mgr 1", email="sarah.it@workflowiq.com", password_hash=hash_password("mgr123"), department="IT", role="Manager")
        mgr_it2 = User(name="Robert IT-Mgr 2", email="robert.it@workflowiq.com", password_hash=hash_password("mgr123"), department="IT", role="Manager")
        admin = User(name="Alex Admin", email="admin@workflowiq.com", password_hash=hash_password("admin123"), department="General", role="Admin")
        
        db.add_all([employee, mgr_it1, mgr_it2, admin])
        db.commit()
        
        # Refresh to get IDs
        db.refresh(employee)
        db.refresh(mgr_it1)
        db.refresh(mgr_it2)
        
        print(f"Users seeded. Employee ID: {employee.id}, Mgr1 ID: {mgr_it1.id}, Mgr2 ID: {mgr_it2.id}")
        
        # Test Case 1: Equal workload (both 0 pending).
        # Should route to Sarah IT-Mgr 1 or Robert IT-Mgr 2. Let's see who is selected.
        selected_mgr = route_request(db, "IT")
        print(f"Equal workload (0 requests): routed to {selected_mgr.name}")
        assert selected_mgr.id in [mgr_it1.id, mgr_it2.id]
        
        # Test Case 2: Load workload.
        # Assign 1 pending request to Sarah (mgr_it1).
        req1 = Request(
            employee_id=employee.id,
            title="Request 1",
            description="Laptop broken",
            category="IT Support",
            priority="High",
            status="Pending",
            assigned_manager_id=mgr_it1.id,
            sla_deadline=datetime.utcnow() + timedelta(hours=24)
        )
        db.add(req1)
        db.commit()
        
        # Now, Sarah has 1 pending request, Robert has 0.
        # Next request for IT should route to Robert.
        selected_mgr = route_request(db, "IT")
        print(f"Workload (Sarah: 1, Robert: 0): routed to {selected_mgr.name}")
        assert selected_mgr.id == mgr_it2.id
        
        # Test Case 3: Workload tie-breaker (both have 1 pending request).
        # Add a request to Robert (mgr_it2) so workload is equal (1 each).
        req2 = Request(
            employee_id=employee.id,
            title="Request 2",
            description="Software license",
            category="IT Support",
            priority="Medium",
            status="Pending",
            assigned_manager_id=mgr_it2.id,
            sla_deadline=datetime.utcnow() + timedelta(hours=24)
        )
        db.add(req2)
        db.commit()
        
        # Workloads are equal (1 pending request each).
        # We need to test tie-breaker: historical average response times.
        # Let's seed past resolved requests for both managers.
        # Sarah resolved a request in 10 hours.
        req_sarah_past = Request(
            employee_id=employee.id,
            title="Sarah Past Request",
            description="Done",
            category="IT Support",
            priority="Medium",
            status="Approved",
            assigned_manager_id=mgr_it1.id,
            created_date=datetime.utcnow() - timedelta(hours=20),
            sla_deadline=datetime.utcnow() + timedelta(hours=24)
        )
        db.add(req_sarah_past)
        db.commit()
        db.refresh(req_sarah_past)
        
        hist_sarah = ApprovalHistory(
            request_id=req_sarah_past.id,
            approver_id=mgr_it1.id,
            decision="Approved",
            comments="Approved in 10h",
            timestamp=datetime.utcnow() - timedelta(hours=10) # 10 hours after created_date
        )
        db.add(hist_sarah)
        db.commit()
        
        # Robert resolved a request in 2 hours (faster).
        req_robert_past = Request(
            employee_id=employee.id,
            title="Robert Past Request",
            description="Done",
            category="IT Support",
            priority="Medium",
            status="Approved",
            assigned_manager_id=mgr_it2.id,
            created_date=datetime.utcnow() - timedelta(hours=20),
            sla_deadline=datetime.utcnow() + timedelta(hours=24)
        )
        db.add(req_robert_past)
        db.commit()
        db.refresh(req_robert_past)
        
        hist_robert = ApprovalHistory(
            request_id=req_robert_past.id,
            approver_id=mgr_it2.id,
            decision="Approved",
            comments="Approved in 2h",
            timestamp=datetime.utcnow() - timedelta(hours=18) # 2 hours after created_date
        )
        db.add(hist_robert)
        db.commit()
        
        # Verify calculated response times
        time_sarah = get_manager_avg_approval_time(db, mgr_it1.id)
        time_robert = get_manager_avg_approval_time(db, mgr_it2.id)
        print(f"Sarah Avg response time: {time_sarah/3600:.1f} hours")
        print(f"Robert Avg response time: {time_robert/3600:.1f} hours")
        
        assert abs(time_sarah - 36000.0) < 10.0 # ~10 hours in seconds
        assert abs(time_robert - 7200.0) < 10.0 # ~2 hours in seconds
        
        # Now workloads are Sarah: 1 pending, Robert: 1 pending.
        # Average response times are Sarah: 10h, Robert: 2h.
        # Tie-breaker should route to Robert because his average response time is lower.
        selected_mgr = route_request(db, "IT")
        print(f"Tie-breaker (Workload 1-1, Sarah avg: 10h, Robert avg: 2h): routed to {selected_mgr.name}")
        assert selected_mgr.id == mgr_it2.id
        
        # Test Case 4: Complete Submit & Approval Process
        print("Submitting request via workflow service...")
        submitted_req = submit_request(
            db=db,
            employee_id=employee.id,
            title="New Laptop Battery Request",
            description="My laptop battery is swelling up and is dangerous.",
            category="IT Support",
            priority="Urgent",
            suggested_department="IT"
        )
        assert submitted_req is not None
        # Verify it went to Robert (who has the better tie-breaker)
        assert submitted_req.assigned_manager_id == mgr_it2.id
        assert submitted_req.status == "Pending"
        
        print("Processing approval via workflow service...")
        updated_req = process_approval(
            db=db,
            request_id=submitted_req.id,
            approver_id=mgr_it2.id,
            decision="Approved",
            comments="Battery replacement approved immediately. Contact IT desk."
        )
        assert updated_req.status == "Approved"
        
        # Check audit log contains entries
        audit_count = db.query(AuditLog).count()
        print(f"Audit log entries written: {audit_count}")
        assert audit_count > 0
        
        print("[OK] Routing & Workflow Engine tests passed.")
        
    finally:
        db.close()

if __name__ == "__main__":
    print("Starting automated tests...")
    test_hashing()
    test_classification()
    test_routing_and_workflow()
    print("\n[SUCCESS] ALL TESTS COMPLETED SUCCESSFULLY!")
