#!/usr/bin/env python3
"""Tests for tooling/check_citations.py"""

import json
import os
import subprocess
import sys
import tempfile


def run_checker(repo_root, docs_dir=None, ledger_path=None):
    """Run check_citations.py and return (returncode, stdout, stderr)."""
    script = os.path.join(repo_root, "tooling", "check_citations.py")
    cmd = [sys.executable, script]
    if docs_dir:
        cmd.extend([docs_dir])
    if ledger_path:
        cmd.extend([ledger_path])
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=repo_root)
    return result.returncode, result.stdout, result.stderr


def test_check_citations_all_pass(tmp_path):
    """All citations resolve when ledger entries exist for all [R-nnn] tokens."""
    repo_root = os.path.abspath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )

    # Create a temp docs directory with a doc that cites [R-001]
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "test.md").write_text(
        "The ML-DSA-87 algorithm is specified in [R-001].\n"
    )

    # Create a references.json with R-001
    references = {
        "version": "2026-12-08",
        "references": {
            "R-001": {
                "id": "R-001",
                "title": "FIPS 204: Module-Lattice-Based Digital Signature Standard",
                "url": "https://doi.org/10.6028/NIST.FIPS.204",
                "date": "2024-08-13",
                "status": "final",
                "retrieved": "2026-12-08",
            }
        },
    }
    (docs_dir / "references.json").write_text(json.dumps(references, indent=2))

    exit_code, stdout, stderr = run_checker(repo_root, str(docs_dir), str(docs_dir / "references.json"))
    assert exit_code == 0, f"Expected exit 0 for valid citation, got {exit_code}"
    assert "PASSED" in stdout, f"Expected 'PASSED' in output, got: {stdout}"


def test_check_citations_unresolved_fails(tmp_path):
    """An unresolved citation cited as 'final' should fail."""
    repo_root = os.path.abspath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )

    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "test.md").write_text(
        "The algorithm is final as specified in [R-999].\n"
    )

    references = {
        "version": "2026-12-08",
        "references": {
            "R-999": {
                "id": "R-999",
                "title": "Test Reference",
                "url": "https://example.com",
                "date": "2024-01-01",
                "status": "unresolved",
                "retrieved": "2026-12-08",
            }
        },
    }
    (docs_dir / "references.json").write_text(json.dumps(references, indent=2))

    exit_code, stdout, stderr = run_checker(repo_root, str(docs_dir), str(docs_dir / "references.json"))
    assert exit_code == 1, f"Expected exit 1 for unresolved citation cited as final, got {exit_code}"


def test_check_citations_missing_citation_fails(tmp_path):
    """A citation token not in the ledger should fail."""
    repo_root = os.path.abspath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )

    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "test.md").write_text(
        "The algorithm is specified in [R-999].\n"
    )

    references = {
        "version": "2026-12-08",
        "references": {
            "R-001": {
                "id": "R-001",
                "title": "FIPS 204: Module-Lattice-Based Digital Signature Standard",
                "url": "https://doi.org/10.6028/NIST.FIPS.204",
                "date": "2024-08-13",
                "status": "final",
                "retrieved": "2026-12-08",
            }
        },
    }
    (docs_dir / "references.json").write_text(json.dumps(references, indent=2))

    exit_code, stdout, stderr = run_checker(repo_root, str(docs_dir), str(docs_dir / "references.json"))
    assert exit_code == 1, f"Expected exit 1 for missing citation, got {exit_code}"


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))