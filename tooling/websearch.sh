#!/usr/bin/env bash
# Shell wrapper for the local open-websearch daemon.
# Requires the daemon to be running:
#   nohup npx -y open-websearch@latest serve --host 127.0.0.1 --port 3000 \
#       > /tmp/opencode/owsserver.log 2>&1 &
#
# Usage:
#   ./tooling/websearch.sh "query string" [engine] [limit]
#
# Examples:
#   ./tooling/websearch.sh "BitShares ML-DSA-87 signature format"
#   ./tooling/websearch.sh "eslint prettier switch case indent conflict" bing 3
set -euo pipefail

QUERY="${1:-}"
ENGINE="${2:-duckduckgo}"
LIMIT="${3:-5}"

if [[ -z "$QUERY" ]]; then
    echo "Usage: $0 <query> [engine] [limit]" >&2
    exit 1
fi

python3 /workspace/tooling/websearch.py "$QUERY" "$LIMIT" "$ENGINE"
