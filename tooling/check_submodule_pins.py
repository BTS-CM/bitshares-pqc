#!/usr/bin/env python3
"""BTS-PQ-1 Task 0.3: Check that all git submodule pins are reachable from a published ref.

Exits 0 when every submodule pin is reachable from an upstream branch or tag.
Exits 1 with the `git push` command when any pin is unpublished (local-only).

Usage:
    python3 tooling/check_submodule_pins.py [--check]

Exit codes:
    0 - all pins reachable from published refs
    1 - at least one pin is unpublished
"""

import subprocess
import sys
import os


def run(cmd, cwd=None, capture=True):
    """Run a command and return (returncode, stdout, stderr)."""
    result = subprocess.run(
        cmd,
        cwd=cwd,
        shell=False,
        capture_output=capture,
        text=True,
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def get_submodules(repo_root):
    """Parse .gitmodules and return list of (name, path, url) tuples."""
    gitmodules = os.path.join(repo_root, ".gitmodules")
    if not os.path.exists(gitmodules):
        return []

    submodules = []
    current = {}
    with open(gitmodules) as f:
        for line in f:
            line = line.strip()
            if line.startswith("[submodule"):
                if current:
                    submodules.append(current)
                current = {}
                # Extract name from [submodule "name"]
                name = line.split('"')[1] if '"' in line else ""
                current["name"] = name
            elif line.startswith("path =") and current:
                current["path"] = line.split("=", 1)[1].strip()
            elif line.startswith("url =") and current:
                current["url"] = line.split("=", 1)[1].strip()

    if current:
        submodules.append(current)

    return submodules


def is_published(repo_root, submodule_path, submodule_url, pin_sha):
    """Check if pin_sha is reachable from any branch or tag in the submodule's remote."""
    # First, check if the submodule directory exists and is a git repo
    submodule_git = os.path.join(repo_root, submodule_path, ".git")
    if not os.path.exists(submodule_git):
        # Submodule not initialized - check via git ls-remote against the URL
        rc, stdout, _ = run(["git", "ls-remote", "--heads", "--tags", submodule_url, pin_sha])
        return rc == 0 and pin_sha in stdout

    # Submodule is initialized - check both local refs and remote
    # Check remote first: this is the source of truth for "published".
    rc, stdout, _ = run(["git", "ls-remote", "--heads", "--tags", submodule_url, pin_sha])
    if rc == 0 and pin_sha in stdout:
        return True

    # Local branches/tags are only a fast-path; they do not count as published
    # unless the remote also carries the commit.
    rc, stdout, _ = run(
        ["git", "rev-parse", "--verify", "--quiet", pin_sha],
        cwd=os.path.join(repo_root, submodule_path),
    )
    if rc == 0:
        # Commit exists locally. Verify it is on a published remote-tracking ref
        # before treating it as published.
        rc2, branches, _ = run(
            ["git", "branch", "-r", "--contains", pin_sha],
            cwd=os.path.join(repo_root, submodule_path),
        )
        if rc2 == 0 and branches.strip():
            return True
        rc3, tags, _ = run(
            ["git", "tag", "--contains", pin_sha],
            cwd=os.path.join(repo_root, submodule_path),
        )
        if rc3 == 0 and tags.strip():
            return True

    return False


def main():
    # Determine the git repo root
    rc, repo_root, _ = run(["git", "rev-parse", "--show-toplevel"])
    if rc != 0:
        print("Not in a git repository.")
        return 1
    repo_root = repo_root.strip()

    submodules = get_submodules(repo_root)

    if not submodules:
        print("No submodules found.")
        return 0

    all_published = True
    for sub in submodules:
        name = sub.get("name", "unknown")
        path = sub.get("path", "")
        url = sub.get("url", "")

        # Get the pinned SHA from git ls-files --stage (works with gitlinks)
        rc, stdout, _ = run(["git", "ls-files", "--stage", path], cwd=repo_root)
        if rc != 0 or not stdout.strip():
            print(f"{name}: NO PIN - gitlink not staged")
            all_published = False
            continue

        # ls-files --stage output: <mode> <sha> <stage>\t<path>
        parts = stdout.strip().split()
        if len(parts) < 3:
            print(f"{name}: ERROR - unexpected ls-files output: {stdout.strip()}")
            all_published = False
            continue

        # parts[0] = mode (160000 for gitlink), parts[1] = SHA, parts[2] = stage
        pin_sha = parts[1]

        published = is_published(repo_root, path, url, pin_sha)

        if published:
            print(f"{name}: {pin_sha[:10]} reachable")
        else:
            print(f"{name}: {pin_sha[:10]} UNPUBLISHED")
            print(f"  Run: git push {url.split('/')[-1].replace('.git', '')} {pin_sha}")
            all_published = False

    if not all_published:
        print("\nOne or more submodule pins are not reachable from published refs.")
        print("Publish them before merging, or record the blocker in FIXME.md.")
        return 1

    print("\nAll submodule pins reachable from published refs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())