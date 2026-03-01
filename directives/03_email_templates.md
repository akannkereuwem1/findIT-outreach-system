# Email Templates Directive

## Purpose
Manage professional, personalized email templates for internship outreach that maximize response rates while maintaining compliance.

## Template Principles
1. **Personalization** - Reference company name, specific projects, recent news
2. **Value Proposition** - Lead with what you offer, not what you want
3. **Brevity** - Under 200 words, scannable
4. **Clear CTA** - One specific ask
5. **Professional Tone** - Respectful, not desperate

## Template Variables
```
{{RECIPIENT_NAME}} - Contact's name or "Hiring Team"
{{COMPANY_NAME}} - Target company
{{COMPANY_INDUSTRY}} - Tech/Finance/HealthCare/AI
{{ROLE_TYPE}} - Software Engineering Internship
{{SENDER_NAME}} - Your name
{{SENDER_EMAIL}} - Your email
{{SENDER_PHONE}} - Your phone
{{SENDER_LINKEDIN}} - Your LinkedIn
{{SENDER_PORTFOLIO}} - Your portfolio URL
{{PERSONALIZATION}} - Company-specific detail
{{UNSUBSCRIBE_LINK}} - Compliance requirement
```

## Core Templates

### Template 1: Direct Application (High Confidence Contact)
**Subject**: Software Engineering Intern - Eager to Contribute at {{COMPANY_NAME}}

**Body**:
```
Dear {{RECIPIENT_NAME}},

I'm a software engineering student actively seeking internship opportunities, and {{COMPANY_NAME}}'s work in {{COMPANY_INDUSTRY}} genuinely excites me. {{PERSONALIZATION}}

I bring hands-on experience with [your key skills], and I'm eager to contribute while learning from your engineering team.

Would you be open to a brief conversation about potential internship opportunities?

My portfolio: {{SENDER_PORTFOLIO}}
LinkedIn: {{SENDER_LINKEDIN}}

Thank you for your time.

Best regards,
{{SENDER_NAME}}
{{SENDER_PHONE}}

---
To opt out of future emails: {{UNSUBSCRIBE_LINK}}
```

### Template 2: Referral/Introduction Request (Medium Confidence)
**Subject**: Seeking Guidance - Software Engineering Internships at {{COMPANY_NAME}}

**Body**:
```
Dear {{RECIPIENT_NAME}},

I hope this message finds you well. I'm reaching out because I'm passionate about {{COMPANY_INDUSTRY}} and impressed by {{COMPANY_NAME}}'s growth in Nigeria.

I'm currently seeking software engineering internship opportunities and would greatly appreciate any guidance you could share about {{COMPANY_NAME}}'s internship program or the best way to apply.

A bit about me: [1-2 sentences about your background/skills]

Portfolio: {{SENDER_PORTFOLIO}}

Thank you for any direction you can provide.

Warm regards,
{{SENDER_NAME}}

---
Unsubscribe: {{UNSUBSCRIBE_LINK}}
```

### Template 3: General Inquiry (Low Confidence/Generic Contact)
**Subject**: Software Engineering Internship Inquiry - {{COMPANY_NAME}}

**Body**:
```
Dear Hiring Team,

I am writing to inquire about software engineering internship opportunities at {{COMPANY_NAME}}.

As a developer with experience in [your tech stack], I am drawn to {{COMPANY_NAME}}'s work in {{COMPANY_INDUSTRY}} and would welcome the chance to contribute to your team.

Please let me know if there are any current or upcoming internship openings, or the appropriate person to contact.

Portfolio: {{SENDER_PORTFOLIO}}
LinkedIn: {{SENDER_LINKEDIN}}

Thank you for your consideration.

Best regards,
{{SENDER_NAME}}
{{SENDER_EMAIL}}

---
Unsubscribe: {{UNSUBSCRIBE_LINK}}
```

## Personalization Guidelines
- **Tech companies**: Reference a specific product, feature, or tech blog post
- **Finance**: Mention their impact on financial inclusion in Nigeria
- **HealthCare**: Note their contribution to healthcare access
- **AI**: Reference specific AI applications or research

## Execution Tool
`execution/render_template.py`

## Output
Rendered email ready for sending via `execution/send_email.py`

## A/B Testing (Future)
Track open rates and responses per template to optimize.

## Learnings
<!-- Document which templates perform best, effective personalization approaches -->
