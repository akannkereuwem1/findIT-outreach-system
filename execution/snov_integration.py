"""
Snov.io Integration - Email Finding & Verification
Execution Layer - API integration for contact discovery

API Documentation: https://snov.io/api

Refactored: uses shared.DataManager for contacts I/O and
shared.ConfigManager for Snov credentials.
"""

import sys
import os
import io
import json
import time
import requests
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
from shared.config_manager import ConfigManager

_dm = DataManager()
_cfg = ConfigManager()

# Snov.io API endpoints
SNOV_API_BASE = "https://api.snov.io/v1"
SNOV_AUTH_URL = f"{SNOV_API_BASE}/oauth/access_token"


class SnovioClient:
    """Snov.io API client for email finding and verification."""
    
    def __init__(self):
        creds = _cfg.get_snov_credentials()
        self.user_id = creds["user_id"]
        self.api_secret = creds["api_secret"]
        self.access_token = None

        if not self.user_id or not self.api_secret:
            print("[WARNING] Snov.io credentials not found in .env")
            print("Required: SNOV_USER_ID and SNOV_API_SECRET")
    
    def authenticate(self) -> bool:
        """Get access token from Snov.io."""
        try:
            response = requests.post(SNOV_AUTH_URL, json={
                "grant_type": "client_credentials",
                "client_id": self.user_id,
                "client_secret": self.api_secret
            })
            
            if response.status_code == 200:
                data = response.json()
                self.access_token = data.get("access_token")
                print("[AUTH] Snov.io authenticated successfully")
                return True
            else:
                print(f"[AUTH ERROR] Status {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            print(f"[AUTH ERROR] {e}")
            return False
    
    def _ensure_auth(self):
        """Ensure we have a valid access token."""
        if not self.access_token:
            if not self.authenticate():
                raise Exception("Failed to authenticate with Snov.io")
    
    def verify_email(self, email: str) -> Dict:
        """
        Verify if an email address is valid and deliverable.
        
        Returns:
            Dict with verification result:
            - status: 'valid', 'invalid', 'unknown'
            - result: detailed verification data
        """
        self._ensure_auth()
        
        url = f"{SNOV_API_BASE}/email-verifier"
        
        try:
            # Add email to verification queue
            add_response = requests.post(url, json={
                "access_token": self.access_token,
                "emails": [email]
            })
            
            if add_response.status_code != 200:
                return {"status": "error", "error": add_response.text, "email": email}
            
            # Check verification result (may need to poll)
            time.sleep(2)  # Wait for verification
            
            check_url = f"{SNOV_API_BASE}/email-verifier"
            check_response = requests.get(check_url, params={
                "access_token": self.access_token,
                "emails": email
            })
            
            if check_response.status_code == 200:
                data = check_response.json()
                return {
                    "status": "completed",
                    "email": email,
                    "result": data
                }
            else:
                return {"status": "error", "error": check_response.text, "email": email}
                
        except Exception as e:
            return {"status": "error", "error": str(e), "email": email}
    
    def get_emails_by_domain(self, domain: str, limit: int = 10) -> Dict:
        """
        Find email addresses associated with a domain.
        
        Args:
            domain: Company domain (e.g., 'paystack.com')
            limit: Maximum number of emails to return
        
        Returns:
            Dict with found emails and their details
        """
        self._ensure_auth()
        
        url = f"{SNOV_API_BASE}/get-domain-emails-with-info"
        
        try:
            response = requests.post(url, json={
                "access_token": self.access_token,
                "domain": domain,
                "type": "all",
                "limit": limit
            })
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "success",
                    "domain": domain,
                    "emails": data.get("emails", []),
                    "total": data.get("result", 0)
                }
            else:
                return {"status": "error", "error": response.text, "domain": domain}
                
        except Exception as e:
            return {"status": "error", "error": str(e), "domain": domain}
    
    def find_email_by_name(self, first_name: str, last_name: str, domain: str) -> Dict:
        """
        Find email address for a specific person at a company.
        
        Args:
            first_name: Person's first name
            last_name: Person's last name
            domain: Company domain
        
        Returns:
            Dict with found email or error
        """
        self._ensure_auth()
        
        url = f"{SNOV_API_BASE}/get-emails-from-names"
        
        try:
            response = requests.post(url, json={
                "access_token": self.access_token,
                "firstName": first_name,
                "lastName": last_name,
                "domain": domain
            })
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "success",
                    "name": f"{first_name} {last_name}",
                    "domain": domain,
                    "result": data
                }
            else:
                return {"status": "error", "error": response.text}
                
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def get_profile_by_email(self, email: str) -> Dict:
        """
        Get profile information for an email address.
        
        Returns name, position, company, social links if available.
        """
        self._ensure_auth()
        
        url = f"{SNOV_API_BASE}/get-profile-by-email"
        
        try:
            response = requests.post(url, json={
                "access_token": self.access_token,
                "email": email
            })
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "success",
                    "email": email,
                    "profile": data
                }
            else:
                return {"status": "error", "error": response.text, "email": email}
                
        except Exception as e:
            return {"status": "error", "error": str(e), "email": email}
    
    def check_balance(self) -> Dict:
        """Check remaining Snov.io credits."""
        self._ensure_auth()
        
        url = f"{SNOV_API_BASE}/get-balance"
        
        try:
            response = requests.get(url, params={
                "access_token": self.access_token
            })
            
            if response.status_code == 200:
                return response.json()
            else:
                return {"error": response.text}
                
        except Exception as e:
            return {"error": str(e)}


