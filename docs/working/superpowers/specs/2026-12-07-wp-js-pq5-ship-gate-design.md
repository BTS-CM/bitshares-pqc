# WP-J5 (js/release/3.x-PQ) design — bitshares-js 3.x-PQ ship gate

## Intent and why
WP-J5 is the ship gate for the PQ-capable bitshares-js release. It bundles all WP-J0..J4 work into a semver-major 3.x-PQ release: version bump, semver-major changelog, migration guide for exchanges/custodians/UI rebuilds, provenance attestations (already configured in WP-J0), a release-readiness gate checklist, and the independent audit gate (Section 7.3). AX-J5: independent audit findings resolved or formally accepted; interop matrix green.

## Constraints
- Current package version is 6.0.3 (legacy line). The PQ fork releases as **3.0.0** per the spec ("v3.0.0 major").
- `publishConfig.provenance: true` already configured (WP-J0 step 4).
- `docs/` in bitshares-js is generated esdoc output; a migration guide should be a root-level markdown file (e.g. `MIGRATION.md`).
- CHANGELOG.md exists but is stale (v0.4.0 era); needs a semver-major 3.0.0 section covering WP-J0..J4.
- Shared interop fixtures (build/fixtures/) are schema placeholders; real golden vectors depend on WP-C1 primitives (blocked). Interop matrix "green" is therefore qualified: verified where fixtures are non-placeholder and via live JS<->Python determinism checks (brainkey, memo format) that run now.
- Zero funding: the "independent audit" is the internal pqc-js-sdk-audit skill (read-only auditor, returns JSON findings with auditor_model, AGENTS.md §11). A Cure53/NCC/Trail of Bits class external audit is a formal release gate for public publishing but is not fundable here; the internal gate stands in and is documented.

## One sensible way
WP-J5 is release prep, not net-new crypto/feature code:
1. Bump package.json to 3.0.0 (semver-major, PQ line).
2. Rewrite CHANGELOG.md: add `## v3.0.0-PQ` major section summarizing WP-J0..J4; keep historical entries.
3. Add `MIGRATION.md`: legacy 6.x -> 3.x-PQ migration guide for exchanges, custodians, and the UI rebuild (brainkey, PQ memo, wallet v2, registry, ws-tls, variant types).
4. Add `RELEASE.md`: the ship-gate checklist (AX-J5) — all WP merged, audit findings resolved/accepted, provenance on, interop matrix green (qualified).
5. Dispatch the pqc-js-sdk-audit auditor (read-only) over the full JS PQ path; record findings JSON in the workspace audit round; resolve Critical/Important findings.
6. Cross-check JS<->Python determinism live (brainkey derivation, PQ memo layout) as the interop-matrix evidence available now.

## Parts left to the builder
- Exact CHANGELOG wording (derive from WP-J0..J4 commit history).
- MIGRATION.md structure and depth (mirror python-bitshares migration guide where useful).
- Audit round directory / JSON shape (follow build/audit-round-N conventions).

## Acceptance (AX-J5)
- All WP-J0..J4 merged in bitshares-js (verified).
- Audit findings resolved or formally accepted (auditor JSON recorded).
- Provenance attestations configured (verified).
- Interop matrix evidence available (JS<->Python determinism check).
