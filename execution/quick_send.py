"""
Quick Send Script - Send remaining emails without blocking delays
One-time use for completing the current batch
"""

import sys
sys.path.insert(0, '.')

from extract_contacts import get_pending_contacts, update_contact_status
from scrape_companies import load_leads
from send_email import send_single_email
from logger import log_sent_email

def get_company_industry(company_name: str) -> str:
    """Get industry for a company from leads data."""
    leads = load_leads()
    for lead in leads:
        if lead['company_name'].lower() == company_name.lower():
            return lead.get('industry', 'Tech')
    return 'Tech'

def quick_send():
    """Send all pending emails quickly."""
    pending = get_pending_contacts()
    
    print(f"\n📧 Sending to {len(pending)} pending contacts...")
    print("="*50)
    
    for i, contact in enumerate(pending):
        email = contact['contact_email']
        name = contact['contact_name']
        company = contact['company_name']
        confidence = contact.get('email_confidence', 'medium')
        industry = get_company_industry(company)
        
        print(f"\n[{i+1}/{len(pending)}] {email} ({company})")
        
        result = send_single_email(
            recipient_email=email,
            recipient_name=name,
            company_name=company,
            company_industry=industry,
            email_confidence=confidence,
            dry_run=False
        )
        
        if result['status'] == 'sent':
            print(f"   ✅ SENT")
            update_contact_status(email, 'contacted')
        elif result['status'] == 'skipped':
            print(f"   ⏭️ SKIPPED: {result.get('reason')}")
        else:
            print(f"   ❌ FAILED: {result.get('error')}")
    
    print("\n" + "="*50)
    print("Quick send complete!")

if __name__ == "__main__":
    quick_send()
