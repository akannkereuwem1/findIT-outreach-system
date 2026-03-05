Below is a **Directive Orchestration Execution (DOE)**–compatible `AGENTS.md` for your compliant internship outreach automation system.

This document assumes a modular, auditable, legally compliant multi-agent pipeline.

---

# AGENTS.md

## Project: Compliant Internship Outreach Automation

## Framework: Directive Orchestration Execution (DOE)

---

# 1. System Overview

This system is an AI-agent–orchestrated automation pipeline that:

* Discovers tech companies within a specified location (e.g., Nigeria)
* Identifies publicly available HR / recruiter contact emails
* Sends compliant internship outreach emails
* Logs all activity into Google Sheets
* Operates under strict legal and ethical scraping constraints

The orchestration follows DOE principles:

* Clear directives
* Isolated agent responsibilities
* Deterministic outputs
* Auditability
* Compliance-first architecture

---

# 2. Global Directives

All agents MUST comply with:

1. Legal Compliance

   * Respect robots.txt
   * No scraping behind login walls
   * No bypassing anti-bot systems
   * No scraping personal data beyond business contact info
   * Follow CAN-SPAM principles
   * Follow GDPR principles (data minimization, purpose limitation)
   * Follow Nigerian Data Protection Act (NDPA)

2. Operational Constraints

   * Implement rate limiting (max 20 emails/day initially)
   * Deduplicate companies before outreach
   * Log every action
   * Fail gracefully with error logs

3. Data Minimization

   * Only collect:

     * Company name
     * Company website
     * Public recruiter/HR email
     * Source URL
   * Do NOT collect personal phone numbers or non-public data

---

# 3. Orchestrator Agent

## Name

OrchestratorAgent

## Role

Coordinates agent execution sequence and validates output contracts.

## Responsibilities

* Accept user inputs:

  * Location (e.g., Nigeria)
  * Industry (FinTech, AI, SaaS, etc.)
  * Internship type (Backend, Frontend, ML)
* Trigger agents in correct order
* Validate schema between agents
* Handle retries
* Halt system if compliance violation is detected

## Output

Structured JSON state passed between agents.

---

# 4. Research Agent

## Name

CompanyResearchAgent

## Status

**✅ IMPLEMENTED** - `execution/research_agent.py`

## Purpose

Identify companies matching criteria.

## Inputs

* Location
* Industry keywords

## Data Sources (Allowed)

* Company websites
* Public directories
* Public job boards
* Startup listings
* LinkedIn company pages (NO scraping logged-in data)

## Process

* Search companies operating within specified geography
* Filter companies hiring software engineers
* Extract:

  * company_name
  * website
  * industry
  * location

## Execution

```bash
python execution/research_agent.py auto              # Auto-discover companies
python execution/research_agent.py auto --count 50   # Find specific count
python execution/research_agent.py auto --industry Finance
python execution/research_agent.py directories       # Load curated list
python execution/research_agent.py status            # View database
```

## Output Schema

```json
{
  "company_name": "",
  "website": "",
  "industry": "",
  "location": ""
}
```

**Supported Industries:**
- Tech
- Finance  
- HealthCare
- AI
- Banking (24 Nigerian banks in curated list)
- AgriTech
- EdTech

---

# 5. Validation Agent

## Name

CompanyValidationAgent

## Purpose

Ensure legitimacy and deduplicate entries.

## Responsibilities

* Remove duplicates
* Verify website is active
* Confirm tech relevance
* Confirm geographic match
* Confirm company size > minimal threshold (optional filter)

## Output

Validated company list.

---

# 6. Contact Discovery Agent

## Name

ContactDiscoveryAgent

## Purpose

Extract publicly available recruiter/HR emails.

## Allowed Methods

* Parse:

  * /contact
  * /careers
  * /about
* Extract:

  * hr@
  * careers@
  * jobs@
  * recruiter@
* Verify via regex
* Validate domain match

## Forbidden Actions

* No email guessing
* No scraping behind login
* No bypassing anti-bot systems

## Output Schema

