# Formal authority cross-check: design

Date: 2026-12-12
Status: approved by the build brief (choose the best approach and build to spec)
Owner: formal verification work package R18
Acceptance gate: AX-R18

## Intent

Make `formal/pq_authority/run.sh` a real cross-check. Two independent tools,
a Python breadth-first search and the TLA+ model checker TLC, must agree on
the number of distinct reachable authority states for every chain
configuration. The script must fail when either tool is missing and must
print the exact acceptance line:

```
Python and TLC state counts match for all configs
```

This closes audit findings FV-01, FV-02, and FV-03.

## Why this matters

The authority weight rule is the only place a bug silently authorizes a
spend on a live chain. A mixed-classical authority that looks safe can
still be spendable by a quantum adversary who forges every secp256k1 key.
The four-class classifier in `libraries/chain/pq_authority_classification.cpp`
decides which authorities count as migrated. A formal model lets us
enumerate the authority state space and show that the safe classes cannot
be satisfied by classical signatures alone.

## Goals

1. The TLA+ spec parses and TLC model-checks every configuration.
2. Python BFS and TLC report the same distinct-state count for every
   configuration.
3. `NoClassicalOnlySpend` is asserted in both tools.
4. `run.sh` exits non-zero when TLC is unavailable, when counts disagree,
   or when a configuration's expected class or count is wrong.
5. CI installs a pinned JDK and a pinned TLC jar, then runs `run.sh`.
6. `configs/` covers every authority class and every threshold boundary.

## Non-goals

- Modeling serialization, fees, database, or network behavior.
- Proving cryptographic hardness. The model assumes a quantum adversary can
  forge every classical signature and no PQ signature.
- Modeling zero-weight keys. Configs use positive weights, so key presence
  and positive total weight coincide. The C++ classifier treats a
  zero-weight key as present; that edge case is out of scope and noted in
  FIXME.
- Replacing the C++ classifier tests. The formal model is independent of
  the implementation it validates.

## Constraints

- The audit skill fixes the state shape:
  `(classical_weight, pq_weight, threshold, used_classical, used_pq)`.
- Transitions add one classical signature, one PQ signature, or one hybrid
  signature that adds both legs.
- TLC 1.8.0, JDK 21. No paid services.
- The workspace has no `java` on PATH. CI must install it. Local runs may
  set `JAVA_BIN` and `TLC_JAR`.

## Approaches considered

### A. Patch the existing files in place

Define `Min`, fix the `run.sh` invocation, keep the hardcoded `Init`, add a
few config files.

Trades off coverage for speed. The TLA spec stays single-config, Python
still counts signature slots that TLA does not track, so the counts cannot
match. Rejected.

### B. Parameterize both models and add a config matrix

Make the totals, threshold, and step size TLA constants. Remove Python's
signature-count bookkeeping so both enumerate the same reachable set.
Mirror the four-class classifier in Python. Cover every class and boundary
in `configs/`. `run.sh` checks Python against TLC and against an expected
count and class.

Keeps the two checkers independent. Adds one constant (`Step`) so the
original 60/60/100 configuration keeps its 121-state count. Chosen.

### C. Extract configs from the C++ implementation

Generate configurations from real authority records and compare against
`classify_authority` through a new C++ harness.

Highest fidelity, but it couples the independent model to the code it
validates and needs a new build target. Rejected for a skeleton.

## Model semantics

State:

- `classical_weight`: total classical weight in the authority (constant).
- `pq_weight`: total PQ weight in the authority (constant).
- `threshold`: weight needed to satisfy the authority (constant).
- `used_classical`: classical weight collected so far.
- `used_pq`: PQ weight collected so far.

Transitions:

- `AddClassicalSig`: if `used_classical < classical_weight`, set
  `used_classical = min(used_classical + Step, classical_weight)`.
- `AddPqSig`: symmetric for PQ.
- `AddHybridSig`: both legs advance together.

