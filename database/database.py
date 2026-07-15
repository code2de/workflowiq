import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base, User
from utils.helpers import hash_password

DATABASE_URL = "sqlite:///workflowiq.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialize database and seed data if empty."""
    Base.metadata.create_all(bind=engine)
    seed_database()

def seed_database():
    """Seed initial users if they do not exist."""
    db = SessionLocal()
    try:
        # Check if users already exist
        if db.query(User).count() > 0:
            return

        # Users to seed
        users_to_seed = [
            # Admin
            {
                "name": "Alex Admin",
                "email": "admin@workflowiq.com",
                "password_hash": hash_password("admin123"),
                "department": "General",
                "role": "Admin"
            },
            # Managers
            {
                "name": "Sarah IT-Manager 1",
                "email": "it.manager1@workflowiq.com",
                "password_hash": hash_password("manager123"),
                "department": "IT",
                "role": "Manager"
            },
            {
                "name": "Robert IT-Manager 2",
                "email": "it.manager2@workflowiq.com",
                "password_hash": hash_password("manager123"),
                "department": "IT",
                "role": "Manager"
            },
            {
                "name": "Emily HR-Manager",
                "email": "hr.manager@workflowiq.com",
                "password_hash": hash_password("manager123"),
                "department": "HR",
                "role": "Manager"
            },
            {
                "name": "Michael Finance-Manager",
                "email": "finance.manager@workflowiq.com",
                "password_hash": hash_password("manager123"),
                "department": "Finance",
                "role": "Manager"
            },
            # Employee
            {
                "name": "John Employee",
                "email": "employee@workflowiq.com",
                "password_hash": hash_password("employee123"),
                "department": "IT",
                "role": "Employee"
            }
        ]

        for user_data in users_to_seed:
            user = User(**user_data)
            db.add(user)
        
        db.commit()
        print("Database seeded successfully with initial users.")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()
