"""
Multi-agent system implementing Planning, Tool Use, Reflection, and Multi-Agent patterns.

Agents:
- Reviewer: Analyzes code changes (Tool Use)
- Planner: Decides action strategy (Planning)
- Writer: Drafts content (Multi-Agent collaboration)
- Gatekeeper: Enforces safety and human approval (Reflection)
"""

import os
import json
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime

# Try importing Claude SDK, with fallback
try:
    from anthropic import Anthropic
    HAS_CLAUDE = True
except ImportError:
    HAS_CLAUDE = False


class ActionType(Enum):
    """Possible actions decided by planner."""
    CREATE_ISSUE = "create_issue"
    CREATE_PR = "create_pr"
    NO_ACTION = "no_action"
    IMPROVE = "improve"


class RiskLevel(Enum):
    """Risk assessment levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class ReviewAnalysis:
    """Result of code review analysis."""
    summary: str
    changes_found: Dict[str, Any]
    categorization: str  # feature, bugfix, refactor, etc.
    risk_level: RiskLevel
    potential_issues: List[str]
    improvements: List[str]


@dataclass
class Plan:
    """Planning decision and justification."""
    action: ActionType
    justification: str
    required_approval: bool = True


@dataclass
class Draft:
    """Draft content for Issue or PR."""
    type: str  # "issue" or "pr"
    title: str
    body: str
    labels: Optional[List[str]] = None
    risk_level: RiskLevel = RiskLevel.MEDIUM


@dataclass
class ReflectionVerdict:
    """Critic reflection result."""
    passed: bool
    issues_found: List[str]
    missing_elements: List[str]
    verdict_reason: str


class Reviewer:
    """
    REVIEWER AGENT: Analyzes code changes using real tools.
    Implements Tool Use Pattern - no fabricated content.
    """
    
    def __init__(self, git_tool):
        """Initialize reviewer with git tool."""
        self.git_tool = git_tool
    
    def analyze_changes(self, base: str = "main", head: str = "HEAD") -> ReviewAnalysis:
        """
        Analyze git diff and provide structured review.
        Tool Use: Uses real git diffs, no fabrication.
        """
        diff = self.git_tool.get_diff(base, head)
        
        if not diff or not diff.diff_output:
            return ReviewAnalysis(
                summary="No changes found",
                changes_found={"files": 0},
                categorization="none",
                risk_level=RiskLevel.LOW,
                potential_issues=[],
                improvements=[]
            )
        
        # Analyze diff content for patterns
        analysis = self._analyze_diff_content(diff.diff_output, diff)
        
        return analysis
    
    def _analyze_diff_content(self, diff_output: str, diff_metadata) -> ReviewAnalysis:
        """Extract patterns from actual diff."""
        potential_issues = []
        improvements = []
        categorization = "mixed"
        risk_level = RiskLevel.LOW
        
        # Pattern matching on actual diff content
        if any(keyword in diff_output.lower() for keyword in ["remove", "delete", "deprecated"]):
            categorization = "refactor"
        elif any(keyword in diff_output.lower() for keyword in ["fix", "bug", "error", "issue"]):
            categorization = "bugfix"
        elif any(keyword in diff_output.lower() for keyword in ["add", "new", "feature"]):
            categorization = "feature"
        
        # Assess risk based on changed files and scope
        if diff_metadata.insertions + diff_metadata.deletions > 500:
            risk_level = RiskLevel.HIGH
        elif diff_metadata.insertions + diff_metadata.deletions > 100:
            risk_level = RiskLevel.MEDIUM
        
        # Check for test files
        has_tests = any("test" in f.lower() for f in diff_metadata.changed_files)
        
        if categorization in ["feature", "bugfix"] and not has_tests:
            potential_issues.append("No test file changes detected")
        
        return ReviewAnalysis(
            summary=f"Analyzed {diff_metadata.files_changed} file(s) with "
                   f"{diff_metadata.insertions} insertions, {diff_metadata.deletions} deletions",
            changes_found={
                "files_changed": diff_metadata.files_changed,
                "insertions": diff_metadata.insertions,
                "deletions": diff_metadata.deletions,
                "changed_files": diff_metadata.changed_files[:5]  # First 5
            },
            categorization=categorization,
            risk_level=risk_level,
            potential_issues=potential_issues,
            improvements=improvements
        )


class Planner:
    """
    PLANNER AGENT: Makes structured decisions using Planning Pattern.
    Takes review output and decides what action to take.
    """
    
    def plan_action(self, review: ReviewAnalysis, explicit_instruction: Optional[str] = None) -> Plan:
        """
        Plan what action to take based on review.
        Planning Pattern: Structured decision before execution.
        """
        
        # If explicit instruction provided, honor it
        if explicit_instruction:
            if "issue" in explicit_instruction.lower():
                return Plan(
                    action=ActionType.CREATE_ISSUE,
                    justification=f"Explicit instruction: {explicit_instruction}",
                    required_approval=True
                )
            elif "pr" in explicit_instruction.lower():
                return Plan(
                    action=ActionType.CREATE_PR,
                    justification=f"Explicit instruction: {explicit_instruction}",
                    required_approval=True
                )
        
        # Data-driven decision from review
        if review.potential_issues or review.improvements:
            if review.risk_level == RiskLevel.HIGH:
                return Plan(
                    action=ActionType.CREATE_ISSUE,
                    justification=f"High-risk changes ({review.categorization}) detected: "
                                 f"{', '.join(review.potential_issues[:2])}",
                    required_approval=True
                )
            else:
                return Plan(
                    action=ActionType.CREATE_PR,
                    justification=f"Good-quality {review.categorization} with potential improvements. "
                                 f"Recommend merging after review.",
                    required_approval=True
                )
        
        return Plan(
            action=ActionType.NO_ACTION,
            justification="No issues or improvements found. Code review passed.",
            required_approval=False
        )


class Writer:
    """
    WRITER AGENT: Drafts Issue and PR content.
    Works with LLM to generate human-readable drafts.
    """
    
    def __init__(self, use_llm: bool = False):
        """Initialize writer."""
        self.use_llm = use_llm and HAS_CLAUDE
        if self.use_llm:
            self.client = Anthropic()
    
    def draft_issue(self, review: ReviewAnalysis, explicit_instruction: Optional[str] = None) -> Draft:
        """Draft an issue from review analysis."""
        
        if self.use_llm:
            return self._llm_draft_issue(review, explicit_instruction)
        else:
            return self._template_draft_issue(review, explicit_instruction)
    
    def draft_pr(self, review: ReviewAnalysis, explicit_instruction: Optional[str] = None) -> Draft:
        """Draft a PR from review analysis."""
        
        if self.use_llm:
            return self._llm_draft_pr(review, explicit_instruction)
        else:
            return self._template_draft_pr(review, explicit_instruction)
    
    def _template_draft_issue(self, review: ReviewAnalysis, instruction: Optional[str]) -> Draft:
        """Template-based issue drafting."""
        title = f"[{review.categorization.upper()}] Code issues detected"
        
        body = f"""## Summary
