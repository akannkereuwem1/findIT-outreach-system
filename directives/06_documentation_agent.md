# Documentation Agent Directive

## Purpose
Maintain comprehensive, up-to-date documentation for the Compliant Internship Outreach Automation system, ensuring all components, processes, and changes are properly documented for maintainability and compliance.

## Inputs
- System implementation status
- Configuration changes
- New features added
- Bug fixes and updates
- Performance metrics
- User feedback
- Compliance requirements

## Documentation Types & Priorities

### 1. **System Architecture Documentation (High Priority)**
- **AGENTS.md** - System specification and agent definitions
- **IMPLEMENTATION_STATUS.md** - Current implementation status and roadmap
- **README.md** - Setup instructions and quick start guide
- Component interaction diagrams
- Data flow documentation

### 2. **User Documentation (High Priority)**
- Setup and installation guides
- Configuration instructions
- CLI command reference
- Troubleshooting guides
- Best practices and usage patterns

### 3. **Technical Documentation (Medium Priority)**
- API documentation for internal modules
- Database schema documentation
- Configuration file specifications
- Error handling procedures
- Rate limiting policies

### 4. **Compliance Documentation (High Priority)**
- Legal compliance checklist
- Privacy policy alignment
- Data handling procedures
- Audit trail specifications
- Risk mitigation strategies

### 5. **Operational Documentation (Medium Priority)**
- Deployment procedures
- Monitoring and alerting setup
- Backup and recovery processes
- Performance optimization guides
- Scaling procedures

## Execution Tool
`execution/generate_docs.py`

## Documentation Standards

### Format Requirements
- **Markdown** for all documentation files
- **Consistent header structure** (# ## ### hierarchy)
- **Table of contents** for documents > 50 lines
- **Code blocks** with proper syntax highlighting
- **Links** between related documents
- **Timestamps** for last updated dates

### Content Requirements
- **Clear, actionable language** - no ambiguous instructions
- **Step-by-step procedures** with expected outcomes
- **Example commands** with sample outputs
- **Error scenarios** and troubleshooting steps
- **Prerequisites** clearly stated
- **Assumptions** documented

### Maintenance Schedule
- **Daily:** Update IMPLEMENTATION_STATUS.md with new features/fixes
- **Weekly:** Review and update README.md for accuracy
- **Monthly:** Full documentation audit and cleanup
- **Per Release:** Update version numbers and changelogs

## Output Files Structure
```
├── README.md                     # Main setup guide
├── AGENTS.md                     # System specification  
├── IMPLEMENTATION_STATUS.md      # Current status & roadmap
├── CHANGELOG.md                  # Version history
├── docs/
│   ├── setup/
│   │   ├── installation.md       # Detailed setup
│   │   ├── configuration.md      # Config guide
│   │   └── troubleshooting.md    # Common issues
│   ├── user_guide/
│   │   ├── getting_started.md    # Quick start
│   │   ├── adding_companies.md   # Data entry
│   │   ├── sending_emails.md     # Campaign management
│   │   └── monitoring.md         # Tracking results
│   ├── technical/
│   │   ├── architecture.md       # System design
│   │   ├── api_reference.md      # Internal APIs
│   │   ├── database_schema.md    # Data structures
│   │   └── deployment.md         # Production setup
│   └── compliance/
│       ├── legal_requirements.md # Legal compliance
│       ├── privacy_policy.md     # Data handling
│       └── audit_procedures.md   # Compliance checks
```

## Document Templates

### 1. **Feature Documentation Template**
```markdown
# Feature Name

## Overview
Brief description of what the feature does.

## Prerequisites  
- List of requirements
- Dependencies needed

## Usage
Step-by-step instructions with examples.

## Configuration
Required configuration options.

## Troubleshooting
Common issues and solutions.

## Related Documentation
Links to related docs.
```

### 2. **API Documentation Template**
```markdown
# Module Name API

## Functions

### function_name(param1, param2)
**Purpose:** What it does
**Parameters:** 
- param1 (type): description
- param2 (type): description
**Returns:** return type and description
**Example:**
```python
result = function_name("value1", "value2")
```
**Errors:** Possible exceptions and causes
```

### 3. **Process Documentation Template**
```markdown
# Process Name

## Purpose
Why this process exists and what it accomplishes.

## Trigger Conditions
When this process should be executed.

## Steps
1. Step one with expected outcome
2. Step two with validation criteria
3. Step three with success metrics

## Validation
How to verify the process completed successfully.

## Rollback
How to undo the process if needed.
```

## Documentation Automation

### Auto-Generated Content
- **Code documentation** from docstrings
- **Configuration schema** from config.json
- **CLI help text** from argument parsers
- **Performance metrics** from log files
- **System status** from monitoring data

### Manual Content
- **Setup instructions** and troubleshooting
- **Business logic explanations** and rationale
- **Compliance procedures** and legal requirements
- **User guides** and best practices
- **Architecture decisions** and trade-offs

## Quality Assurance

### Documentation Review Checklist
- [ ] All new features documented
- [ ] Step-by-step instructions tested
- [ ] Links verified and functional  
- [ ] Code examples run successfully
- [ ] Screenshots current and accurate
- [ ] No sensitive information exposed
- [ ] Consistent formatting applied
- [ ] Spelling and grammar checked

### Validation Process
1. **Technical Review** - Verify accuracy of technical content
2. **User Testing** - Test instructions with fresh environment
3. **Compliance Check** - Ensure legal/privacy requirements met
4. **Link Validation** - Check all internal/external links work
5. **Version Control** - Track changes and maintain history

## Integration Points

### With Other Agents
- **Logger Agent** - Extract metrics and status for documentation
- **Compliance Agent** - Document compliance procedures and results
- **Outreach Agent** - Update performance metrics and results
- **Research Agent** - Document new data sources and methods

### With External Systems
- **Git repository** - Version control for all documentation
- **GitHub Pages** - Host public documentation (if applicable)
- **Internal wiki** - Sync with internal documentation systems

## Performance Metrics
- Documentation completeness percentage
- Time from feature completion to documentation
- User issue reduction after documentation updates
- Documentation page views and usage analytics

## Compliance Requirements
- **Audit Trail** - Track all documentation changes
- **Access Control** - Sensitive docs have proper permissions
- **Data Privacy** - No personal data in public documentation
- **Legal Review** - Compliance docs reviewed by legal team

## Emergency Procedures
- **Rollback Documentation** - Revert to previous version if errors found
- **Hotfix Documentation** - Rapid updates for critical issues
- **Incident Documentation** - Document system failures and resolutions

## Learnings Section
<!-- Track documentation improvements, user feedback, and process optimizations -->

## Version History
- **v1.0** - Initial directive created (March 1, 2026)
- Document major updates and improvements here