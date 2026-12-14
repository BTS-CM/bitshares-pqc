#!/usr/bin/env python3
"""POST helper for the local open-websearch daemon (/search endpoint).

webfetch is GET-only, but open-websearch /search is a POST endpoint.
This small urllib helper bridges the gap so OpenCode's webfetch tool
(which supports POST with a JSON body) can call a local search daemon
when the native websearch tool is blocked by backend quota (HTTP 402).

Usage:
    python3 tooling/websearch.py "query string" [limit] [engine]

Examples:
    python3 tooling/websearch.py "BitShares ML-DSA-87 signature format" 5 duckduckgo
    python3 tooling/websearch.py "eslint prettier switch case indent conflict" 3 bing
"""

import json
import sys
import urllib.request
import urllib.error

DAEMON = "http://127.0.0.1:3000/search"


def search(query, limit=5, engine="duckduckgo"):
    """Query the local open-websearch daemon and return structured results."""
    body = json.dumps(
        {"query": query, "limit": limit, "engines": [engine]}
    ).encode()
    req = urllib.request.Request(
        DAEMON, data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.URLError as exc:
        return {"error": str(exc), "results": []}
    except json.JSONDecodeError as exc:
        return {"error": f"invalid JSON: {exc}", "results": []}

    if data.get("error"):
        return {"error": data["error"], "results": []}
    d = data.get("data", {})
    return {"results": d.get("results", []), "total": d.get("totalResults", 0)}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 websearch.py <query> [limit] [engine]", file=sys.stderr)
        sys.exit(1)
    query = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    engine = sys.argv[3] if len(sys.argv) > 3 else "duckduckgo"
    print(json.dumps(search(query, limit=limit, engine=engine), indent=2))
