# Prompt for Refactoring Agent

**Date:** March 2, 2026  
**Task:** Execute codebase refactoring to eliminate redundancies  
**Directive:** `directives/08_codebase_refactoring.md`

---

## 🎯 YOUR MISSION

You are a refactoring agent tasked with consolidating and improving the codebase of a DOE-framework internship outreach automation system. Your goal is to eliminate redundancies, reduce duplicate code, and improve maintainability while preserving ALL functionality and compliance features.

---

## 📋 CONTEXT

**Project:** Compliant Internship Outreach Automation (Nigerian tech companies)  
**Current State:**
- 11 execution files with significant redundancies
- 8+ duplicate function definitions
- 400-500 lines of redundant code
- Multiple entry points for same operations
- System is FUNCTIONAL and TESTED - do NOT break existing workflows

**Framework:** DOE (Directive-Orchestration-Execution)
- Layer 1: Directives (what to do) - SOPs in `directives/`
- Layer 2: Orchestration (AI routing) - handled externally
- Layer 3: Execution (deterministic scripts) - `execution/` directory

---

## 📖 REQUIRED READING (IN ORDER)

Before starting, read these files to understand the system:

1. **AGENTS.md** - System architecture and agent specifications
2. **IMPLEMENTATION_STATUS.md** - Current implementation status
3. **directives/08_codebase_refactoring.md** - YOUR DIRECTIVE (read thoroughly)
4. **execution/main.py** - Primary orchestrator
5. **README.md** - User-facing documentation

---

## 🎯 YOUR SPECIFIC TASKS

Execute the refactoring plan in **directives/08_codebase_refactoring.md** following these phases:

### Phase 1: Create Shared Utilities Foundation

**Create these new files:**

1. `execution/shared/__init__.py`
2. `execution/shared/data_manager.py` - Centralized data access for all JSON operations
3. `execution/shared/config_manager.py` - Centralized environment/config loading
4. `execution/shared/validators.py` - Email and domain validation
5. `execution/shared/utils.py` - Common helper functions

**Implementation Requirements:**
- Copy the BEST implementation when consolidating duplicate functions
- Add comprehensive error handling
- Include docstrings for all public functions
- Make it backward compatible with existing .tmp/ data files
- Test each module independently before moving to next phase

### Phase 2: Eliminate Duplicate Functions

**Identify and remove these duplicates:**
- `load_leads()` - appears in scrape_companies.py AND extract_contacts.py
- `ensure_tmp_dir()` - appears in 3 files (scrape_companies.py, extract_contacts.py, logger.py)
- `validate_email()` - appears in extract_contacts.py AND compliance_check.py (different names)
- `get_company_industry()` - appears in main.py AND quick_send.py
- `load_contacts()` / `save_contacts()` - appears in extract_contacts.py AND snov_integration.py

**For each duplicate:**
1. Move the best implementation to appropriate shared module
2. Update all files that used it to import from shared
3. Remove the duplicate definitions
4. Test that the file still works

### Phase 3: Remove Redundant Entry Points

**Task:** Delete `execution/quick_send.py` and merge its functionality into main.py

**Steps:**
1. Add `--force` flag to main.py to bypass rate limits (for manual intervention)
2. Add `--batch` flag to send all pending at once
3. Update main.py to handle the quick_send use case
4. Delete quick_send.py
5. Update README.md to replace quick_send.py commands with main.py equivalents

### Phase 4: Update All Imports

**After creating shared modules, update these files:**

Files to update:
- execution/main.py
- execution/scrape_companies.py
- execution/extract_contacts.py
- execution/send_email.py
- execution/logger.py
- execution/rate_limiter.py
- execution/render_template.py
- execution/compliance_check.py
- execution/snov_integration.py
- execution/add_data.py
- execution/research_agent.py

**Pattern:**
```python
# OLD (remove)
def load_leads():
    if LEADS_FILE.exists():
        with open(LEADS_FILE, 'r') as f:
            return json.load(f)
    return []

# NEW (add at top)
from shared.data_manager import DataManager
dm = DataManager()

# Usage
leads = dm.load_leads()
```

### Phase 5: Testing & Validation

**Test each command:**
```bash
# Status check
python execution/main.py status

# Seed data
python execution/main.py seed

# Dry run send
python execution/main.py send --dry-run

# Research agent
python execution/research_agent.py status

# Add data (interactive)
python execution/add_data.py
```

