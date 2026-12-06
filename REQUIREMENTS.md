# Build Environment Requirements — BTS-PQ-1 Workspace

This document tracks everything required to rebuild this workspace from scratch
if the Docker image crashes or the environment is lost. It is the authoritative
record for WP-C0 step 6 (link OpenSSL 3.5 and AWS-LC in CI matrix builds) and
step 7 (build docs / Gitian descriptors).

## Host environment (this session)

| Item | Value |
|------|-------|
| OS | Debian GNU/Linux 13 (trixie) |
| Kernel | Linux |
| Architecture | amd64 |
| Python | 3.12.16 |
| pip | uv (uv pip) |
| Git | 2.47.3 |

## System packages to install (apt)

These are required to build bitshares-core from source on Ubuntu 24.04
(mirrored here on Debian trixie):

```
apt-get update
apt-get install -y \
    build-essential \
    cmake \
    g++ \
    gcc \
    make \
    git \
    ccache \
    autoconf \
    automake \
    libtool \
    doxygen \
    ca-certificates \
    libssl-dev \          # OpenSSL 3.5 dev headers (default PQ backend)
    liboqs-dev \          # liboqs (agility/interop backend)
    libcurl4-openssl-dev \
    libbz2-dev \
    libzstd-dev \
    liblzma-dev \
    libz-dev \
    libncurses-dev \
    libboost-thread-dev \
    libboost-iostreams-dev \
    libboost-date-time-dev \
    libboost-system-dev \
    libboost-filesystem-dev \
    libboost-program-options-dev \
    libboost-chrono-dev \
    libboost-test-dev \
    libboost-context-dev \
    libboost-regex-dev \
    libboost-coroutine-dev
```

### OpenSSL version requirement

The spec requires **OpenSSL 3.5** (native ML-KEM/ML-DSA with hybrid PQ key
exchange as TLS default). This environment has `libssl3t64 3.5.9-1~deb13u1`
and `libssl-dev 3.5.9-1~deb13u1` — matches.

### AWS-LC backend

AWS-LC (FIPS-aligned backend) is **not** installed as an apt package in this
environment. When `FC_PQ_IMPL=aws-lc` is selected, AWS-LC must be built from
source or fetched via a PPA. The CI matrix (`fc_pq_impl: [openssl, aws-lc,
liboqs]`) handles this per-backend.

### liboqs backend

`liboqs-dev` is installed via apt above. liboqs is agility/interop testing
only — never shipped as a production validation claim (spec §8.3).

## Python packages

| Package | Version | Purpose |
|---------|---------|---------|
| pypdf | 7.3.0 | PDF → MD conversion (spec conversion, already done) |

Installed via:
```
pip3 install pypdf
```
(or `uv pip install pypdf` in this environment)

## Workspace structure (create if missing)

```
tooling/          # wrappers, auditors, repair tools (never inline scripts)
build/            # evidence, artifacts, audit rounds (gitignored)
build/fixtures/   # interop golden vectors shared across core/JS/Python
scripts/          # companion economics script (pqc_economics.py, Appendix D)
docs/             # BSIP drafts 137-144, deviation notes, migration guide
```

## Files in this workspace (baseline commit e8ea31e)

- `AGENTS.md` — culture, vision, mission, objectives, urgency constraints
- `BitShares_PQC_Build_Specification.md` — converted spec (BTS-PQ-1 Rev 1.0)
- `BitShares_PQC_Build_Specification.pdf` — original specification
- `TODO.md` — running todo list (WP-C0 in progress)
- `docs/pre-implementation-formalization.md` — 90-day readiness plan
- `scripts/pqc_economics.py` — Appendix D economics script
- `tooling/generate_cbom.py` — WP-X1 CBOM generator (CycloneDX 1.4)
- `skills/` — 50 skills (38 retained, 12 new PQC, 2 edited)
- `repos/` — upstream acquired copies (gitignored, independent repos)

## Acquired upstream repositories (read-only reference)

| Repo | Path | Submodules |
|------|------|------------|
| bitshares-core | `repos/bitshares-core` | `libraries/fc` (bitshares-fc), `docs` (wiki) |
| bitshares-js | `repos/bitshares-js` | none |
| python-bitshares | `repos/python-bitshares` | none |

## Verification command (WP-C0 AX-0 prerequisite)

From `repos/bitshares-core`:

```bash
mkdir -p _build && pushd _build
cmake -D CMAKE_BUILD_TYPE=Release \
      -DFC_PQ_IMPL=openssl \
      ..
make -j$(nproc) witness_node cli_wallet
```

The build must succeed with OpenSSL 3.5 before WP-C0 step 6 (AWS-LC linking)
can be verified.

## Notes

- `build/` is gitignored (evidence/artifacts per AGENTS.md).
- `repos/` is gitignored (upstream copies are independent git repos).
- No inline scripts: any useful script lives in `tooling/` with a descriptive
  name (AGENTS.md culture rule).
- Commit at least once per TODO line item (AGENTS.md culture rule).
