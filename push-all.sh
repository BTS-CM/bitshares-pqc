#!/usr/bin/env bash
# push-all.sh - publish the BTS-PQ-1 work to the litepresence forks.
#
# Run it from the project directory (the one holding AGENTS.md and repos/).
# The container sees that directory as /workspace; this script therefore
# resolves its own location and never hardcodes an absolute path.
#
# Security: the token is read with echo off, held only in a shell variable,
# passed to git inside the URL for that single command, and never written to
# any .git/config. A scrub pass at the end removes any URL credential left
# behind by an earlier run.
#
# Usage: ./push-all.sh [--force]

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

FORCE=0
[[ "${1:-}" == "--force" ]] && FORCE=1

# ---------------------------------------------------------------- token input
read -rsp "GitHub PAT (input hidden): " GITHUB_TOKEN
echo
if [[ -z "${GITHUB_TOKEN}" ]]; then
    echo -e "${RED}ERROR: no token entered${NC}"
    exit 1
fi

# --------------------------------------------------------------- token scrub
# Remove any credential embedded in a remote URL by a previous run.
scrub_configs() {
    for f in "$SCRIPT_DIR"/repos/*/.git/config "$SCRIPT_DIR"/.git/config; do
        [[ -f "$f" ]] || continue
        sed -i -E 's#https://[^@/]*@github\.com#https://github.com#g' "$f"
    done
}
trap scrub_configs EXIT

# ------------------------------------------------------------------- pushing
FAILED=0
PUSHED=()

# push_repo <local-dir> <fork-slug> <local-branch> <remote-branch> <label>
push_repo() {
    local dir="$1" slug="$2" lbranch="$3" rbranch="$4" label="$5"

    echo -e "\n${YELLOW}=== ${label} ===${NC}"

    if [[ ! -d "$SCRIPT_DIR/$dir/.git" ]]; then
        echo -e "${RED}no git repo at $dir${NC}"
        FAILED=1
        return 1
    fi

    # Branch defaults to whatever is checked out if the named one is absent.
    if ! git -C "$SCRIPT_DIR/$dir" rev-parse --verify --quiet "refs/heads/$lbranch" >/dev/null; then
        lbranch="$(git -C "$SCRIPT_DIR/$dir" rev-parse --abbrev-ref HEAD)"
        echo -e "${YELLOW}branch fallback: using current HEAD ($lbranch)${NC}"
    fi

    local url="https://x-access-token:${GITHUB_TOKEN}@github.com/litepresence/${slug}.git"
    local flags=()
    if [[ $FORCE -eq 1 ]]; then
        flags+=(--force)
    fi

    echo "pushing $lbranch -> litepresence/${slug}:$rbranch"
    if git -C "$SCRIPT_DIR/$dir" -c credential.helper= push "${flags[@]}" "$url" "$lbranch:refs/heads/$rbranch"; then
        echo -e "${GREEN}ok: $label${NC}"
        PUSHED+=("$label -> litepresence/${slug}#${rbranch}")
    else
        echo -e "${RED}failed: $label${NC}"
        FAILED=1
    fi
}

echo -e "${GREEN}=== publishing to litepresence forks ===${NC}"

push_repo repos/bitshares-core  bitshares-core     core/pq2-protocol post-quantum-bitshares bitshares-core
push_repo repos/bitshares-js    bitsharesjs        js/pq1-serialize  post-quantum-bitshares bitshares-js
push_repo repos/python-bitshares python-bitshares py/pq2-bitshares  post-quantum-bitshares python-bitshares

# Workspace root: AGENTS.md, skills/, tooling/, docs/, GOVERNANCE.md.
echo -e "\n${YELLOW}=== workspace root (bitshares-pqc) ===${NC}"
wurl="https://x-access-token:${GITHUB_TOKEN}@github.com/litepresence/bitshares-pqc.git"
wflags=()
[[ $FORCE -eq 1 ]] && wflags+=(--force)
if git -C "$SCRIPT_DIR" -c credential.helper= push "${wflags[@]}" "$wurl" "HEAD:refs/heads/master"; then
    echo -e "${GREEN}ok: workspace root${NC}"
    PUSHED+=("workspace -> litepresence/bitshares-pqc#master")
else
    echo -e "${RED}failed: workspace root${NC}"
    FAILED=1
fi

# ---------------------------------------------------------------- finish up
unset GITHUB_TOKEN
scrub_configs

echo -e "\n${GREEN}=== summary ===${NC}"
for line in "${PUSHED[@]:-}"; do
    [[ -n "$line" ]] && echo "  $line"
done

if [[ $FAILED -eq 0 ]]; then
    echo -e "${GREEN}all targets published${NC}"
    exit 0
fi

echo -e "${RED}some targets failed.${NC}"
echo "If the failure says 'fetch first' or 'non-fast-forward', the fork branch"
echo "already exists from an earlier publish. Re-run with --force:"
echo "  ./push-all.sh --force"
exit 1
