#!/usr/bin/env python3
"""Tests for tooling/check_retractions.py"""

import os
import subprocess
import sys
import tempfile


def run_checker(repo_root, target_doc=None, retractions_doc=None):
    """Run check_retractions.py and return (returncode, stdout, stderr)."""
    script = os.path.join(repo_root, "tooling", "check_retractions.py")
    cmd = [sys.executable, script]
    if target_doc:
        cmd.append(target_doc)
    if retractions_doc:
        cmd.append(retractions_doc)
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=repo_root)
    return result.returncode, result.stdout, result.stderr


def test_check_retractions_all_pass(tmp_path):
    """All superseded sentences have matching retraction entries."""
    repo_root = os.path.abspath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )
    print(f"DEBUG: repo_root={repo_root}, script_exists={os.path.exists(os.path.join(repo_root, 'tooling', 'check_retractions.py'))}")

    # Create a temp security target with a [superseded] sentence
    target_dir = tmp_path / "docs"
    target_dir.mkdir()
    (target_dir / "security-target.md").write_text(
        "The algorithm is final as specified in [R-001].[superseded]\n"
        "Another statement.\n"
    )

    # Create a retractions log with a matching entry
    retractions_dir = tmp_path / "docs"
    (retractions_dir / "retractions.md").write_text(
        "# Retractions\n\n"
        "### 2026-12-08\n\n"
        "**Superseded:** The algorithm is final as specified in [R-001].\n"
        "**Replaced by:** The algorithm is provisional pending further review.\n"
        "**Reason:** New analysis shows the algorithm needs review.\n"
    )

    exit_code, stdout, stderr = run_checker(
        repo_root, str(target_dir / "security-target.md"),
        str(retractions_dir / "retractions.md")
    )
    print(f"DEBUG all_pass: exit={exit_code} out={stdout[:200]} err={stderr[:100]}")
    assert exit_code == 0, f"Expected exit 0 for valid retraction, got {exit_code}"


def test_check_retractions_missing_entry_fails(tmp_path):
    """A superseded sentence without a matching retraction entry should fail."""
    repo_root = os.path.abspath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )
    print(f"DEBUG: repo_root={repo_root}, script_exists={os.path.exists(os.path.join(repo_root, 'tooling', 'check_retractions.py'))}")

    # Create a temp security target with a [superseded] sentence
    target_dir = tmp_path / "docs"
    target_dir.mkdir()
    (target_dir / "security-target.md").write_text(
        "The algorithm is final as specified in [R-001].[superseded]\n"
    )

    # Create an empty retractions log
    retractions_dir = tmp_path / "docs"
    (retractions_dir / "retractions.md").write_text(
        "# Retractions\n\nNo retractions yet.\n"
    )

    exit_code, stdout, stderr = run_checker(
        repo_root, str(target_dir / "security-target.md"),
        str(retractions_dir / "retractions.md")
    )
    print(f"DEBUG unpublish: exit={exit_code} out={stdout[:100]} err={stderr[:100]}")
    assert exit_code == 1, f"Expected exit 1 for missing retraction entry, got {exit_code}"


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))