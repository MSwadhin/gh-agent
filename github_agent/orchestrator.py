"""
Agent Orchestrator: Coordinates multi-agent workflow.
Demonstrates Planning, Tool Use, Reflection, and Multi-Agent patterns together.
"""

from typing import Optional, Dict, Any
from .agents import (
    Reviewer, Planner, Writer, Gatekeeper,
    ReviewAnalysis, Plan, Draft, ReflectionVerdict, ActionType
)
from .tools import GitToolWrapper, GitHubToolWrapper


class AgentOrchestrator:
    """Orchestrates the multi-agent workflow."""
    
    def __init__(self, repo_path: str = ".", gh_token: Optional[str] = None, 
                 gh_owner: Optional[str] = None, gh_repo: Optional[str] = None):
        """Initialize orchestrator with agents and tools."""
        self.git_tool = GitToolWrapper(repo_path)
        self.github_tool = GitHubToolWrapper(gh_token, gh_owner, gh_repo)
        
        self.reviewer = Reviewer(self.git_tool)
        self.planner = Planner()
        self.writer = Writer(use_llm=True)
        self.gatekeeper = Gatekeeper()
    
    def review_changes(self, base: str = "main", head: str = "HEAD") -> Dict[str, Any]:
        """
        TASK 1: Review Changes
        
        Workflow:
        1. [Reviewer] Analyze changes using real git diffs
        2. [Planner] Decide action based on analysis
        3. Display results to user
        """
        print("\n" + "="*70)
        print("[ORCHESTRATOR] Task 1: Review Changes")
        print("="*70)
        
        # Step 1: Review
        print(f"\n[Reviewer] Analyzing changes between {base}..{head}...")
        review = self.reviewer.analyze_changes(base, head)
        
        print(f"[Reviewer] Summary: {review.summary}")
        print(f"[Reviewer] Change: {review.categorization}")
        print(f"[Reviewer] Risk: {review.risk_level.value}")
        
        if review.potential_issues:
            print("[Reviewer] Issues found:")
            for issue in review.potential_issues:
                print(f"  - {issue}")
        
        # Step 2: Plan
        print("\n[Planner] Determining action...")
        plan = self.planner.plan_action(review)
        print(f"[Planner] Decision: {plan.action.value}")
        print(f"[Planner] Reason: {plan.justification}")
        
        return {
            "review": review,
            "plan": plan,
            "base": base,
            "head": head
        }
    
    def draft_and_create(self, review: ReviewAnalysis, plan: Plan, 
                        explicit_instruction: Optional[str] = None,
                        auto_approve: bool = False) -> Dict[str, Any]:
        """
        TASK 2: Draft and Create Issue or PR with Human Approval
        
        Workflow:
        1. [Planner] Decide content type (Issue/PR)
        2. [Writer] Draft content
        3. [Gatekeeper] Verify and require approval
        4. Create on GitHub if approved
        """
        print("\n" + "="*70)
        print("[ORCHESTRATOR] Task 2: Draft and Create Issue/PR")
        print("="*70)
        
        if plan.action == ActionType.NO_ACTION:
            print("\n[Planner] No action required. Skipping draft.")
            return {"status": "no_action"}
        
        # Step 1: Draft content
        print(f"\n[Writer] Drafting {plan.action.value}...")
        if plan.action == ActionType.CREATE_ISSUE:
            draft = self.writer.draft_issue(review, explicit_instruction)
        elif plan.action == ActionType.CREATE_PR:
            draft = self.writer.draft_pr(review, explicit_instruction)
        else:
            draft = self.writer.draft_issue(review, explicit_instruction)
        
        print(f"[Writer] Draft created: {draft.title}")
        
        # Step 2: Reflect and verify (Gatekeeper Critic)
        print("\n[Gatekeeper] Performing reflection analysis...")
        verdict = self.gatekeeper.verify_draft(draft)
        
        # Step 3: Require approval
        approved = auto_approve or self.gatekeeper.require_approval(draft, verdict)
        
        self.gatekeeper.log_action(
            approved,
            plan.action.value,
            f"Draft: {draft.title}"
        )
        
        if not approved:
            print("\n[Gatekeeper] Draft rejected. No changes made.")
            return {
                "status": "rejected",
                "draft": draft,
                "verdict": verdict
            }
        
        # Step 4: Create on GitHub
        print("\n[Gatekeeper] Creating on GitHub...")
        result = self._create_on_github(draft, plan)
        
        return {
            "status": "created" if result["success"] else "failed",
            "draft": draft,
            "verdict": verdict,
            "github_result": result
        }
    
    def _create_on_github(self, draft: Draft, plan: Plan) -> Dict[str, Any]:
        """Create issue or PR on GitHub."""
        try:
            if draft.type == "issue":
                success, url = self.github_tool.create_issue(
                    draft.title,
                    draft.body,
                    draft.labels
                )
                if success:
                    print(f"[GitHub] Issue created: {url}")
                    return {"success": True, "url": url}
                else:
                    print(f"[GitHub] Failed: {url}")
                    return {"success": False, "error": url}
            
            elif draft.type == "pr":
                success, url = self.github_tool.create_pr(
                    draft.title,
                    draft.body,
                    "feature-branch"  # Would be from plan context
                )
                if success:
                    print(f"[GitHub] PR created: {url}")
                    return {"success": True, "url": url}
                else:
                    print(f"[GitHub] Failed: {url}")
                    return {"success": False, "error": url}
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def improve_issue_or_pr(self, number: int, item_type: str = "issue") -> Dict[str, Any]:
        """
        TASK 3: Improve Existing Issue or PR
        
        Workflow:
        1. [Reviewer] Fetch and analyze current content
        2. [Writer] Suggest improvements
        3. [Gatekeeper] Present for approval
        """
        print("\n" + "="*70)
        print(f"[ORCHESTRATOR] Task 3: Improve Existing {item_type.upper()}")
        print("="*70)
        
        # Fetch from GitHub
        if item_type == "issue":
            item = self.github_tool.get_issue(number)
        else:
            item = self.github_tool.get_pr(number)
        
        if not item:
            print(f"[Reviewer] Could not fetch {item_type} #{number}")
            return {"status": "not_found"}
        
        # Analyze current content
        print(f"\n[Reviewer] Analyzing current {item_type}...")
        critique = self._critique_content(item, item_type)
        
        # Suggest improvements
        print("\n[Writer] Suggesting improvements...")
        improved = self._suggest_improvements(item, critique, item_type)
        
        return {
            "status": "analyzed",
            "current": item,
            "critique": critique,
            "suggestions": improved
        }
    
    def _critique_content(self, item: Dict, item_type: str) -> Dict[str, Any]:
        """Critic: Analyze content for improvements."""
        title = item.get("title", "")
        body = item.get("body", "")
        
        issues = []
        missing = []
        
        # Check for clarity
        if len(title) < 10:
            issues.append("Title is too vague")
        
        if not body or len(body) < 50:
            missing.append("Detailed description/body content")
        
        # Check for acceptance criteria (issue) or test plan (PR)
        if item_type == "issue":
            if "criteria" not in body.lower() and "acceptance" not in body.lower():
                missing.append("Acceptance criteria")
            if "steps" not in body.lower() and "reproduce" not in body.lower():
                missing.append("Steps to reproduce")
        
        elif item_type == "pr":
            if "test" not in body.lower():
                missing.append("Test plan")
            if "change" not in body.lower() and "behavior" not in body.lower():
                missing.append("Behavior change description")
        
        return {
            "issues": issues,
            "missing_elements": missing,
            "suggestions_needed": len(issues) + len(missing) > 0
        }
    
    def _suggest_improvements(self, item: Dict, critique: Dict, item_type: str) -> Dict[str, Any]:
        """Writer: Generate improved version."""
        improved_body = item.get("body", "")
        
        # Add missing sections
        if "missing_elements" in critique:
            if item_type == "issue" and "Acceptance criteria" in critique["missing_elements"]:
                improved_body += "\n\n## Acceptance Criteria\n- [ ] Criteria 1\n- [ ] Criteria 2"
            
            if item_type == "pr" and "Test plan" in critique["missing_elements"]:
                improved_body += "\n\n## Test Plan\n- [ ] Unit tests pass\n- [ ] Integration tests pass"
        
        return {
            "improved_title": item.get("title", ""),
            "improved_body": improved_body,
            "changes_made": critique["missing_elements"],
            "ready_for_review": True
        }
    
    def workflow_review_to_creation(self, base: str = "main", head: str = "HEAD",
                                   instruction: Optional[str] = None,
                                   auto_approve: bool = False) -> Dict[str, Any]:
        """
        Complete workflow: Review -> Plan -> Draft -> Create
        Demonstrates all patterns together.
        """
        # Task 1: Review
        review_result = self.review_changes(base, head)
        review = review_result["review"]
        plan = review_result["plan"]
        
        # Task 2: Draft and Create
        creation_result = self.draft_and_create(
            review, plan,
            explicit_instruction=instruction,
            auto_approve=auto_approve
        )
        
        return {
            "review": review_result,
            "creation": creation_result
        }
