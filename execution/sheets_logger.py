"""
Google Sheets Logger - Real-time outreach tracking.
Execution Layer - GoogleSheetsLoggingAgent implementation.

Logs every sent email to a Google Sheet with two tabs:
  • "Outreach Log"  — one row per email (append-only)
  • "Summary"       — live stats (total sent, by industry, response rate)

Authentication: Google Service Account JSON key.

Setup (one-time):
  1. Go to https://console.cloud.google.com/
  2. Create a project → Enable "Google Sheets API"
  3. Create a Service Account → Download JSON key
  4. Save key as  credentials/google_service_account.json
  5. Create a Google Sheet → share it with the service account email
  6. Add to .env:
       GOOGLE_SHEET_ID=<sheet id from URL>
       GOOGLE_SERVICE_ACCOUNT_JSON=credentials/google_service_account.json

Usage:
  python execution/sheets_logger.py          # Show sheet status
  python execution/sheets_logger.py sync     # Sync all sent_log.json → sheet
  python execution/sheets_logger.py test     # Log a test row
"""

import sys
import os
import io
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Fix Windows console encoding (only once)
if sys.platform == "win32" and not os.environ.get("_ENCODING_FIXED"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        os.environ["_ENCODING_FIXED"] = "1"
    except (AttributeError, io.UnsupportedOperation):
        pass

sys.path.insert(0, str(Path(__file__).parent))

from shared.config_manager import ConfigManager
from shared.data_manager import DataManager

_cfg = ConfigManager()
_dm = DataManager()

# ---------------------------------------------------------------------------
# Column layout for "Outreach Log" tab
# ---------------------------------------------------------------------------
LOG_HEADERS = [
    "Company Name",
    "Website",
    "Industry",
    "Contact Email",
    "Contact Name",
    "Source",
    "Template Used",
    "Subject",
    "Date Contacted",
    "Status",          # Sent / Failed / Replied
    "Notes",
]

# Column layout for "Summary" tab
SUMMARY_HEADERS = [
    "Metric",
    "Value",
    "Updated At",
]


class SheetsLogger:
    """Append-only Google Sheets logger for outreach activity."""

    def __init__(self):
        self._sh_cfg = _cfg.get_sheets_config()
        self._sheet_id: Optional[str] = self._sh_cfg.get("sheet_id")
        self._sa_json: Optional[str] = self._sh_cfg.get("service_account_json")
        self._log_tab: str = self._sh_cfg.get("log_tab", "Outreach Log")
        self._summary_tab: str = self._sh_cfg.get("summary_tab", "Summary")
        self._gc = None          # gspread client
        self._spreadsheet = None # opened spreadsheet

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _is_configured(self) -> bool:
        """Return True if all required credentials are present."""
        return bool(self._sheet_id and self._sa_json)

    def _connect(self) -> bool:
        """Authenticate and open the spreadsheet. Returns False on failure."""
        if self._spreadsheet:
            return True  # already connected

        if not self._is_configured():
            print("[SHEETS] Not configured — set GOOGLE_SHEET_ID and "
                  "GOOGLE_SERVICE_ACCOUNT_JSON in .env")
            return False

        try:
            import gspread
            from google.oauth2.service_account import Credentials

            sa_path = Path(self._sa_json)
            # Resolve relative to project root
            if not sa_path.is_absolute():
                sa_path = _dm.base_dir / sa_path

            if not sa_path.exists():
                print(f"[SHEETS] Service account file not found: {sa_path}")
                return False

            scopes = [
                "https://www.googleapis.com/auth/spreadsheets",
                "https://www.googleapis.com/auth/drive.file",
            ]
            creds = Credentials.from_service_account_file(str(sa_path), scopes=scopes)
            self._gc = gspread.authorize(creds)
            self._spreadsheet = self._gc.open_by_key(self._sheet_id)
            return True

        except Exception as exc:
            print(f"[SHEETS] Connection failed: {type(exc).__name__}: {exc}")
            return False

    def _get_or_create_worksheet(self, title: str, rows: int = 1000, cols: int = 20):
        """Get worksheet by title, creating it if it doesn't exist."""
        try:
            return self._spreadsheet.worksheet(title)
        except Exception:
            return self._spreadsheet.add_worksheet(title=title, rows=rows, cols=cols)

    def _ensure_headers(self, ws, headers: List[str]):
        """Write headers in row 1 if they're not already there."""
        existing = ws.row_values(1)
        if existing != headers:
            ws.update(range_name="A1", values=[headers])
            # Bold headers
            try:
                ws.format("A1:Z1", {
                    "textFormat": {"bold": True},
                    "backgroundColor": {"red": 0.23, "green": 0.47, "blue": 0.85},
                })
            except Exception:
                pass  # Formatting is best-effort

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def log_email(
        self,
        contact_email: str,
        company_name: str,
        contact_name: str,
        template_used: str,
        subject: str,
        status: str = "Sent",
        notes: str = "",
    ) -> bool:
        """Append one row to the Outreach Log tab. Returns True on success."""
        if not self._connect():
            return False

        try:
            # Look up website + industry from leads
            website  = self._get_company_website(company_name)
            industry = self._get_company_industry(company_name)

            ws = self._get_or_create_worksheet(self._log_tab)
            self._ensure_headers(ws, LOG_HEADERS)

            row = [
                company_name,
                website,
                industry,
                contact_email,
                contact_name,
                "",                                    # Source (will be filled by sync)
                template_used,
                subject,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                status,
                notes,
            ]
            ws.append_row(row, value_input_option="USER_ENTERED")
            print(f"[SHEETS] Logged: {contact_email} → {self._log_tab}")
            return True

        except Exception as exc:
            print(f"[SHEETS] Failed to log email: {exc}")
            return False

    def update_status(self, contact_email: str, new_status: str) -> bool:
        """Find a row by email and update its Status column."""
        if not self._connect():
            return False

        try:
            ws = self._get_or_create_worksheet(self._log_tab)
            # Find the email column index (C = 3)
            email_col = LOG_HEADERS.index("Contact Email") + 1
            status_col = LOG_HEADERS.index("Status") + 1
            notes_col  = LOG_HEADERS.index("Notes") + 1

            cell = ws.find(contact_email, in_column=email_col)
            if cell:
                ws.update_cell(cell.row, status_col, new_status)
                ws.update_cell(cell.row, notes_col,
                               f"Updated {datetime.now().strftime('%Y-%m-%d %H:%M')}")
                print(f"[SHEETS] Updated status: {contact_email} → {new_status}")
                return True
            else:
                print(f"[SHEETS] Row not found for: {contact_email}")
                return False

        except Exception as exc:
            print(f"[SHEETS] Failed to update status: {exc}")
            return False

    def sync_from_log(self, force: bool = False) -> Dict:
        """Sync entire sent_log.json → Outreach Log tab.

        Skips emails already present in the sheet (by email + date) unless force=True.
        Returns dict with counts: {synced, skipped, errors}
        """
        if not self._connect():
            return {"synced": 0, "skipped": 0, "errors": 0, "reason": "not connected"}

        sent_log = _dm.load_sent_log()
        if not sent_log:
            print("[SHEETS] sent_log.json is empty — nothing to sync")
            return {"synced": 0, "skipped": 0, "errors": 0}

        try:
            ws = self._get_or_create_worksheet(self._log_tab)
            self._ensure_headers(ws, LOG_HEADERS)

            # Dedup check is built dynamically after loading industry_map below

            leads = _dm.load_leads()
            website_map  = {l["company_name"].lower(): l.get("website", "")  for l in leads}
            industry_map = {l["company_name"].lower(): l.get("industry", "") for l in leads}

            # Use LOG_HEADERS to find the right column dynamically
            email_col_idx = LOG_HEADERS.index("Contact Email") + 1
            if not force:
                existing_emails = set(ws.col_values(email_col_idx))
            else:
                existing_emails = set()

            rows_to_add = []
            skipped = 0
            errors = 0

            for entry in sent_log:
                email = entry.get("contact_email", "")
                if not force and email in existing_emails:
                    skipped += 1
                    continue

                try:
                    company = entry.get("company_name", "")
                    row = [
                        company,
                        website_map.get(company.lower(), ""),
                        industry_map.get(company.lower(), ""),
                        email,
                        entry.get("contact_name", ""),
                        "",
                        entry.get("template_used", ""),
                        entry.get("subject", ""),
                        entry.get("sent_timestamp", "")[:19].replace("T", " "),
                        entry.get("status", "sent").capitalize(),
                        entry.get("error_message") or "",
                    ]
                    rows_to_add.append(row)
                except Exception as exc:
                    errors += 1
                    print(f"[SHEETS] Error preparing row for {email}: {exc}")

            if rows_to_add:
                # Batch append is faster than one-by-one
                ws.append_rows(rows_to_add, value_input_option="USER_ENTERED")

            synced = len(rows_to_add)
            print(f"[SHEETS] Sync complete: {synced} synced, {skipped} skipped, {errors} errors")
            return {"synced": synced, "skipped": skipped, "errors": errors}

        except BaseException as exc:
            print(f"[SHEETS] Sync failed: {type(exc).__name__}: {exc}")
            return {"synced": 0, "skipped": 0, "errors": 1, "reason": str(exc)}

    def update_summary(self) -> bool:
        """Rewrite the Summary tab with current stats from sent_log.json."""
        if not self._connect():
            return False

        try:
            ws = self._get_or_create_worksheet(self._summary_tab, rows=50, cols=5)
            self._ensure_headers(ws, SUMMARY_HEADERS)

            sent_log = _dm.load_sent_log()
            contacts  = _dm.load_contacts()
            leads     = _dm.load_leads()
            dnc       = _dm.load_do_not_contact()

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            today   = datetime.now().date().isoformat()

            total_sent    = sum(1 for e in sent_log if e.get("status") == "sent")
            total_failed  = sum(1 for e in sent_log if e.get("status") == "failed")
            today_sent    = sum(1 for e in sent_log
                                if e.get("sent_timestamp", "").startswith(today)
                                and e.get("status") == "sent")
            pending       = sum(1 for c in contacts if c.get("status") == "pending")
            contacted     = sum(1 for c in contacts if c.get("status") == "contacted")
            replied       = sum(1 for e in sent_log if e.get("replied"))

            # By-industry breakdown
            industry_sent: Dict[str, int] = {}
            website_to_ind = {
                l["company_name"].lower(): l.get("industry", "Unknown") for l in leads
            }
            for entry in sent_log:
                if entry.get("status") == "sent":
                    ind = website_to_ind.get(entry.get("company_name", "").lower(), "Unknown")
                    industry_sent[ind] = industry_sent.get(ind, 0) + 1

            rows = [
                SUMMARY_HEADERS,
                ["--- TOTALS ---", "", now_str],
                ["Total Emails Sent", total_sent, now_str],
                ["Total Failed", total_failed, now_str],
                ["Sent Today", today_sent, now_str],
                ["Replied", replied, now_str],
                ["Response Rate", f"{replied/total_sent*100:.1f}%" if total_sent else "0%", now_str],
                ["", "", ""],
                ["--- CONTACTS ---", "", ""],
                ["Total Contacts", len(contacts), now_str],
                ["Pending", pending, now_str],
                ["Contacted", contacted, now_str],
                ["Do-Not-Contact List", len(dnc), now_str],
                ["", "", ""],
                ["--- COMPANIES ---", "", ""],
                ["Total in Database", len(leads), now_str],
                ["", "", ""],
                ["--- BY INDUSTRY (Sent) ---", "", ""],
            ]
            for ind, count in sorted(industry_sent.items(), key=lambda x: -x[1]):
                rows.append([ind, count, now_str])

            ws.clear()
            ws.update(range_name="A1", values=rows)

            # Format header row only (single API call)
            try:
                ws.format("A1:C1", {"textFormat": {"bold": True}})
            except Exception:
                pass

            print(f"[SHEETS] Summary tab updated — {total_sent} total sent, {replied} replies")
            return True

        except BaseException as exc:
            print(f"[SHEETS] Failed to update summary: {type(exc).__name__}: {exc}")
            return False

    def get_sheet_url(self) -> str:
        """Return the browser URL for the sheet."""
        if self._sheet_id:
            return f"https://docs.google.com/spreadsheets/d/{self._sheet_id}"
        return "(not configured)"

    def status(self) -> Dict:
        """Return connection + sheet info for display."""
        if not self._is_configured():
            return {
                "configured": False,
                "reason": "Missing GOOGLE_SHEET_ID or GOOGLE_SERVICE_ACCOUNT_JSON in .env",
                "url": None,
            }
        connected = self._connect()
        info = {
            "configured": True,
            "connected": connected,
            "sheet_id": self._sheet_id,
            "url": self.get_sheet_url(),
            "log_tab": self._log_tab,
            "summary_tab": self._summary_tab,
        }
        if connected:
            try:
                ws = self._get_or_create_worksheet(self._log_tab)
                all_vals = ws.get_all_values()
                info["logged_rows"] = max(0, len(all_vals) - 1)  # excl header
            except Exception:
                info["logged_rows"] = "?"
        return info

    # ------------------------------------------------------------------
    # Internal data helpers
    # ------------------------------------------------------------------

    def _get_company_website(self, company_name: str) -> str:
        leads = _dm.load_leads()
        for l in leads:
            if l.get("company_name", "").lower() == company_name.lower():
                return l.get("website", "")
        return ""

    def _get_company_industry(self, company_name: str) -> str:
        leads = _dm.load_leads()
        for l in leads:
            if l.get("company_name", "").lower() == company_name.lower():
                return l.get("industry", "")
        return ""


# Module-level singleton
_sl: Optional[SheetsLogger] = None


def get_sheets_logger() -> SheetsLogger:
    """Return the module-level SheetsLogger singleton."""
    global _sl
    if _sl is None:
        _sl = SheetsLogger()
    return _sl


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    sl = SheetsLogger()

    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"

    if cmd == "status":
        info = sl.status()
        print("\n" + "="*50)
        print("  GOOGLE SHEETS STATUS")
        print("="*50)
        for k, v in info.items():
            print(f"  {k}: {v}")
        print("="*50)

    elif cmd == "sync":
        force = "--force" in sys.argv
        print(f"\n[Syncing sent_log.json → Google Sheets{'  (force)' if force else ''}...]")
        result = sl.sync_from_log(force=force)
        sl.update_summary()
        print(f"\nResult: {result}")

    elif cmd == "summary":
        print("\n[Updating Summary tab...]")
        sl.update_summary()

    elif cmd == "test":
        print("\n[Logging test row...]")
        ok = sl.log_email(
            contact_email="test@example.com",
            company_name="Test Corp",
            contact_name="Test User",
            template_used="general_inquiry",
            subject="Test Subject",
            status="Sent",
            notes="test row — safe to delete",
        )
        print(f"Result: {'OK' if ok else 'FAILED'}")

    else:
        print(f"Unknown command: {cmd}")
        print("Usage: python sheets_logger.py [status|sync|summary|test]")
