"""
Scrape Companies Module - Lead Generation
Execution Layer - Company discovery and data collection

NOTE: This script provides a framework. Actual scraping implementation
depends on available APIs and should respect terms of service.

Refactored: uses shared.DataManager for all JSON I/O.
Removed local duplicates: ensure_tmp_dir, load_leads, save_leads.
"""

import os
import sys
import io
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import time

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
from shared.validators import extract_domain_from_url

_dm = DataManager()


def ensure_tmp_dir():
    """Ensure .tmp directory exists. Delegates to DataManager."""
    _dm.ensure_tmp_dir()


def load_leads() -> List[Dict]:
    """Load existing leads from file."""
    return _dm.load_leads()


def save_leads(leads: List[Dict]):
    """Save leads to file."""
    _dm.save_leads(leads)


def add_lead(
    company_name: str,
    industry: str,
    location: str,
    website: str,
    source: str,
    linkedin_url: Optional[str] = None,
    company_size: Optional[str] = None
) -> Dict:
    """
    Add a new lead to the leads list.
    Deduplicates by website domain.
    """
    leads = load_leads()
    
    # Check for duplicate by domain
    domain = extract_domain_from_url(website)
    
    existing_domains = [
        extract_domain_from_url(lead['website'])
        for lead in leads
    ]
    
    if domain in existing_domains:
        print(f"[SKIP] Duplicate: {company_name} ({domain})")
        return {"status": "duplicate", "company": company_name}
    
    # Create new lead
    lead = {
        "company_name": company_name,
        "industry": industry,
        "location": location,
        "website": website,
        "linkedin_url": linkedin_url,
        "company_size": company_size,
        "discovered_date": datetime.now().isoformat(),
        "source": source,
        "status": "new"
    }
    
    leads.append(lead)
    save_leads(leads)
    
    print(f"[ADDED] {company_name} ({industry}, {location})")
    return {"status": "added", "lead": lead}


def add_leads_bulk(leads_data: List[Dict]) -> Dict:
    """
    Add multiple leads at once.
    
    Each lead dict should have:
        - company_name
        - industry
        - location
        - website
        - source
        - linkedin_url (optional)
        - company_size (optional)
    """
    results = {"added": 0, "duplicates": 0, "errors": 0}
    
    for lead_data in leads_data:
        try:
            result = add_lead(
                company_name=lead_data['company_name'],
                industry=lead_data['industry'],
                location=lead_data['location'],
                website=lead_data['website'],
                source=lead_data['source'],
                linkedin_url=lead_data.get('linkedin_url'),
                company_size=lead_data.get('company_size')
            )
            
            if result['status'] == 'added':
                results['added'] += 1
            elif result['status'] == 'duplicate':
                results['duplicates'] += 1
                
        except Exception as e:
            results['errors'] += 1
            print(f"[ERROR] Failed to add lead: {e}")
    
    return results


def get_leads_by_location(location: str) -> List[Dict]:
    """Get leads filtered by location."""
    leads = load_leads()
    return [lead for lead in leads if location.lower() in lead['location'].lower()]


def get_leads_by_industry(industry: str) -> List[Dict]:
    """Get leads filtered by industry."""
    leads = load_leads()
    return [lead for lead in leads if industry.lower() in lead['industry'].lower()]


def get_leads_summary() -> Dict:
    """Get summary statistics of leads."""
    leads = load_leads()
    
    by_location = {}
    by_industry = {}
    by_status = {}
    
    for lead in leads:
        loc = lead.get('location', 'Unknown')
        ind = lead.get('industry', 'Unknown')
        status = lead.get('status', 'new')
        
        by_location[loc] = by_location.get(loc, 0) + 1
        by_industry[ind] = by_industry.get(ind, 0) + 1
        by_status[status] = by_status.get(status, 0) + 1
    
    return {
        "total_leads": len(leads),
        "by_location": by_location,
        "by_industry": by_industry,
        "by_status": by_status
    }


# === Sample Data for Initial Testing ===
SAMPLE_COMPANIES = [
    {
        "company_name": "Paystack",
        "industry": "Finance",
        "location": "Lagos",
        "website": "https://paystack.com",
        "linkedin_url": "https://linkedin.com/company/paystack",
        "company_size": "100-500",
        "source": "manual_entry"
    },
    {
        "company_name": "Flutterwave",
        "industry": "Finance",
        "location": "Lagos",
        "website": "https://flutterwave.com",
        "linkedin_url": "https://linkedin.com/company/flutterwave",
        "company_size": "500+",
        "source": "manual_entry"
    },
    {
        "company_name": "Andela",
        "industry": "Tech",
        "location": "Lagos",
        "website": "https://andela.com",
        "linkedin_url": "https://linkedin.com/company/andela",
        "company_size": "500+",
        "source": "manual_entry"
    },
    {
        "company_name": "Kuda Bank",
        "industry": "Finance",
        "location": "Lagos",
        "website": "https://kuda.com",
        "linkedin_url": "https://linkedin.com/company/kudabank",
        "company_size": "100-500",
        "source": "manual_entry"
    },
    {
        "company_name": "Interswitch",
        "industry": "Finance",
        "location": "Lagos",
        "website": "https://interswitchgroup.com",
        "linkedin_url": "https://linkedin.com/company/interswitch",
        "company_size": "500+",
        "source": "manual_entry"
    },
    {
        "company_name": "54gene",
        "industry": "HealthCare",
        "location": "Lagos",
        "website": "https://54gene.com",
        "linkedin_url": "https://linkedin.com/company/54gene",
        "company_size": "50-100",
        "source": "manual_entry"
    },
    {
        "company_name": "Helium Health",
        "industry": "HealthCare",
        "location": "Lagos",
        "website": "https://heliumhealth.com",
        "linkedin_url": "https://linkedin.com/company/heliumhealth",
        "company_size": "50-100",
        "source": "manual_entry"
    },
    {
        "company_name": "Data Science Nigeria",
        "industry": "AI",
        "location": "Lagos",
        "website": "https://datasciencenigeria.org",
        "linkedin_url": "https://linkedin.com/company/datasciencenigeria",
        "company_size": "10-50",
        "source": "manual_entry"
    },
    {
        "company_name": "MainOne",
        "industry": "Tech",
        "location": "Lagos",
        "website": "https://mainone.net",
        "linkedin_url": "https://linkedin.com/company/mainone",
        "company_size": "100-500",
        "source": "manual_entry"
    },
    {
        "company_name": "SystemSpecs",
        "industry": "Finance",
        "location": "Lagos",
        "website": "https://systemspecs.com.ng",
        "linkedin_url": "https://linkedin.com/company/systemspecs",
        "company_size": "100-500",
        "source": "manual_entry"
    }
]


def seed_sample_data():
    """Seed the leads file with sample companies for testing."""
    print("Seeding sample company data...")
    results = add_leads_bulk(SAMPLE_COMPANIES)
    print(f"\nSeed Results: {results['added']} added, {results['duplicates']} duplicates")
    return results


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--seed":
        seed_sample_data()
    else:
        summary = get_leads_summary()
        print("\n=== Leads Summary ===")
        print(f"Total leads: {summary['total_leads']}")
        print(f"\nBy Location: {summary['by_location']}")
        print(f"By Industry: {summary['by_industry']}")
        print(f"By Status: {summary['by_status']}")
        
        if summary['total_leads'] == 0:
            print("\nNo leads found. Run with --seed to add sample data.")
