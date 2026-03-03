"""
Shared utilities for the Internship Outreach Automation system.
Provides centralized data access, config management, validation, and helpers.
"""

from .data_manager import DataManager
from .config_manager import ConfigManager
from .validators import validate_email_format, is_personal_email, validate_domain, extract_domain_from_url, normalize_email
from .utils import get_company_industry, extract_domain, normalize_company_name, format_timestamp, safe_get

__all__ = [
    "DataManager",
    "ConfigManager",
    "validate_email_format",
    "is_personal_email",
    "validate_domain",
    "extract_domain_from_url",
    "normalize_email",
    "get_company_industry",
    "extract_domain",
    "normalize_company_name",
    "format_timestamp",
    "safe_get",
]
