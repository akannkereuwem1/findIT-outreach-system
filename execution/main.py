"""
Main Orchestration Script - Internship Outreach Automation
Execution Layer - Main entry point for running outreach campaigns

Usage:
    python main.py status               - Show system status
    python main.py seed                 - Seed sample data
    python main.py send [--dry-run]     - Run outreach campaign
    python main.py send [--force]       - Bypass rate limits (manual override)
    python main.py send [--batch]       - Send all pending at once
    python main.py send-one EMAIL       - Send to specific email

Refactored: get_company_industry now imported from shared.utils.
            quick_send.py functionality merged via --force / --batch flags.
"""

import argparse
import sys
import time
import io
import os
from datetime import datetime
from pathlib import Path

# Fix Windows console encoding for emoji support (only once)
if sys.platform == 'win32' and not os.environ.get('_ENCODING_FIXED'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        os.environ['_ENCODING_FIXED'] = '1'
    except (AttributeError, io.UnsupportedOperation):
        pass  # Not supported in this Python version

# Add execution directory to path
sys.path.insert(0, str(Path(__file__).parent))

from shared.utils import get_company_industry as _get_industry
from logger import (
    get_daily_sent_count,
    get_hourly_sent_count,
    generate_daily_summary,
    ensure_tmp_dir,
)
from rate_limiter import rate_limiter
from scrape_companies import load_leads, get_leads_summary, seed_sample_data
from extract_contacts import (
    load_contacts,
    get_pending_contacts,
    get_pending_contacts_by_industry,
    get_contacts_summary,
    seed_sample_contacts,
    update_contact_status,
)
from compliance_check import filter_compliant_contacts, get_compliance_summary
from send_email import send_single_email


def get_company_industry(company_name: str) -> str:
    """Get industry for a company from leads data."""
    return _get_industry(company_name, load_leads())


def show_status():
    """Display current system status."""
    print("\n" + "="*50)
    print("  INTERNSHIP OUTREACH AUTOMATION - STATUS")
    print("="*50)
    
    # Rate limit status
    rate_status = rate_limiter.get_status()
    print(f"\n[Rate Limits]")
    print(f"   Daily:  {rate_status['daily_sent']}/10 sent ({rate_status['daily_remaining']} remaining)")
    print(f"   Hourly: {rate_status['hourly_sent']}/5 sent ({rate_status['hourly_remaining']} remaining)")
    print(f"   Can send now: {'Yes' if rate_status['can_send_now'] else 'No'}")
    
    # Leads summary
    leads_summary = get_leads_summary()
    print(f"\n[Leads - Companies]")
    print(f"   Total: {leads_summary['total_leads']}")
    if leads_summary['by_industry']:
        print(f"   By Industry: {leads_summary['by_industry']}")
    if leads_summary['by_location']:
        print(f"   By Location: {leads_summary['by_location']}")
    
    # Contacts summary
    contacts_summary = get_contacts_summary()
    print(f"\n[Contacts]")
    print(f"   Total: {contacts_summary['total_contacts']}")
    if contacts_summary['by_confidence']:
        print(f"   By Confidence: {contacts_summary['by_confidence']}")
    if contacts_summary['by_status']:
        print(f"   By Status: {contacts_summary['by_status']}")
    
    # Pending contacts
    pending = get_pending_contacts()
    print(f"\n[Ready to Email] {len(pending)} contacts")
    
    # Compliance
    if pending:
        compliant, _ = filter_compliant_contacts(pending)
        print(f"   Compliant: {len(compliant)}")
    
    print("\n" + "="*50)


def seed_data():
    """Seed sample data for testing."""
    print("\n[Seeding sample data...]")
    ensure_tmp_dir()
    
    print("\n--- Companies ---")
    seed_sample_data()
    
    print("\n--- Contacts ---")
    seed_sample_contacts()
    
    print("\n[SUCCESS] Sample data seeded successfully!")
    print("Run 'python main.py status' to see the data.")


def run_outreach_campaign(dry_run: bool = False, max_emails: int = None, force: bool = False, batch: bool = False, industry: str = None):
    """
    Run the outreach campaign.

    Args:
        dry_run:    If True, don't actually send emails (for testing).
        max_emails: Maximum emails to send (default: daily limit).
        force:      If True, bypass rate limiting (manual override / quick-send mode).
        batch:      If True, send all pending contacts at once without confirmation.
        industry:   If set, only send to contacts from companies in this industry.
    """
    print("\n" + "="*50)
    print("  INTERNSHIP OUTREACH CAMPAIGN")
    print("  " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    if dry_run:
        print("  [DRY RUN MODE]")
    if industry:
        print(f"  Industry filter: {industry}")
    print("="*50)
    
    # Get pending contacts (optionally filtered by industry)
    if industry:
        pending = get_pending_contacts_by_industry(industry)
        print(f"\n[Found {len(pending)} pending contacts in {industry}]")
    else:
        pending = get_pending_contacts()
        print(f"\n[Found {len(pending)} pending contacts]")
    
    if not pending:
        print("No pending contacts. Run 'python main.py seed' to add sample data.")
        return
    
    # Filter for compliant contacts
    compliant, rejected = filter_compliant_contacts(pending)
    print(f"{len(compliant)} compliant, {len(rejected)} rejected")
    
    if rejected:
        print("\nRejected contacts:")
        for r in rejected[:5]:  # Show first 5
            print(f"  - {r['contact_email']}: {r['rejection_reasons']}")
    
    if not compliant:
        print("\nNo compliant contacts to email.")
        return
    
    # Check rate limits (skipped when --force)
    rate_status = rate_limiter.get_status()
    if force:
        available_sends = min(len(compliant), max_emails if max_emails else 999)
        print(f"\n[FORCE MODE] Bypassing rate limits - will send {available_sends} email(s)")
    else:
        available_sends = min(
            rate_status['daily_remaining'],
            len(compliant),
            max_emails if max_emails else 999
        )
        print(f"\n[Will attempt to send {available_sends} email(s)]")

    if available_sends == 0:
        print("Rate limit reached. Try again later. Use --force to bypass.")
        return

    # Confirmation (skipped for dry_run and --batch)
    if not dry_run and not batch:
        confirm = input("\nProceed with sending? (y/n): ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return
    
    # Send emails
    results = {"sent": 0, "failed": 0, "skipped": 0}
    
    for i, contact in enumerate(compliant[:available_sends]):
        print(f"\n[{i+1}/{available_sends}] Processing: {contact['contact_email']}")
        
        # Wait for rate limit (skipped in force/dry-run mode)
        if not dry_run and not force and not rate_limiter.wait_if_needed():
            print("Daily limit reached. Stopping.")
            break
        
        # Send email
        result = send_single_email(
            recipient_email=contact['contact_email'],
            recipient_name=contact['contact_name'],
            company_name=contact['company_name'],
            company_industry=get_company_industry(contact['company_name']),
            email_confidence=contact.get('email_confidence', 'medium'),
            dry_run=dry_run
        )
        
        # Update status
        if result['status'] == 'sent':
            results['sent'] += 1
            if not dry_run:
                update_contact_status(contact['contact_email'], 'contacted')
        elif result['status'] == 'dry_run':
            results['sent'] += 1
        elif result['status'] == 'skipped':
            results['skipped'] += 1
        else:
            results['failed'] += 1
        
        # Small delay between operations
        if not dry_run and i < available_sends - 1:
            print("Waiting before next email...")
            time.sleep(2)
    
    # Summary
    print("\n" + "="*50)
    print("  CAMPAIGN SUMMARY")
    print("="*50)
    print(f"  Sent: {results['sent']}")
    print(f"  Failed: {results['failed']}")
    print(f"  Skipped: {results['skipped']}")
    print("="*50)


def send_to_one(email: str, dry_run: bool = False):
    """Send to a specific email address."""
    contacts = load_contacts()
    
    # Find contact
    contact = None
    for c in contacts:
        if c['contact_email'].lower() == email.lower():
            contact = c
            break
    
    if not contact:
        print(f"Contact not found: {email}")
        print("Add the contact first using extract_contacts.py")
        return
    
    print(f"\n[Sending to: {contact['contact_name']} at {contact['company_name']}]")
    
    result = send_single_email(
        recipient_email=contact['contact_email'],
        recipient_name=contact['contact_name'],
        company_name=contact['company_name'],
        company_industry=get_company_industry(contact['company_name']),
        email_confidence=contact.get('email_confidence', 'medium'),
        dry_run=dry_run
    )
    
    print(f"\nResult: {result['status']}")
    
    if result['status'] == 'sent' and not dry_run:
        update_contact_status(email, 'contacted')


def run_pipeline(industry: str, count: int = 10, max_emails: int = 5, dry_run: bool = False, force: bool = False):
    """Full pipeline: research companies → extract contacts → send emails."""
    print("\n" + "="*50)
    print(f"  PIPELINE: {industry.upper()}")
    print("  " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    if dry_run:
        print("  [DRY RUN MODE]")
    print("="*50)

    # Step 1: Research
    print(f"\n[Step 1/3] Researching {count} {industry} companies in Nigeria...")
    from research_agent import research_agent
    research_agent.auto_discover_and_add(count=count, industry=industry)

    # Step 2: Extract contacts for this industry's companies via Snov.io
    print(f"\n[Step 2/3] Extracting contacts for {industry} companies via Snov.io...")
    leads = load_leads()
    industry_leads = [l for l in leads if industry.lower() in l.get("industry", "").lower()]
    print(f"  {len(industry_leads)} {industry} companies in database")

    from snov_integration import find_contacts_for_company
    from extract_contacts import add_contact
    from shared.utils import extract_domain

    contacts_found = 0
    for lead in industry_leads:
        domain = extract_domain(lead.get("website", ""))
        if not domain:
            continue
        try:
            snov_contacts = find_contacts_for_company(domain)
            for sc in snov_contacts[:2]:  # max 2 contacts per company
                result = add_contact(
                    company_name=lead["company_name"],
                    contact_name=sc.get("name") or "HR / Recruitment Team",
                    contact_title=sc.get("position") or "HR Manager",
                    contact_email=sc.get("email", ""),
                    source="snov_io",
                    email_confidence="high" if sc.get("email_status") == "valid" else "medium",
                )
                if result.get("status") == "added":
                    contacts_found += 1
        except Exception:
            pass
    print(f"  {contacts_found} new contacts added")

    # Step 3: Send
    print(f"\n[Step 3/3] Sending up to {max_emails} emails to {industry} contacts...")
    run_outreach_campaign(
        dry_run=dry_run,
        max_emails=max_emails,
        force=force,
        batch=True,
        industry=industry,
    )


def add_contact_and_log(email: str, lead: dict) -> bool:
    """Helper: add a scraped email as a contact. Returns True if newly added."""
    from extract_contacts import add_contact
    result = add_contact(
        company_name=lead.get("company_name", ""),
        contact_name="HR / Recruitment Team",
        contact_title="HR Manager",
        contact_email=email,
        source="website_scrape",
        email_confidence="medium",
    )
    return result.get("status") == "added"


def sync_sheets():
    """Sync all sent_log.json history to Google Sheets and refresh the Summary tab."""
    sys.path.insert(0, str(Path(__file__).parent))
    try:
        from sheets_logger import SheetsLogger
    except ImportError as exc:
        print(f"[ERROR] Could not import sheets_logger: {exc}")
        return

    sl = SheetsLogger()
    info = sl.status()

    if not info.get("configured"):
        print("\n[SHEETS] Not configured.")
        print(info.get("reason", ""))
        print("\nSetup steps:")
        print("  1. console.cloud.google.com -> Enable Sheets API")
        print("  2. Service Account -> download JSON key")
        print("  3. Save as  credentials/google_service_account.json")
        print("  4. Share your sheet with the service account email")
        print("  5. Add GOOGLE_SHEET_ID to .env")
        return

    if not info.get("connected"):
        print("[SHEETS] Could not connect — check credentials and sheet permissions.")
        return

    try:
        print(f"\nSyncing to: {info['url']}")
        result = sl.sync_from_log()
        print(f"[LOG] Updating Summary tab...")
        sl.update_summary()
        print(f"\nDone: {result}")
    except KeyboardInterrupt:
        print("\n[SHEETS] Interrupted.")
    except Exception as exc:
        print(f"\n[SHEETS ERROR] {type(exc).__name__}: {exc}")


def sheets_status():
    """Show Google Sheets connection and configuration status."""
    sys.path.insert(0, str(Path(__file__).parent))
    try:
        from sheets_logger import SheetsLogger
    except ImportError as exc:
        print(f"[ERROR] Could not import sheets_logger: {exc}")
        return

    try:
        sl = SheetsLogger()
        info = sl.status()

        print("\n" + "="*50)
        print("  GOOGLE SHEETS STATUS")
        print("="*50)
        for k, v in info.items():
            print(f"  {k:<20} {v}")
        print("="*50)
    except KeyboardInterrupt:
        print("\n[SHEETS] Interrupted.")
    except Exception as exc:
        print(f"\n[SHEETS ERROR] {type(exc).__name__}: {exc}")


def main():
    parser = argparse.ArgumentParser(description='Internship Outreach Automation')
    parser.add_argument('command',
                       choices=['status', 'seed', 'send', 'send-one',
                                'pipeline', 'sync-sheets', 'sheets-status'],
                       help='Command to run')
    parser.add_argument('--dry-run', action='store_true',
                       help='Run without actually sending emails')
    parser.add_argument('--force', action='store_true',
                       help='Bypass rate limits (manual override / replaces quick_send.py)')
    parser.add_argument('--batch', action='store_true',
                       help='Send all pending contacts without confirmation prompt')
    parser.add_argument('--max', type=int, default=None,
                       help='Maximum emails to send')
    parser.add_argument('--industry', type=str, default=None,
                       help='Filter by industry (e.g. Banking, FinTech, AI)')
    parser.add_argument('--count', type=int, default=10,
                       help='Number of companies to research (pipeline command)')
    parser.add_argument('email', nargs='?', default=None,
                       help='Email address (for send-one command)')

    args = parser.parse_args()

    ensure_tmp_dir()

    if args.command == 'status':
        show_status()
    elif args.command == 'seed':
        seed_data()
    elif args.command == 'send':
        run_outreach_campaign(
            dry_run=args.dry_run,
            max_emails=args.max,
            force=args.force,
            batch=args.batch,
            industry=args.industry,
        )
    elif args.command == 'pipeline':
        if not args.industry:
            print("Error: --industry is required for pipeline")
            print("Example: python main.py pipeline --industry Banking --count 10 --max 5")
            return
        run_pipeline(
            industry=args.industry,
            count=args.count,
            max_emails=args.max or 5,
            dry_run=args.dry_run,
            force=args.force,
        )
    elif args.command == 'send-one':
        if not args.email:
            print("Error: Please provide an email address")
            print("Usage: python main.py send-one email@example.com")
            return
        send_to_one(args.email, dry_run=args.dry_run)
    elif args.command == 'sync-sheets':
        sync_sheets()
    elif args.command == 'sheets-status':
        sheets_status()


if __name__ == "__main__":
    main()