Found {len(review.potential_issues)} potential issue(s) in recent {review.categorization} changes.

## Issues
"""
        for issue in review.potential_issues:
            body += f"- {issue}\n"
        
        body += f"""
## Change Statistics
- Files changed: {review.changes_found.get('files_changed', 0)}
- Insertions: {review.changes_found.get('insertions', 0)}
- Deletions: {review.changes_found.get('deletions', 0)}

## Risk Assessment
Risk Level: **{review.risk_level.value.upper()}**

## Recommendation
Please review the changes and address the above issues.

## Next Steps
- [ ] Review identified issues
- [ ] Implement fixes
- [ ] Run tests
- [ ] Request approval
"""
        
        return Draft(
            type="issue",
            title=title,
            body=body,
            labels=["review-needed", review.categorization],
            risk_level=review.risk_level
        )
    
    def _template_draft_pr(self, review: ReviewAnalysis, instruction: Optional[str]) -> Draft:
        """Template-based PR drafting."""
        title = f"[{review.categorization.upper()}] {instruction or 'Code improvements'}"
        
        body = f"""## Description
This PR implements {review.categorization} changes with the following scope:

## Files Affected
"""
        files = review.changes_found.get('changed_files', [])[:5]
        for file in files:
            body += f"- `{file}`\n"
        
        body += f"""
## Change Statistics
- Total files: {review.changes_found.get('files_changed', 0)}
- Lines added: +{review.changes_found.get('insertions', 0)}
- Lines removed: -{review.changes_found.get('deletions', 0)}

## Behavior Changes
N/A - Review required

## Test Plan
- [ ] Unit tests passing
- [ ] Integration tests passing
- [ ] Manual testing completed

## Risk Assessment
**Risk Level:** {review.risk_level.value.upper()}

## Checklist
- [ ] Code follows style guidelines
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] Ready for review
"""
        
        return Draft(
            type="pr",
            title=title,
            body=body,
            labels=[review.categorization, "review-needed"],
            risk_level=review.risk_level
        )
    
    def _llm_draft_issue(self, review: ReviewAnalysis, instruction: Optional[str]) -> Draft:
        """Use LLM to draft issue."""
        try:
            prompt = f"""Given this code review analysis, draft a clear GitHub Issue.

Review Analysis:
{json.dumps(asdict(review), default=str, indent=2)}

Instruction: {instruction or 'Create an issue to address the findings'}

