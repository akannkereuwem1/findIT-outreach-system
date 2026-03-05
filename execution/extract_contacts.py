"""
Extract Contacts Module - Contact Information Extraction
Execution Layer - Find HR/hiring contacts at target companies

NOTE: This script provides a framework for contact management.
Actual contact extraction depends on available data sources.

Refactored: uses shared.DataManager and shared.validators.
Removed local duplicates: ensure_tmp_dir, load_contacts, save_contacts, load_leads, validate_email.
"""

import sys
import os
import io
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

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
from shared.validators import validate_email_format, extract_domain_from_url

_dm = DataManager()


def ensure_tmp_dir():
    """Ensure .tmp directory exists. Delegates to DataManager."""
    _dm.ensure_tmp_dir()


def load_contacts() -> List[Dict]:
    """Load existing contacts from file."""
    return _dm.load_contacts()


def save_contacts(contacts: List[Dict]):
    """Save contacts to file."""
    _dm.save_contacts(contacts)


def load_leads() -> List[Dict]:
    """Load leads from file."""
    return _dm.load_leads()


def validate_email(email: str) -> bool:
    """Validate email format. Delegates to shared validators."""
    return validate_email_format(email)


def add_contact(
    company_name: str,
    contact_name: str,
    contact_title: str,
    contact_email: str,
    source: str,
    contact_linkedin: Optional[str] = None,
    email_confidence: str = "medium"
) -> Dict:
    """
    Add a new contact to the contacts list.
    Deduplicates by email address.
    """
    contacts = load_contacts()
    
    # Validate email
    if not validate_email(contact_email):
        print(f"[SKIP] Invalid email format: {contact_email}")
        return {"status": "invalid_email", "email": contact_email}
    
    # Check for duplicate by email
    existing_emails = [c['contact_email'].lower() for c in contacts]
    
    if contact_email.lower() in existing_emails:
        print(f"[SKIP] Duplicate contact: {contact_email}")
        return {"status": "duplicate", "email": contact_email}
    
    # Create new contact
    contact = {
        "company_name": company_name,
        "contact_name": contact_name,
        "contact_title": contact_title,
        "contact_email": contact_email,
        "contact_linkedin": contact_linkedin,
        "email_confidence": email_confidence,
        "source": source,
        "extracted_date": datetime.now().isoformat(),
        "status": "pending"
    }
    
    contacts.append(contact)
    save_contacts(contacts)
    
    print(f"[ADDED] {contact_name} ({contact_title}) at {company_name}")
    return {"status": "added", "contact": contact}


def add_contacts_bulk(contacts_data: List[Dict]) -> Dict:
    """
    Add multiple contacts at once.
    
    Each contact dict should have:
        - company_name
        - contact_name
        - contact_title
        - contact_email
        - source
        - contact_linkedin (optional)
        - email_confidence (optional)
    """
    results = {"added": 0, "duplicates": 0, "invalid": 0}
    
    for contact_data in contacts_data:
        try:
            result = add_contact(
                company_name=contact_data['company_name'],
                contact_name=contact_data['contact_name'],
                contact_title=contact_data['contact_title'],
                contact_email=contact_data['contact_email'],
                source=contact_data['source'],
                contact_linkedin=contact_data.get('contact_linkedin'),
                email_confidence=contact_data.get('email_confidence', 'medium')
            )
            
            if result['status'] == 'added':
                results['added'] += 1
            elif result['status'] == 'duplicate':
                results['duplicates'] += 1
            elif result['status'] == 'invalid_email':
                results['invalid'] += 1
                
        except Exception as e:
            results['invalid'] += 1
            print(f"[ERROR] Failed to add contact: {e}")
    
    return results


def get_pending_contacts() -> List[Dict]:
    """Get contacts that haven't been emailed yet."""
    contacts = load_contacts()
    return [c for c in contacts if c.get('status') == 'pending']


