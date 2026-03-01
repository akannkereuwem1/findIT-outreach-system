# Contact Extraction Directive

## Purpose
Find HR contacts, engineering managers, or founders at target companies who handle internship hiring.

## Inputs
- Company data from `.tmp/leads.json`
- Target roles: HR Manager, Talent Acquisition, Engineering Manager, CTO, Founder

## Contact Priority (Best to Least)
1. **HR/Talent Acquisition** - Direct hiring authority
2. **Engineering Manager** - Technical hiring input
3. **CTO/VP Engineering** - Small companies
4. **Founder/CEO** - Startups < 20 employees
5. **General careers/info email** - Last resort

## Data Sources
1. **Company Website**
   - /about, /team, /careers pages
   - Contact page
2. **LinkedIn**
   - Company employees with HR/Engineering titles
3. **Email Pattern Detection**
   - Common patterns: first@company.com, first.last@company.com
4. **Public Directories**
   - Crunchbase
   - Company press releases

## Execution Tool
`execution/extract_contacts.py`

## Output Schema
```json
{
  "company_name": "string",
  "contact_name": "string",
  "contact_title": "string",
  "contact_email": "string",
  "contact_linkedin": "string (optional)",
  "email_confidence": "high|medium|low",
  "source": "string",
  "extracted_date": "ISO date"
}
```

## Output File
`.tmp/contacts.json`

## Validation Rules
- [ ] Email format is valid (regex check)
- [ ] Email domain matches company website
- [ ] No personal emails (gmail, yahoo, etc.) unless startup founder
- [ ] Contact is likely decision-maker

## Compliance
- Only use publicly available information
- No scraping behind login walls
- Respect company privacy policies
- Mark unverified emails as "low confidence"

## Edge Cases
- **No individual contact found**: Use careers@company.com or info@
- **Multiple potential contacts**: Prefer HR, then most senior engineering
- **Generic emails only**: Still include, lower priority for outreach

## Learnings
<!-- Document effective extraction patterns, blocked sources, etc. -->
