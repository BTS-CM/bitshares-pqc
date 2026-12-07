# WP-J4 (js/pq4-ws-tls and pqc-ui-kit) design — bitshares-js

## Intent and why
WP-J4 adds transport-security and UI-kit pieces: (1) a ws-tls layer that defines the RFC 10024 PQ/T hybrid TLS 1.3 groups, enforces TLS 1.3, and negotiates/exposes PQ node features on the WebSocket connection; (2) headless `@bitshares/pqc-ui-kit` component source (key-type badges, migration wizard flow, PQ memo composer, fee estimator, sunset countdown) for the future UI rebuild. Mirrors the spec's WP-J4 (js/pq4-ws-tls and pqc-ui-kit, P1, weeks 6-8).

## Constraints shaping the approach
- `bitsharesjs-ws` (6.0.2) is a **dependency**, not a checked-out repo in `repos/`. It is not a separate git repo in this workspace, so per the "no branch mixes repos" rule the ws-tls work must live in `bitshares-js` as a wrapper layer around `bitsharesjs-ws` (ChainWebSocket / Apis / Manager), not as a fork of bitsharesjs-ws itself.
- `react` / `preact` are **not dependencies** of `bitshares-js` (it is a pure JS library, not a React app). `@bitshares/pqc-ui-kit` is described as a separately published package. The sensible in-repo deliverable is the **headless component source** (pure JS, framework-agnostic) plus component tests rendering against fixture API responses; React/Preact porting happens when the package is published separately.
- RFC 10024 groups: X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024. TLS 1.3 only; non-PQ groups disabled.
- Single developer, sequential commits, one commit per checklist item.

## Approaches considered

**Approach A (recommended): All of WP-J4 inside bitshares-js.**
- `lib/ws-tls.js`: RFC 10024 group constants, TLS 1.3 minVersion config, a `PqWs` wrapper around `bitsharesjs-ws` ChainWebSocket/Apis that negotiates and exposes the negotiated TLS group and node PQ features, with a `requirePQ` mode that rejects connections without PQ.
- `lib/pqc-ui-kit/`: headless pure-JS component source (key-type badges, migration wizard flow, PQ memo composer, fee estimator, sunset countdown), documented as the source for the separately-published `@bitshares/pqc-ui-kit` React/Preact package.
- Tests: ws-tls KATs + PQ negotiation test; ui-kit component render tests against fixture API responses.
- Fits: single repo (no branch-mixes-repos), no new React dep, AX-J4 testable (ui-kit renders vs fixtures; ws connects to an RFC 10024 endpoint config).

**Approach B: Fork bitsharesjs-ws as a separate repo (rejected).**
- bitsharesjs-ws is not checked out in `repos/`; checking it out would create a second owner repo, violating "no branch mixes repos" / single-developer sequential flow.

**Approach C: Only pqc-ui-kit, defer ws-tls (rejected).**
- Leaves half of WP-J4 (the TLS 1.3 / RFC 10024 transport piece) undone; AX-J4's "ws library connects to an RFC 10024 endpoint" would be uncovered.

## Chosen approach: A
One sensible way exists given the repo layout. Approaches B and C don't fit the constraints.

## Parts left to the builder
- Exact test fixture values for the ws-tls PQ negotiation (derive at implement time, freeze as fixtures).
- pqc-ui-kit component prop shapes (keep minimal, framework-agnostic).

## Acceptance (AX-J4)
- ui-kit components render against fixture API responses
- ws library connects to an RFC 10024 endpoint config (requirePQ mode rejects non-PQ)
