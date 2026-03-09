# GitHub Repository Agent

A personalized AI agent that automates code review, issue/PR drafting, and GitHub operations using multi-agent patterns with human oversight.

## Architecture Overview

The system implements four required design patterns:

### 1. **Multi-Agent Pattern** (Separate Specialized Roles)
- **Reviewer**: Analyzes code changes with real git diffs
- **Planner**: Makes strategic decisions on what action to take
- **Writer**: Drafts professional Issue/PR content
- **Gatekeeper**: Enforces safety gates and requires human approval

### 2. **Tool Use Pattern** (Real Tool Integration, No Fabrication)
- `GitToolWrapper`: Real git diff analysis
- `GitHubToolWrapper`: GitHub API integration
- All claims grounded in actual tool outputs

### 3. **Planning Pattern** (Structured Decision-Making)
- Review analysis → Action decision
- Options: CREATE_ISSUE, CREATE_PR, NO_ACTION
- Evidence-based justification

### 4. **Reflection Pattern** (Critical Verification)
- Critic step: Quality gate verification
- Checks for completeness, clarity, and required elements
- Produces detailed ReflectionVerdict before human approval

## Core Capabilities

### Task 1: Review Changes
Analyzes git diff and provides structured review.

```bash
python agent.py review --base main --head HEAD
```

**Output:**
- Change categorization (feature/bugfix/refactor)
- Risk assessment (low/medium/high)
- Potential issues & improvements
- Decision: Create Issue, Create PR, or No Action

### Task 2: Draft and Create Issue or PR
Draft content with human approval before GitHub creation.

```bash
# Review-based drafting
python agent.py draft issue
python agent.py draft pr

# Explicit instruction-based drafting
python agent.py draft issue --instruction "Add input validation to auth endpoint"
python agent.py draft pr --instruction "Refactor pricing logic"
```

**Workflow:**
1. [Reviewer] Analyze changes
2. [Planner] Decide action
3. [Writer] Draft content
4. [Gatekeeper] Reflect & verify
5. [Gatekeeper] Require human approval (BEFORE creation)
6. Create on GitHub (only if approved)

### Task 3: Improve Existing Issue or PR
Critique and suggest improvements to existing items.

```bash
python agent.py improve issue --number 42
python agent.py improve pr --number 17
```

**Workflow:**
1. [Reviewer] Fetch and analyze
2. [Writer] Suggest structured improvements
3. [Gatekeeper] Present for review

## Installation

```bash
# Clone repository
git clone https://github.com/yourusername/github-agent.git
cd github-agent

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export GITHUB_TOKEN="your-token"
export GITHUB_OWNER="your-username"
export GITHUB_REPO="your-repo"
```

## Usage Examples

### Example 1: Review bugfix
```bash
$ python agent.py review --base main --head HEAD

[Reviewer] Summary: Analyzed 2 file(s) with 25 insertions, 8 deletions
[Reviewer] Category: bugfix
[Reviewer] Risk: low
[Planner] Decision: CREATE_ISSUE
[Planner] Reason: Potential issues detected
```

### Example 2: Draft and create issue
```bash
$ python agent.py draft issue

[Writer] Draft created: [BUGFIX] Code issues detected
[Gatekeeper] Reflection Verdict: PASS
[ISSUE] DRAFT REVIEW
Title: [BUGFIX] Code issues detected
Risk Level: low

Issues Found:
  ⚠️  No test file changes detected

[GATEKEEPER] Approve draft? (yes/no): yes
[Gatekeeper] Creating on GitHub...
[GitHub] Issue created: https://github.com/.../issues/123
```

### Example 3: Improve existing issue
```bash
$ python agent.py improve issue --number 42

[Reviewer] Analyzing current issue...
[Reviewer] Issue lacks acceptance criteria
[Writer] Proposed improved structured version
[Gatekeeper] Reflection verdict: PASS

Suggested Improvements:
  • Add: Acceptance criteria
  • Add: Steps to reproduce
```

## Pattern Implementation Details

### Planning Pattern
- **Location**: `Planner.plan_action()`
- **Input**: ReviewAnalysis
- **Output**: Plan with action + justification
- **Key Benefit**: Structured reasoning before execution

### Tool Use Pattern
- **Location**: `GitToolWrapper`, `GitHubToolWrapper`
- **Benefit**: No hallucinated findings
- **Evidence Grounding**: All decisions based on tool outputs

### Reflection Pattern
- **Location**: `Gatekeeper.verify_draft()`
- **Critic Checks**: Title, body, required fields, risk level
- **Safety Gate**: Review verdict before approval

### Multi-Agent Pattern
- **Reviewer** → analyzes
- **Planner** → decides
- **Writer** → drafts
- **Gatekeeper** → verifies + approves

Each agent has clear responsibility and cannot take actions outside its scope.

## Human Approval Requirement

The Gatekeeper NEVER creates anything on GitHub without explicit human approval:

```
[GATEKEEPER] Approve draft? (yes/no): _
```

If user types "no":
```
[Gatekeeper] Draft rejected. No changes made.
```

All approvals are logged in `.github_agent_log.json` for audit trail.

## Testing

```bash
python tests/test_agents.py
```

Tests demonstrate:
- Tool Use Pattern (git integration)
- Planning Pattern (decision logic)
- Reflection Pattern (critique)
- Multi-Agent Pattern (orchestration)

## Configuration

### Environment Variables
```bash
GITHUB_TOKEN    # GitHub API token
GITHUB_OWNER    # Repository owner
GITHUB_REPO     # Repository name
```

### Claude API (Optional)
If using Claude for LLM-based drafting:
```bash
export ANTHROPIC_API_KEY="your-key"
```

## Project Structure

```
github_agent/
├── __init__.py           # Package initialization
├── tools.py              # Tool wrappers (git, GitHub)
├── agents.py             # Agent implementations
├── orchestrator.py       # Multi-agent orchestration
└── cli.py               # CLI interface

tests/
└── test_agents.py       # Comprehensive tests

agent.py                 # Main entry point
requirements.txt         # Dependencies
```

## Key Design Decisions

1. **Multi-agent over monolithic**: Clarity of responsibilities and easier testing
2. **CLI over Web UI**: Better demonstrates pattern flow and decision-making
3. **Mandatory human approval**: Safety-first approach for GitHub operations
4. **Template-based drafting**: Reliable, predictable output with fallback from LLM
5. **Real tools only**: No fabricated evidence, all grounded in git/GitHub data

## Limitations and Future Work

- Currently requires GITHUB_TOKEN for creation (can be async request-based)
- LLM drafting depends on API availability (fallback to templates)
- Improvement suggestions are templated (could use LLM)
- No PR branch creation (assumes branch exists)

## Safety Features

✓ No silent operations - all GitHub actions require approval
✓ Audit trail - all actions logged
✓ Quality gates - Gatekeeper reflection before human review
✓ Tool grounding - no fabricated findings
✓ Clear agent separation - each role has clear scope

## Files and Artifacts

- `.github_agent_log.json` - Audit log of all operations
- Review analysis documents - Saved locally before GitHub creation

## Contributing

This is an educational reference implementation. For production use, consider:
- Adding authentication for approval workflow
- Implementing async approval requests
- Adding more sophisticated LLM integration
- Enhanced error handling and recovery
- Metrics and monitoring

## License

MIT License - See LICENSE file

---

**Status**: ✅ All patterns implemented and tested
**Patterns**: Planning, Tool Use, Reflection, Multi-Agent
**Approval**: Human-in-the-loop (mandatory)
**Grounding**: Real git and GitHub tools
