"""
Add Companies & Contacts - Interactive Script
Run: python add_data.py

Refactored: domain extraction now uses shared.validators.extract_domain_from_url.
"""

import sys
import os
import io
from pathlib import Path

# Fix Windows console encoding for emoji support (only once)
if sys.platform == 'win32' and not os.environ.get('_ENCODING_FIXED'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        os.environ['_ENCODING_FIXED'] = '1'
    except (AttributeError, io.UnsupportedOperation):
        pass

sys.path.insert(0, str(Path(__file__).parent))

from shared.validators import extract_domain_from_url
from scrape_companies import add_lead, get_leads_summary, load_leads
from extract_contacts import add_contact, get_contacts_summary, load_contacts


def add_company_interactive():
    """Add a company interactively."""
    print("\n=== Add New Company ===")
    
    name = input("Company name: ").strip()
    if not name:
        print("Cancelled.")
        return
    
    industry = input("Industry (Tech/Finance/HealthCare/AI) [Tech]: ").strip() or "Tech"
    location = input("Location (Lagos/Abuja/Uyo) [Lagos]: ").strip() or "Lagos"
    website = input("Website (https://...): ").strip()
    
    if not website:
        print("Website required.")
        return
    
    result = add_lead(
        company_name=name,
        industry=industry,
        location=location,
        website=website,
        source="manual"
    )
    
    print(f"\n[SUCCESS] Company added: {name}")
    
    # Offer to add contact
    add_contact_now = input("\nAdd a contact for this company? (y/n) [y]: ").strip().lower()
    if add_contact_now != 'n':
        add_contact_for_company(name)


def add_contact_for_company(company_name: str = None):
    """Add a contact interactively."""
    print("\n=== Add New Contact ===")
    
    if not company_name:
        company_name = input("Company name: ").strip()
    
    contact_name = input("Contact name (or 'HR Team'): ").strip() or "HR Team"
    contact_title = input("Title (e.g., 'Human Resources'): ").strip() or "Human Resources"
    contact_email = input("Email: ").strip()
    
    if not contact_email:
        print("Email required.")
        return
    
    confidence = input("Email confidence (high/medium/low) [medium]: ").strip() or "medium"
    
    result = add_contact(
        company_name=company_name,
        contact_name=contact_name,
        contact_title=contact_title,
        contact_email=contact_email,
        source="manual",
        email_confidence=confidence
    )
    
    print(f"\n[SUCCESS] Contact added: {contact_email}")


def bulk_add_nigerian_companies():
    """Add a curated list of Nigerian tech companies."""
    
    companies = [
        # Finance/Fintech
        {"company_name": "Moniepoint", "industry": "Finance", "location": "Lagos", "website": "https://moniepoint.com"},
        {"company_name": "Cowrywise", "industry": "Finance", "location": "Lagos", "website": "https://cowrywise.com"},
        {"company_name": "PiggyVest", "industry": "Finance", "location": "Lagos", "website": "https://piggyvest.com"},
        {"company_name": "Carbon", "industry": "Finance", "location": "Lagos", "website": "https://getcarbon.co"},
        {"company_name": "Eyowo", "industry": "Finance", "location": "Lagos", "website": "https://eyowo.com"},
        {"company_name": "TeamApt", "industry": "Finance", "location": "Lagos", "website": "https://teamapt.com"},
        
        # Tech
        {"company_name": "Terragon Group", "industry": "Tech", "location": "Lagos", "website": "https://terragongroup.com"},
        {"company_name": "Hotels.ng", "industry": "Tech", "location": "Lagos", "website": "https://hotels.ng"},
        {"company_name": "Konga", "industry": "Tech", "location": "Lagos", "website": "https://konga.com"},
        {"company_name": "Jumia Nigeria", "industry": "Tech", "location": "Lagos", "website": "https://jumia.com.ng"},
        {"company_name": "Softcom", "industry": "Tech", "location": "Lagos", "website": "https://softcom.ng"},
        {"company_name": "Seamfix", "industry": "Tech", "location": "Lagos", "website": "https://seamfix.com"},
        
        # HealthCare
        {"company_name": "Reliance HMO", "industry": "HealthCare", "location": "Lagos", "website": "https://reliancehmo.com"},
        {"company_name": "mPharma", "industry": "HealthCare", "location": "Lagos", "website": "https://mpharma.com"},
        {"company_name": "Kangpe", "industry": "HealthCare", "location": "Lagos", "website": "https://kangpe.com"},
        
        # AI
        {"company_name": "Zindi", "industry": "AI", "location": "Lagos", "website": "https://zindi.africa"},
        {"company_name": "InstaDeep", "industry": "AI", "location": "Lagos", "website": "https://instadeep.com"},
        
        # Abuja
        {"company_name": "Ventures Platform", "industry": "Finance", "location": "Abuja", "website": "https://venturesplatform.com"},
        {"company_name": "Payant", "industry": "Finance", "location": "Abuja", "website": "https://payant.ng"},
    ]
    
    print(f"\n[Adding {len(companies)} Nigerian tech companies...]")
    
    added = 0
    for company in companies:
        result = add_lead(
            company_name=company["company_name"],
            industry=company["industry"],
            location=company["location"],
            website=company["website"],
            source="curated_list"
        )
        if result.get("status") == "added":
            added += 1
    
    print(f"\n[SUCCESS] Added {added} new companies!")
    return added


def generate_generic_contacts():
    """Generate careers@domain contacts for companies without contacts."""
    leads = load_leads()
    contacts = load_contacts()

    # Find companies without contacts
    companies_with_contacts = set(c['company_name'].lower() for c in contacts)
    companies_without = [
        lead for lead in leads
        if lead['company_name'].lower() not in companies_with_contacts
    ]

    print(f"\n[Found {len(companies_without)} companies without contacts]")

    if not companies_without:
        print("All companies have contacts!")
        return

    confirm = input(f"Generate careers@ emails for these? (y/n) [y]: ").strip().lower()
    if confirm == 'n':
        return

    added = 0
    for lead in companies_without:
        domain = extract_domain_from_url(lead.get('website', ''))

        if domain:
            result = add_contact(
                company_name=lead['company_name'],
                contact_name="Hiring Team",
                contact_title="Careers",
                contact_email=f"careers@{domain}",
                source="generated",
                email_confidence="low"
            )
            if result.get("status") == "added":
                added += 1

    print(f"\n[SUCCESS] Generated {added} contacts!")


def show_menu():
    """Show main menu."""
    print("\n" + "="*50)
    print("  ADD COMPANIES & CONTACTS")
    print("="*50)
    
    leads = get_leads_summary()
    contacts = get_contacts_summary()
    
    print(f"\n[Current] {leads['total_leads']} companies, {contacts['total_contacts']} contacts")
    print(f"   Pending to email: {contacts['by_status'].get('pending', 0)}")
    
    print("\n Options:")
    print("  1. Add single company")
    print("  2. Add single contact")
    print("  3. Bulk add Nigerian tech companies (curated list)")
    print("  4. Generate contacts for companies without them")
    print("  5. Exit")
    
    return input("\nChoice [1-5]: ").strip()


def main():
    while True:
        choice = show_menu()
        
        if choice == '1':
            add_company_interactive()
        elif choice == '2':
            add_contact_for_company()
        elif choice == '3':
            bulk_add_nigerian_companies()
        elif choice == '4':
            generate_generic_contacts()
        elif choice == '5':
            print("\nGoodbye!")
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
