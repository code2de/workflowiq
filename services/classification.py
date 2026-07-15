import os
import json
import re
import google.generativeai as genai
from utils.constants import CATEGORIES, DEPARTMENTS, PRIORITIES

def classify_request(text: str) -> dict:
    """
    Classify an employee request using Gemini API, with keyword-based fallback if offline or key is missing.
    
    Returns a dict with:
        - category (str)
        - priority (str)
        - suggested_department (str)
        - suggested_summary (str)
        - confidence_score (float)
        - is_mock (bool)
    """
    api_key = os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        return _fallback_classification(text, reason="No GEMINI_API_KEY found in environment.")
        
    try:
        genai.configure(api_key=api_key)
        # Using gemini-1.5-flash as it is highly efficient for classification tasks
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""
        Analyze the following employee request and classify it.
        Request Text: "{text}"

        You must return a JSON object with the following fields:
        1. "category": Choose one of {CATEGORIES}.
        2. "priority": Choose one of {PRIORITIES} based on the urgency and impact described in the text.
        3. "suggested_department": Choose one of {DEPARTMENTS}.
        4. "suggested_summary": A brief, professional title (3-6 words) summarizing the request.
        5. "confidence_score": A float value between 0.0 and 1.0 indicating your confidence.

        Return ONLY the raw JSON object. Do not include markdown code block formatting (like ```json).
        """
        
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        
        # Parse the output
        result = json.loads(response.text.strip())
        
        # Validate returned categories are in constants
        if result.get("category") not in CATEGORIES:
            result["category"] = "General"
        if result.get("suggested_department") not in DEPARTMENTS:
            result["suggested_department"] = "General"
        if result.get("priority") not in PRIORITIES:
            result["priority"] = "Medium"
            
        result["confidence_score"] = float(result.get("confidence_score", 0.85))
        result["is_mock"] = False
        return result

    except Exception as e:
        return _fallback_classification(text, reason=f"Gemini API Error: {str(e)}")


def _fallback_classification(text: str, reason: str) -> dict:
    """Fallback keyword-based classification system when Gemini is unavailable."""
    text_lower = text.lower()
    
    # Defaults
    category = "General"
    department = "General"
    priority = "Medium"
    summary = "General Request"
    confidence = 0.50
    
    # Check for IT Support
    it_keywords = ["laptop", "computer", "battery", "vpn", "password", "account", "software", "hardware", "wifi", "monitor", "email", "server", "access", "screen", "keyboard"]
    # Check for Leave Request
    hr_keywords = ["leave", "pto", "vacation", "sick", "holiday", "absence", "time off", "paternity", "maternity", "hr", "payroll", "medical"]
    # Check for Purchase Request
    finance_keywords = ["buy", "purchase", "order", "invoice", "cost", "price", "budget", "reimbursement", "spend", "license", "subscription", "hardware purchase"]
    # Check for Facilities
    facilities_keywords = ["desk", "chair", "light", "office", "air conditioning", "ac", "broken", "leak", "clean", "badge", "key", "door", "building"]

    # Simple matching
    it_hits = sum(1 for kw in it_keywords if kw in text_lower)
    hr_hits = sum(1 for kw in hr_keywords if kw in text_lower)
    fin_hits = sum(1 for kw in finance_keywords if kw in text_lower)
    fac_hits = sum(1 for kw in facilities_keywords if kw in text_lower)
    
    max_hits = max(it_hits, hr_hits, fin_hits, fac_hits)
    
    if max_hits > 0:
        confidence = min(0.50 + 0.10 * max_hits, 0.90)
        if max_hits == it_hits:
            category = "IT Support"
            department = "IT"
            summary = "IT Support Request"
        elif max_hits == hr_hits:
            category = "Leave Request"
            department = "HR"
            summary = "Leave of Absence Request"
        elif max_hits == fin_hits:
            category = "Purchase Request"
            department = "Finance"
            summary = "Purchase/Reimbursement Request"
        elif max_hits == fac_hits:
            category = "General"
            department = "Facilities"
            summary = "Facilities Service Request"
            
    # Priority heuristics
    urgent_keywords = ["urgent", "urgently", "asap", "broken", "critical", "blocking", "emergency", "swollen", "cracked"]
    if any(kw in text_lower for kw in urgent_keywords):
        priority = "High"
        if "swollen" in text_lower or "emergency" in text_lower:
            priority = "Urgent"
    elif "tomorrow" in text_lower or "next week" in text_lower:
        priority = "Medium"
    else:
        priority = "Low"
        
    # Generate a basic summary based on text length
    cleaned_text = re.sub(r'[^\w\s]', '', text)
    words = cleaned_text.split()
    if words:
        summary = " ".join(words[:4]).capitalize() + "..."
    
    return {
        "category": category,
        "priority": priority,
        "suggested_department": department,
        "suggested_summary": summary,
        "confidence_score": round(confidence, 2),
        "is_mock": True,
        "mock_reason": reason
    }
