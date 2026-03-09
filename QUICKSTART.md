# Quick Start Guide

## Installation

```bash
# Navigate to project directory
cd github-agent

# Install dependencies
pip install -r requirements.txt
```

## Configuration (Optional)

For GitHub operations (creating issues/PRs), set environment variables:

```bash
export GITHUB_TOKEN="ghp_xxxxxxxxxxxxx"  # Generate on GitHub settings
export GITHUB_OWNER="your-username"
export GITHUB_REPO="your-repository"
```

## Running Tests

```bash
# Verify all patterns work correctly
python tests/test_agents.py
```

Expected output: `6 passed`

## Basic Usage

### 1. Review Code Changes

```bash
# Review changes between main and HEAD
python agent.py review --base main --head HEAD

# Review a range of commits
python agent.py review --range HEAD~5..HEAD
```

**What happens:**
1. Analyzes git diff
2. Categorizes changes (feature/bugfix/refactor)
3. Assesses risk level
4. Identifies issues
5. Recommends action

### 2. Draft and Create Issue

```bash
# Automatic drafting based on review
python agent.py draft issue

# Explicit instruction
python agent.py draft issue --instruction "Add rate limiting to auth endpoint"
```

**Workflow:**
1. Analyzes changes
2. Drafts content
3. Shows draft for review
4. Asks: "Approve draft? (yes/no)"
5. Creates on GitHub if approved
6. Shows GitHub link if successful

### 3. Draft and Create PR

```bash
# Automatic PR drafting
python agent.py draft pr

# Explicit instruction
python agent.py draft pr --instruction "Refactor duplicated pricing logic"
```

### 4. Improve Existing Issue

```bash
python agent.py improve issue --number 42
```

**Output:**
- Identifies missing elements
- Suggests structured improvements
- Shows where content is unclear

### 5. Improve Existing PR

```bash
python agent.py improve pr --number 17
```

## What Each Agent Does

### Reviewer Agent (Tool Analysis)
- Reads actual git diffs
- Counts files, insertions, deletions
- Detects change patterns
- Reports real findings only

### Planner Agent (Decision Logic)
- Evaluates review results
- Makes action decision:
  - CREATE_ISSUE (problems found)
  - CREATE_PR (good changes)
  - NO_ACTION (no issues)
- Justifies decision with evidence

### Writer Agent (Content)
- Drafts professional titles
- Generates bodies with structure
- Includes risk assessment
- Pulls from review findings

### Gatekeeper Agent (Safety)
- Verifies draft quality
- Checks required fields
- Ensures appropriate rigor
- BLOCKS without human approval

## Understanding the Output

### Review Output Example
```
[Reviewer] Summary: Analyzed 2 file(s) with 25 insertions, 8 deletions
[Reviewer] Change: bugfix
[Reviewer] Risk: low
[Planner] Decision: CREATE_ISSUE
[Planner] Reason: Potential issues detected: ['Missing test coverage']
```

### Draft and Create Output Example
```
[Writer] Draft created: [BUGFIX] Code issues detected
[Gatekeeper] Reflection Verdict: PASS

[ISSUE] DRAFT REVIEW
Title: [BUGFIX] Code issues detected
Risk Level: low

Issues Found:
  ⚠️  No test file changes detected

[GATEKEEPER] Approve draft? (yes/no): yes
[Gatekeeper] Creating on GitHub...
[GitHub] Issue created: https://github.com/owner/repo/issues/123
```

## Key Concepts

### Human Approval is Required
Every draft must be explicitly approved. Type "yes" to proceed or "no" to reject.

### All Evidence Grounded
Every finding comes from actual git diffs. No fabricated issues.

### Audit Trails
All operations logged in `.github_agent_log.json` automatically.

### Reflection Verdict
Before asking for approval, the Gatekeeper performs quality checks:
- Is title descriptive? (min 5 chars)
- Is body detailed? (min 20 chars)  
- Are required sections present?
- Is risk level documented?

## Troubleshooting

### GitHub Operations Not Working?
```bash
# Missing credentials
export GITHUB_TOKEN="your-token"
export GITHUB_OWNER="your-username"
export GITHUB_REPO="your-repo"

# Test connection
python -c "from github_agent.tools import GitHubToolWrapper; print('OK')"
```

### Git Errors?
```bash
# Make sure you're in a git repository
cd /path/to/git/repo
python agent.py review
```

### Import Errors?
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

## Examples

### Example 1: Simple Bugfix Review
```bash
$ python agent.py review --base main --head bugfix/auth-timeout

[Reviewer] Analyzed 1 file(s) with 12 insertions, 4 deletions
[Reviewer] Change: bugfix
[Reviewer] Risk: low
[Planner] Decision: CREATE_ISSUE
[Planner] Reason: Potential issues detected: ['No test file changes']
```

### Example 2: Major Refactoring
```bash
$ python agent.py review --base main --head refactor/pricing

[Reviewer] Analyzed 10 file(s) with 450 insertions, 120 deletions
[Reviewer] Change: refactor
[Reviewer] Risk: high
[Planner] Decision: CREATE_ISSUE
[Planner] Reason: High-risk changes detected with large scope
```

### Example 3: Feature with Good Coverage
```bash
$ python agent.py review --base main --head feature/dashboard

[Reviewer] Analyzed 5 file(s) with 80 insertions, 12 deletions
[Reviewer] Change: feature
[Reviewer] Risk: medium
[Planner] Decision: CREATE_PR
[Planner] Reason: Changes look solid, test coverage good
```

## Architecture at a Glance

```
Git Changes
    ↓
[Reviewer] analyzes using real git diffs
    ↓
[Planner] decides action based on review
    ↓
[Writer] drafts content if needed
    ↓
[Gatekeeper] verifies quality
    ↓
[Human] approves (yes/no)
    ↓
[GitHub] only created if approved
```

## Next Steps

1. **Explore the Code**: See `github_agent/agents.py` to understand the multi-agent pattern
2. **Read the Reflection Report**: `REFLECTION_REPORT.md` explains design decisions
3. **Run Tests**: `python tests/test_agents.py` demonstrates all patterns
4. **Try It Out**: Use on a real repository to see patterns in action

## Support

For more details:
- Pattern explanations: `REFLECTION_REPORT.md`
- API documentation: `README.md`
- Code examples: `tests/test_agents.py`

---

**Created**: March 2026
**Version**: 1.0.0
**Status**: Production-Ready