```json
{
  "company_name": "",
  "website": "",
  "contact_email": "",
  "source_url": ""
}
```

---

# 7. Personalization Agent

## Name

EmailPersonalizationAgent

## Purpose

Generate customized internship inquiry.

## Inputs

* Company name
* Industry
* Internship focus

## Requirements

* Professional tone
* Non-spammy
* Clear subject line
* Include:

  * Name
  * Portfolio link
  * Resume link
  * Internship interest
  * Opt-out sentence (if required)

## Output

```json
{
  "subject": "",
  "body": ""
}
```

---

# 8. Outreach Agent

## Name

EmailOutreachAgent

## Purpose

Send compliant emails.

## Delivery Options

* Gmail API
* SMTP
* Mailgun (low-volume plan)

## Constraints

* Rate limit: configurable (default 10–20/day)
* Track bounce responses
* Include:

  * Sender name
  * Valid reply-to
  * Clear identity
  * No deceptive subject lines

## Output

```json
{
  "company_name": "",
  "email_sent": true,
  "timestamp": "",
  "status": "Sent | Failed | Bounced"
}
```

---

# 9. Logging Agent

## Name

GoogleSheetsLoggingAgent

## Purpose

Maintain outreach tracking database.

## Google Sheets Columns (Outreach Log tab)

| Column         | Description                |
| -------------- | -------------------------- |
| Company Name   | Target company             |
| Website        | Company URL                |
| Industry       | Banking, Finance, Tech etc |
| Contact Email  | Recipient email            |
| Contact Name   | HR/Recruiter name          |
| Source         | Where contact was found    |
| Template Used  | Email template name        |
| Subject        | Email subject line         |
| Date Contacted | Timestamp                  |
| Status         | Sent / Failed / Replied    |
| Notes          | Errors or additional info  |

## Requirements

* Append-only writes
* Prevent duplicate logging
* API-based integration

---

# 10. Compliance Monitor Agent

## Name

ComplianceAgent

## Purpose

Prevent system abuse and legal violations.

## Responsibilities

* Monitor email volume
* Validate robots.txt compliance
* Enforce daily cap
* Ensure opt-out text inclusion
* Log audit trail

If violation detected → halt orchestration.

---

# 11. Documentation Agent

## Name

DocumentationAgent

## Purpose

Maintain comprehensive, up-to-date system documentation for maintainability, compliance, and user guidance.

## Responsibilities

* Update system implementation status
* Generate user guides and setup instructions
* Maintain technical API documentation
* Track compliance and audit documentation
* Create troubleshooting guides
* Monitor documentation completeness

## Input Sources

* System status changes
* New feature implementations
* Configuration updates
* Performance metrics
* User feedback
* Compliance requirements

## Output Documentation

* IMPLEMENTATION_STATUS.md (status tracking)
* README.md updates (setup guides)
* User guides (step-by-step instructions)
* Technical documentation (API reference)
* Compliance documentation (audit procedures)

## Execution Tool

`execution/generate_docs.py`

## Quality Standards

* Tested step-by-step instructions
* Consistent markdown formatting
* Regular validation of links and examples
* Version-controlled changes
* Compliance-reviewed content

---

# 12. Telegram Interface Agent

## Name

TelegramBotAgent

## Status

**✅ IMPLEMENTED** - `execution/telegram_bot.py`

## Purpose

Provide a secure, menu-driven Telegram interface for the Orchestrator Agent.

## Responsibilities

* Authenticate users via `ALLOWED_USER_ID` in `.env`
* Route commands to execution scripts (no business logic)
* Run long-running tasks in subprocesses
* Provide async feedback and status updates
* Support emergency halt via `/stop`
* Offer context-aware follow-up actions

## Commands

| Command | Description |
|---------|-------------|
| `/start` | Show main menu |
| `/help` | Display help |
| `/status` | System status |
| `/find` | Find companies |
| `/extract` | Extract contacts |
| `/send` | Send emails |
| `/stop` | Emergency halt |

## Execution

```bash
python execution/telegram_bot.py              # Run the bot
python execution/telegram_bot.py --test       # Test configuration
```

