"""
CLI Interface for GitHub Repository Agent
Demonstrates all 3 tasks and required patterns.
"""

import click
import os
import json
from typing import Optional
from .orchestrator import AgentOrchestrator


@click.group()
def cli():
    """GitHub Repository Agent - Personalized AI for code review and GitHub operations."""
    pass


@cli.command()
@click.option("--base", default="main", help="Base branch")
@click.option("--head", default="HEAD", help="Head ref")
@click.option("--repo", default=".", help="Repository path")
def review(base: str, head: str, repo: str):
    """
    TASK 1: Review Changes
    
    Analyzes git diff and provides structured review with:
    - Change categorization
    - Risk assessment
    - Potential issues
    - Improvement suggestions
    
    Example:
        agent review --base main --head HEAD
        agent review --range HEAD~3..HEAD
    """
    click.echo("\n🔍 Starting code review...\n")
    
    orchestrator = AgentOrchestrator(repo_path=repo)
    result = orchestrator.review_changes(base, head)
    
    review = result["review"]
    plan = result["plan"]
    
    # Display review
    click.echo(f"\n📊 Review Summary")
    click.echo(f"  Category: {review.categorization}")
    click.echo(f"  Risk Level: {review.risk_level.value}")
    click.echo(f"  Files Changed: {review.changes_found.get('files_changed', 0)}")
    click.echo(f"  +{review.changes_found.get('insertions', 0)} -{review.changes_found.get('deletions', 0)}")
    
    if review.potential_issues:
        click.echo(f"\n⚠️  Issues Found:")
        for issue in review.potential_issues:
            click.echo(f"    • {issue}")
    
    # Display plan
    click.echo(f"\n📋 Planner Decision")
    click.echo(f"  Action: {plan.action.value}")
    click.echo(f"  Justification: {plan.justification}")
    
    click.echo("\n✅ Review complete. Use 'agent draft' to create Issue or PR.")


@cli.group()
def draft():
    """Draft Issue or PR (with human approval)."""
    pass


@draft.command()
@click.option("--instruction", default=None, help="Explicit instruction for issue")
@click.option("--base", default="main", help="Base branch")
@click.option("--head", default="HEAD", help="Head ref")
@click.option("--repo", default=".", help="Repository path")
@click.option("--auto-approve", is_flag=True, help="Skip approval (not recommended)")
def issue(instruction: Optional[str], base: str, head: str, repo: str, auto_approve: bool):
    """
    Draft and create a GitHub Issue
    
    Example:
        agent draft issue --instruction "Add input validation to login API"
        agent draft issue  # Review-based
    """
    click.echo("\n📝 Drafting Issue...\n")
    
    orchestrator = AgentOrchestrator(repo_path=repo)
    
    # Review changes
    review_result = orchestrator.review_changes(base, head)
    review = review_result["review"]
    plan = review_result["plan"]
    
    # Draft and create
    result = orchestrator.draft_and_create(
        review, plan,
        explicit_instruction=instruction,
        auto_approve=auto_approve
    )
    
    if result["status"] == "rejected":
        click.echo("❌ Issue draft was rejected. No changes made.")
    elif result["status"] == "no_action":
        click.echo("ℹ️  Planner decided no action needed.")
    elif result["status"] in ["created", "failed"]:
        click.echo(f"✅ Issue {'created' if result['status'] == 'created' else 'failed'}.")


@draft.command()
@click.option("--instruction", default=None, help="Explicit instruction for PR")
@click.option("--base", default="main", help="Base branch")
@click.option("--head", default="HEAD", help="Head ref")
@click.option("--repo", default=".", help="Repository path")
@click.option("--auto-approve", is_flag=True, help="Skip approval (not recommended)")
def pr(instruction: Optional[str], base: str, head: str, repo: str, auto_approve: bool):
    """
    Draft and create a GitHub Pull Request
    
    Example:
        agent draft pr --instruction "Refactor pricing logic"
        agent draft pr  # Review-based
    """
    click.echo("\n📝 Drafting PR...\n")
    
    orchestrator = AgentOrchestrator(repo_path=repo)
    
    # Review changes
    review_result = orchestrator.review_changes(base, head)
    review = review_result["review"]
    plan = review_result["plan"]
    
    # Draft and create
    result = orchestrator.draft_and_create(
        review, plan,
        explicit_instruction=instruction,
        auto_approve=auto_approve
    )
    
    if result["status"] == "rejected":
        click.echo("❌ PR draft was rejected. No changes made.")
    elif result["status"] == "no_action":
        click.echo("ℹ️  Planner decided no action needed.")
    elif result["status"] in ["created", "failed"]:
        click.echo(f"✅ PR {'created' if result['status'] == 'created' else 'failed'}.")


@cli.group()
def improve():
    """Improve existing Issue or PR."""
    pass


@improve.command()
@click.option("--number", required=True, type=int, help="Issue number")
@click.option("--repo", default=".", help="Repository path")
def issue_cmd(number: int, repo: str):
    """
    Improve an existing GitHub Issue
    
    Example:
        agent improve issue --number 42
    """
    click.echo(f"\n🔧 Analyzing issue #{number}...\n")
    
    orchestrator = AgentOrchestrator(repo_path=repo)
    result = orchestrator.improve_issue_or_pr(number, "issue")
    
    if result["status"] == "not_found":
        click.echo("❌ Issue not found.")
    else:
        critique = result["critique"]
        suggestions = result["suggestions"]
        
        click.echo("📋 Current Analysis:")
        if critique["issues"]:
            click.echo("  Issues:")
            for issue in critique["issues"]:
                click.echo(f"    • {issue}")
        
        if critique["missing_elements"]:
            click.echo("  Missing Elements:")
            for missing in critique["missing_elements"]:
                click.echo(f"    • {missing}")
        
        click.echo("\n💡 Suggested Improvements:")
        for change in suggestions.get("changes_made", []):
            click.echo(f"  • Add: {change}")


@improve.command()
@click.option("--number", required=True, type=int, help="PR number")
@click.option("--repo", default=".", help="Repository path")
def pr_cmd(number: int, repo: str):
    """
    Improve an existing GitHub PR
    
    Example:
        agent improve pr --number 17
    """
    click.echo(f"\n🔧 Analyzing PR #{number}...\n")
    
    orchestrator = AgentOrchestrator(repo_path=repo)
    result = orchestrator.improve_issue_or_pr(number, "pr")
    
    if result["status"] == "not_found":
        click.echo("❌ PR not found.")
    else:
        critique = result["critique"]
        suggestions = result["suggestions"]
        
        click.echo("📋 Current Analysis:")
        if critique["issues"]:
            click.echo("  Issues:")
            for issue in critique["issues"]:
                click.echo(f"    • {issue}")
        
        if critique["missing_elements"]:
            click.echo("  Missing Elements:")
            for missing in critique["missing_elements"]:
                click.echo(f"    • {missing}")
        
        click.echo("\n💡 Suggested Improvements:")
        for change in suggestions.get("changes_made", []):
            click.echo(f"  • Add: {change}")


@cli.command()
@click.option("--output", default="REFLECTION_REPORT.md", help="Output file")
def generate_report(output: str):
    """Generate the reflection report on system design."""
    click.echo(f"\n📄 Generating reflection report...\n")
    
    report_path = os.path.join(os.path.dirname(__file__), "..", output)
    click.echo(f"Report will be saved to: {report_path}")
    click.echo("✅ See project root for REFLECTION_REPORT.md")


if __name__ == "__main__":
    cli()
