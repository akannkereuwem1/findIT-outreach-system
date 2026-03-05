# Compliance & Logging Directive

## Purpose
Maintain audit trails, track responses, manage opt-outs, and ensure all outreach activities are compliant and documented.

## Logging Requirements

### 1. Sent Log (`.tmp/sent_log.json`)
Every email sent must be logged with:
```json
{
  "id": "uuid",
  "contact_email": "string",
  "company_name": "string",
  "contact_name": "string",
  "sent_timestamp": "ISO datetime",
  "template_used": "string",
  "subject": "string",
  "status": "sent|failed|bounced",
  "opened": false,
  "replied": false,
  "reply_type": "positive|negative|neutral|none",
  "notes": "string"
}
```

### 2. Do-Not-Contact List (`.tmp/do_not_contact.json`)
Contacts who have opted out or requested no contact:
```json
{
  "email": "string",
  "company": "string",
  "added_date": "ISO date",
  "reason": "unsubscribed|bounced|requested|other",
  "source": "string"
}
```

### 3. Response Tracking (`.tmp/responses.json`)
Track all responses received:
```json
{
  "id": "uuid",
  "original_email_id": "uuid",
  "contact_email": "string",
  "company_name": "string",
  "response_date": "ISO datetime",
  "response_type": "positive|negative|neutral",
  "follow_up_required": true|false,
  "follow_up_date": "ISO date (if applicable)",
  "notes": "string"
}
```

## Compliance Checklist (Per Email)
- [x] Unsubscribe link included
- [x] Sender clearly identified
- [x] Truthful subject line
- [x] Contact not in do-not-contact list
- [x] Public information source documented

## Execution Tools
- `execution/logger.py` - Core logging functions
- `execution/compliance_check.py` - Pre-send validation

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

## Daily Operations

### Morning Check
1. Review any bounced emails from previous day
2. Add bounced emails to do-not-contact
3. Check for any unsubscribe requests
4. Generate daily send quota status

### After Each Send Session
1. Update sent_log.json
2. Check for immediate bounces
3. Generate session summary

### End of Day
1. Backup all logs
2. Generate daily report:
   - Emails sent
   - Current queue size
   - Response rate
   - Bounce rate

## Metrics to Track
| Metric | Target |
|--------|--------|
| Delivery Rate | > 95% |
| Open Rate | > 20% |
| Response Rate | > 5% |
| Positive Response Rate | > 2% |
| Bounce Rate | < 5% |

## Data Retention
- Sent logs: Keep indefinitely
- Do-not-contact: Keep indefinitely
- Response tracking: Keep indefinitely
- Temporary files in `.tmp/`: Can regenerate

## Privacy & Security
- Never share contact lists externally
- Encrypt sensitive data at rest (future enhancement)
- Log access to compliance files
- Regular review of do-not-contact list

## Unsubscribe Handling
When an unsubscribe request is received:
1. Add to do-not-contact immediately
2. Send confirmation (optional)
3. Log the request
4. Remove from active contacts queue

## Learnings
<!-- Document compliance issues, effective tracking approaches -->
