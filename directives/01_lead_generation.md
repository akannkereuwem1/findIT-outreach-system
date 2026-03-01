# Lead Generation Directive

## Purpose
Discover and compile a list of companies in target locations and industries that may offer Software Engineering internships.

## Inputs
- **Locations**: Lagos, Abuja, Uyo (Nigeria)
- **Industries**: Tech, Finance, HealthCare, AI
- **Role Focus**: Software Engineering Internship

## Data Sources (Priority Order)
1. **Google Search** - `"tech companies in Lagos" site:linkedin.com/company`
2. **LinkedIn Company Search** - Filter by location and industry
3. **Local Tech Directories**:
   - TechCabal directory
   - Nigerian Startup ecosystem lists
   - Jobberman company listings
4. **Industry-specific sources**:
   - Fintech: CBN-licensed fintech list, Flutterwave ecosystem
   - HealthTech: Nigerian health tech startups
   - AI: African AI companies lists

## Execution Tool
`execution/scrape_companies.py`

## Output Schema
```json
{
  "company_name": "string",
  "industry": "string",
  "location": "string",
  "website": "string",
  "linkedin_url": "string (optional)",
  "company_size": "string (optional)",
  "discovered_date": "ISO date",
  "source": "string"
}
```

## Output File
`.tmp/leads.json`

## Quality Checks
- [ ] Company has active web presence
- [ ] Company is in target location
- [ ] Company is in target industry
- [ ] No duplicates (match by website domain)

## Rate Limits
- Max 50 companies per search session
- 2-second delay between web requests
- Respect robots.txt

## Edge Cases
- **Company not in target city but has Nigeria HQ**: Include, note in location field
- **Startup vs Established**: Include both, note company_size
- **Remote-first company**: Include if they hire in Nigeria

## Learnings
<!-- Add discoveries about effective search terms, new data sources, API limits here -->