Generate a JSON object with:
{{
  "title": "...",
  "body": "..."
}}"""
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}]
            )
            
            text = response.content[0].text
            # Parse JSON from response
            import re
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return Draft(
                    type="issue",
                    title=data.get("title", "Issue"),
                    body=data.get("body", ""),
                    labels=["ai-generated"],
                    risk_level=review.risk_level
                )
        except Exception as e:
            print(f"LLM drafting failed: {e}")
        
        return self._template_draft_issue(review, instruction)
    
    def _llm_draft_pr(self, review: ReviewAnalysis, instruction: Optional[str]) -> Draft:
        """Use LLM to draft PR."""
        try:
            prompt = f"""Given this code review analysis, draft a professional GitHub PR.

Review Analysis:
{json.dumps(asdict(review), default=str, indent=2)}

Instruction: {instruction or 'Create a PR for the changes'}

Generate a JSON object with:
{{
  "title": "...",
  "body": "..."
}}"""
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}]
            )
            
            text = response.content[0].text
            import re
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return Draft(
                    type="pr",
                    title=data.get("title", "PR"),
                    body=data.get("body", ""),
                    labels=["ai-generated"],
                    risk_level=review.risk_level
                )
        except Exception as e:
            print(f"LLM drafting failed: {e}")
        
        return self._template_draft_pr(review, instruction)


class Gatekeeper:
    """
    GATEKEEPER AGENT: Enforces safety and requires human approval.
    Implements Reflection Pattern through Critic verification.
    """
    
    def verify_draft(self, draft: Draft) -> ReflectionVerdict:
        """
        Critic verification: Check draft quality before human approval.
        Reflection Pattern: Critical analysis before proceeding.
        """
        issues = []
        missing = []
        
        # Verify required fields
        if not draft.title or len(draft.title) < 5:
            issues.append("Title is too short or empty")
        
        if not draft.body or len(draft.body) < 20:
            issues.append("Body is too short or lacks detail")
        
        # Issue-specific checks
        if draft.type == "issue":
            if "Summary" not in draft.body and "Description" not in draft.body:
                missing.append("Problem description/summary")
            if "Acceptance criteria" not in draft.body and "Steps" not in draft.body:
                missing.append("Acceptance criteria or reproduction steps")
        
        # PR-specific checks
        elif draft.type == "pr":
            if "Files Affected" not in draft.body and "files" not in draft.body.lower():
                missing.append("Files affected section")
            if "Test" not in draft.body:
                missing.append("Test plan")
            if "Behavior" not in draft.body and "change" not in draft.body.lower():
                missing.append("Behavior changes documentation")
        
        # Risk assessment checks
        if draft.risk_level == RiskLevel.HIGH:
            if "Risk" not in draft.body:
                issues.append("High-risk draft must document risk level")
        
        passed = len(issues) == 0
        verdict_reason = "Draft passed quality checks" if passed else \
                        "Draft has issues that should be addressed"
        
        return ReflectionVerdict(
            passed=passed,
            issues_found=issues,
            missing_elements=missing,
            verdict_reason=verdict_reason
        )
    
    def require_approval(self, draft: Draft, verdict: ReflectionVerdict) -> bool:
        """
        Enforce human approval before GitHub action.
        Core Gatekeeper responsibility: No silent actions.
        """
        print("\n" + "="*70)
        print(f"[GATEKEEPER] Reflection Verdict: {'PASS' if verdict.passed else 'FAIL'}")
        print("="*70)
        
        print(f"\n[{draft.type.upper()}] DRAFT REVIEW")
        print(f"Title: {draft.title}")
        print(f"Risk Level: {draft.risk_level.value}")
        
        if verdict.issues_found:
            print("\nIssues Found:")
            for issue in verdict.issues_found:
                print(f"  ⚠️  {issue}")
        
        if verdict.missing_elements:
            print("\nMissing Elements:")
            for missing in verdict.missing_elements:
                print(f"  ℹ️  {missing}")
        
        print(f"\nVerdict: {verdict.verdict_reason}")
        print(f"\n{draft.body[:200]}...")
        print("\n" + "-"*70)
        
        # Require explicit human approval
        response = input("\n[GATEKEEPER] Approve draft? (yes/no): ").strip().lower()
        
        return response == "yes"
    
    def log_action(self, action: bool, action_type: str, details: str):
        """Log all GitHub actions for audit trail."""
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "action": action_type,
            "approved": action,
            "details": details
        }
        
        log_file = ".github_agent_log.json"
        logs = []
        
        if os.path.exists(log_file):
            with open(log_file, "r") as f:
                logs = json.load(f)
        
        logs.append(log_entry)
        
        with open(log_file, "w") as f:
            json.dump(logs, f, indent=2)
        
        return log_entry
