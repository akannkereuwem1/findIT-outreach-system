"""
Send Email Module - SMTP Email Sending with Compliance
Execution Layer - Deterministic email sending

Refactored: SMTP credentials now loaded via shared.ConfigManager.
"""

import sys
import os
import io
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Optional, Tuple
from pathlib import Path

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

from shared.config_manager import ConfigManager

# Import local modules
from logger import (
    log_sent_email,
    is_do_not_contact,
    was_email_sent,
    add_to_do_not_contact
)
from rate_limiter import rate_limiter
from render_template import render_template, select_template, generate_personalization

_cfg = ConfigManager()


class EmailSender:
    """SMTP Email Sender with compliance checks."""
    
    def __init__(self):
        smtp_conf = _cfg.get_smtp_config()
        sender_info = _cfg.get_sender_info()

        self.smtp_host = smtp_conf["smtp_host"]
        self.smtp_port = smtp_conf["smtp_port"]
        self.smtp_username = smtp_conf["smtp_username"]
        self.smtp_password = smtp_conf["smtp_password"]
        self.sender_name = sender_info["SENDER_NAME"]
        self.sender_email = sender_info["SENDER_EMAIL"]

        self._validate_config()
    
    def _validate_config(self):
        """Validate SMTP configuration."""
        missing = []
        if not self.smtp_username:
            missing.append("SMTP_USERNAME")
        if not self.smtp_password:
            missing.append("SMTP_PASSWORD")
        if not self.sender_email:
            missing.append("SENDER_EMAIL")
        
        if missing:
            print(f"[WARNING] Missing environment variables: {', '.join(missing)}")
            print("Please configure .env file before sending emails.")
    
    def pre_send_check(self, recipient_email: str) -> Tuple[bool, str]:
        """
        Run pre-send compliance checks.
        Returns: (can_send, reason)
        """
        # Check do-not-contact list
        if is_do_not_contact(recipient_email):
            return False, "Recipient is in do-not-contact list"
        
        # Check if already sent
        if was_email_sent(recipient_email):
            return False, "Email already sent to this recipient"
        
        # Check rate limits
        can_send, reason = rate_limiter.can_send()
        if not can_send:
            return False, f"Rate limit: {reason}"
        
        return True, "OK"
    
    def send_email(
        self,
        recipient_email: str,
        recipient_name: str,
        company_name: str,
        company_industry: str,
        email_confidence: str = "medium",
        personalization: str = "",
        dry_run: bool = False
    ) -> Dict:
        """
        Send a personalized email to a contact.
        
        Args:
            recipient_email: Recipient's email address
            recipient_name: Recipient's name
            company_name: Company name
            company_industry: Industry (Tech, Finance, HealthCare, AI)
            email_confidence: Contact confidence level (high, medium, low)
            personalization: Custom personalization text
            dry_run: If True, don't actually send (for testing)
        
        Returns:
            Dict with status, message, and email details
        """
        # Pre-send checks
        can_send, reason = self.pre_send_check(recipient_email)
        if not can_send:
            return {
                "status": "skipped",
                "reason": reason,
                "recipient": recipient_email
            }
        
        # Select and render template
        template_name = select_template(email_confidence)
        
        if not personalization:
            personalization = generate_personalization(company_name, company_industry)
        
        rendered = render_template(
            template_name=template_name,
            recipient_name=recipient_name,
            company_name=company_name,
            company_industry=company_industry,
            personalization=personalization
        )
        
        subject = rendered["subject"]
        body = rendered["body"]
        
        if dry_run:
            print(f"[DRY RUN] Would send to: {recipient_email}")
            print(f"[DRY RUN] Subject: {subject}")
            return {
                "status": "dry_run",
                "recipient": recipient_email,
                "subject": subject,
                "template": template_name
            }
        
        # Build email
        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = f"{self.sender_name} <{self.sender_email}>"
        message["To"] = recipient_email
        message["Reply-To"] = self.sender_email
        
        # Add plain text body
        message.attach(MIMEText(body, "plain"))
        
        # Send email
        try:
            context = ssl.create_default_context()
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls(context=context)
                server.login(self.smtp_username, self.smtp_password)
                server.sendmail(
                    self.sender_email,
                    recipient_email,
                    message.as_string()
                )
            
            # Log successful send
            email_id = log_sent_email(
                contact_email=recipient_email,
                company_name=company_name,
                contact_name=recipient_name,
                template_used=template_name,
                subject=subject,
                status="sent"
            )
            
            # Record send for rate limiting
            rate_limiter.record_send()
            
            print(f"[SENT] Email sent to {recipient_email} at {company_name}")
            
            return {
                "status": "sent",
                "email_id": email_id,
                "recipient": recipient_email,
                "company": company_name,
                "subject": subject,
                "template": template_name
            }
            
        except smtplib.SMTPAuthenticationError as e:
            error_msg = "SMTP authentication failed. Check credentials."
            log_sent_email(
                contact_email=recipient_email,
                company_name=company_name,
                contact_name=recipient_name,
                template_used=template_name,
                subject=subject,
                status="failed",
                error_message=error_msg
            )
            return {
                "status": "failed",
                "error": error_msg,
                "recipient": recipient_email
            }
            
        except smtplib.SMTPRecipientsRefused as e:
            error_msg = f"Recipient refused: {recipient_email}"
            # Add to do-not-contact as bounced
            add_to_do_not_contact(recipient_email, company_name, "bounced", "smtp_refused")
            log_sent_email(
                contact_email=recipient_email,
                company_name=company_name,
                contact_name=recipient_name,
                template_used=template_name,
                subject=subject,
                status="failed",
                error_message=error_msg
            )
            return {
                "status": "failed",
                "error": error_msg,
                "recipient": recipient_email
            }
            
        except Exception as e:
            error_msg = str(e)
            log_sent_email(
                contact_email=recipient_email,
                company_name=company_name,
                contact_name=recipient_name,
                template_used=template_name,
                subject=subject,
                status="failed",
                error_message=error_msg
            )
            return {
                "status": "failed",
                "error": error_msg,
                "recipient": recipient_email
            }


# Global sender instance
email_sender = EmailSender()


def send_single_email(
    recipient_email: str,
    recipient_name: str,
    company_name: str,
    company_industry: str,
    email_confidence: str = "medium",
    personalization: str = "",
    dry_run: bool = False
) -> Dict:
    """Convenience function to send a single email."""
    return email_sender.send_email(
        recipient_email=recipient_email,
        recipient_name=recipient_name,
        company_name=company_name,
        company_industry=company_industry,
        email_confidence=email_confidence,
        personalization=personalization,
        dry_run=dry_run
    )


if __name__ == "__main__":
    # Test with dry run
    result = send_single_email(
        recipient_email="test@example.com",
        recipient_name="Test User",
        company_name="Example Corp",
        company_industry="Tech",
        dry_run=True
    )
    print(f"\nResult: {result}")
