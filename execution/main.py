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


def run_outreach_campaign(dry_run: bool = False, max_emails: int = None, force: bool = False, batch: bool = False):
    """
    Run the outreach campaign.

    Args:
        dry_run:    If True, don't actually send emails (for testing).
        max_emails: Maximum emails to send (default: daily limit).
        force:      If True, bypass rate limiting (manual override / quick-send mode).
        batch:      If True, send all pending contacts at once without confirmation.
    """
    print("\n" + "="*50)
    print("  INTERNSHIP OUTREACH CAMPAIGN")
    print("  " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    if dry_run:
        print("  [DRY RUN MODE]")
    print("="*50)
    
    # Get pending contacts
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


def main():
    parser = argparse.ArgumentParser(description='Internship Outreach Automation')
    parser.add_argument('command', choices=['status', 'seed', 'send', 'send-one'],
                       help='Command to run')
    parser.add_argument('--dry-run', action='store_true',
                       help='Run without actually sending emails')
    parser.add_argument('--force', action='store_true',
                       help='Bypass rate limits (manual override / replaces quick_send.py)')
    parser.add_argument('--batch', action='store_true',
                       help='Send all pending contacts without confirmation prompt')
    parser.add_argument('--max', type=int, default=None,
                       help='Maximum emails to send')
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
        )
    elif args.command == 'send-one':
        if not args.email:
            print("Error: Please provide an email address")
            print("Usage: python main.py send-one email@example.com")
            return
        send_to_one(args.email, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
