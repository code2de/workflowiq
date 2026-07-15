# WorkflowIQ System Constants

DEPARTMENTS = ["IT", "HR", "Finance", "Facilities", "General"]

CATEGORIES = ["IT Support", "Leave Request", "Purchase Request", "General"]

# SLA durations in hours for each category
SLA_HOURS = {
    "IT Support": 24,        # 1 day
    "Leave Request": 48,      # 2 days
    "Purchase Request": 72,   # 3 days
    "General": 48            # 2 days (default fallback)
}

PRIORITIES = ["Low", "Medium", "High", "Urgent"]

STATUS_OPTIONS = ["Pending", "Approved", "Rejected", "Clarification Needed"]
