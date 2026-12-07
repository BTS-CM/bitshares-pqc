#!/usr/bin/env bash
# Run the GitHub MCP server in its own container, with the PAT only in that
# container's environment. opencode runs in a separate container and connects
# via host.docker.internal; the PAT never enters the opencode container.
#
# Client->server connectivity: OpenCode's server container cannot resolve the
# Docker-only service name "github-mcp" (ENOTFOUND). The other MCP servers all
# use "host.docker.internal:PORT" with the port published to the host, so this
# script publishes 127.0.0.1:8082->8082 and uses
# http://host.docker.internal:8082/mcp as the URL.
#
# Client->server auth: github-mcp-server requires a Bearer token on its MCP
# endpoint (HTTP 401 otherwise). OpenCode 2.2.5 does not accept "oauth: true"
# for remote MCP servers (it rejects the config as malformed), so "oauth: false"
# is used here. If your github-mcp-server image supports a --no-auth flag, pass
# GITHUB_MCP_EXTRA_ARGS="--no-auth" to disable client auth on the private
# network. Otherwise complete the GitHub OAuth device flow when OpenCode prompts
# you -- OpenCode obtains its own scoped OAuth token, not the PAT.
#
# One-time setup (run on the host, NOT inside opencode):
#   mkdir -p ~/.config/github-mcp
#   printf 'GITHUB_PERSONAL_ACCESS_TOKEN=%s\n' '<your-token>' > ~/.config/github-mcp/env
#   chmod 600 ~/.config/github-mcp/env
#   ./github-mcp-server.sh
set -euo pipefail

NETWORK="${GITHUB_MCP_NETWORK:-opencode-mcp}"
CONTAINER="${GITHUB_MCP_CONTAINER:-github-mcp}"
ENV_FILE="${GITHUB_MCP_ENV_FILE:-$HOME/.config/github-mcp/env}"
IMAGE="${GITHUB_MCP_IMAGE:-ghcr.io/github/github-mcp-server}"
OPENARCONFIG="${OPENARCONFIG:-$HOME/.config/opencode/opencode.jsonc}"
PUBLISH_HOST="${GITHUB_MCP_PUBLISH_HOST:-127.0.0.1}"
PUBLISH_PORT="${GITHUB_MCP_PUBLISH_PORT:-8082}"
EXTRA_ARGS="${GITHUB_MCP_EXTRA_ARGS:-}"

if [ ! -f "$ENV_FILE" ]; then
    echo "error: token file not found: $ENV_FILE" >&2
    echo "create it with:" >&2
    echo "  printf 'GITHUB_PERSONAL_ACCESS_TOKEN=%s\\n' '<your-token>' > '$ENV_FILE'" >&2
    echo "  chmod 600 '$ENV_FILE'" >&2
    exit 1
fi

# ---------------------------------------------------------------------------
# 1. Ensure the Docker network exists.
# ---------------------------------------------------------------------------
docker network inspect "$NETWORK" >/dev/null 2>&1 || docker network create "$NETWORK"

# ---------------------------------------------------------------------------
# 2. Start (or restart) the github-mcp-server container.
#    PAT lives only here. Port 8082 is published to 127.0.0.1:8082 on the
#    host so OpenCode can reach it via host.docker.internal (same pattern as
#    the bitshares-mcp, stellar-mcp, and ethereum-mcp servers).
# ---------------------------------------------------------------------------
docker rm -f "$CONTAINER" >/dev/null 2>&1 || true

echo "starting github-mcp-server (publish ${PUBLISH_HOST}:${PUBLISH_PORT}->8082) ..."
docker run -d \
    --name "$CONTAINER" \
    --network "$NETWORK" \
    --publish "${PUBLISH_HOST}:${PUBLISH_PORT}:8082" \
    --restart unless-stopped \
    --env-file "$ENV_FILE" \
    -e GITHUB_TOOLSETS=repos \
    "$IMAGE" http --port 8082 ${EXTRA_ARGS}

echo "github-mcp is running on network '$NETWORK' at http://$CONTAINER:8082"
echo "published to host at http://${PUBLISH_HOST}:${PUBLISH_PORT}/mcp (127.0.0.1 only)."

# ---------------------------------------------------------------------------
# 3. Configure OpenCode: oauth=false (OpenCode 2.2.5 rejects oauth: true for
#    remote MCP servers), URL via host.docker.internal.
# ---------------------------------------------------------------------------
if [ -f "$OPENARCONFIG" ]; then
    echo "configuring OpenCode MCP server at $OPENARCONFIG ..."
    python3 - "$OPENARCONFIG" <<'PY'
import json, sys
path = sys.argv[1]
with open(path) as f:
    cfg = json.load(f)
servers = cfg.setdefault("mcp", {}).setdefault("servers", {})
github = servers.setdefault("github", {})
github["type"] = "remote"
github["url"] = "http://host.docker.internal:8082/mcp"
github["oauth"] = False
servers["github"] = github
cfg["mcp"]["servers"] = servers
with open(path, "w") as f:
    json.dump(cfg, f, indent=2)
    f.write("\n")
PY
    echo "github MCP server configured: oauth=false, url=http://host.docker.internal:8082/mcp"
else
    echo "warning: OpenCode config not found at $OPENARCONFIG"
fi

echo
echo "Restart OpenCode so it re-reads the config and reconnects to the github MCP server."
if [ -z "$EXTRA_ARGS" ]; then
    echo "Tip: if the server returns HTTP 401 (client auth required), restart with:"
    echo "  GITHUB_MCP_EXTRA_ARGS=\"--no-auth\" ./github-mcp-server.sh"
    echo "(only if your github-mcp-server image supports --no-auth)"
fi
