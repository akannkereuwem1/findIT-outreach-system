# Send Outreach Directive

## Purpose
Send personalized internship inquiry emails via SMTP with rate limiting and compliance safeguards.

## Inputs
- Contacts from `.tmp/contacts.json`
- Rendered email from template
- Sender credentials from `.env`

## Configuration
```
SMTP Host: smtp.gmail.com
SMTP Port: 587
TLS: Enabled
Daily Limit: 10 emails
Hourly Limit: 5 emails
Min Delay: 120 seconds between emails
```

## Pre-Send Checklist
- [ ] Contact not in do-not-contact list
- [ ] Email not already sent to this contact (check `.tmp/sent_log.json`)
- [ ] Daily limit not reached
- [ ] Hourly limit not reached
- [ ] Unsubscribe link included in email
- [ ] Valid SMTP credentials loaded

## Execution Tool
`execution/send_email.py`

## Email Headers (Compliance)
```
From: {{SENDER_NAME}} <{{SENDER_EMAIL}}>
Reply-To: {{SENDER_EMAIL}}
X-Mailer: Internship-Outreach-System/1.0
List-Unsubscribe: <{{UNSUBSCRIBE_LINK}}>
```

## Rate Limiting Logic
```python
# Pseudocode
if daily_sent >= 10:
    STOP - "Daily limit reached"
if hourly_sent >= 5:
    WAIT until next hour
    
send_email()
wait(120 seconds minimum)
log_sent()
```

## Execution Flow
1. Load contacts queue
2. Filter already-contacted
3. Check rate limits
4. For each contact (up to limit):
   a. Render personalized template
   b. Send via SMTP
   c. Log to sent_log.json
   d. Wait minimum delay
5. Report summary

## Output Log Entry
```json
{
  "contact_email": "string",
  "company_name": "string",
  "sent_timestamp": "ISO datetime",
  "template_used": "string",
  "subject": "string",
  "status": "sent|failed",
  "error_message": "string (if failed)"
}
```

## Error Handling
| Error | Action |
|-------|--------|
| SMTP Auth Failed | Stop, alert user to check credentials |
| Rate Limit by Provider | Pause 1 hour, retry |
| Invalid Email Address | Log, skip, continue |
| Network Timeout | Retry once, then skip |
| Daily Limit Reached | Stop, schedule for tomorrow |

## Compliance Requirements
1. **CAN-SPAM / PECR alignment**:
   - Clear sender identification
   - Valid physical address (or LinkedIn profile)
   - Unsubscribe mechanism
   - Honest subject lines

2. **NDPR (Nigeria Data Protection)**:
   - Only use publicly available contact info
   - Clear purpose statement
   - Provide opt-out

## Post-Send
- Update `.tmp/sent_log.json`
- Update contact status in `.tmp/contacts.json`
- Generate daily summary

## Learnings
<!-- Document delivery issues, optimal send times, bounce patterns -->
