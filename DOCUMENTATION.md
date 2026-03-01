# FindMe Automation - Complete Documentation

> **Compliant Internship Outreach Automation System**  
> Version 1.0.0 | Last Updated: March 2026

---

## Table of Contents

1. [Overview](#1-overview)
2. [Architecture](#2-architecture)
3. [Installation & Setup](#3-installation--setup)
4. [Configuration Reference](#4-configuration-reference)
5. [Directives (SOPs)](#5-directives-sops)
6. [Execution Scripts](#6-execution-scripts)
7. [Data Schemas](#7-data-schemas)
8. [Workflows](#8-workflows)
9. [Compliance & Legal](#9-compliance--legal)
10. [API Integrations](#10-api-integrations)
11. [Troubleshooting](#11-troubleshooting)
12. [Future Enhancements](#12-future-enhancements)

---

## 1. Overview

### 1.1 Purpose

FindMe Automation is a **DOE (Directive-Orchestration-Execution)** framework designed to automate compliant internship outreach to Nigerian tech companies. The system discovers companies, extracts contact information, personalizes email templates, and sends outreach emails while maintaining strict compliance with email regulations.

### 1.2 Key Features

| Feature | Description |
|---------|-------------|
| **Lead Generation** | Discover and compile companies in target locations/industries |
| **Contact Extraction** | Find HR, engineering managers, and decision-makers |
| **Email Templating** | Professional, personalized templates with variable substitution |
| **Rate Limiting** | Configurable daily/hourly limits with minimum delays |
| **Compliance Logging** | Full audit trail of all outreach activities |
| **Do-Not-Contact Management** | Automatic respect for opt-out requests |
| **Email Verification** | Snov.io integration for contact verification |
| **Dry Run Mode** | Test campaigns without actually sending |

### 1.3 Target Market

- **Geographic Focus**: Lagos, Abuja, Uyo (Nigeria)
- **Industries**: Tech, Finance, HealthCare, AI
- **Role Type**: Software Engineering Internship

---

## 2. Architecture

### 2.1 Three-Layer DOE Framework

```
┌─────────────────────────────────────────────────────────────────┐
│                    Layer 1: DIRECTIVES                          │
│                     (What to do - SOPs)                         │
│                                                                 │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌───────────┐ │
│  │ 01_lead_gen │ │ 02_contacts │ │ 03_templates│ │ 04_send   │ │
│  └─────────────┘ └─────────────┘ └─────────────┘ └───────────┘ │
│                           │                                     │
│                           ▼                                     │
├─────────────────────────────────────────────────────────────────┤
│                    Layer 2: ORCHESTRATION                       │
│                   (Decision making - AI/Human)                  │
│                                                                 │
│            Read directives → Make decisions → Call tools        │
│                           │                                     │
│                           ▼                                     │
├─────────────────────────────────────────────────────────────────┤
│                    Layer 3: EXECUTION                           │
│                 (Deterministic Python scripts)                  │
│                                                                 │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │ main.py  │ │ send.py  │ │ logger.py│ │ rate.py  │ ...      │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Directory Structure

```
findme_automation/
├── AGENTS.md              # AI agent instructions
├── DOCUMENTATION.md       # This file
├── README.md              # Quick start guide
├── config.json            # System configuration
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (git-ignored)
├── .env.template          # Credential template
│
├── directives/            # Layer 1: SOPs
│   ├── 01_lead_generation.md
│   ├── 02_contact_extraction.md
│   ├── 03_email_templates.md
│   ├── 04_send_outreach.md
│   └── 05_compliance_logging.md
│
├── execution/             # Layer 3: Python scripts
│   ├── main.py            # Main orchestration CLI
│   ├── send_email.py      # SMTP email sender
│   ├── logger.py          # Compliance logging
│   ├── rate_limiter.py    # Rate limiting
│   ├── render_template.py # Template rendering
│   ├── scrape_companies.py# Lead management
│   ├── extract_contacts.py# Contact management
│   ├── compliance_check.py# Pre-send validation
│   ├── add_data.py        # Interactive data entry
│   ├── quick_send.py      # Rapid send script
│   └── snov_integration.py# Snov.io API client
│
└── .tmp/                  # Intermediate files (git-ignored)
    ├── leads.json         # Discovered companies
    ├── contacts.json      # Extracted contacts
    ├── sent_log.json      # Email send history
    ├── do_not_contact.json# Opt-out list
    └── responses.json     # Response tracking
```

### 2.3 Data Flow

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   Discover   │───▶│   Extract    │───▶│   Validate   │───▶│    Send      │
│  Companies   │    │   Contacts   │    │  Compliance  │    │   Emails     │
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
       │                   │                   │                   │
       ▼                   ▼                   ▼                   ▼
  leads.json         contacts.json        Filtered           sent_log.json
                                          contacts
```

---

## 3. Installation & Setup

### 3.1 Prerequisites

- Python 3.8+
- Gmail account with App Password (for SMTP)
- (Optional) Snov.io account for email verification

### 3.2 Installation Steps

```bash
# 1. Clone/download the repository
cd findme_automation

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create environment file
cp .env.template .env

# 4. Edit .env with your credentials
# See Section 4.2 for environment variables

# 5. Seed sample data (optional)
cd execution
python main.py seed

# 6. Check status
python main.py status
```

### 3.3 Gmail App Password Setup

1. Enable 2-Factor Authentication on your Google account
2. Go to Google Account → Security → App Passwords
3. Generate a new App Password for "Mail"
4. Use this password in `SMTP_PASSWORD` (not your regular password)

---

## 4. Configuration Reference

### 4.1 config.json

```json
{
  "system": {
    "name": "Compliant Internship Outreach Automation",
    "version": "1.0.0",
    "framework": "DOE (Directive-Orchestration-Execution)"
  },
  "targets": {
    "geographic_locations": ["Lagos", "Abuja", "Uyo"],
    "country": "Nigeria",
    "industries": ["Tech", "Finance", "HealthCare", "AI"],
    "role_type": "Software Engineering Internship"
  },
  "rate_limits": {
    "daily_email_limit": 10,
    "hourly_email_limit": 5,
    "min_delay_between_emails_seconds": 120
  },
  "email": {
    "delivery_method": "SMTP",
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
    "use_tls": true
  },
  "compliance": {
    "include_unsubscribe_link": true,
    "log_all_outreach": true,
    "respect_do_not_contact": true
  },
  "paths": {
    "leads_file": ".tmp/leads.json",
    "contacts_file": ".tmp/contacts.json",
    "sent_log": ".tmp/sent_log.json",
    "templates_dir": "templates/"
  }
}
```

### 4.2 Environment Variables (.env)

| Variable | Description | Required |
|----------|-------------|----------|
| `SMTP_HOST` | SMTP server hostname | No (defaults to smtp.gmail.com) |
| `SMTP_PORT` | SMTP server port | No (defaults to 587) |
| `SMTP_USERNAME` | SMTP login username | Yes |
| `SMTP_PASSWORD` | SMTP password (App Password for Gmail) | Yes |
| `SENDER_NAME` | Your full name | Yes |
| `SENDER_EMAIL` | Your email address | Yes |
| `SENDER_PHONE` | Your phone number | Yes |
| `SENDER_LINKEDIN` | Your LinkedIn URL | Yes |
| `SENDER_PORTFOLIO` | Your portfolio URL | Yes |
| `SNOV_USER_ID` | Snov.io User ID | Optional |
| `SNOV_API_SECRET` | Snov.io API Secret | Optional |

**Example .env:**
```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=yourname@gmail.com
SMTP_PASSWORD=your-app-password

SENDER_NAME=John Doe
SENDER_EMAIL=yourname@gmail.com
SENDER_PHONE=+234 xxx xxx xxxx
SENDER_LINKEDIN=https://linkedin.com/in/johndoe
SENDER_PORTFOLIO=https://johndoe.dev

SNOV_USER_ID=your-snov-user-id
SNOV_API_SECRET=your-snov-api-secret
```

---

## 5. Directives (SOPs)

Directives are Standard Operating Procedures that define **what** to do. They are living documents that should be updated as you learn.

### 5.1 Lead Generation (`01_lead_generation.md`)

**Purpose**: Discover companies in target locations/industries.

**Data Sources**:
1. Google Search (`"tech companies in Lagos" site:linkedin.com/company`)
2. LinkedIn Company Search
3. Local Tech Directories (TechCabal, Jobberman)
4. Industry-specific sources

**Output Schema**:
```json
{
  "company_name": "string",
  "industry": "Tech|Finance|HealthCare|AI",
  "location": "Lagos|Abuja|Uyo",
  "website": "https://...",
  "linkedin_url": "optional",
  "company_size": "optional",
  "discovered_date": "ISO date",
  "source": "manual|curated_list|search"
}
```

### 5.2 Contact Extraction (`02_contact_extraction.md`)

**Purpose**: Find hiring decision-makers at target companies.

**Contact Priority**:
1. HR/Talent Acquisition (highest)
2. Engineering Manager
3. CTO/VP Engineering
4. Founder/CEO (for startups)
5. Generic careers@ email (last resort)

**Output Schema**:
```json
{
  "company_name": "string",
  "contact_name": "string",
  "contact_title": "string",
  "contact_email": "string",
  "contact_linkedin": "optional",
  "email_confidence": "high|medium|low",
  "source": "string",
  "extracted_date": "ISO date",
  "status": "pending|contacted|replied"
}
```

### 5.3 Email Templates (`03_email_templates.md`)

**Purpose**: Professional, personalized email templates.

**Template Selection by Confidence**:
| Contact Confidence | Template |
|-------------------|----------|
| High | `direct_application` - Strong direct ask |
| Medium | `referral_request` - Guidance seeking |
| Low | `general_inquiry` - Generic inquiry |

**Available Variables**:
- `{{RECIPIENT_NAME}}` - Contact's name or "Hiring Team"
- `{{COMPANY_NAME}}` - Target company
- `{{COMPANY_INDUSTRY}}` - Industry sector
- `{{ROLE_TYPE}}` - "Software Engineering Internship"
- `{{PERSONALIZATION}}` - Company-specific detail
- `{{SENDER_NAME}}`, `{{SENDER_EMAIL}}`, etc.

### 5.4 Send Outreach (`04_send_outreach.md`)

**Purpose**: Send emails with rate limiting and compliance.

**Pre-Send Checklist**:
- [ ] Contact not in do-not-contact list
- [ ] Email not already sent to this contact
- [ ] Daily limit not reached
- [ ] Hourly limit not reached
- [ ] Unsubscribe link included

**Rate Limits**:
- Daily: 10 emails
- Hourly: 5 emails
- Min delay: 120 seconds between sends

### 5.5 Compliance Logging (`05_compliance_logging.md`)

**Purpose**: Maintain audit trails and manage opt-outs.

**Logged Data**:
- All sent emails (success/failure)
- Do-not-contact entries
- Response tracking
- Daily summaries

---

## 6. Execution Scripts

### 6.1 main.py - Main Orchestration CLI

The primary entry point for running the outreach system.

**Commands**:

```bash
# Show system status
python main.py status

# Seed sample data
python main.py seed

# Run outreach campaign (dry run first!)
python main.py send --dry-run

# Actually send emails
python main.py send

# Limit maximum emails
python main.py send --max 3

# Send to specific contact
python main.py send-one email@example.com
```

**Functions**:
- `show_status()` - Display rate limits, leads, contacts summary
- `seed_data()` - Populate sample companies and contacts
- `run_outreach_campaign()` - Main campaign loop
- `send_to_one()` - Send to single recipient

### 6.2 send_email.py - SMTP Email Sender

Handles actual email delivery via SMTP.

**Classes**:
```python
class EmailSender:
    def pre_send_check(recipient_email) -> (bool, str)
    def send_email(recipient_email, recipient_name, company_name, 
                   company_industry, email_confidence, personalization,
                   dry_run) -> Dict
```

**Workflow**:
1. Validate SMTP configuration
2. Run pre-send compliance checks
3. Select and render appropriate template
4. Build MIME message with proper headers
5. Send via SMTP/TLS
6. Log result and update rate limiter

### 6.3 logger.py - Compliance Logging

All logging and tracking operations.

**Key Functions**:
```python
# Sent log operations
log_sent_email(contact_email, company_name, contact_name, 
               template_used, subject, status, error_message) -> email_id
was_email_sent(email) -> bool
get_daily_sent_count() -> int
get_hourly_sent_count() -> int

# Do-not-contact operations
add_to_do_not_contact(email, company, reason, source)
is_do_not_contact(email) -> bool

# Response tracking
log_response(original_email_id, contact_email, company_name,
             response_type, follow_up_required, follow_up_date, notes)
```

### 6.4 rate_limiter.py - Rate Limiting

Enforces email sending limits to prevent abuse.

**Class**:
```python
class RateLimiter:
    def __init__(daily_limit=10, hourly_limit=5, min_delay_seconds=120)
    def can_send() -> (bool, str)
    def wait_if_needed() -> bool
    def record_send()
    def get_status() -> dict
```

**Usage**:
```python
from rate_limiter import rate_limiter

# Check if we can send
can_send, reason = rate_limiter.can_send()

# Wait if needed (blocks until allowed or daily limit reached)
if rate_limiter.wait_if_needed():
    # Send email
    rate_limiter.record_send()
```

### 6.5 render_template.py - Template Rendering

Renders email templates with variable substitution.

**Templates Available**:
1. `direct_application` - For high-confidence contacts
2. `referral_request` - For medium-confidence contacts
3. `general_inquiry` - For low-confidence/generic contacts

**Key Functions**:
```python
render_template(template_name, recipient_name, company_name,
                company_industry, personalization, custom_variables) -> Dict

select_template(email_confidence) -> str

generate_personalization(company_name, industry) -> str
```

### 6.6 scrape_companies.py - Lead Management

Company data management and sample data seeding.

**Key Functions**:
```python
# CRUD operations
load_leads() -> List[Dict]
save_leads(leads)
add_lead(company_name, industry, location, website, source, 
         linkedin_url, company_size) -> Dict
add_leads_bulk(leads_data) -> Dict

# Queries
get_leads_by_location(location) -> List[Dict]
get_leads_by_industry(industry) -> List[Dict]
get_leads_summary() -> Dict

# Seeding
seed_sample_data()  # Adds sample Nigerian companies
```

### 6.7 extract_contacts.py - Contact Management

Contact data management and validation.

**Key Functions**:
```python
# CRUD operations
load_contacts() -> List[Dict]
save_contacts(contacts)
add_contact(company_name, contact_name, contact_title, contact_email,
            source, contact_linkedin, email_confidence) -> Dict
add_contacts_bulk(contacts_data) -> Dict

# Queries
get_pending_contacts() -> List[Dict]
get_contacts_for_company(company_name) -> List[Dict]
get_contacts_summary() -> Dict
update_contact_status(contact_email, new_status)

# Validation
validate_email(email) -> bool
```

### 6.8 compliance_check.py - Compliance Validation

Pre-send validation and filtering.

**Key Functions**:
```python
# Single contact check
check_contact_compliance(contact) -> (is_compliant, issues)

# Batch filtering
filter_compliant_contacts(contacts) -> (compliant, rejected_with_reasons)

# Content validation
validate_email_content(subject, body) -> (is_compliant, issues)

# Summary
get_compliance_summary(contacts) -> Dict
```

**Compliance Checks**:
1. Valid email format
2. Not in do-not-contact list
3. Not already contacted
4. Company name present

### 6.9 add_data.py - Interactive Data Entry

Interactive CLI for adding companies and contacts.

**Functions**:
```python
add_company_interactive()     # Add single company via prompts
add_contact_for_company()     # Add contact via prompts
bulk_add_nigerian_companies() # Add curated list of 19 Nigerian companies
generate_generic_contacts()   # Create careers@ emails for companies
```

**Usage**:
```bash
python add_data.py
# Follow interactive prompts
```

### 6.10 quick_send.py - Rapid Send Script

Sends to all pending contacts without interactive prompts.

```bash
python quick_send.py
# Sends to all pending, compliant contacts
```

### 6.11 snov_integration.py - Snov.io API Client

Email verification and contact discovery via Snov.io API.

**Class**:
```python
class SnovioClient:
    def authenticate() -> bool
    def verify_email(email) -> Dict
    def get_emails_by_domain(domain, limit) -> Dict
    def find_email_by_name(first_name, last_name, domain) -> Dict
    def get_profile_by_email(email) -> Dict
    def check_balance() -> Dict
```

**CLI Usage**:
```bash
# Verify all pending contacts
python snov_integration.py verify

# Check Snov.io credits
python snov_integration.py balance

# Find emails at domain
python snov_integration.py find paystack.com

# Verify single email
python snov_integration.py check test@example.com
```

**Helper Functions**:
```python
verify_contacts_batch(emails) -> List[Dict]
find_contacts_for_company(domain) -> List[Dict]
verify_pending_contacts()  # Verify all pending
update_contact_confidence(email, new_confidence, verification_status)
```

---

## 7. Data Schemas

### 7.1 leads.json

```json
[
  {
    "company_name": "Paystack",
    "industry": "Finance",
    "location": "Lagos",
    "website": "https://paystack.com",
    "linkedin_url": "https://linkedin.com/company/paystack",
    "company_size": "100-500",
    "discovered_date": "2026-03-01T10:00:00",
    "source": "curated_list",
    "status": "new"
  }
]
```

### 7.2 contacts.json

```json
[
  {
    "company_name": "Paystack",
    "contact_name": "Jane Doe",
    "contact_title": "Talent Acquisition Manager",
    "contact_email": "jane.doe@paystack.com",
    "contact_linkedin": "https://linkedin.com/in/janedoe",
    "email_confidence": "high",
    "source": "linkedin",
    "extracted_date": "2026-03-01T10:30:00",
    "status": "pending",
    "verification_status": "verified"
  }
]
```

### 7.3 sent_log.json

```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "contact_email": "jane.doe@paystack.com",
    "company_name": "Paystack",
    "contact_name": "Jane Doe",
    "sent_timestamp": "2026-03-01T11:00:00",
    "template_used": "direct_application",
    "subject": "Software Engineering Intern - Eager to Contribute at Paystack",
    "status": "sent",
    "error_message": null,
    "opened": false,
    "replied": false,
    "reply_type": "none",
    "notes": ""
  }
]
```

### 7.4 do_not_contact.json

```json
[
  {
    "email": "unsubscribed@example.com",
    "company": "Example Corp",
    "added_date": "2026-03-01T12:00:00",
    "reason": "unsubscribed",
    "source": "reply"
  }
]
```

### 7.5 responses.json

```json
[
  {
    "id": "660e9500-f30c-52e5-b827-557766551111",
    "original_email_id": "550e8400-e29b-41d4-a716-446655440000",
    "contact_email": "jane.doe@paystack.com",
    "company_name": "Paystack",
    "response_date": "2026-03-02T09:00:00",
    "response_type": "positive",
    "follow_up_required": true,
    "follow_up_date": "2026-03-05",
    "notes": "Interested, asked for resume"
  }
]
```

---

## 8. Workflows

### 8.1 Initial Setup Workflow

```
1. Install dependencies
   └── pip install -r requirements.txt

2. Configure environment
   └── Create .env from .env.template
   └── Add SMTP credentials
   └── Add personal information

3. Seed initial data
   └── python main.py seed
   └── OR python add_data.py (interactive)

4. Verify setup
   └── python main.py status
```

### 8.2 Daily Outreach Workflow

```
1. Morning Check
   ├── python main.py status
   └── Review any responses/bounces

2. Prepare Campaign
   ├── Add new companies if needed
   └── Add new contacts if needed

3. Test Run
   └── python main.py send --dry-run

4. Execute Campaign
   └── python main.py send

5. Post-Send Review
   ├── Check sent_log.json for any failures
   └── Update do_not_contact.json if needed
```

### 8.3 Contact Verification Workflow (with Snov.io)

```
1. Check Snov.io balance
   └── python snov_integration.py balance

2. Verify pending contacts
   └── python snov_integration.py verify

3. Review updated confidence levels
   └── python main.py status

4. Send to verified contacts
   └── python main.py send
```

### 8.4 Adding New Companies Workflow

**Option A: Interactive**
```bash
python add_data.py
# Follow prompts
```

**Option B: Bulk Add**
```python
from scrape_companies import add_leads_bulk

new_companies = [
    {"company_name": "NewCo", "industry": "Tech", 
     "location": "Lagos", "website": "https://newco.com",
     "source": "research"}
]
add_leads_bulk(new_companies)
```

---

## 9. Compliance & Legal

### 9.1 Email Compliance Framework

The system is designed to align with:

| Regulation | Compliance Feature |
|------------|-------------------|
| **CAN-SPAM** (US) | Clear sender ID, unsubscribe option, honest subjects |
| **PECR** (UK) | Opt-out mechanism, public data only |
| **NDPR** (Nigeria) | Clear purpose, opt-out, public data sources |
| **GDPR** (EU) | Data minimization, right to erasure |

### 9.2 Built-in Compliance Features

1. **Unsubscribe Option**: Every email includes "reply with unsubscribe" text
2. **Do-Not-Contact List**: Automatic filtering of opt-outs
3. **Duplicate Prevention**: Never email same contact twice
4. **Rate Limiting**: Prevents spam-like behavior
5. **Source Tracking**: Document where each contact came from
6. **Audit Trail**: Complete log of all outreach

### 9.3 Best Practices

- Only use publicly available contact information
- Never scrape behind login walls
- Honor unsubscribe requests immediately
- Keep subject lines honest and relevant
- Maintain professional, respectful tone
- Don't use deceptive or misleading content

---

## 10. API Integrations

### 10.1 Gmail SMTP

**Configuration**:
- Host: `smtp.gmail.com`
- Port: `587`
- Security: TLS

**Requirements**:
- 2FA enabled on Google account
- App Password generated (not regular password)

**Rate Limits** (Gmail):
- 500 emails/day for regular accounts
- Lower limits for new accounts

### 10.2 Snov.io API

**Endpoints Used**:
| Endpoint | Purpose |
|----------|---------|
| `/oauth/access_token` | Authentication |
| `/email-verifier` | Verify email addresses |
| `/get-domain-emails-with-info` | Find emails by domain |
| `/get-emails-from-names` | Find email by person name |
| `/get-profile-by-email` | Get profile information |
| `/get-balance` | Check remaining credits |

**Authentication**:
```python
POST /oauth/access_token
{
    "grant_type": "client_credentials",
    "client_id": "YOUR_USER_ID",
    "client_secret": "YOUR_API_SECRET"
}
```

**Credit Usage**:
- Email verification: ~1 credit per email
- Domain search: ~10 credits per domain
- Check balance regularly before bulk operations

---

## 11. Troubleshooting

### 11.1 Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| SMTP Auth Failed | Wrong credentials | Use Gmail App Password, not regular password |
| Rate limit reached | Daily/hourly cap | Wait until limit resets |
| Contact not found | Typo or not in contacts.json | Check spelling, add contact first |
| Empty leads/contacts | No .tmp directory | Run `python main.py seed` |
| Snov auth error | Invalid credentials | Verify SNOV_USER_ID and SNOV_API_SECRET |

### 11.2 Debugging Commands

```bash
# Check system status
python main.py status

# Verify .env is loaded
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print(os.getenv('SENDER_EMAIL'))"

# Test SMTP connection
python -c "import smtplib; s=smtplib.SMTP('smtp.gmail.com', 587); s.starttls(); print('OK')"

# Check rate limiter
python rate_limiter.py
```

### 11.3 Log File Locations

| File | Purpose |
|------|---------|
| `.tmp/sent_log.json` | All send attempts |
| `.tmp/do_not_contact.json` | Blocked emails |
| `.tmp/responses.json` | Response tracking |
| `.tmp/leads.json` | Company database |
| `.tmp/contacts.json` | Contact database |

---

## 12. Future Enhancements

### 12.1 Planned Features

- [ ] **Email Open Tracking**: Track when emails are opened
- [ ] **A/B Testing**: Compare template performance
- [ ] **Response Auto-Classification**: AI-powered response categorization
- [ ] **Calendar Integration**: Schedule follow-ups
- [ ] **Web Dashboard**: Visual campaign management
- [ ] **Multi-sender Support**: Rotate between email accounts
- [ ] **LinkedIn Automation**: Connect requests integration
- [ ] **CRM Integration**: Sync with Salesforce, HubSpot

### 12.2 Potential API Integrations

- Hunter.io (email finding)
- Clearbit (company enrichment)
- LinkedIn Sales Navigator
- Google Calendar (follow-up scheduling)

### 12.3 Contributing

When improving the system:
1. Update relevant directive with learnings
2. Test changes with `--dry-run` first
3. Document new features in this file
4. Follow the DOE architecture principles

---

## Appendix A: Quick Reference

### CLI Commands

```bash
# Status & Information
python main.py status           # System overview

# Data Management
python main.py seed            # Add sample data
python add_data.py             # Interactive add

# Sending Emails
python main.py send --dry-run  # Test run
python main.py send            # Execute campaign
python main.py send --max 5    # Limit to 5 emails
python main.py send-one EMAIL  # Send to specific

# Quick Operations
python quick_send.py           # Send all pending

# Snov.io Integration
python snov_integration.py verify      # Verify contacts
python snov_integration.py balance     # Check credits
python snov_integration.py find DOMAIN # Find emails
python snov_integration.py check EMAIL # Verify one
```

### File Paths

| Path | Description |
|------|-------------|
| `config.json` | System configuration |
| `.env` | Credentials (create from .env.template) |
| `.tmp/leads.json` | Company database |
| `.tmp/contacts.json` | Contact database |
| `.tmp/sent_log.json` | Send history |
| `.tmp/do_not_contact.json` | Opt-out list |

---

*Documentation generated March 2026*