# Global client instance
snov_client = SnovioClient()


def verify_contacts_batch(emails: List[str]) -> List[Dict]:
    """
    Verify a batch of email addresses.
    
    Returns list of verification results.
    """
    results = []
    
    for email in emails:
        print(f"Verifying: {email}...")
        result = snov_client.verify_email(email)
        results.append(result)
        time.sleep(1)  # Rate limiting
    
    return results


def find_contacts_for_company(domain: str) -> List[Dict]:
    """
    Find HR/recruitment contacts at a company using Snov.io.
    
    Args:
        domain: Company domain (e.g., 'paystack.com')
    
    Returns:
        List of found contacts
    """
    result = snov_client.get_emails_by_domain(domain)
    
    if result.get("status") == "success":
        emails = result.get("emails", [])
        
        # Filter for HR-related contacts
        hr_keywords = ['hr', 'human', 'talent', 'recruit', 'people', 'career']
        
        hr_contacts = []
        other_contacts = []
        
        for contact in emails:
            email = contact.get("email", "").lower()
            position = contact.get("position", "").lower()
            
            is_hr = any(kw in email or kw in position for kw in hr_keywords)
            
            if is_hr:
                hr_contacts.append(contact)
            else:
                other_contacts.append(contact)
        
        # Return HR contacts first, then others
        return hr_contacts + other_contacts
    
    return []


def load_contacts() -> List[Dict]:
    """Load contacts from file. Delegates to DataManager."""
    return _dm.load_contacts()


def save_contacts(contacts: List[Dict]):
    """Save contacts to file. Delegates to DataManager."""
    _dm.save_contacts(contacts)


def update_contact_confidence(email: str, new_confidence: str, verification_status: str = None):
    """Update a contact's confidence level after verification."""
    contacts = load_contacts()
    
    for contact in contacts:
        if contact.get('contact_email', '').lower() == email.lower():
            contact['email_confidence'] = new_confidence
            if verification_status:
                contact['verification_status'] = verification_status
            print(f"[UPDATED] {email} -> confidence: {new_confidence}")
            break
    
    save_contacts(contacts)


def verify_pending_contacts():
    """Verify all pending contacts using Snov.io."""
    contacts = load_contacts()
    pending = [c for c in contacts if c.get('status') == 'pending']
    
    print(f"\n[Verifying {len(pending)} pending contacts...]")
    print("="*50)
    
    # Check balance first
    balance = snov_client.check_balance()
    print(f"Snov.io Credits: {balance}")
    
    verified = 0
    failed = 0
    
    for contact in pending:
        email = contact.get('contact_email')
        company = contact.get('company_name')
        
        print(f"\n[{verified + failed + 1}/{len(pending)}] {email} ({company})")
        
        result = snov_client.verify_email(email)
        
        if result.get('status') == 'completed':
            # Check the verification result
            email_data = result.get('result', {})
            
            # Snov.io returns verification status
            # Possible values: valid, invalid, unknown, catch_all
            status = email_data.get('result', 'unknown')
            
            if status == 'valid':
                update_contact_confidence(email, 'high', 'verified')
                print(f"   [VALID] High confidence")
                verified += 1
            elif status == 'catch_all':
                update_contact_confidence(email, 'medium', 'catch_all')
                print(f"   [CATCH-ALL] Medium confidence (may work)")
                verified += 1
            elif status == 'invalid':
                update_contact_confidence(email, 'low', 'invalid')
                print(f"   [INVALID] Marked as low confidence")
                failed += 1
            else:
                update_contact_confidence(email, 'medium', 'unknown')
                print(f"   [UNKNOWN] Medium confidence")
                verified += 1
        else:
            print(f"   [WARNING] Verification error: {result.get('error', 'Unknown')}")
            failed += 1
        
        time.sleep(2)  # Rate limiting
    
    print("\n" + "="*50)
    print(f"Verification Complete: {verified} verified, {failed} failed")
    return {"verified": verified, "failed": failed}


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Snov.io Integration Tool")
        print("\nUsage:")
        print("  python snov_integration.py verify       - Verify pending contacts")
        print("  python snov_integration.py balance      - Check Snov.io credits")
        print("  python snov_integration.py find DOMAIN  - Find emails at domain")
        print("  python snov_integration.py check EMAIL  - Verify single email")
        sys.exit(0)
    
    command = sys.argv[1]
    
    if command == "verify":
        verify_pending_contacts()
    
    elif command == "balance":
        balance = snov_client.check_balance()
        print(f"Snov.io Balance: {json.dumps(balance, indent=2)}")
    
    elif command == "find" and len(sys.argv) > 2:
        domain = sys.argv[2]
        print(f"Finding emails at {domain}...")
        result = snov_client.get_emails_by_domain(domain)
        print(json.dumps(result, indent=2))
    
    elif command == "check" and len(sys.argv) > 2:
        email = sys.argv[2]
        print(f"Verifying {email}...")
        result = snov_client.verify_email(email)
        print(json.dumps(result, indent=2))
    
    else:
        print(f"Unknown command or missing argument: {command}")