## Security

* Single authorized user only (`ALLOWED_USER_ID`)
* Silent rejection of unauthorized access
* Process isolation via subprocesses
* Graceful timeout handling

## Configuration (.env)

```
TELEGRAM_BOT_TOKEN=your-bot-token
ALLOWED_USER_ID=your-telegram-user-id
```

---

# 13. Suggested Tech Stack (Low Cost)

Backend:

* Python
* requests + BeautifulSoup
* Google Sheets API
* Gmail API
* SQLite (local state tracking)

Optional:

* LangGraph (for agent flow)
* Celery (for async tasks)
* Docker (deployment)

Hosting:

* Local machine
* Cheap VPS (DigitalOcean / Hetzner)

---

# 14. Folder Structure (DOE Implementation)

```
/findme_automation
│
├── directives/                           # Layer 1 - SOPs (What to do)
│   ├── 01_lead_generation.md             # Company discovery process
│   ├── 02_contact_extraction.md          # HR contact finding
│   ├── 03_email_templates.md             # Email template management
│   ├── 04_send_outreach.md               # SMTP sending process
│   ├── 05_compliance_logging.md          # Compliance & tracking
│   ├── 06_documentation_agent.md         # Documentation maintenance
│   └── 07_telegram_interface.md          # Telegram bot protocols
│
├── execution/                            # Layer 3 - Scripts (Doing the work)
│   ├── main.py                          # Main orchestration entry point
│   ├── research_agent.py                # ✅ Auto company discovery
│   ├── telegram_bot.py                  # ✅ Telegram interface bot
│   ├── send_email.py                    # SMTP email sender with compliance
│   ├── logger.py                        # Compliance logging & audit trails
│   ├── rate_limiter.py                  # Email rate limiting (10/day, 5/hour)
│   ├── render_template.py               # Email template renderer (3 templates)
│   ├── scrape_companies.py              # Lead/company management
│   ├── extract_contacts.py              # Contact data management  
│   ├── compliance_check.py              # Pre-send validation
│   ├── snov_integration.py              # Email verification API
│   ├── add_data.py                      # Interactive data entry
│   └── sheets_logger.py                 # ✅ Google Sheets integration
│
├── credentials/                          # Google service account keys
│   └── google_service_account.json      # (git-ignored)
│
├── .tmp/                                # Intermediate files (git-ignored)
│   ├── leads.json                       # Company database (69 companies)
│   ├── contacts.json                    # Contact database (29 contacts)
│   ├── sent_log.json                    # Email audit log
│   ├── do_not_contact.json              # Opt-out list
│   └── responses.json                   # Response tracking
│
├── config.json                          # System configuration
├── .env                                 # Environment variables (credentials)
├── .env.template                        # Credential template
├── requirements.txt                     # Python dependencies
├── README.md                            # Setup & usage documentation
└── AGENTS.md                            # This file - system specification
```

---

# 15. Rate Limiting Policy

Phase 1 (Warm-up):

* 5 emails/day for 7 days

Phase 2:

* 10–20 emails/day

Never:

* Send bulk blasts
* Send identical copy-paste emails

---

# 16. Risk Mitigation Checklist

* SPF, DKIM, DMARC configured
* Use custom domain email (not free Gmail long term)
* Avoid spam-trigger words
* Personalize subject lines
* Include opt-out line
* Log everything

---

# 17. Execution Flow (DOE Sequence)

1. OrchestratorAgent receives input
2. CompanyResearchAgent returns candidate list
3. CompanyValidationAgent filters
4. ContactDiscoveryAgent extracts emails
5. ComplianceAgent checks legality
6. EmailPersonalizationAgent generates message
7. EmailOutreachAgent sends
8. GoogleSheetsLoggingAgent logs result
9. DocumentationAgent updates status and metrics

---

# 18. Success Metrics

* Email deliverability rate > 85%
* Bounce rate < 5%
* Positive response rate > 5%
* Zero legal complaints
* Zero scraping violations

Be pragmatic. Be reliable. Self-anneal
