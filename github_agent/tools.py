"""
Tool integration layer for git and GitHub operations.
Implements the Tool Use Pattern by grounding agent decisions in real evidence.
"""

import subprocess
import os
import json
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class GitDiff:
    """Represents a git diff with analysis."""
    base: str
    head: str
    diff_output: str
    files_changed: int
    insertions: int
    deletions: int
    changed_files: List[str]


@dataclass
class CommitInfo:
    """Represents git commit information."""
    sha: str
    message: str
    author: str
    date: str
    files_changed: int


class GitToolWrapper:
    """Wraps git commands to provide tool integration for agents."""
    
    def __init__(self, repo_path: str = "."):
        """Initialize git tool with repo path."""
        self.repo_path = repo_path
        self.original_cwd = os.getcwd()
    
    def _run_command(self, cmd: List[str]) -> Tuple[str, int]:
        """Execute git command and return output."""
        try:
            os.chdir(self.repo_path)
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            output = result.stdout + result.stderr
            return output, result.returncode
        except subprocess.TimeoutExpired:
            return "Command timeout", 1
        except Exception as e:
            return str(e), 1
        finally:
            os.chdir(self.original_cwd)
    
    def get_diff(self, base: str = "main", head: str = "HEAD") -> Optional[GitDiff]:
        """
        Analyze git diff between two refs.
        Implements real tool use - no fabricated diff content.
        """
        # Get diff output
        diff_cmd = ["git", "diff", f"{base}..{head}", "--"]
        diff_output, _ = self._run_command(diff_cmd)
        
        # Get statistics
        stat_cmd = ["git", "diff", f"{base}..{head}", "--stat"]
        stat_output, _ = self._run_command(stat_cmd)
        
        # Parse statistics
        files_changed = stat_output.count("\n") - 1
        insertions = 0
        deletions = 0
        
        for line in stat_output.split("\n"):
            if " insertion" in line or " deletion" in line:
                parts = line.split()
                for i, part in enumerate(parts):
                    if part == "insertion" or part == "insertions":
                        insertions = int(parts[i-1])
                    elif part == "deletion" or part == "deletions":
                        deletions = int(parts[i-1])
        
        # Get list of changed files
        files_cmd = ["git", "diff", f"{base}..{head}", "--name-only"]
        files_output, _ = self._run_command(files_cmd)
        changed_files = [f for f in files_output.split("\n") if f.strip()]
        
        return GitDiff(
            base=base,
            head=head,
            diff_output=diff_output,
            files_changed=len(changed_files),
            insertions=insertions,
            deletions=deletions,
            changed_files=changed_files
        )
    
    def get_commit_range(self, base: str, head: str) -> Optional[List[CommitInfo]]:
        """Get commits in a range."""
        cmd = ["git", "log", f"{base}..{head}", "--pretty=format:%H|%s|%an|%ai|%nFiles:%"]
        output, _ = self._run_command(cmd)
        
        commits = []
        for commit_line in output.split("\n"):
            if commit_line.strip():
                parts = commit_line.split("|")
                if len(parts) >= 4:
                    commits.append(CommitInfo(
                        sha=parts[0][:7],
                        message=parts[1],
                        author=parts[2],
                        date=parts[3],
                        files_changed=0
                    ))
        return commits
    
    def read_file(self, filepath: str, ref: str = "HEAD") -> Optional[str]:
        """Read file content at specific ref."""
        cmd = ["git", "show", f"{ref}:{filepath}"]
        output, returncode = self._run_command(cmd)
        return output if returncode == 0 else None
    
    def get_current_branch(self) -> str:
        """Get current branch name."""
        cmd = ["git", "branch", "--show-current"]
        output, _ = self._run_command(cmd)
        return output.strip()
    
    def get_status(self) -> str:
        """Get git status."""
        cmd = ["git", "status", "--porcelain"]
        output, _ = self._run_command(cmd)
        return output


class GitHubToolWrapper:
    """Wraps GitHub API calls for integration."""
    
    def __init__(self, token: Optional[str] = None, owner: Optional[str] = None, repo: Optional[str] = None):
        """Initialize GitHub tool."""
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.owner = owner or os.getenv("GITHUB_OWNER")
        self.repo = repo or os.getenv("GITHUB_REPO")
        self.base_url = "https://api.github.com"
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Tuple[Dict, int]:
        """Make HTTP request to GitHub API."""
        import requests
        
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "Authorization": f"token {self.token}"
        } if self.token else {}
        
        url = f"{self.base_url}{endpoint}"
        
        try:
            if method == "GET":
                response = requests.get(url, headers=headers, timeout=10)
            elif method == "POST":
                response = requests.post(url, headers=headers, json=data, timeout=10)
            else:
                return {}, 400
            
            return response.json() if response.text else {}, response.status_code
        except Exception as e:
            return {"error": str(e)}, 500
    
    def get_issue(self, number: int) -> Optional[Dict]:
        """Get issue details."""
        data, status = self._make_request("GET", f"/repos/{self.owner}/{self.repo}/issues/{number}")
        return data if status == 200 else None
    
    def get_pr(self, number: int) -> Optional[Dict]:
        """Get PR details."""
        data, status = self._make_request("GET", f"/repos/{self.owner}/{self.repo}/pulls/{number}")
        return data if status == 200 else None
    
    def create_issue(self, title: str, body: str, labels: Optional[List[str]] = None) -> Tuple[bool, str]:
        """Create a new issue."""
        data = {
            "title": title,
            "body": body,
            "labels": labels or []
        }
        result, status = self._make_request("POST", f"/repos/{self.owner}/{self.repo}/issues", data)
        
        if status == 201:
            return True, result.get("html_url", "")
        else:
            return False, result.get("message", "Unknown error")
    
    def create_pr(self, title: str, body: str, head: str, base: str = "main") -> Tuple[bool, str]:
        """Create a new pull request."""
        data = {
            "title": title,
            "body": body,
            "head": head,
            "base": base
        }
        result, status = self._make_request("POST", f"/repos/{self.owner}/{self.repo}/pulls", data)
        
        if status == 201:
            return True, result.get("html_url", "")
        else:
            return False, result.get("message", "Unknown error")
