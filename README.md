# FindIT Automation

Automated internship outreach system for Nigerian tech companies. Built with compliance-first design using the DOE (Directive-Orchestration-Execution) framework.

## What It Does

1. **Discovers** tech companies automatically (Research Agent)
2. **Stores** companies you want to contact
3. **Finds** HR/recruiter email addresses
4. **Sends** personalized internship request emails
5. **Tracks** everything for compliance

## Quick Start

### Prerequisites

- Python 3.8+
- Gmail account with [App Password](https://support.google.com/accounts/answer/185833)

### Installation

```bash
git clone https://github.com/yourusername/findme_automation.git
cd findme_automation
pip install -r requirements.txt
```

### Configuration

1. Copy `.env.template` to `.env`
2. Add your credentials:

```env
GMAIL_ADDRESS=your.email@gmail.com
GMAIL_APP_PASSWORD=your-16-char-app-password
SENDER_NAME=Your Full Name
```

3. Update `config.json` with your details (portfolio links, target industries, etc.)

### First Run

```bash
# Load sample companies
python execution/main.py seed

# Check system status
python execution/main.py status

# Send emails (test mode first)
python execution/main.py send --dry-run

# Send for real
python execution/main.py send
```

## Usage

### Commands

| Command | Description |
|---------|-------------|
| `python execution/main.py status` | View dashboard (contacts, limits, stats) |
| `python execution/main.py send` | Send outreach emails (asks for confirmation) |
| `python execution/main.py send --dry-run` | Preview without sending |
| `python execution/main.py send --force` | Bypass rate limits (manual override) |
| `python execution/main.py send --batch` | Send all pending without confirmation prompt |
| `python execution/main.py send --force --batch` | Send all pending, bypass rate limits (replaces quick_send.py) |
| `python execution/research_agent.py auto` | **Auto-discover new companies** |
| `python execution/add_data.py` | Add companies manually |
| `python execution/main.py send --industry INDUSTRY` | Filter emails by industry (Banking, Finance, Tech, etc.) |
| `python execution/main.py pipeline --industry INDUSTRY` | Full pipeline: research → extract → send |
| `python execution/main.py sync-sheets` | Sync sent_log.json to Google Sheets |
| `python execution/main.py sheets-status` | Check Google Sheets connection status |

### Finding Companies (Automated)

```bash
# Auto-discover ~20 Nigerian tech companies
python execution/research_agent.py auto

# Find more companies
python execution/research_agent.py auto --count 50

# Filter by industry
python execution/research_agent.py auto --industry Finance
python execution/research_agent.py auto --industry HealthCare

# Check current database
python execution/research_agent.py status
```

### Google Sheets Integration

Track all outreach in a Google Sheet with real-time logging.

**Setup:**
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create project → Enable Google Sheets API
3. Create Service Account → Download JSON key
4. Save key as `credentials/google_service_account.json`
5. Create a Google Sheet → Share with service account email (Editor)
6. Add to `.env`:
   ```
   GOOGLE_SHEET_ID=your-sheet-id-from-url
   GOOGLE_SERVICE_ACCOUNT_JSON=credentials/google_service_account.json
   ```

**Commands:**
```bash
python execution/main.py sheets-status   # Check connection
python execution/main.py sync-sheets     # Sync all history to sheet
```

**Sheet Structure:**
- **Outreach Log** tab: Company, Website, Industry, Email, Status, Date
- **Summary** tab: Total sent, by-industry breakdown, response rate

### Full Pipeline (Research → Extract → Send)

Run the complete outreach workflow in one command:

```bash
# Research 10 Banking companies, extract contacts, send 5 emails
python execution/main.py pipeline --industry Banking --count 10 --max 5

# Dry-run first
python execution/main.py pipeline --industry Finance --count 20 --max 10 --dry-run
```

### Adding Companies (Manual)

```bash
python execution/add_data.py
```

You'll be prompted for:
- Company name
- Website URL
- Industry
- Location

### Rate Limits

Built-in protection against spam flags:
- **10 emails/day** maximum
- **5 emails/hour** maximum
- **2 minute delay** between emails

## Project Structure

```
findme_automation/
├── execution/
│   ├── shared/                  # Shared utility modules (refactored)
│   │   ├── data_manager.py      # Centralized JSON data access
│   │   ├── config_manager.py    # Centralized config/env loading
│   │   ├── validators.py        # Email & domain validation
│   │   └── utils.py             # Common helper functions
│   ├── main.py                  # Main orchestration entry point
│   ├── research_agent.py        # Auto company discovery
│   ├── send_email.py            # SMTP email sending
│   ├── add_data.py              # Interactive data entry
│   ├── extract_contacts.py      # Contact management
│   ├── scrape_companies.py      # Lead management
│   ├── compliance_check.py      # Pre-send compliance checks
│   ├── logger.py                # Audit logging
│   ├── rate_limiter.py          # Rate limiting
│   ├── render_template.py       # Email template rendering
│   ├── sheets_logger.py         # Google Sheets integration
│   └── snov_integration.py      # Snov.io API integration
├── directives/                  # SOPs (process documentation)
├── credentials/                 # Google service account keys (git-ignored)
│   └── google_service_account.json
├── .tmp/                        # Data storage (git-ignored)
│   ├── leads.json               # Company database
│   ├── contacts.json            # HR/recruiter emails
│   ├── sent_log.json            # Email audit log
│   └── do_not_contact.json      # Opt-out list
├── config.json                  # Settings
└── .env                         # Credentials (git-ignored)
```

## Data Files

| File | Purpose |
|------|---------|
| `leads.json` | Company database |
| `contacts.json` | HR/recruiter emails |
| `sent_log.json` | Email audit log |
| `do_not_contact.json` | Opt-out list |
| `responses.json` | Reply tracking |

## Compliance

This system follows:
- **CAN-SPAM** - Unsubscribe option in every email
- **GDPR** - Data minimization, purpose limitation
- **NDPA** - Nigerian Data Protection Act compliance

All emails are logged with timestamps for audit purposes.

## Troubleshooting

### "Authentication failed"
- Enable 2FA on Gmail
- Generate new App Password
- Check `.env` has no extra spaces

### "Rate limit exceeded"
- Wait for limit reset (check with `main.py status`)
- Limits reset: hourly and daily

### "Email not sent"
- Check `sent_log.json` for error details
- Verify recipient not in `do_not_contact.json`

## License

MIT

## Contributing

1. Fork the repo
2. Create feature branch
3. Submit PR with description

See `AGENTS.md` for architecture details.