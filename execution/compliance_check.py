"""
Compliance Check Module - Pre-send validation
Execution Layer - Deterministic compliance validation

Refactored: validate_email_format and is_personal_email now imported from
shared.validators instead of being redefined locally.
"""

import sys
import os
import io
from pathlib import Path
from typing import Dict, List, Tuple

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

from shared.validators import validate_email_format, is_personal_email
from logger import is_do_not_contact, was_email_sent


def check_contact_compliance(contact: Dict) -> Tuple[bool, List[str]]:
    """
    Run all compliance checks on a contact.
    
    Args:
        contact: Dict with contact information
            Required: email, company_name
            Optional: contact_name, email_confidence
    
    Returns:
        (is_compliant, list_of_issues)
    """
    issues = []
    email = contact.get('contact_email', contact.get('email', ''))
    company = contact.get('company_name', '')
    
    # Check 1: Valid email format
    if not email:
        issues.append("Missing email address")
    elif not validate_email_format(email):
        issues.append(f"Invalid email format: {email}")
    
    # Check 2: Not a personal email (warning, not blocking)
    # if is_personal_email(email):
    #     issues.append(f"Personal email domain (may be founder): {email}")
    
    # Check 3: Not in do-not-contact list
    if email and is_do_not_contact(email):
        issues.append(f"Email in do-not-contact list: {email}")
    
    # Check 4: Not already contacted
    if email and was_email_sent(email):
        issues.append(f"Already contacted: {email}")
    
    # Check 5: Company name present
    if not company:
        issues.append("Missing company name")
    
    is_compliant = len(issues) == 0
    return is_compliant, issues


def filter_compliant_contacts(contacts: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
    """
    Filter a list of contacts to only compliant ones.
    
    Returns:
        (compliant_contacts, rejected_contacts_with_reasons)
    """
    compliant = []
    rejected = []
    
    for contact in contacts:
        is_ok, issues = check_contact_compliance(contact)
        
        if is_ok:
            compliant.append(contact)
        else:
            rejected.append({
                **contact,
                "rejection_reasons": issues
            })
    
    return compliant, rejected


def validate_email_content(subject: str, body: str) -> Tuple[bool, List[str]]:
    """
    Validate email content for compliance.
    
    Checks:
    - Subject is not empty or misleading
    - Body contains unsubscribe option
    - Sender is identified
    """
    issues = []
    
    # Check subject
    if not subject or len(subject) < 10:
        issues.append("Subject line too short or empty")
    
    if any(word in subject.lower() for word in ['urgent', 'act now', 'limited time']):
        issues.append("Subject contains potentially spammy language")
    
    # Check body
    if not body:
        issues.append("Email body is empty")
    
    # Check for unsubscribe option
    unsubscribe_keywords = ['unsubscribe', 'opt out', 'opt-out', 'stop receiving']
    if not any(kw in body.lower() for kw in unsubscribe_keywords):
        issues.append("Missing unsubscribe option in email body")
    
    # Check sender identification
    if 'regards' not in body.lower() and 'sincerely' not in body.lower():
        issues.append("Email may be missing proper sign-off")
    
    is_compliant = len(issues) == 0
    return is_compliant, issues


def get_compliance_summary(contacts: List[Dict]) -> Dict:
    """
    Get compliance summary for a list of contacts.
    """
    compliant, rejected = filter_compliant_contacts(contacts)
    
    rejection_reasons = {}
    for r in rejected:
        for reason in r.get('rejection_reasons', []):
            rejection_reasons[reason] = rejection_reasons.get(reason, 0) + 1
    
    return {
        "total_contacts": len(contacts),
        "compliant": len(compliant),
        "rejected": len(rejected),
        "compliance_rate": f"{(len(compliant)/len(contacts)*100):.1f}%" if contacts else "N/A",
        "rejection_breakdown": rejection_reasons
    }


if __name__ == "__main__":
    # Test compliance checks
    test_contacts = [
        {"contact_email": "hr@techcorp.com", "company_name": "TechCorp"},
        {"contact_email": "invalid-email", "company_name": "BadCorp"},
        {"contact_email": "test@gmail.com", "company_name": "Startup Inc"},
        {"contact_email": "", "company_name": "NoEmail Corp"},
    ]
    
    summary = get_compliance_summary(test_contacts)
    print("Compliance Summary:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
