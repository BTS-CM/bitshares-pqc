#!/usr/bin/env bash
# push-all.sh - Push all PQC changes to litepresence forks
# Usage: ./push-all.sh (will prompt for token securely)

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Prompt for token securely (no echo, no history)
read -s -p "Enter GitHub PAT (hidden input): " GITHUB_TOKEN
echo  # newline after hidden input
export GITHUB_TOKEN

if [[ -z "${GITHUB_TOKEN}" ]]; then
    echo -e "${RED}ERROR: No token provided${NC}"
    exit 1
fi

# Configure git (no token in config)
git config --global user.name "opencode-agent[bot]"
git config --global user.email "opencode-agent[bot]@users.noreply.github.com"

# Helper function to push a repo
push_repo() {
    local repo_dir="$1"
    local remote_name="$2"
    local local_branch="$3"
    local remote_branch="$4"
    local repo_name="$5"

    echo -e "\n${YELLOW}=== Pushing ${repo_name} ===${NC}"
    cd "${repo_dir}"

    # Add remote if not exists (using token in URL for this push only)
    local remote_url="https://${GITHUB_TOKEN}@github.com/litepresence/$(basename ${remote_name}).git"
    if ! git remote | grep -q "^litepresence$"; then
        git remote add litepresence "${remote_url}"
    else
        git remote set-url litepresence "${remote_url}"
    fi

    # Push
    echo "Pushing ${local_branch} -> litepresence:${remote_branch}"
    if git push -u litepresence "${local_branch}:${remote_branch}" 2>&1; then
        echo -e "${GREEN}✓ ${repo_name} pushed successfully${NC}"
        return 0
    else
        echo -e "${RED}✗ ${repo_name} push failed${NC}"
        return 1
    fi
}

# Main
echo -e "${GREEN}=== Pushing all PQC changes to litepresence forks ===${NC}\n"

# Array of repos: "local_dir:remote_name:local_branch:remote_branch:display_name"
repos=(
    "/workspace/repos/bitshares-core:bitshares-core:core/pq2-protocol:post-quantum-bitshares:bitshares-core"
    "/workspace/repos/bitshares-js:bitsharesjs:master:post-quantum-bitshares:bitshares-js"
    "/workspace/repos/python-bitshares:python-bitshares:master:post-quantum-bitshares:python-bitshares"
)

FAILED=0
for repo in "${repos[@]}"; do
    IFS=':' read -r dir remote_name local_branch remote_branch name <<< "$repo"
    if ! push_repo "$dir" "$remote_name" "$local_branch" "$remote_branch" "$name"; then
        FAILED=1
    fi
done

# Push workspace root
echo -e "\n${YELLOW}=== Pushing workspace root (GOVERNANCE.md, skills, etc.) ===${NC}"
cd /workspace
if ! git remote | grep -q "^origin$"; then
    git remote add origin "https://${GITHUB_TOKEN}@github.com/litepresence/bitshares-pqc.git"
fi
git push -u origin master && echo -e "${GREEN}✓ Workspace root pushed${NC}" || { echo -e "${RED}✗ Workspace push failed${NC}"; FAILED=1; }

# Clear token from memory
unset GITHUB_TOKEN

# Summary
echo -e "\n${GREEN}=== Push Complete ===${NC}"
if [[ $FAILED -eq 0 ]]; then
    echo -e "${GREEN}All repositories pushed successfully!${NC}"
    echo ""
    echo "Verify at:"
    echo "  https://github.com/litepresence/bitshares-core/tree/post-quantum-bitshares"
    echo "  https://github.com/litepresence/bitsharesjs/tree/post-quantum-bitshares"
    echo "  https://github.com/litepresence/python-bitshares/tree/post-quantum-bitshares"
    echo "  https://github.com/litepresence/bitshares-pqc"
else
    echo -e "${RED}Some pushes failed. Check output above.${NC}"
    exit 1
fi