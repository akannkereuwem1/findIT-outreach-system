"""
Utils - Common helper functions.
Execution Layer - Shared utility module.

Consolidates:
- get_company_industry() duplicated in main.py AND quick_send.py
- extract_domain() duplicated in scrape_companies.py, extract_contacts.py, add_data.py
- normalize_company_name() (new, convenience)
- format_timestamp() (new, convenience)
- safe_get() (new, convenience)
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from .validators import extract_domain_from_url


# ---------------------------------------------------------------------------
# Company / lead helpers
# ---------------------------------------------------------------------------


def get_company_industry(company_name: str, leads: Optional[List[Dict]] = None) -> str:
    """Return the industry for *company_name* by searching *leads*.

    If *leads* is None the caller is expected to pass in the loaded list.
    Falls back to ``'Tech'`` when no match is found.

    This is the single authoritative implementation.  Previously duplicated
    verbatim in ``main.py`` and ``quick_send.py``.

    Example::

        from shared.data_manager import DataManager
        from shared.utils import get_company_industry

        dm = DataManager()
        industry = get_company_industry("Paystack", dm.load_leads())
    """
    if not leads:
        return "Tech"
    for lead in leads:
        if lead.get("company_name", "").lower() == company_name.lower():
            return lead.get("industry", "Tech")
    return "Tech"


def normalize_company_name(name: str) -> str:
    """Return a lowercase, stripped version of *name* for comparisons."""
    return name.strip().lower() if name else ""


# ---------------------------------------------------------------------------
# Domain / URL helpers
# ---------------------------------------------------------------------------


def extract_domain(url: str) -> str:
    """Extract bare domain from a URL string.

    Thin re-export of ``validators.extract_domain_from_url`` so callers can
    just do ``from shared.utils import extract_domain``.
    """
    return extract_domain_from_url(url)


# ---------------------------------------------------------------------------
# Dict helpers
# ---------------------------------------------------------------------------


def safe_get(dict_obj: Dict, key: str, default: Any = None) -> Any:
    """Safe dictionary getter that never raises ``KeyError``."""
    return dict_obj.get(key, default) if isinstance(dict_obj, dict) else default


# ---------------------------------------------------------------------------
# Timestamp helpers
# ---------------------------------------------------------------------------


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """Return an ISO-8601 timestamp string.

    Uses *dt* if provided, otherwise uses ``datetime.now()``.
    """
    return (dt or datetime.now()).isoformat()