`Step` is a positive integer. A configuration with total weight `W` and
step `s` reaches the values `0, s, 2s, ..., W` with the final value capped
at `W`. The reachable set is the Cartesian product of the classical and PQ
value sets, so the distinct-state count is `values(C, s) * values(P, s)`.

`values(W, s) = floor(W / s) + 1 + (1 if W mod s else 0)`.

The original configuration (60, 60, 100, step 6) reaches 11 values per leg,
so it keeps its documented 121 states.

### Invariants

`NoClassicalOnlySpend` (from the audit skill):

```
(threshold > classical_weight and threshold > pq_weight)
  implies
(no reachable state has used_classical >= threshold and used_pq = 0)
  and
(no reachable state has used_pq >= threshold and used_classical = 0)
```

`QuantumSafe` (classical-forgery model):

```
classical_weight < threshold
  implies
(no reachable state has used_classical >= threshold and used_pq = 0)
```

`QuantumSafe` catches unsafe mixed authorities where the PQ leg alone can
reach the threshold. The skill invariant only fires when both legs are
below the threshold, so it would miss that case.

### Classification mirror

Python mirrors `classify_authority` for positive-weight authorities:

- both sides present and both `>= threshold`: `mixed`
- both sides present, both `< threshold`, total `>= threshold`: `and_hybrid`
- both sides present otherwise: `mixed`
- only PQ: `pq_only`
- only classical, or empty: `classical_only`

`and_hybrid` and `pq_only` are the classes Gate G2 counts as migrated.

## Configuration matrix

Each JSON file in `configs/` carries:

- `name`, `description`
- `classical_total`, `pq_total`, `threshold`, `step`
- `expected_class`
- `expected_states`
- `expected_quantum_safe`

Configurations cover:

1. classical only, classical weight alone satisfies the threshold
2. PQ only, PQ weight alone satisfies the threshold
3. mixed, both sides alone satisfy the threshold
4. mixed, classical side alone satisfies
5. mixed, PQ side alone satisfies (classical side is below threshold)
6. and-hybrid, original 60/60/100 configuration
7. and-hybrid at the exact boundary (`C + P = T`)
8. and-hybrid with a single key per side
9. impossible authority (`C + P < T`), classified mixed
10. equality case (`C = P = T`)
11. empty authority
12. PQ only, unsatisfiable
13. and-hybrid with unequal weights and a step that divides neither total

This covers each class and each boundary at `C = T`, `P = T`, and
`C + P = T`.

## run.sh contract

1. Locate a Java runtime. Use `JAVA_BIN` when set, else `java` on `PATH`.
2. Locate TLC. Use `TLC_JAR` or `TLA2TOOLS_JAR` when set, else
   `formal/pq_authority/vendor/tla2tools.jar`, else
   `/usr/share/java/tla2tools.jar`, else `tlc` on `PATH`.
3. If Java or TLC is missing, print install instructions and exit 1.
4. For each config:
   - run `python3 model.py --config <file>`;
   - write a TLA config file from the JSON;
   - run TLC with `-deadlock -cleanup -workers 1` and a temporary metadir;
   - parse `N distinct states found`;
   - compare Python, TLC, and expected counts, plus class and quantum
     safety.
5. On any mismatch, print the config name and values and exit 1.
6. On full success, print `Python and TLC state counts match for all configs`.

## CI

Add a `formal-verification` job to `.github/workflows/ci.yml`:

- `actions/setup-java@v4`, Temurin 21.
- Download TLC 1.8.0 from the tlaplus GitHub release, verify its SHA-256,
  export `TLC_JAR`.
- Run `./formal/pq_authority/run.sh`.

Pinned jar SHA-256:
`60f4f0a3d591b159868005c3a00c76859b4cd709a8a7817a414b6e9380f0875f`.

## Acceptance

AX-R18 passes when `./formal/pq_authority/run.sh` exits 0 and prints the
acceptance line, and the CI job runs on every push and pull request.