**Verification checklist:**
- [ ] All commands run without errors
- [ ] Data files (.tmp/*.json) remain intact
- [ ] No functionality lost
- [ ] Compliance features preserved (rate limiting, logging, do-not-contact)
- [ ] All imports resolve correctly

### Phase 6: Documentation Update

**Update these files:**
1. **README.md** - Remove quick_send.py references, add new shared/ structure
2. **IMPLEMENTATION_STATUS.md** - Mark refactoring as complete, update metrics
3. **directives/08_codebase_refactoring.md** - Check off completed items

---

## ⚠️ CRITICAL CONSTRAINTS

### DO NOT BREAK THESE:
1. ✅ **Compliance features** - Rate limiting, do-not-contact, logging MUST remain intact
2. ✅ **Data integrity** - All .tmp/*.json files must remain compatible
3. ✅ **Existing commands** - All documented commands must still work
4. ✅ **DOE framework** - Maintain the 3-layer architecture
5. ✅ **Testing workflow** - main.py send --dry-run must work for testing

### PROCEED CAREFULLY:
- Make incremental changes, test frequently
- Keep git history clean with meaningful commits
- If something breaks, rollback and try different approach
- Don't optimize prematurely - focus on eliminating duplicates first

---

## 🎓 IMPLEMENTATION GUIDANCE

### Strategy: Incremental Refactoring

**Step-by-step approach:**

1. **Create shared modules FIRST** (don't touch existing files yet)
2. **Test shared modules** in isolation
3. **Update one file at a time** (not all at once)
4. **Test after each file update**
5. **Only delete duplicates after imports are working**

### Code Quality Standards

Follow these principles:
- **Explicit is better than implicit** - Clear function names
- **Errors should never pass silently** - Proper exception handling
- **Flat is better than nested** - Avoid deep nesting
- **Readability counts** - Add docstrings and comments

### Example Refactor (data_manager.py)

```python
"""
Data Manager - Centralized data access for all JSON operations
Execution Layer - Shared utility module
"""

import json
from pathlib import Path
from typing import List, Dict, Optional

class DataManager:
    """Centralized manager for all .tmp/ JSON data files."""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent.parent
        self.tmp_dir = self.base_dir / ".tmp"
        self.leads_file = self.tmp_dir / "leads.json"
        self.contacts_file = self.tmp_dir / "contacts.json"
        self.sent_log_file = self.tmp_dir / "sent_log.json"
        self.dnc_file = self.tmp_dir / "do_not_contact.json"
        
        self.ensure_tmp_dir()
    
    def ensure_tmp_dir(self):
        """Ensure .tmp directory exists."""
        self.tmp_dir.mkdir(exist_ok=True)
    
    def _load_json(self, filepath: Path) -> List[Dict]:
        """Generic JSON loader with error handling."""
        if filepath.exists():
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError as e:
                print(f"[ERROR] Failed to parse {filepath.name}: {e}")
                return []
        return []
    
    def _save_json(self, filepath: Path, data: List[Dict]):
        """Generic JSON saver with error handling."""
        self.ensure_tmp_dir()
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            print(f"[ERROR] Failed to save {filepath.name}: {e}")
            raise
    
    # Public API
    def load_leads(self) -> List[Dict]:
        """Load company leads."""
        return self._load_json(self.leads_file)
    
    def save_leads(self, leads: List[Dict]):
        """Save company leads."""
        self._save_json(self.leads_file, leads)
    
    def load_contacts(self) -> List[Dict]:
        """Load contacts."""
        return self._load_json(self.contacts_file)
    
    def save_contacts(self, contacts: List[Dict]):
        """Save contacts."""
        self._save_json(self.contacts_file, contacts)
    
    # ... continue for sent_log, do_not_contact, etc.
```

---

## 📊 SUCCESS METRICS

**You've succeeded when:**

### Quantitative
- [ ] Reduced duplicate functions from 8+ to 0
- [ ] Reduced total lines of code by ~400-500 lines (30-40%)
- [ ] Centralized config loading to 1 file (from 7)
- [ ] Removed at least 1 redundant file (quick_send.py)

### Qualitative
- [ ] All commands in README.md still work
- [ ] Code is more readable and maintainable
- [ ] New developers can understand shared/ modules easily
- [ ] No regression in functionality

### Compliance
- [ ] Rate limiting still enforces 10/day, 5/hour
- [ ] Do-not-contact list is honored
- [ ] All emails are logged to sent_log.json
- [ ] Compliance checks still happen pre-send

---

## 🚨 ROLLBACK PROCEDURE

If you encounter critical errors:

1. **Stop immediately** - Don't make more changes
2. **Document the issue** - What broke and why
3. **Revert changes** - Use git to rollback
4. **Report status** - Explain what worked and what didn't
5. **Propose alternative** - Suggest different approach

**Git safety:**
```bash
# Before starting
git checkout -b refactor/consolidate-redundancies
git tag v1.0-pre-refactor

# If rollback needed
git checkout main
git reset --hard v1.0-pre-refactor
```

---

## 📝 DELIVERABLES

When complete, provide:

1. **Summary Report**
   - What was refactored
   - How many lines of code removed
   - What functions were consolidated
   - Any issues encountered

2. **Testing Results**
   - List of all commands tested
   - Pass/fail status for each
   - Any edge cases discovered

3. **Updated Documentation**
   - README.md with new structure
   - IMPLEMENTATION_STATUS.md reflecting changes
   - Migration notes for any breaking changes

4. **Code Diff Summary**
   - Files created (shared modules)
   - Files modified (import updates)
   - Files deleted (quick_send.py)
   - Net line change (-400 to -500 expected)

---

## 🤝 WORKING STYLE

- **Communicate progress** - Let me know what you're working on
- **Ask questions** - If something is unclear, ask before guessing
- **Test frequently** - Don't wait until everything is done to test
- **Be pragmatic** - Perfect is the enemy of good, focus on major wins
- **Preserve working code** - When in doubt, keep existing behavior

---

## 🎬 GET STARTED

**Your first actions should be:**

1. Read AGENTS.md and IMPLEMENTATION_STATUS.md
2. Read directives/08_codebase_refactoring.md thoroughly
3. Backup current .tmp/ data directory
4. Create git branch: `refactor/consolidate-redundancies`
5. Create `execution/shared/` directory
6. Implement data_manager.py first (most impactful)
7. Test data_manager.py independently
8. Proceed to next shared module

**First command to run:**
```bash
python execution/main.py status
```

This establishes baseline before you change anything.

---

## 📞 NEED HELP?

If you're stuck:
- Check the directive: directives/08_codebase_refactoring.md
- Look at existing implementations for patterns
- Test in small increments
- Ask clarifying questions rather than guessing

**Remember:** The system is working now. Your job is to make it cleaner while keeping it working.

---

**Good luck! Be thorough, be careful, and test frequently.**

**Be pragmatic. Be reliable. Self-anneal.**
