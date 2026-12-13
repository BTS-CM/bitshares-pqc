# Formal authority cross-check: implementation plan

Date: 2026-12-12
Spec: `docs/superpowers/specs/2026-12-12-formal-authority-crosscheck-design.md`
Acceptance gate: AX-R18
Findings closed: FV-01, FV-02, FV-03

## Current state

- `PQAuthority.tla` fails to parse: `Min` is undefined.
- `PQAuthority.tla` hardcodes one configuration in `Init`.
- Python tracks signature-count slots that TLA does not, and uses
  `total // 10` increments while TLA uses 20, so counts cannot match.
- `run.sh` passes `PQAuthority.tla` where TLC expects a `.cfg` file, does
  not parse state counts, and only warns when TLC is missing.
- `configs/` holds one file with a stale `expected_states`.

The failing test is `./formal/pq_authority/run.sh`. It must end with the
acceptance line and exit 0.

## Task 1: Configuration matrix

Write 13 JSON files in `formal/pq_authority/configs/`. Each file carries
the totals, threshold, step, expected class, expected state count, and
expected quantum safety. Remove `max_classical_sigs`, `max_pq_sigs`, and
`expected_invariant` from the old schema.

Verification: `python3 -c` loads every file and checks the fields exist.

## Task 2: TLA+ spec

Rewrite `PQAuthority.tla`:

- `EXTENDS Naturals, TLC`.
- `CONSTANTS ClassicalTotal, PqTotal, Threshold, Step`.
- Define `Min(a, b)`.
- Keep the five-variable state tuple. Initialize the three constant
  variables from the `CONSTANTS`.
- Three transitions with the `min(used + Step, total)` recurrence.
- `NoClassicalOnlySpend` and `QuantumSafe` invariants.
- `Inv == NoClassicalOnlySpend /\ QuantumSafe`.

Verification: TLC runs one hand-written config and reports 121 distinct
states for 60/60/100/step 6.

## Task 3: Python BFS model

Rewrite `model.py`:

- `reachable_states(classical_total, pq_total, step)` returns the set of
  `(used_classical, used_pq)` pairs.
- Same recurrence as TLA.
- `classification(...)` mirrors the C++ four-class classifier.
- `no_classical_only_spend(...)` and `quantum_safe(...)` evaluate the
  invariants over the reachable set.
- `--config <file>` prints one JSON object with name, states, class,
  quantum safety, and invariant result.
- `--all` runs every config and prints one JSON line per config.
- Default behavior with no arguments runs the original 60/60/100 config
  and prints human-readable output.

Verification: `python3 model.py --all` reports 121 states for the
60/60/100 config and the expected class for every file.

## Task 4: run.sh

Rewrite `run.sh`:

- Resolve `JAVA_BIN` then `java`.
- Resolve `TLC_JAR`, `TLA2TOOLS_JAR`, the vendor path, the system path,
  then `tlc`.
- Exit 1 with install instructions when either is missing.
- Loop over `configs/*.json`, run Python, generate a TLA `.cfg` in a
  temporary directory, run TLC, parse the distinct-state count.
- Compare Python, TLC, and expected counts. Compare class and quantum
  safety against the file.
- Exit 1 on any mismatch.
- Print `Python and TLC state counts match for all configs` on success.

Verification: run with `JAVA_BIN` and `TLC_JAR` pointing at the local JDK
21 and TLC 1.8.0. Expect exit 0 and the acceptance line.

## Task 5: CI install

Add a `formal-verification` job to `.github/workflows/ci.yml`:

- `actions/setup-java@v4` with Temurin 21.
- Download TLC 1.8.0, verify SHA-256
  `60f4f0a3d591b159868005c3a00c76859b4cd709a8a7817a414b6e9380f0875f`,
  export `TLC_JAR`.
- Run `./formal/pq_authority/run.sh`.

Verification: `python3 -c "import yaml"` parse check, or a YAML lint. Read
the job back to confirm the path and env.

## Task 6: Audit

Run the `formal-verification-audit` checklist:

- Python BFS exists and counts states.
- TLA spec exists and TLC checks it.
- run.sh cross-checks and fails on mismatch.
- NoClassicalOnlySpend asserted in both.
- Configs cover every class and boundary.
- run.sh is in CI.

Write the JSON evidence to `build/audit-round-formal/formal-verification-audit.json`
with `auditor_model` set to the executing model string.

## Task 7: Close TODO items, commit

- Mark FV-01, FV-02, FV-03 `[x]` in `TODO.md`.
- Add a FIXME entry for the zero-weight-key edge case.
- Commit spec, plan, model, configs, script, and CI in one
  conventional-commit change.

## Risks

- TLC state counts can differ if the metadir retains old states. Use a
  fresh `mktemp -d` per run and `-cleanup`.
- TLC needs `INIT` and `NEXT` in the config, not only `INVARIANT`.
- A step that does not divide the total caps at the total, producing one
  extra value. Both models implement the same cap; expected counts in the
  config files account for it.
