"""
Template Renderer - Render personalized email templates
Execution Layer - Deterministic template rendering

Refactored: sender info now provided by shared.ConfigManager instead of
inline os.getenv calls.
"""

import sys
import os
import io
import re
from pathlib import Path
from typing import Dict, Optional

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

_cfg = ConfigManager()

# Email Templates
TEMPLATES = {
    "direct_application": {
        "subject": "SIWES Industrial Training Application - {{COMPANY_NAME}}",
        "body": """Dear {{RECIPIENT_NAME}},

I'm a software engineering student actively seeking a SIWES (Students Industrial Work Experience Scheme) Industrial Training placement, and {{COMPANY_NAME}}'s work in {{COMPANY_INDUSTRY}} genuinely excites me. {{PERSONALIZATION}}

I bring hands-on experience with modern development practices, and I'm eager to contribute while learning from your engineering team during my IT period.

Would you be open to a brief conversation about potential SIWES/IT placement opportunities?

My portfolio: {{SENDER_PORTFOLIO}}
LinkedIn: {{SENDER_LINKEDIN}}

Thank you for your time.

Best regards,
{{SENDER_NAME}}
{{SENDER_PHONE}}

---
To opt out of future emails, reply with "unsubscribe"."""
    },
    
    "referral_request": {
        "subject": "SIWES Industrial Training Inquiry - {{COMPANY_NAME}}",
        "body": """Dear {{RECIPIENT_NAME}},

I hope this message finds you well. I'm reaching out because I'm passionate about {{COMPANY_INDUSTRY}} and impressed by {{COMPANY_NAME}}'s growth in Nigeria.

I'm currently seeking a SIWES (Students Industrial Work Experience Scheme) Industrial Training placement and would greatly appreciate any guidance you could share about {{COMPANY_NAME}}'s IT placement programme or the best way to apply.

{{PERSONALIZATION}}

Portfolio: {{SENDER_PORTFOLIO}}

Thank you for any direction you can provide.

Warm regards,
{{SENDER_NAME}}

---
To opt out of future emails, reply with "unsubscribe"."""
    },
    
    "general_inquiry": {
        "subject": "SIWES Industrial Training Application - {{COMPANY_NAME}}",
        "body": """Dear {{RECIPIENT_NAME}},

I am writing to inquire about SIWES (Students Industrial Work Experience Scheme) Industrial Training placement opportunities at {{COMPANY_NAME}}.

As a developer with experience in building software solutions, I am drawn to {{COMPANY_NAME}}'s work in {{COMPANY_INDUSTRY}} and would welcome the chance to contribute to your team during my IT period.

{{PERSONALIZATION}}

Please let me know if there are any current or upcoming SIWES/IT placement openings, or the appropriate person to contact.

Portfolio: {{SENDER_PORTFOLIO}}
LinkedIn: {{SENDER_LINKEDIN}}

Thank you for your consideration.

Best regards,
{{SENDER_NAME}}
{{SENDER_EMAIL}}

---
To opt out of future emails, reply with "unsubscribe"."""
    }
}


def get_sender_info() -> Dict[str, str]:
    """Get sender information from ConfigManager (sourced from .env)."""
    return _cfg.get_sender_info()


def render_template(
    template_name: str,
    recipient_name: str,
    company_name: str,
    company_industry: str,
    personalization: str = "",
    custom_variables: Optional[Dict[str, str]] = None
) -> Dict[str, str]:
    """
    Render an email template with variables.
    
    Args:
        template_name: One of 'direct_application', 'referral_request', 'general_inquiry'
        recipient_name: Name of recipient or 'Hiring Team'
        company_name: Target company name
        company_industry: Industry (Tech, Finance, HealthCare, AI)
        personalization: Custom personalization sentence
        custom_variables: Additional template variables
    
    Returns:
        Dict with 'subject' and 'body' keys
    """
    if template_name not in TEMPLATES:
        raise ValueError(f"Unknown template: {template_name}. Available: {list(TEMPLATES.keys())}")
    
    template = TEMPLATES[template_name]
    
    # Build variable map
    variables = get_sender_info()
    variables.update({
        "RECIPIENT_NAME": recipient_name or "Hiring Team",
        "COMPANY_NAME": company_name,
        "COMPANY_INDUSTRY": company_industry,
        "ROLE_TYPE": "SIWES Industrial Training",
        "PERSONALIZATION": personalization if personalization else "",
    })
    
    if custom_variables:
        variables.update(custom_variables)
    
    # Render subject
    subject = template["subject"]
    for key, value in variables.items():
        subject = subject.replace(f"{{{{{key}}}}}", str(value))
    
    # Render body
    body = template["body"]
    for key, value in variables.items():
        body = body.replace(f"{{{{{key}}}}}", str(value))
    
    # Clean up empty personalization
    body = re.sub(r'\n\s*\n\s*\n', '\n\n', body)
    
    return {
        "subject": subject,
        "body": body,
        "template_used": template_name
    }


def select_template(email_confidence: str) -> str:
    """
    Select appropriate template based on contact confidence.
    
    Args:
        email_confidence: 'high', 'medium', or 'low'
    
    Returns:
        Template name
    """
    mapping = {
        "high": "direct_application",
        "medium": "referral_request",
        "low": "general_inquiry"
    }
    return mapping.get(email_confidence, "general_inquiry")


def generate_personalization(company_name: str, industry: str) -> str:
    """
    Generate a placeholder personalization string.
    User should customize this for each company.
    """
    templates = {
        "Tech": f"I've been following {company_name}'s innovative tech solutions and am impressed by your engineering culture, which I believe would be an ideal environment for my IT placement.",
        "Finance": f"I admire {company_name}'s contribution to financial inclusion in Nigeria and believe my SIWES placement here would give me hands-on fintech experience.",
        "HealthCare": f"Your work at {company_name} in improving healthcare access in Nigeria resonates with my passion for impactful technology, and I'd love to do my IT placement with your team.",
        "AI": f"I'm excited by {company_name}'s AI initiatives and would love to gain practical machine learning experience during my SIWES IT placement.",
        "Banking": f"I am eager to gain practical banking technology experience at {company_name} during my SIWES Industrial Training placement."
    }
    return templates.get(industry, f"I'm impressed by {company_name}'s work and would be thrilled to complete my SIWES Industrial Training placement with your team.")


if __name__ == "__main__":
    # Test template rendering
    result = render_template(
        template_name="direct_application",
        recipient_name="John Doe",
        company_name="TechCorp Nigeria",
        company_industry="Tech",
        personalization="I recently read about your expansion into AI-powered logistics."
    )
    
    print("=== Rendered Email ===")
    print(f"Subject: {result['subject']}")
    print(f"\n{result['body']}")
