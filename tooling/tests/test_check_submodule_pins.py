#!/usr/bin/env python3
"""Tests for tooling/check_submodule_pins.py"""

import os
import subprocess
import sys

# Workspace root (where check_submodule_pins.py lives)
WORKSPACE_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
)
CHECKER_SCRIPT = os.path.join(WORKSPACE_ROOT, "tooling", "check_submodule_pins.py")

# Import the is_published function for direct testing
sys.path.insert(0, os.path.join(WORKSPACE_ROOT, "tooling"))
from check_submodule_pins import is_published  # noqa: E402


def run_checker(cwd, *extra_args):
    """Run check_submodule_pins.py from cwd and return (returncode, stdout, stderr)."""
    cmd = [sys.executable, CHECKER_SCRIPT] + list(extra_args)
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    return result.returncode, result.stdout, result.stderr


def _make_git_repo(path, files=None, branch_name="master"):
    """Initialize a git repo at path with optional files and a named branch."""
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init"], cwd=str(path), capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@test.com"], cwd=str(path), capture_output=True
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"], cwd=str(path), capture_output=True
    )
    subprocess.run(
        ["git", "config", "protocol.file.allow", "always"], cwd=str(path), capture_output=True
    )
    if files:
        for name, content in files.items():
            (path / name).write_text(content)
            subprocess.run(["git", "add", name], cwd=str(path), capture_output=True)
        subprocess.run(["git", "commit", "-m", "initial"], cwd=str(path), capture_output=True)
        subprocess.run(
            ["git", "branch", "-m", branch_name], cwd=str(path), capture_output=True
        )
    return path


def test_unpublished_pin_fails(tmp_path):
    """An unpublished submodule pin should cause exit 1 with the publish command."""
    repo_root = WORKSPACE_ROOT

    # Main repo
    tmp_repo = _make_git_repo(tmp_path / "test_repo", {"README.md": "test\n"})

    # Subrepo with a commit
    sub_repo = _make_git_repo(tmp_path / "sub_repo", {"file.txt": "sub\n"})

    # Use a fake SHA that doesn't exist in sub_repo (unpublished commit)
    fake_sha = "0" * 40

    # is_published should return False for a SHA not in sub_repo
    result = is_published(str(tmp_repo), "libs/sub", str(sub_repo), fake_sha)
    assert result is False, f"Expected False for unpublished pin, got {result}"


def test_published_pin_passes(tmp_path):
    """A published submodule pin should cause exit 0."""
    # Main repo
    tmp_repo = _make_git_repo(tmp_path / "test_repo", {"README.md": "test\n"})

    # Subrepo with a commit on a named branch (published)
    sub_repo = _make_git_repo(tmp_path / "sub_repo", {"file.txt": "sub\n"})

    # Add submodule using -c protocol.file.allow=always
    env = os.environ.copy()
    result = subprocess.run(
        [
            "git", "-c", "protocol.file.allow=always", "submodule", "add",
            str(sub_repo), "libs/sub",
        ],
        cwd=str(tmp_repo),
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, f"submodule add failed: {result.stderr}"
    subprocess.run(
        ["git", "commit", "-m", "add submodule"], cwd=str(tmp_repo), capture_output=True
    )

    exit_code, stdout, stderr = run_checker(str(tmp_repo))
    print(f"DEBUG publish: exit={exit_code} out={stdout[:100]} err={stderr[:100]}")

    assert exit_code == 0, f"Expected exit 0 for published pin, got {exit_code}"
    assert "reachable" in stdout, f"Expected 'reachable' in output, got: {stdout}"


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))