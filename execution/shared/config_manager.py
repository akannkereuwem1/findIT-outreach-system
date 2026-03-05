"""
Config Manager - Centralized environment and configuration loading.
Execution Layer - Shared utility module.

Consolidates:
- load_dotenv() calls spread across 7 files
- os.getenv() calls for SMTP / sender / Snov credentials
- config.json loading duplicated in multiple places
- Path definitions duplicated across 6 files
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv


class Paths:
    """Canonical path registry for the project.

    Import this class anywhere to get consistent paths:

        from shared.config_manager import Paths
        leads = json.load(open(Paths.LEADS_FILE))
    """

    BASE_DIR: Path = Path(__file__).parent.parent.parent
    TMP_DIR: Path = BASE_DIR / ".tmp"

    LEADS_FILE: Path = TMP_DIR / "leads.json"
    CONTACTS_FILE: Path = TMP_DIR / "contacts.json"
    SENT_LOG: Path = TMP_DIR / "sent_log.json"
    DO_NOT_CONTACT: Path = TMP_DIR / "do_not_contact.json"
    RESPONSES_LOG: Path = TMP_DIR / "responses.json"

    ENV_FILE: Path = BASE_DIR / ".env"
    CONFIG_FILE: Path = BASE_DIR / "config.json"


class ConfigManager:
    """Centralised, cached config/environment loader.

    Usage::

        from shared.config_manager import ConfigManager
        cfg = ConfigManager()
        smtp = cfg.get_smtp_config()
    """

    def __init__(self, env_path: Optional[Path] = None, config_path: Optional[Path] = None):
        self._env_path = env_path or Paths.ENV_FILE
        self._config_path = config_path or Paths.CONFIG_FILE

        self._env_loaded = False
        self._config: Dict[str, Any] = {}
        self._load()

    # ------------------------------------------------------------------
    # Internal loaders
    # ------------------------------------------------------------------

    def _load(self) -> None:
        """Load .env and config.json once."""
        load_dotenv(self._env_path)
        self._env_loaded = True
        self._config = self._load_config_json()

    def _load_config_json(self) -> Dict[str, Any]:
        """Load config.json safely."""
        if self._config_path.exists():
            try:
                with open(self._config_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError as exc:
                print(f"[WARNING] Could not parse config.json: {exc}")
        return {}

    def reload_config(self) -> None:
        """Force a reload of .env and config.json (call after editing config)."""
        self._load()

    # ------------------------------------------------------------------
    # Raw accessors
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        """Get an environment variable with optional default."""
        return os.getenv(key, default)

    def get_config(self, *keys: str, default: Any = None) -> Any:
        """Navigate nested config.json by key path.

        Example::
            cfg.get_config("rate_limits", "daily_email_limit", default=10)
        """
        node = self._config
        for key in keys:
            if not isinstance(node, dict):
                return default
            node = node.get(key, None)
            if node is None:
                return default
        return node

    # ------------------------------------------------------------------
    # SMTP / email sending
    # ------------------------------------------------------------------

    def get_smtp_config(self) -> Dict[str, Any]:
        """Return SMTP connection parameters."""
        return {
            "smtp_host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
            "smtp_port": int(os.getenv("SMTP_PORT", 587)),
            "smtp_username": os.getenv("SMTP_USERNAME"),
            "smtp_password": os.getenv("SMTP_PASSWORD"),
        }

    def get_sender_info(self) -> Dict[str, str]:
        """Return sender identity variables for email templates."""
        return {
            "SENDER_NAME": os.getenv("SENDER_NAME", "[Your Name]"),
            "SENDER_EMAIL": os.getenv("SENDER_EMAIL", "[your-email@example.com]"),
            "SENDER_PHONE": os.getenv("SENDER_PHONE", "[Your Phone]"),
            "SENDER_LINKEDIN": os.getenv("SENDER_LINKEDIN", "[Your LinkedIn URL]"),
            "SENDER_PORTFOLIO": os.getenv("SENDER_PORTFOLIO", "[Your Portfolio URL]"),
        }

    # ------------------------------------------------------------------
    # Rate limits
    # ------------------------------------------------------------------

    def get_rate_limits(self) -> Dict[str, int]:
        """Return rate-limit configuration from config.json (with defaults)."""
        rl = self._config.get("rate_limits", {})
        return {
            "daily_email_limit": int(rl.get("daily_email_limit", 10)),
            "hourly_email_limit": int(rl.get("hourly_email_limit", 5)),
            "min_delay_between_emails_seconds": int(
                rl.get("min_delay_between_emails_seconds", 120)
            ),
        }

    # ------------------------------------------------------------------
    # Snov.io credentials
    # ------------------------------------------------------------------

    def get_snov_credentials(self) -> Dict[str, Optional[str]]:
        """Return Snov.io API credentials."""
        return {
            "user_id": os.getenv("SNOV_USER_ID"),
            "api_secret": os.getenv("SNOV_API_SECRET"),
        }

    # ------------------------------------------------------------------
    # Target geography / industry
    # ------------------------------------------------------------------

    def get_targets(self) -> Dict[str, Any]:
        """Return geographic and industry targeting from config.json."""
        targets = self._config.get("targets", {})
        return {
            "geographic_locations": targets.get("geographic_locations", ["Lagos", "Abuja", "Uyo"]),
            "country": targets.get("country", "Nigeria"),
            "industries": targets.get("industries", ["Tech", "Finance", "HealthCare", "AI"]),
            "role_type": targets.get("role_type", "Software Engineering Internship"),
        }

    # ------------------------------------------------------------------
    # Telegram
    # ------------------------------------------------------------------

    def get_telegram_config(self) -> Dict[str, Optional[str]]:
        """Return Telegram bot credentials."""
        return {
            "bot_token": os.getenv("TELEGRAM_BOT_TOKEN"),
            "allowed_user_id": os.getenv("ALLOWED_USER_ID"),
        }

    # ------------------------------------------------------------------
    # Google Sheets
    # ------------------------------------------------------------------

    def get_sheets_config(self) -> Dict[str, Optional[str]]:
        """Return Google Sheets integration config."""
        return {
            "service_account_json": os.getenv(
                "GOOGLE_SERVICE_ACCOUNT_JSON",
                "credentials/google_service_account.json",
            ),
            "sheet_id": os.getenv("GOOGLE_SHEET_ID"),
            "log_tab": os.getenv("GOOGLE_LOG_TAB", "Outreach Log"),
            "summary_tab": os.getenv("GOOGLE_SUMMARY_TAB", "Summary"),
        }


# Module-level singleton
_cm: Optional[ConfigManager] = None


def get_config_manager() -> ConfigManager:
    """Return the module-level ConfigManager singleton."""
    global _cm
    if _cm is None:
        _cm = ConfigManager()
    return _cm
