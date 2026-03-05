"""
Logger Module - Compliance Logging for Internship Outreach
Execution Layer - Deterministic logging operations

Refactored: uses shared.DataManager for all JSON I/O.
Removed local duplicates: ensure_tmp_dir, load_json, save_json.
"""

import sys
import os
import io
from datetime import datetime
from pathlib import Path
from typing import Optional
import uuid

# Fix Windows console encoding for emoji support (only once)
if sys.platform == 'win32' and not os.environ.get('_ENCODING_FIXED'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        os.environ['_ENCODING_FIXED'] = '1'
    except (AttributeError, io.UnsupportedOperation):
        pass

# Add execution directory to path so shared/ is importable when running directly
sys.path.insert(0, str(Path(__file__).parent))

from shared.data_manager import DataManager

_dm = DataManager()

# Expose the path constants that some callers import directly
SENT_LOG = _dm.sent_log_file
DO_NOT_CONTACT = _dm.dnc_file
RESPONSES_LOG = _dm.responses_file


def ensure_tmp_dir():
    """Ensure .tmp directory exists. Delegates to DataManager."""
    _dm.ensure_tmp_dir()


def load_json(filepath: Path) -> list:
    """Generic JSON loader. Delegates to DataManager._load_json."""
    return _dm._load_json(filepath)


def save_json(filepath: Path, data: list):
    """Generic JSON saver. Delegates to DataManager._save_json."""
    _dm._save_json(filepath, data)


def log_sent_email(
    contact_email: str,
    company_name: str,
    contact_name: str,
    template_used: str,
    subject: str,
    status: str = "sent",
    error_message: Optional[str] = None,
) -> str:
    """Log a sent email to sent_log.json. Returns generated email_id (uuid)."""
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
        "notes": "",
    }

    logs = _dm.load_sent_log()
    logs.append(entry)
    _dm.save_sent_log(logs)

    print(f"[LOG] Email logged: {contact_email} ({status})")

    # Auto-sync to Google Sheets (non-blocking — fails silently if not configured)
    try:
        from sheets_logger import get_sheets_logger
        get_sheets_logger().log_email(
            contact_email=contact_email,
            company_name=company_name,
            contact_name=contact_name,
            template_used=template_used,
            subject=subject,
            status=status.capitalize(),
            notes=error_message or "",
        )
    except Exception:
        pass  # Sheets logging is best-effort

    return email_id


def add_to_do_not_contact(
    email: str,
    company: str,
    reason: str = "unsubscribed",
    source: str = "manual",
):
    """Add an email to the do-not-contact list."""
    entry = {
        "email": email.lower(),
        "company": company,
        "added_date": datetime.now().isoformat(),
        "reason": reason,
        "source": source,
    }

    dnc_list = _dm.load_do_not_contact()

    if not any(d["email"] == email.lower() for d in dnc_list):
        dnc_list.append(entry)
        _dm.save_do_not_contact(dnc_list)
        print(f"[DNC] Added to do-not-contact: {email}")
    else:
        print(f"[DNC] Already in do-not-contact: {email}")


def is_do_not_contact(email: str) -> bool:
    """Return True if email is in the do-not-contact list."""
    dnc_list = _dm.load_do_not_contact()
    return any(d["email"] == email.lower() for d in dnc_list)


def was_email_sent(email: str) -> bool:
    """Return True if a successful email was already sent to this address."""
    logs = _dm.load_sent_log()
    return any(
        log["contact_email"].lower() == email.lower() and log["status"] == "sent"
        for log in logs
    )


def log_response(
    original_email_id: str,
    contact_email: str,
    company_name: str,
    response_type: str,
    follow_up_required: bool = False,
    follow_up_date: Optional[str] = None,
    notes: str = "",
):
    """Log a received response."""
    entry = {
        "id": str(uuid.uuid4()),
        "original_email_id": original_email_id,
        "contact_email": contact_email,
        "company_name": company_name,
        "response_date": datetime.now().isoformat(),
        "response_type": response_type,
        "follow_up_required": follow_up_required,
        "follow_up_date": follow_up_date,
        "notes": notes,
    }

    responses = _dm.load_responses()
    responses.append(entry)
    _dm.save_responses(responses)

    print(f"[RESPONSE] Logged {response_type} response from {contact_email}")


def get_daily_sent_count() -> int:
    """Return count of emails successfully sent today."""
    logs = _dm.load_sent_log()
    today = datetime.now().date().isoformat()
    return sum(
        1
        for log in logs
        if log["sent_timestamp"].startswith(today) and log["status"] == "sent"
    )


def get_hourly_sent_count() -> int:
    """Return count of emails successfully sent in the current hour."""
    logs = _dm.load_sent_log()
    current_hour = datetime.now().strftime("%Y-%m-%dT%H")
    return sum(
        1
        for log in logs
        if log["sent_timestamp"].startswith(current_hour) and log["status"] == "sent"
    )


def generate_daily_summary() -> dict:
    """Return a summary dict for today's outreach activity."""
    logs = _dm.load_sent_log()
    today = datetime.now().date().isoformat()
    today_logs = [log for log in logs if log["sent_timestamp"].startswith(today)]

    return {
        "date": today,
        "total_sent": sum(1 for log in today_logs if log["status"] == "sent"),
        "total_failed": sum(1 for log in today_logs if log["status"] == "failed"),
        "companies_contacted": list(set(log["company_name"] for log in today_logs)),
        "templates_used": {},
    }


if __name__ == "__main__":
    ensure_tmp_dir()
    print("Logger module initialized.")
    print(f"Daily sent count: {get_daily_sent_count()}")
    print(f"Hourly sent count: {get_hourly_sent_count()}")
