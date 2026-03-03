"""
Data Manager - Centralized data access for all JSON operations.
Execution Layer - Shared utility module.

Consolidates:
- load_json() / save_json()  (was duplicated in logger.py + others)
- ensure_tmp_dir()           (was duplicated in scrape_companies, extract_contacts, logger)
- load_leads() / save_leads()    (was duplicated in scrape_companies + extract_contacts)
- load_contacts() / save_contacts() (was duplicated in extract_contacts + snov_integration)
- load_sent_log() / save_sent_log()
- load_do_not_contact() / save_do_not_contact()
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


class DataManager:
    """Centralized manager for all .tmp/ JSON data files."""

    def __init__(self):
        # Resolve paths relative to project root (two levels above execution/shared/)
        self.base_dir: Path = Path(__file__).parent.parent.parent
        self.tmp_dir: Path = self.base_dir / ".tmp"

        # Canonical file paths
        self.leads_file: Path = self.tmp_dir / "leads.json"
        self.contacts_file: Path = self.tmp_dir / "contacts.json"
        self.sent_log_file: Path = self.tmp_dir / "sent_log.json"
        self.dnc_file: Path = self.tmp_dir / "do_not_contact.json"
        self.responses_file: Path = self.tmp_dir / "responses.json"

        self.ensure_tmp_dir()

    # ------------------------------------------------------------------
    # Directory helpers
    # ------------------------------------------------------------------

    def ensure_tmp_dir(self) -> None:
        """Ensure .tmp directory exists."""
        self.tmp_dir.mkdir(exist_ok=True)

    # ------------------------------------------------------------------
    # Generic load / save
    # ------------------------------------------------------------------

    def _load_json(self, filepath: Path) -> List[Dict]:
        """Generic JSON loader with error handling. Returns [] if missing or corrupt."""
        if filepath.exists():
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError as exc:
                print(f"[ERROR] Failed to parse {filepath.name}: {exc}")
                return []
        return []

    def _save_json(self, filepath: Path, data: List[Dict]) -> None:
        """Generic JSON saver with error handling. Raises on failure."""
        self.ensure_tmp_dir()
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as exc:
            print(f"[ERROR] Failed to save {filepath.name}: {exc}")
            raise

    # ------------------------------------------------------------------
    # Leads (companies)
    # ------------------------------------------------------------------

    def load_leads(self) -> List[Dict]:
        """Load company leads from .tmp/leads.json."""
        return self._load_json(self.leads_file)

    def save_leads(self, leads: List[Dict]) -> None:
        """Persist company leads to .tmp/leads.json."""
        self._save_json(self.leads_file, leads)

    # ------------------------------------------------------------------
    # Contacts
    # ------------------------------------------------------------------

    def load_contacts(self) -> List[Dict]:
        """Load contacts from .tmp/contacts.json."""
        return self._load_json(self.contacts_file)

    def save_contacts(self, contacts: List[Dict]) -> None:
        """Persist contacts to .tmp/contacts.json."""
        self._save_json(self.contacts_file, contacts)

    # ------------------------------------------------------------------
    # Sent log
    # ------------------------------------------------------------------

    def load_sent_log(self) -> List[Dict]:
        """Load the email audit log from .tmp/sent_log.json."""
        return self._load_json(self.sent_log_file)

    def save_sent_log(self, log: List[Dict]) -> None:
        """Persist the email audit log to .tmp/sent_log.json."""
        self._save_json(self.sent_log_file, log)

    # ------------------------------------------------------------------
    # Do-not-contact list
    # ------------------------------------------------------------------

    def load_do_not_contact(self) -> List[Dict]:
        """Load do-not-contact list from .tmp/do_not_contact.json."""
        return self._load_json(self.dnc_file)

    def save_do_not_contact(self, dnc: List[Dict]) -> None:
        """Persist do-not-contact list to .tmp/do_not_contact.json."""
        self._save_json(self.dnc_file, dnc)

    # ------------------------------------------------------------------
    # Responses log
    # ------------------------------------------------------------------

    def load_responses(self) -> List[Dict]:
        """Load response log from .tmp/responses.json."""
        return self._load_json(self.responses_file)

    def save_responses(self, responses: List[Dict]) -> None:
        """Persist response log to .tmp/responses.json."""
        self._save_json(self.responses_file, responses)

    # ------------------------------------------------------------------
    # Convenience: generic access by filename (for legacy callers)
    # ------------------------------------------------------------------

    def load_file(self, filepath: Path) -> List[Dict]:
        """Load any JSON file. Convenience wrapper around _load_json."""
        return self._load_json(filepath)

    def save_file(self, filepath: Path, data: List[Dict]) -> None:
        """Save any JSON file. Convenience wrapper around _save_json."""
        self._save_json(filepath, data)


# Module-level singleton for convenience
_dm: Optional[DataManager] = None


def get_data_manager() -> DataManager:
    """Return the module-level DataManager singleton."""
    global _dm
    if _dm is None:
        _dm = DataManager()
    return _dm
