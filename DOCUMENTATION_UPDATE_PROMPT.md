# DOCUMENTATION UPDATE AGENT PROMPT

## Objective
Update all project documentation to reflect the latest system changes. Execute each section in order. Do not skip steps.

## Context
**Project:** c:\Users\WELCOME\Desktop\workspace\findme_automation
**Date:** March 3, 2026
**Session Changes:** Google Sheets integration, industry filtering, pipeline command, Banking industry support

---

## TASK 1: Update README.md

### Location: `README.md`

### 1.1 Add new commands to the Commands table (after line ~65)

Add these rows to the existing Commands table:

| Command | Description |
|---------|-------------|
| `python execution/main.py send --industry INDUSTRY` | Filter emails by industry (Banking, Finance, Tech, etc.) |
| `python execution/main.py pipeline --industry INDUSTRY` | Full pipeline: research → extract → send |
| `python execution/main.py sync-sheets` | Sync sent_log.json to Google Sheets |
| `python execution/main.py sheets-status` | Check Google Sheets connection status |

### 1.2 Add new section after "Finding Companies" (around line ~95)

Insert this new section:

```markdown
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
```

### 1.3 Add Pipeline section after Google Sheets section

```markdown
### Full Pipeline (Research → Extract → Send)

Run the complete outreach workflow in one command:

```bash
# Research 10 Banking companies, extract contacts, send 5 emails
python execution/main.py pipeline --industry Banking --count 10 --max 5

# Dry-run first
python execution/main.py pipeline --industry Finance --count 20 --max 10 --dry-run
```
```

### 1.4 Update Project Structure tree

Add these lines under `execution/`:
```
│   ├── sheets_logger.py         # Google Sheets integration
```

Add this directory:
```
├── credentials/                 # Google service account keys (git-ignored)
│   └── google_service_account.json
```

---

## TASK 2: Update IMPLEMENTATION_STATUS.md

### Location: `IMPLEMENTATION_STATUS.md`

### 2.1 Add new section after "Rate Limiting & Compliance" (around line 95)

Insert as a new numbered section:

```markdown
### 7. **Google Sheets Integration**

**Status:** ✅ Complete  
**Implementation:** `execution/sheets_logger.py`

**Features:**
- Real-time logging: Every sent email auto-logs to Google Sheets
- Two tabs: "Outreach Log" (detail) + "Summary" (aggregates)
- Industry column: Auto-populated from leads database
- Deduplication: Prevents duplicate rows on re-sync
- Graceful degradation: If not configured, system continues without sheets

**Sheet Columns (Outreach Log):**
| Column | Description |
|--------|-------------|
| Company Name | Target company |
| Website | Company URL |
| Industry | Banking, Finance, Tech, etc. |
| Contact Email | Recipient address |
| Contact Name | HR/Recruiter name |
| Source | Where contact was found |
| Template Used | Email template name |
| Subject | Email subject line |
| Date Contacted | Timestamp |
| Status | Sent / Failed / Replied |
| Notes | Error messages or notes |

**Commands:**
- `main.py sync-sheets` - Bulk sync sent_log.json → Sheet
- `main.py sheets-status` - Check connection status

### 8. **Pipeline Command**

**Status:** ✅ Complete  
**Implementation:** `execution/main.py` (`run_pipeline` function)

Combines research → contact extraction → email sending in one command.

```bash
python main.py pipeline --industry Banking --count 10 --max 5
```

### 9. **Industry Filtering**

**Status:** ✅ Complete  
**Implementation:** `--industry` flag on `send` and `pipeline` commands

Filters pending contacts by company industry before sending.

```bash
python main.py send --industry Finance --max 5
```

### 10. **Banking Industry Support**

**Status:** ✅ Complete  
**Implementation:** 24 Nigerian banks added to curated directory

Banks added: Access Bank, GTBank, Zenith Bank, First Bank, UBA, Fidelity Bank, Sterling Bank, Stanbic IBTC, Ecobank, FCMB, Wema Bank, Union Bank, Polaris Bank, Keystone Bank, Heritage Bank, Providus Bank, Titan Trust Bank, Globus Bank, SunTrust Bank, Jaiz Bank, Parallex Bank, Kuda Bank, VBank, Rubies Bank
```

### 2.2 Update the data counts section

Find and update these values:
- **Companies:** Change from `69` to `89`
- **Industries:** Add `Banking: 10` to the by-industry list
- **Contacts:** Change from `29` to `34`

---

## TASK 3: Update AGENTS.md

### Location: `AGENTS.md`

### 3.1 Update Section 9 (GoogleSheetsLoggingAgent)

Find the "GoogleSheetsLoggingAgent" section and replace the Google Sheets Columns table with:

```markdown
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
```

### 3.2 Add to Section 4 (Research Agent)

Under the Research Agent section, add to the industries list:

```markdown
**Supported Industries:**
- Tech
- Finance  
- HealthCare
- AI
- Banking (24 Nigerian banks in curated list)
- AgriTech
- EdTech
```

### 3.3 Update Folder Structure in Section 14

Add these lines to the folder structure:

Under `execution/`:
```
│   ├── sheets_logger.py                 # ✅ Google Sheets integration
```

Add new directory:
```
├── credentials/                          # Google service account keys
│   └── google_service_account.json      # (git-ignored)
```

---

## TASK 4: Update .env.template

### Location: `.env.template`

### 4.1 Verify Google Sheets section exists

Confirm these lines exist at the end of the file (DO NOT duplicate if already present):

```env
# ========================
# Google Sheets Integration
# ========================
GOOGLE_SHEET_ID=your-google-sheet-id-here
GOOGLE_SERVICE_ACCOUNT_JSON=credentials/google_service_account.json
```

---

## TASK 5: Update directives/05_compliance_logging.md

### Location: `directives/05_compliance_logging.md`

### 5.1 Add Google Sheets logging section

Add after the existing logging documentation:

```markdown
## Google Sheets Integration

All sent emails are automatically logged to Google Sheets for real-time tracking.

### Setup Requirements
1. Google Cloud project with Sheets API enabled
2. Service account JSON key in `credentials/`
3. `GOOGLE_SHEET_ID` in `.env`
4. Sheet shared with service account email (Editor access)

### Logged Data
- Company name and website
- Industry classification
- Contact email and name
- Template used and subject line
- Timestamp and status
- Error messages (if failed)

### Commands
- `sync-sheets`: Bulk sync all sent_log.json history
- `sheets-status`: Check connection and row count

### Graceful Degradation
If Google Sheets is not configured:
- System continues to function normally
- Local logging (sent_log.json) remains active
- No errors thrown - sheets logging silently skipped
```

---

## TASK 6: Verify .gitignore

### Location: `.gitignore`

### 6.1 Confirm these entries exist (DO NOT duplicate):

```
credentials/*.json
```

---

## VALIDATION CHECKLIST

After completing all tasks, verify:

- [ ] README.md has Google Sheets, Pipeline, and new commands sections
- [ ] IMPLEMENTATION_STATUS.md has sections 7-10 (Sheets, Pipeline, Industry filter, Banking)
- [ ] AGENTS.md has updated sheet columns with Industry, folder structure updated
- [ ] .env.template has Google Sheets variables
- [ ] directives/05_compliance_logging.md has Google Sheets section
- [ ] .gitignore has `credentials/*.json`

---

## EXECUTION NOTES

1. Read each file before editing to avoid duplicates
2. Preserve existing formatting and style
3. Use exact markdown syntax shown above
4. Do not add sections that already exist
5. Update counts/numbers to current values (89 companies, 34 contacts, etc.)
