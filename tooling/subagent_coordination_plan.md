# Subagent Coordination Plan — BTS-PQ-1 TODO Automation

## Principle
- Subagents = read-only auditors: investigate, run tests, collect JSON evidence. Never edit code, never commit.
- Main agent (me) = dispatcher: writes code, runs builds, commits.
- Conflict groups from tooling/todo_conflict_classification.md are the partitioning unit.
- Core groups (A–H) are serialized per conflict group (one build at a time). Independent groups (JS, Python, workspace) run in parallel.

## Phase 1 — Investigation (subagents, parallel)
Spawn one subagent per conflict group. Each returns JSON:
  - group_id, files_involved, exact_line_numbers, current_state, blockers, difficulty, recommended_first_item

Groups:
  A. Build unblocker (R0-CM-01, R0-BF-01, R0-CM-03)
  B. Authority serialization (R2-LC-01/02/04, R3-API-01/02)
  C. Hardfork safety (R2-HF-01/02/03, Qwen C1/C2/C10)
  D. P2P transport (R4-PT-01..05, GLM F17, Qwen I14)
  E. Consensus (Deepseek CORE-01..09, Arena R3-*)
  F. API surface (R3-API-05/08)
  G. Wallet V2 (GLM F9, R4-PM-02/05/07, R4-W2-01/02)
  H. PQ memo (R4-PM-01/03)
  I. Independent (JS, Python, formal, docs, R7-PR-*)

## Phase 2 — Implementation (main agent, sequential per core group)
Process conflict groups in dependency order: A → B → C → D → E → F → G → H.
Within each group, implement items one at a time: write failing test → implement → run affected tests → report.

Independent groups (I) proceed in parallel with core.

## Phase 3 — Verification (subagents, parallel)
Subagents run full test suites per group, compare against baseline git rev-parse HEAD, produce JSON evidence with auditor_model.

## Phase 4 — Commit (main agent only)
Conventional commit per item with Co-authored-by trailer. Mark [x] in TODO.md.

## Automation script
tooling/subagent_dispatch.py — spawns subagents, collects JSON, writes to build/audit-round-N/.