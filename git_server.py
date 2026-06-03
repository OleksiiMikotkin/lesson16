"""Git MCP Server — inspect and commit in any local git repository."""

import os
import subprocess
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("git-server")

_DEFAULT_REPO = os.environ.get("GIT_REPO_PATH", "")

def _git(args: list[str], repo_path: str) -> str:
    if not (Path(repo_path) / ".git").exists():
        return f"Error: '{repo_path}' is not a git repository."
    try:
        result = subprocess.run(
            ["git"] + args,
            cwd=repo_path,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return result.stdout.strip() or result.stderr.strip() or "(no output)"
    except subprocess.TimeoutExpired:
        return "Error: git command timed out."
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def git_status(repo_path: str | None = None) -> str:
    """Show the working tree status of a git repository."""
    return _git(["status"], repo_path or _DEFAULT_REPO)


@mcp.tool()
def git_log(repo_path: str | None = None, limit: int = 10) -> str:
    """Show recent commit history."""
    return _git(["log", f"--max-count={limit}", "--oneline"], repo_path or _DEFAULT_REPO)


@mcp.tool()
def git_diff(repo_path: str | None = None, file: str | None = None) -> str:
    """Show unstaged changes, optionally for a specific file."""
    args = ["diff"] + ([file] if file else [])
    return _git(args, repo_path or _DEFAULT_REPO)


@mcp.tool()
def git_commit(repo_path: str | None = None, message: str = "", files: list[str] | None = None) -> str:
    """Stage files and create a commit."""
    resolved = repo_path or _DEFAULT_REPO
    stage = _git(["add"] + (files or ["-A"]), resolved)
    if stage.startswith("Error:"):
        return stage
    return _git(["commit", "-m", message], resolved)


@mcp.resource("git://log")
def recent_commits() -> str:
    """Last 10 commits of the default repository."""
    return _git(["log", "--max-count=10", "--oneline", "--decorate"], _DEFAULT_REPO)


if __name__ == "__main__":
    mcp.run(transport="stdio")
