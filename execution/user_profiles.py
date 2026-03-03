"""
User Profiles Module - Multi-User Support with SQLite
Execution Layer - User management for multi-tenant outreach

Stores user profiles including:
- Personal info (name, email, portfolio, LinkedIn)
- SMTP credentials (per-user email sending)
- Target preferences (industries, locations)
- Usage statistics

Usage:
    from user_profiles import UserProfileManager
    
    manager = UserProfileManager()
    manager.create_user(telegram_id="123456", name="John Doe", ...)
    profile = manager.get_user(telegram_id="123456")
"""

import os
import sys
import io
import sqlite3
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, asdict

# Fix Windows console encoding (only once)
if sys.platform == 'win32' and not os.environ.get('_ENCODING_FIXED'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        os.environ['_ENCODING_FIXED'] = '1'
    except (AttributeError, io.UnsupportedOperation):
        pass  # Not supported in this Python version

# Paths
BASE_DIR = Path(__file__).parent.parent
DB_FILE = BASE_DIR / ".tmp" / "users.db"


@dataclass
class UserProfile:
    """User profile data structure."""
    telegram_id: str
    name: str
    email: str
    
    # SMTP Configuration
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""  # Encrypted in DB
    
    # Personal branding
    phone: str = ""
    linkedin_url: str = ""
    portfolio_url: str = ""
    github_url: str = ""
    
    # Target preferences
    target_industries: str = "Tech,Finance,AI"  # Comma-separated
    target_locations: str = "Lagos,Abuja"  # Comma-separated
    target_role: str = "Software Engineering Internship"
    
    # Settings
    daily_email_limit: int = 10
    hourly_email_limit: int = 5
    
    # Stats
    total_emails_sent: int = 0
    created_at: str = ""
    updated_at: str = ""
    is_active: bool = True
    is_approved: bool = False  # Admin must approve new users
    
    def get_industries_list(self) -> List[str]:
        """Get target industries as list."""
        return [i.strip() for i in self.target_industries.split(",") if i.strip()]
    
    def get_locations_list(self) -> List[str]:
        """Get target locations as list."""
        return [l.strip() for l in self.target_locations.split(",") if l.strip()]


class UserProfileManager:
    """
    Manages user profiles in SQLite database.
    Supports multi-user outreach campaigns.
    """
    
    def __init__(self, db_path: Path = None):
        self.db_path = db_path or DB_FILE
        self.db_path.parent.mkdir(exist_ok=True)
        self._init_db()
    
    def _get_conn(self) -> sqlite3.Connection:
        """Get database connection."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_db(self):
        """Initialize database schema."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                telegram_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                
                smtp_host TEXT DEFAULT 'smtp.gmail.com',
                smtp_port INTEGER DEFAULT 587,
                smtp_username TEXT,
                smtp_password_hash TEXT,
                
                phone TEXT,
                linkedin_url TEXT,
                portfolio_url TEXT,
                github_url TEXT,
                
                target_industries TEXT DEFAULT 'Tech,Finance,AI',
                target_locations TEXT DEFAULT 'Lagos,Abuja',
                target_role TEXT DEFAULT 'Software Engineering Internship',
                
                daily_email_limit INTEGER DEFAULT 10,
                hourly_email_limit INTEGER DEFAULT 5,
                
                total_emails_sent INTEGER DEFAULT 0,
                created_at TEXT,
                updated_at TEXT,
                is_active INTEGER DEFAULT 1,
                is_approved INTEGER DEFAULT 0
            )
        """)
        
        # User-specific sent log
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_sent_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id TEXT NOT NULL,
                recipient_email TEXT NOT NULL,
                company_name TEXT,
                subject TEXT,
                status TEXT,
                sent_at TEXT,
                FOREIGN KEY (telegram_id) REFERENCES users(telegram_id)
            )
        """)
        
        # User-specific leads (companies they're targeting)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id TEXT NOT NULL,
                company_name TEXT NOT NULL,
                website TEXT,
                industry TEXT,
                location TEXT,
                contact_email TEXT,
                status TEXT DEFAULT 'new',
                added_at TEXT,
                FOREIGN KEY (telegram_id) REFERENCES users(telegram_id),
                UNIQUE(telegram_id, website)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def _encrypt_password(self, password: str) -> str:
        """Simple obfuscation for password storage."""
        # Note: In production, use proper encryption (Fernet, etc.)
        # This is basic obfuscation for the demo
        import base64
        return base64.b64encode(password.encode()).decode()
    
    def _decrypt_password(self, encrypted: str) -> str:
        """Decrypt stored password."""
        import base64
        try:
            return base64.b64decode(encrypted.encode()).decode()
        except:
            return ""
    
    # =========================================================================
    # USER CRUD OPERATIONS
    # =========================================================================
    
    def create_user(
        self,
        telegram_id: str,
        name: str,
        email: str,
        smtp_username: str = None,
        smtp_password: str = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Create a new user profile.
        Returns: {"status": "created|exists|error", "user": UserProfile}
        """
        conn = self._get_conn()
        cursor = conn.cursor()
        
        # Check if user exists
        cursor.execute("SELECT telegram_id FROM users WHERE telegram_id = ?", (telegram_id,))
        if cursor.fetchone():
            conn.close()
            return {"status": "exists", "message": "User already registered"}
        
        now = datetime.now().isoformat()
        
        try:
            cursor.execute("""
                INSERT INTO users (
                    telegram_id, name, email,
                    smtp_username, smtp_password_hash,
                    phone, linkedin_url, portfolio_url, github_url,
                    target_industries, target_locations, target_role,
                    daily_email_limit, hourly_email_limit,
                    created_at, updated_at, is_active, is_approved
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                telegram_id, name, email,
                smtp_username or email,
                self._encrypt_password(smtp_password or ""),
                kwargs.get('phone', ''),
                kwargs.get('linkedin_url', ''),
                kwargs.get('portfolio_url', ''),
                kwargs.get('github_url', ''),
                kwargs.get('target_industries', 'Tech,Finance,AI'),
                kwargs.get('target_locations', 'Lagos,Abuja'),
                kwargs.get('target_role', 'Software Engineering Internship'),
                kwargs.get('daily_email_limit', 10),
                kwargs.get('hourly_email_limit', 5),
                now, now,
                1,  # is_active
                0   # is_approved (needs admin approval)
            ))
            
            conn.commit()
            conn.close()
            
            return {
                "status": "created",
                "message": "Profile created. Awaiting admin approval.",
                "telegram_id": telegram_id
            }
        except Exception as e:
            conn.close()
            return {"status": "error", "message": str(e)}
    
    def get_user(self, telegram_id: str) -> Optional[UserProfile]:
        """Get user profile by Telegram ID."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return UserProfile(
            telegram_id=row['telegram_id'],
            name=row['name'],
            email=row['email'],
            smtp_host=row['smtp_host'] or 'smtp.gmail.com',
            smtp_port=row['smtp_port'] or 587,
            smtp_username=row['smtp_username'] or '',
            smtp_password=self._decrypt_password(row['smtp_password_hash'] or ''),
            phone=row['phone'] or '',
            linkedin_url=row['linkedin_url'] or '',
            portfolio_url=row['portfolio_url'] or '',
            github_url=row['github_url'] or '',
            target_industries=row['target_industries'] or 'Tech',
            target_locations=row['target_locations'] or 'Lagos',
            target_role=row['target_role'] or 'Software Engineering Internship',
            daily_email_limit=row['daily_email_limit'] or 10,
            hourly_email_limit=row['hourly_email_limit'] or 5,
            total_emails_sent=row['total_emails_sent'] or 0,
            created_at=row['created_at'] or '',
            updated_at=row['updated_at'] or '',
            is_active=bool(row['is_active']),
            is_approved=bool(row['is_approved'])
        )
    
    def update_user(self, telegram_id: str, **kwargs) -> Dict[str, Any]:
        """Update user profile fields."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        # Build update query dynamically
        allowed_fields = [
            'name', 'email', 'smtp_host', 'smtp_port', 'smtp_username',
            'phone', 'linkedin_url', 'portfolio_url', 'github_url',
            'target_industries', 'target_locations', 'target_role',
            'daily_email_limit', 'hourly_email_limit', 'is_active', 'is_approved'
        ]
        
        updates = []
        values = []
        
        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f"{field} = ?")
                values.append(value)
        
        # Handle password separately (needs encryption)
        if 'smtp_password' in kwargs:
            updates.append("smtp_password_hash = ?")
            values.append(self._encrypt_password(kwargs['smtp_password']))
        
        if not updates:
            conn.close()
            return {"status": "error", "message": "No valid fields to update"}
        
        updates.append("updated_at = ?")
        values.append(datetime.now().isoformat())
        values.append(telegram_id)
        
        try:
            cursor.execute(
                f"UPDATE users SET {', '.join(updates)} WHERE telegram_id = ?",
                values
            )
            conn.commit()
            conn.close()
            return {"status": "updated", "message": "Profile updated"}
        except Exception as e:
            conn.close()
            return {"status": "error", "message": str(e)}
    
    def delete_user(self, telegram_id: str) -> Dict[str, Any]:
        """Delete user profile."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM users WHERE telegram_id = ?", (telegram_id,))
        cursor.execute("DELETE FROM user_sent_log WHERE telegram_id = ?", (telegram_id,))
        cursor.execute("DELETE FROM user_leads WHERE telegram_id = ?", (telegram_id,))
        
        conn.commit()
        conn.close()
        return {"status": "deleted", "message": "Profile deleted"}
    
    def list_users(self, only_approved: bool = False) -> List[UserProfile]:
        """List all users."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        if only_approved:
            cursor.execute("SELECT telegram_id FROM users WHERE is_approved = 1")
        else:
            cursor.execute("SELECT telegram_id FROM users")
        
        rows = cursor.fetchall()
        conn.close()
        
        return [self.get_user(row['telegram_id']) for row in rows]
    
    def approve_user(self, telegram_id: str) -> Dict[str, Any]:
        """Approve a user (admin only)."""
        return self.update_user(telegram_id, is_approved=True)
    
    def is_user_approved(self, telegram_id: str) -> bool:
        """Check if user is approved."""
        user = self.get_user(telegram_id)
        return user is not None and user.is_approved
    
    def user_exists(self, telegram_id: str) -> bool:
        """Check if user exists."""
        return self.get_user(telegram_id) is not None
    
    # =========================================================================
    # USER-SPECIFIC LEADS
    # =========================================================================
    
    def add_user_lead(
        self,
        telegram_id: str,
        company_name: str,
        website: str,
        industry: str = "",
        location: str = "",
        contact_email: str = ""
    ) -> Dict[str, Any]:
        """Add a lead for a specific user."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT OR REPLACE INTO user_leads 
                (telegram_id, company_name, website, industry, location, contact_email, status, added_at)
                VALUES (?, ?, ?, ?, ?, ?, 'new', ?)
            """, (telegram_id, company_name, website, industry, location, contact_email, datetime.now().isoformat()))
            
            conn.commit()
            conn.close()
            return {"status": "added", "company": company_name}
        except Exception as e:
            conn.close()
            return {"status": "error", "message": str(e)}
    
    def get_user_leads(self, telegram_id: str, status: str = None) -> List[Dict]:
        """Get leads for a specific user."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        if status:
            cursor.execute(
                "SELECT * FROM user_leads WHERE telegram_id = ? AND status = ?",
                (telegram_id, status)
            )
        else:
            cursor.execute("SELECT * FROM user_leads WHERE telegram_id = ?", (telegram_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def update_lead_status(self, telegram_id: str, website: str, status: str):
        """Update lead status for a user."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE user_leads SET status = ? WHERE telegram_id = ? AND website = ?",
            (status, telegram_id, website)
        )
        
        conn.commit()
        conn.close()
    
    # =========================================================================
    # USER-SPECIFIC SENT LOG
    # =========================================================================
    
    def log_user_email(
        self,
        telegram_id: str,
        recipient_email: str,
        company_name: str,
        subject: str,
        status: str
    ):
        """Log an email sent by a user."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO user_sent_log 
            (telegram_id, recipient_email, company_name, subject, status, sent_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (telegram_id, recipient_email, company_name, subject, status, datetime.now().isoformat()))
        
        # Update user's total sent count
        cursor.execute(
            "UPDATE users SET total_emails_sent = total_emails_sent + 1 WHERE telegram_id = ?",
            (telegram_id,)
        )
        
        conn.commit()
        conn.close()
    
    def get_user_sent_today(self, telegram_id: str) -> int:
        """Get count of emails sent by user today."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        today = datetime.now().strftime("%Y-%m-%d")
        cursor.execute(
            "SELECT COUNT(*) as count FROM user_sent_log WHERE telegram_id = ? AND sent_at LIKE ?",
            (telegram_id, f"{today}%")
        )
        
        row = cursor.fetchone()
        conn.close()
        
        return row['count'] if row else 0
    
    def get_user_sent_log(self, telegram_id: str, limit: int = 50) -> List[Dict]:
        """Get sent log for a user."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM user_sent_log WHERE telegram_id = ? ORDER BY sent_at DESC LIMIT ?",
            (telegram_id, limit)
        )
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def user_already_emailed(self, telegram_id: str, recipient_email: str) -> bool:
        """Check if user already emailed this recipient."""
        conn = self._get_conn()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id FROM user_sent_log WHERE telegram_id = ? AND recipient_email = ?",
            (telegram_id, recipient_email)
        )
        
        row = cursor.fetchone()
        conn.close()
        
        return row is not None
    
    # =========================================================================
    # STATISTICS
    # =========================================================================
    
    def get_user_stats(self, telegram_id: str) -> Dict[str, Any]:
        """Get statistics for a user."""
        user = self.get_user(telegram_id)
        if not user:
            return {}
        
        conn = self._get_conn()
        cursor = conn.cursor()
        
        # Total leads
        cursor.execute(
            "SELECT COUNT(*) as count FROM user_leads WHERE telegram_id = ?",
            (telegram_id,)
        )
        total_leads = cursor.fetchone()['count']
        
        # Leads by status
        cursor.execute(
            "SELECT status, COUNT(*) as count FROM user_leads WHERE telegram_id = ? GROUP BY status",
            (telegram_id,)
        )
        leads_by_status = {row['status']: row['count'] for row in cursor.fetchall()}
        
        # Emails today
        today_sent = self.get_user_sent_today(telegram_id)
        
        conn.close()
        
        return {
            "name": user.name,
            "email": user.email,
            "is_approved": user.is_approved,
            "total_emails_sent": user.total_emails_sent,
            "emails_sent_today": today_sent,
            "daily_limit": user.daily_email_limit,
            "remaining_today": max(0, user.daily_email_limit - today_sent),
            "total_leads": total_leads,
            "leads_by_status": leads_by_status,
            "target_industries": user.get_industries_list(),
            "target_locations": user.get_locations_list()
        }


# =============================================================================
# CLI INTERFACE
# =============================================================================

def main():
    """CLI interface for user management."""
    import argparse
    
    parser = argparse.ArgumentParser(description="User Profile Management")
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # List users
    list_parser = subparsers.add_parser("list", help="List all users")
    list_parser.add_argument("--approved", action="store_true", help="Only approved users")
    
    # Show user
    show_parser = subparsers.add_parser("show", help="Show user details")
    show_parser.add_argument("telegram_id", help="Telegram user ID")
    
    # Approve user
    approve_parser = subparsers.add_parser("approve", help="Approve a user")
    approve_parser.add_argument("telegram_id", help="Telegram user ID")
    
    # Delete user
    delete_parser = subparsers.add_parser("delete", help="Delete a user")
    delete_parser.add_argument("telegram_id", help="Telegram user ID")
    
    # Stats
    stats_parser = subparsers.add_parser("stats", help="Show user stats")
    stats_parser.add_argument("telegram_id", help="Telegram user ID")
    
    args = parser.parse_args()
    manager = UserProfileManager()
    
    if args.command == "list":
        users = manager.list_users(only_approved=args.approved)
        print(f"\n{'='*60}")
        print(f"  REGISTERED USERS ({len(users)} total)")
        print(f"{'='*60}")
        for u in users:
            status = "[OK]" if u.is_approved else "[PENDING]"
            print(f"  {status} {u.telegram_id}: {u.name} <{u.email}>")
        print()
    
    elif args.command == "show":
        user = manager.get_user(args.telegram_id)
        if user:
            print(f"\n{'='*60}")
            print(f"  USER PROFILE: {user.name}")
            print(f"{'='*60}")
            print(f"  Telegram ID: {user.telegram_id}")
            print(f"  Email: {user.email}")
            print(f"  Approved: {'Yes' if user.is_approved else 'No'}")
            print(f"  Industries: {user.target_industries}")
            print(f"  Locations: {user.target_locations}")
            print(f"  Emails Sent: {user.total_emails_sent}")
            print()
        else:
            print(f"User {args.telegram_id} not found")
    
    elif args.command == "approve":
        result = manager.approve_user(args.telegram_id)
        print(f"Approve result: {result}")
    
    elif args.command == "delete":
        result = manager.delete_user(args.telegram_id)
        print(f"Delete result: {result}")
    
    elif args.command == "stats":
        stats = manager.get_user_stats(args.telegram_id)
        if stats:
            print(f"\n{'='*60}")
            print(f"  STATS: {stats['name']}")
            print(f"{'='*60}")
            print(f"  Emails Today: {stats['emails_sent_today']}/{stats['daily_limit']}")
            print(f"  Total Sent: {stats['total_emails_sent']}")
            print(f"  Total Leads: {stats['total_leads']}")
            print(f"  Leads by Status: {stats['leads_by_status']}")
            print()
        else:
            print(f"User {args.telegram_id} not found")
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
