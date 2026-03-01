"""
Logger Module - Compliance Logging for Internship Outreach
Execution Layer - Deterministic logging operations
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional
import uuid

# Paths
BASE_DIR = Path(__file__).parent.parent
TMP_DIR = BASE_DIR / ".tmp"
SENT_LOG = TMP_DIR / "sent_log.json"
DO_NOT_CONTACT = TMP_DIR / "do_not_contact.json"
RESPONSES_LOG = TMP_DIR / "responses.json"


def ensure_tmp_dir():
    """Ensure .tmp directory exists."""
    TMP_DIR.mkdir(exist_ok=True)


def load_json(filepath: Path) -> list:
    """Load JSON file or return empty list."""
    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_json(filepath: Path, data: list):
    """Save data to JSON file."""
    ensure_tmp_dir()
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, default=str)


def log_sent_email(
    contact_email: str,
    company_name: str,
    contact_name: str,
    template_used: str,
    subject: str,
    status: str = "sent",
    error_message: Optional[str] = None
) -> str:
    """
    Log a sent email to sent_log.json
    Returns: email_id (uuid)
    """
    email_id = str(uuid.uuid4())
    
    entry = {
        "id": email_id,
        "contact_email": contact_email,
        "company_name": company_name,
        "contact_name": contact_name,
        "sent_timestamp": datetime.now().isoformat(),
        "template_used": template_used,
        "subject": subject,
        "status": status,
        "error_message": error_message,
        "opened": False,
        "replied": False,
        "reply_type": "none",
        "notes": ""
    }
    
    logs = load_json(SENT_LOG)
    logs.append(entry)
    save_json(SENT_LOG, logs)
    
    print(f"[LOG] Email logged: {contact_email} ({status})")
    return email_id


def add_to_do_not_contact(
    email: str,
    company: str,
    reason: str = "unsubscribed",
    source: str = "manual"
):
    """Add an email to do-not-contact list."""
    entry = {
        "email": email.lower(),
        "company": company,
        "added_date": datetime.now().isoformat(),
        "reason": reason,
        "source": source
    }
    
    dnc_list = load_json(DO_NOT_CONTACT)
    
    # Check if already exists
    if not any(d['email'] == email.lower() for d in dnc_list):
        dnc_list.append(entry)
        save_json(DO_NOT_CONTACT, dnc_list)
        print(f"[DNC] Added to do-not-contact: {email}")
    else:
        print(f"[DNC] Already in do-not-contact: {email}")


def is_do_not_contact(email: str) -> bool:
    """Check if email is in do-not-contact list."""
    dnc_list = load_json(DO_NOT_CONTACT)
    return any(d['email'] == email.lower() for d in dnc_list)


def was_email_sent(email: str) -> bool:
    """Check if we've already sent an email to this address."""
    logs = load_json(SENT_LOG)
    return any(
        log['contact_email'].lower() == email.lower() and log['status'] == 'sent'
        for log in logs
    )


def log_response(
    original_email_id: str,
    contact_email: str,
    company_name: str,
    response_type: str,
    follow_up_required: bool = False,
    follow_up_date: Optional[str] = None,
    notes: str = ""
):
    """Log a response received."""
    entry = {
        "id": str(uuid.uuid4()),
        "original_email_id": original_email_id,
        "contact_email": contact_email,
        "company_name": company_name,
        "response_date": datetime.now().isoformat(),
        "response_type": response_type,
        "follow_up_required": follow_up_required,
        "follow_up_date": follow_up_date,
        "notes": notes
    }
    
    responses = load_json(RESPONSES_LOG)
    responses.append(entry)
    save_json(RESPONSES_LOG, responses)
    
    print(f"[RESPONSE] Logged {response_type} response from {contact_email}")


def get_daily_sent_count() -> int:
    """Get number of emails sent today."""
    logs = load_json(SENT_LOG)
    today = datetime.now().date().isoformat()
    
    return sum(
        1 for log in logs
        if log['sent_timestamp'].startswith(today) and log['status'] == 'sent'
    )


def get_hourly_sent_count() -> int:
    """Get number of emails sent in the current hour."""
    logs = load_json(SENT_LOG)
    current_hour = datetime.now().strftime("%Y-%m-%dT%H")
    
    return sum(
        1 for log in logs
        if log['sent_timestamp'].startswith(current_hour) and log['status'] == 'sent'
    )


def generate_daily_summary() -> dict:
    """Generate summary of today's outreach."""
    logs = load_json(SENT_LOG)
    today = datetime.now().date().isoformat()
    
    today_logs = [log for log in logs if log['sent_timestamp'].startswith(today)]
    
    return {
        "date": today,
        "total_sent": sum(1 for log in today_logs if log['status'] == 'sent'),
        "total_failed": sum(1 for log in today_logs if log['status'] == 'failed'),
        "companies_contacted": list(set(log['company_name'] for log in today_logs)),
        "templates_used": dict()
    }


if __name__ == "__main__":
    # Test logging
    ensure_tmp_dir()
    print("Logger module initialized.")
    print(f"Daily sent count: {get_daily_sent_count()}")
    print(f"Hourly sent count: {get_hourly_sent_count()}")