def get_pending_contacts_by_industry(industry: str) -> List[Dict]:
    """Get pending contacts whose company belongs to the given industry."""
    leads = load_leads()
    industry_lower = industry.lower()
    matching_companies = {
        l["company_name"].lower()
        for l in leads
        if industry_lower in l.get("industry", "").lower()
    }
    return [
        c for c in get_pending_contacts()
        if c["company_name"].lower() in matching_companies
    ]


def get_contacts_for_company(company_name: str) -> List[Dict]:
    """Get all contacts for a specific company."""
    contacts = load_contacts()
    return [c for c in contacts if c['company_name'].lower() == company_name.lower()]


def update_contact_status(contact_email: str, new_status: str):
    """Update the status of a contact."""
    contacts = load_contacts()
    
    for contact in contacts:
        if contact['contact_email'].lower() == contact_email.lower():
            contact['status'] = new_status
            contact['updated_date'] = datetime.now().isoformat()
            break
    
    save_contacts(contacts)


def get_contacts_summary() -> Dict:
    """Get summary statistics of contacts."""
    contacts = load_contacts()
    
    by_company = {}
    by_confidence = {}
    by_status = {}
    
    for contact in contacts:
        company = contact.get('company_name', 'Unknown')
        conf = contact.get('email_confidence', 'unknown')
        status = contact.get('status', 'pending')
        
        by_company[company] = by_company.get(company, 0) + 1
        by_confidence[conf] = by_confidence.get(conf, 0) + 1
        by_status[status] = by_status.get(status, 0) + 1
    
    return {
        "total_contacts": len(contacts),
        "by_company": by_company,
        "by_confidence": by_confidence,
        "by_status": by_status
    }


def generate_generic_contact(company: Dict) -> Dict:
    """
    Generate a generic contact entry for a company
    using careers@domain pattern.
    """
    website = company.get('website', '')
    domain = extract_domain_from_url(website)
    
    return {
        "company_name": company['company_name'],
        "contact_name": "Hiring Team",
        "contact_title": "HR / Recruitment",
        "contact_email": f"careers@{domain}",
        "source": "generated_pattern",
        "email_confidence": "low"
    }


# === Sample Contact Data for Testing ===
SAMPLE_CONTACTS = [
    {
        "company_name": "Paystack",
        "contact_name": "Hiring Team",
        "contact_title": "People Operations",
        "contact_email": "careers@paystack.com",
        "source": "website",
        "email_confidence": "high"
    },
    {
        "company_name": "Flutterwave",
        "contact_name": "Talent Team",
        "contact_title": "Talent Acquisition",
        "contact_email": "talent@flutterwave.com",
        "source": "linkedin",
        "email_confidence": "medium"
    },
    {
        "company_name": "Andela",
        "contact_name": "Recruitment",
        "contact_title": "Engineering Recruitment",
        "contact_email": "recruiting@andela.com",
        "source": "website",
        "email_confidence": "high"
    },
    {
        "company_name": "Kuda Bank",
        "contact_name": "People Team",
        "contact_title": "HR",
        "contact_email": "people@kuda.com",
        "source": "linkedin",
        "email_confidence": "medium"
    },
    {
        "company_name": "Interswitch",
        "contact_name": "HR Department",
        "contact_title": "Human Resources",
        "contact_email": "hr@interswitchgroup.com",
        "source": "website",
        "email_confidence": "high"
    }
]


def seed_sample_contacts():
    """Seed the contacts file with sample data for testing."""
    print("Seeding sample contact data...")
    results = add_contacts_bulk(SAMPLE_CONTACTS)
    print(f"\nSeed Results: {results['added']} added, {results['duplicates']} duplicates")
    return results


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--seed":
        seed_sample_contacts()
    else:
        summary = get_contacts_summary()
        print("\n=== Contacts Summary ===")
        print(f"Total contacts: {summary['total_contacts']}")
        print(f"\nBy Confidence: {summary['by_confidence']}")
        print(f"By Status: {summary['by_status']}")
        
        pending = get_pending_contacts()
        print(f"\nPending contacts ready to email: {len(pending)}")
        
        if summary['total_contacts'] == 0:
            print("\nNo contacts found. Run with --seed to add sample data.")
