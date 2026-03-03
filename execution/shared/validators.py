"""
Validators - Email and domain validation utilities.
Execution Layer - Shared utility module.

Consolidates:
- validate_email() in extract_contacts.py
- validate_email_format() in compliance_check.py
- Domain extraction logic duplicated in multiple files
"""

import re
from typing import Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_EMAIL_PATTERN = re.compile(
    r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)

_PERSONAL_DOMAINS = frozenset(
    [
        "gmail.com",
        "yahoo.com",
        "hotmail.com",
        "outlook.com",
        "aol.com",
        "icloud.com",
        "mail.com",
        "protonmail.com",
        "ymail.com",
        "live.com",
    ]
)


# ---------------------------------------------------------------------------
# Email validation
# ---------------------------------------------------------------------------


def validate_email_format(email: str) -> bool:
    """Return True if *email* matches the basic RFC-ish pattern.

    This is the single authoritative implementation.  Both
    ``extract_contacts.validate_email`` and
    ``compliance_check.validate_email_format`` used identical regexes — they
    are now both replaced by this function.
    """
    if not email or not isinstance(email, str):
        return False
    return bool(_EMAIL_PATTERN.match(email.strip()))


# Keep a short alias so existing callers that used the old name still work.
validate_email = validate_email_format


def is_personal_email(email: str) -> bool:
    """Return True if the email domain belongs to a consumer mail provider."""
    if not email or "@" not in email:
        return False
    domain = email.lower().split("@")[-1]
    return domain in _PERSONAL_DOMAINS


def normalize_email(email: str) -> str:
    """Lowercase and strip whitespace from an email address."""
    return email.strip().lower() if email else ""


# ---------------------------------------------------------------------------
# Domain helpers
# ---------------------------------------------------------------------------


def extract_domain_from_url(url: str) -> str:
    """Extract bare domain from a URL string.

    Examples::

        >>> extract_domain_from_url("https://www.paystack.com/about")
        'paystack.com'
        >>> extract_domain_from_url("paystack.com")
        'paystack.com'
    """
    if not url:
        return ""
    domain = url.lower()
    for prefix in ("https://", "http://", "www."):
        if domain.startswith(prefix):
            domain = domain[len(prefix):]
    # Drop path / query
    domain = domain.split("/")[0].split("?")[0].split("#")[0]
    return domain.strip()


def validate_domain(domain: str) -> bool:
    """Return True if *domain* looks like a valid hostname."""
    if not domain:
        return False
    pattern = re.compile(r"^[a-zA-Z0-9\-]+(\.[a-zA-Z0-9\-]+)+$")
    return bool(pattern.match(domain.strip()))
