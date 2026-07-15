# WorkflowIQ: AI-Augmented Approval & Resource Routing System (MVP)

WorkflowIQ is an enterprise workflow automation platform designed to simplify and automate internal approval processes. It replaces emails and spreadsheet trackers with a centralized system that intelligently classifies requests, assigns them to appropriate department managers based on active workload, tracks response deadlines (SLAs), and records complete audit logs.

---

## deployed live on Streamlit : https://workflowiq.streamlit.app/

## ⚡ Key MVP Features

1. **Role-Based Workspaces**: Multi-page app showing tailored dashboards for Employees, Managers, and Admins.
2. **AI-Assisted Request Submission**: Employees describe requests in natural language. Gemini AI extracts the request's category, priority, department, and a suggested summary. A regex-based fallback covers offline/missing API key states.
3. **Intelligent Workload Routing**: Auto-routes incoming requests to department managers with the lowest pending workload. Ties are broken using each manager's average historical response time.
4. **Interactive Action Cycle**: Managers review details and make actions (*Approve*, *Reject*, or *Request Clarification*). Employees see queries on their dashboard and can reply to resubmit.
5. **Business Intelligence (BI) Analytics**: Beautiful dark-themed analytics built with Plotly displaying SLA compliance, request distribution, and manager workloads.
6. **Detailed Audit Trails**: System logs and timestamps logins, creations, routings, comments, and decision outcomes.

---

## 🛠️ Technology Stack

* **Frontend & Navigation**: Streamlit (programmatic routing via `st.navigation`)
* **Database**: SQLite (SQLAlchemy ORM)
* **Visualizations**: Plotly Express & Plotly Graph Objects
* **Artificial Intelligence**: Google Gemini API (`google-generativeai`)
* **Security & Configuration**: SHA-256 password hashing, `python-dotenv`

---

## ⚙️ Quick Start Guide

### 1. Prerequisites
Ensure you have Python 3.10+ installed.

### 2. Setup Virtual Environment
Run the following commands in your terminal:
```bash
# Clone/navigate to directory
cd d:/careerProjects/workflowai

# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Install project dependencies
pip install -r requirements.txt
```

### 3. Add Gemini API Key (Optional)
Create a `.env` file in the root folder and add your key:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
```
*Note: If the key is not found, the app activates a rule-based mock analyzer that parses text keywords to provide realistic predictions so you can test the system fully.*

### 4. Run Automated Test Suite
To verify the routing logic, tie-breakers, and database logging function correctly, run:
```bash
python scratch/test_workflow.py
```

### 5. Launch Application
Start the Streamlit dev server:
```bash
streamlit run app.py
```

---

## 🔑 Demo Login Credentials

The database is seeded automatically with the following credentials on first startup:

| Account Type | Email Address | Password | Department |
| :--- | :--- | :--- | :--- |
| **Employee** | `employee@workflowiq.com` | `employee123` | IT |
| **IT Manager 1** | `it.manager1@workflowiq.com` | `manager123` | IT |
| **IT Manager 2** | `it.manager2@workflowiq.com` | `manager123` | IT |
| **HR Manager** | `hr.manager@workflowiq.com` | `manager123` | HR |
| **Finance Manager** | `finance.manager@workflowiq.com` | `manager123` | Finance |
| **Admin** | `admin@workflowiq.com` | `admin123` | General |

---

## 📂 Project Architecture

```
WorkflowIQ/
│
├── app.py                      # Main entrypoint, handles authentication & navigation
├── requirements.txt            # Dependency listings
├── workflowiq.db               # SQLite database file (created on startup)
│
├── pages/                      # Programmatically routed dashboard screens
│   ├── Login.py                # Premium Sign In page
│   ├── Employee_Dashboard.py   # Request tracking and clarification responses
│   ├── Create_Request.py       # Submission form integrated with Gemini AI assist
│   ├── Manager_Dashboard.py    # Request review controls & response times
│   ├── Admin_Dashboard.py      # System config, user directory & global audits
│   └── Analytics.py            # Business intelligence reports & Plotly charts
│
├── database/                   # Data modeling
│   ├── models.py               # Declarative SQLAlchemy models (User, Request, etc.)
│   └── database.py             # Session configs and seed functions
│
├── services/                   # Business logic layers
│   ├── classification.py       # Gemini API client & regex keyword parser
│   ├── routing.py              # Workload-based tie-breaker routing engine
│   ├── workflow.py             # Request submission & approval workflows
│   ├── analytics.py            # KPI aggregation
│   └── audit.py                # Database logger
│
├── utils/                      # Utilities
│   ├── helpers.py              # Password hashing & CSS page design styles
│   └── constants.py            # Department categories & SLA times
│
└── scratch/                    # Sandbox scripts
    └── test_workflow.py        # Backend verification tests
```
