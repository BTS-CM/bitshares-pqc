# PQ authority formal model

This directory holds the authority-satisfaction model for acceptance gate
AX-R18. Two independent checkers enumerate the same state space:

- `model.py` is a Python breadth-first search.
- `PQAuthority.tla` is a TLA+ specification checked by TLC.

`run.sh` runs both over every file in `configs/` and fails when the
distinct-state counts disagree, when a configuration does not match its
declared class or count, or when TLC is missing.

## Install TLC

The CI job installs Temurin 21 and pins the TLC 1.8.0 jar by SHA-256.
For a local run:

```bash
sudo apt-get install -y default-jre
mkdir -p formal/pq_authority/vendor
curl -fsSL -o formal/pq_authority/vendor/tla2tools.jar \
  https://github.com/tlaplus/tlaplus/releases/download/v1.8.0/tla2tools.jar
```

You can also point the script at existing tools:

```bash
JAVA_BIN=/path/to/java TLC_JAR=/path/to/tla2tools.jar \
  ./formal/pq_authority/run.sh
```

## Run

```bash
./formal/pq_authority/run.sh
```

A passing run ends with:

```
Python and TLC state counts match for all configs
```

## Model

State: `(classical_weight, pq_weight, threshold, used_classical, used_pq)`.

A classical signature advances `used_classical` by `Step`, capped at
`classical_weight`. A PQ signature does the same for `used_pq`. A hybrid
signature advances both legs. The authority is satisfied when
`used_classical + used_pq >= threshold`.

A configuration with total `W` and step `s` reaches `0, s, 2s, ..., W`.
The reachable set is the Cartesian product of the two legs, so the count
is `values(C, s) * values(P, s)`.

## Configs

Each JSON file declares the totals, threshold, step, expected class,
expected state count, and expected quantum safety. The matrix covers
`classical_only`, `pq_only`, `mixed`, and `and_hybrid`, plus the
boundaries at `C = T`, `P = T`, and `C + P = T`.

## Invariants

- `NoClassicalOnlySpend`: when both legs are below the threshold, no
  single-leg set satisfies the authority.
- `QuantumSafe`: a classical-forging adversary that controls no PQ key
  cannot satisfy an authority whose classical total is below the
  threshold.
- `Classification`: the mirrored classifier output matches the class
  recorded in the config.
