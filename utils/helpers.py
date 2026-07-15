import hashlib
import streamlit as st
from datetime import datetime

# Simple password hashing with SHA-256 and static salt for MVP
SALT = "workflowiq_secure_salt_2026_!"

def hash_password(password: str) -> str:
    """Hash a password using SHA-256 and a constant salt."""
    salted = f"{password}{SALT}".encode('utf-8')
    return hashlib.sha256(salted).hexdigest()

def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against its SHA-256 hash."""
    return hash_password(password) == hashed_password

def format_datetime(dt: datetime) -> str:
    """Format datetime for display in the UI."""
    if not dt:
        return "N/A"
    return dt.strftime("%Y-%m-%d %H:%M")

def get_status_badge(status: str) -> str:
    """Generate HTML for a styled status badge."""
    colors = {
        "Pending": ("#f59e0b", "rgba(245, 158, 11, 0.1)", "Pending"),
        "Approved": ("#10b981", "rgba(16, 185, 129, 0.1)", "Approved"),
        "Rejected": ("#ef4444", "rgba(239, 68, 68, 0.1)", "Rejected"),
        "Clarification Needed": ("#06b6d4", "rgba(6, 182, 212, 0.1)", "Clarification")
    }
    color, bg, label = colors.get(status, ("#6b7280", "rgba(107, 114, 128, 0.1)", status))
    return f'<span style="color: {color}; background-color: {bg}; border: 1px solid {color}; border-radius: 4px; padding: 2px 8px; font-weight: 600; font-size: 0.85em; display: inline-block;">{label}</span>'

def get_priority_badge(priority: str) -> str:
    """Generate HTML for a styled priority badge."""
    colors = {
        "Low": ("#94a3b8", "rgba(148, 163, 184, 0.1)"),
        "Medium": ("#3b82f6", "rgba(59, 130, 246, 0.1)"),
        "High": ("#f97316", "rgba(249, 115, 22, 0.1)"),
        "Urgent": ("#ef4444", "rgba(239, 68, 68, 0.1)")
    }
    color, bg = colors.get(priority, ("#94a3b8", "rgba(148, 163, 184, 0.1)"))
    return f'<span style="color: {color}; background-color: {bg}; border: 1px solid {color}; border-radius: 4px; padding: 2px 8px; font-weight: 600; font-size: 0.85em; display: inline-block;">{priority}</span>'

def inject_custom_css():
    """Inject premium custom CSS styles into the Streamlit application."""
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
        
        /* Apply global typography */
        html, body, [class*="css"], .stMarkdown {
            font-family: 'Outfit', sans-serif !important;
        }

        /* Set premium background color and glow */
        .stApp {
            background-color: #0b0f19;
            background-image: radial-gradient(circle at 10% 20%, rgba(99, 102, 241, 0.08) 0%, transparent 40%),
                              radial-gradient(circle at 90% 80%, rgba(6, 182, 212, 0.08) 0%, transparent 40%);
            color: #f8fafc;
        }

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background-color: #0f172a !important;
            border-right: 1px solid rgba(255, 255, 255, 0.05);
        }

        /* Glassmorphism Premium Card Styling */
        .premium-card {
            background: rgba(15, 23, 42, 0.6);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 20px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        }

        /* Stat numbers styling */
        .metric-value {
            font-size: 2.25rem;
            font-weight: 700;
            background: linear-gradient(135deg, #818cf8 0%, #22d3ee 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-top: 4px;
            margin-bottom: 4px;
        }
        
        .metric-label {
            font-size: 0.875rem;
            color: #94a3b8;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        /* Styled Submit Buttons */
        div.stButton > button {
            background: linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%) !important;
            color: #ffffff !important;
            font-weight: 600 !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 10px 24px !important;
            transition: all 0.3s ease !important;
            box-shadow: 0 4px 14px 0 rgba(79, 70, 229, 0.4) !important;
        }
        
        div.stButton > button:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 6px 20px 0 rgba(6, 182, 212, 0.5) !important;
            color: #ffffff !important;
        }

        /* Secondary actions button */
        div[data-testid="stFormSubmitButton"] > button {
            background: linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%) !important;
        }

        /* Headers styling */
        h1, h2, h3 {
            font-weight: 700 !important;
            letter-spacing: -0.02em !important;
        }
        
        h1 {
            background: linear-gradient(135deg, #ffffff 0%, #cbd5e1 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        /* Table header customizations */
        th {
            background-color: #1e293b !important;
            color: #f1f5f9 !important;
        }

        /* Inputs styled */
        div[data-baseweb="input"] {
            background-color: #1e293b !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            border-radius: 8px !important;
        }
        
        div[data-baseweb="textarea"] {
            background-color: #1e293b !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            border-radius: 8px !important;
        }

        /* Gemini AI assist box */
        .gemini-assist-box {
            background: rgba(99, 102, 241, 0.1);
            border: 1px solid rgba(99, 102, 241, 0.2);
            border-radius: 12px;
            padding: 18px;
            margin-top: 12px;
            margin-bottom: 12px;
        }

        </style>
    """, unsafe_allow_html=True)
