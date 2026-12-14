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
    libboost-coroutine-dev \
    libzstd1 \            # zstd runtime lib
    libkrb5-3 \           # Kerberos 5
    libgssapi-krb5-2 \    # GSS-API Kerberos 5
    libcom_err2 \         # Common error description library
    libkeyutils1 \        # Linux Key Management Utilities
```

## Local toolchain (installed without root)

Since no root/sudo access, build tools were installed by downloading `.deb`
packages and extracting with `dpkg-deb -x` to `/workspace/../local/`:

| Package | Version | Installed to |
|---------|---------|-------------|
| gcc-14 | 14.2.0-19 | /home/oracle/local/usr/bin/gcc |
| g++-14 | 14.2.0-19 | /home/oracle/local/usr/bin/g++ |
| cmake | 4.5.1 | /home/oracle/local/usr/bin/cmake (via uv pip) |
| make | 4.4.1-2 | /home/oracle/local/usr/bin/make |
| binutils | 2.44-3 | /home/oracle/local/usr/bin/as, ld |
| Boost 1.83 | 1.83.0-4.2 | /home/oracle/local/usr/include/boost, libboost_*.so |
| OpenSSL 3.5 | 3.5.9-1~deb13u1 | /home/oracle/local/usr/lib/x86_64-linux-gnu/ |
| libzstd | 1.5.7+dfsg-1+deb13u1 | /home/oracle/local/usr/lib/x86_64-linux-gnu/ |
| libkrb5-3 | 1.21.3-5+deb13u2 | /home/oracle/local/usr/lib/x86_64-linux-gnu/ |
| libgssapi-krb5-2 | 1.21.3-5+deb13u2 | /home/oracle/local/usr/lib/x86_64-linux-gnu/ |
| libcom_err2 | 1.21.3-5+deb13u2 | /home/oracle/local/usr/lib/x86_64-linux-gnu/ |
| libkeyutils1 | 1.6.3-6 | /home/oracle/local/usr/lib/x86_64-linux-gnu/ |
| autoconf | 2.72-3.1 | /home/oracle/local/usr/bin/autoreconf |
| automake | 1:1.17-4 | /home/oracle/local/usr/bin/aclocal, automake |
| libtool | 2.5.4-4 | /home/oracle/local/usr/bin/libtool |
| m4 | 1.4.19-8 | /home/oracle/local/usr/bin/m4 |

Link local libraries into expected paths:
```
# symlinks created in /home/oracle/local/usr/bin:
ln -sf x86_64-linux-gnu-g++-14 g++
ln -sf x86_64-linux-gnu-gcc-14 gcc
ln -sf x86_64-linux-gnu-g++-14 c++
ln -sf x86_64-linux-gnu-gcc-14 cc

# libzstd, libkrb5, libgssapi_krb5, libcom_err, libkeyutils symlinks:
ln -sf libzstd.so.1 libzstd.so
ln -sf libkrb5.so.3 libkrb5.so
ln -sf libgssapi_krb5.so.2 libgssapi_krb5.so
ln -sf libcom_err.so.2 libcom_err.so
ln -sf libkeyutils.so.1 libkeyutils.so

# Copy libcom_err.so.2 from system (not in libkeyutils1 deb):
cp /usr/lib/x86_64-linux-gnu/libcom_err.so.2 /home/oracle/local/usr/lib/x86_64-linux-gnu/
```

## OpenSSL version requirement

The spec requires **OpenSSL 3.5** (native ML-KEM/ML-DSA with hybrid PQ key
exchange as TLS default). This environment has `libssl3t64 3.5.9-1~deb13u1`
and `libssl-dev 3.5.9-1~deb13u1` — matches.

## AWS-LC backend

AWS-LC (FIPS-aligned backend) is **not** installed as an apt package in this
environment. When `FC_PQ_IMPL=aws-lc` is selected, AWS-LC must be built from
source or fetched via a PPA. The CI matrix (`fc_pq_impl: [openssl, aws-lc,
liboqs]`) handles this per-backend.

## liboqs backend

`liboqs-dev` is installed via apt above. liboqs is agility/interop testing
only — never shipped as a production validation claim (spec §8.3).

## Python packages

| Package | Version | Purpose |
|---------|---------|---------|
| pypdf | 7.3.0 | PDF → MD conversion (spec conversion, already done) |
| graphenelib | >=1.5.0,<2.0.0 | Required by python-bitshares (ships graphenebase/graphenecommon). Not on PyPI — install from local wheel or private index. Required to run python-bitshares test suite. |

Installed via:
```
pip3 install pypdf
```
(or `uv pip install pypdf` in this environment)

graphenelib (not on PyPI):
```
pip install --no-index /path/to/graphenelib.whl
```
or from a private PyPI mirror. Required for `pytest` in repos/python-bitshares.

## Workspace structure (create if missing)

```
tooling/          # wrappers, auditors, repair tools (never inline scripts)
build/            # evidence, artifacts, audit rounds (gitignored)
build/fixtures/   # interop golden vectors shared across core/JS/Python
scripts/          # companion economics script (pqc_economics.py, Appendix D)
docs/             # BSIP drafts 137-144, deviation notes, migration guide
```

## Files in this workspace (baseline commit HEAD)

- `AGENTS.md` — culture, vision, mission, objectives, urgency constraints
- `BitShares_PQC_Build_Specification.md` — converted spec (BTS-PQ-1 Rev 1.0)
- `BitShares_PQC_Build_Specification.pdf` — original specification
- `TODO.md` — running todo list
- `FIXME.md` — deferred/out-of-scope/frontier tasks (build blocker documented)
- `REQUIREMENTS.md` — this file
- `docs/pre-implementation-formalization.md` — 90-day readiness plan
- `docs/wp-c1-implementation-plan.md` — WP-C1 implementation plan
- `docs/wp-x3-interop-matrix-design.md` — WP-X3 interop matrix design
- `docs/wp-x3-drift-response-procedure.md` — drift response procedure
- `docs/wp-x4-testnet-rehearsal-plan.md` — WP-X4 testnet rehearsal plan
- `docs/wp-x4-witness-drill-procedure.md` — witness drill procedure
- `docs/wp-x4-sunset-guard-drill.md` — emergency sunset guard drill
- `docs/wp-x4-exchange-sandbox.md` — exchange sandbox procedure
- `docs/BSIP-137-variant-types.md` — BSIP-137 draft
- `docs/BSIP-138-pq-key-derivation.md` — BSIP-138 draft
- `docs/BSIP-139-pq-memo-format.md` — BSIP-139 draft
- `docs/BSIP-140-pq-key-registry.md` — BSIP-140 draft
- `docs/BSIP-141-confidential-ops-deprecation.md` — BSIP-141 draft
- `docs/BSIP-142-fee-schedule.md` — BSIP-142 draft
- `docs/BSIP-143-htlc-balance-claim.md` — BSIP-143 draft
- `docs/BSIP-144-legacy-sunset.md` — BSIP-144 draft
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
export PATH=/home/oracle/local/usr/bin:$PATH
export LD_LIBRARY_PATH=/home/oracle/local/usr/lib/x86_64-linux-gnu:/home/oracle/local/usr/lib:$LD_LIBRARY_PATH
cmake -D CMAKE_BUILD_TYPE=Release \
      -D CMAKE_C_COMPILER=/home/oracle/local/usr/bin/gcc \
      -D CMAKE_CXX_COMPILER=/home/oracle/local/usr/bin/g++ \
      -D CMAKE_C_FLAGS="--sysroot=/home/oracle/local -I/home/oracle/local/usr/include" \
      -D CMAKE_CXX_FLAGS="--sysroot=/home/oracle/local -I/home/oracle/local/usr/include" \
      -D CMAKE_EXE_LINKER_FLAGS="-L/home/oracle/local/usr/lib/x86_64-linux-gnu -L/usr/lib/x86_64-linux-gnu -L/lib/x86_64-linux-gnu -lssl -lcrypto -lzstd -lkrb5 -lgssapi_krb5 -lcom_err -lkeyutils" \
      -DMANUAL_SUBMODULES=1 \
      -DFC_PQ_IMPL=openssl \
      -DCMAKE_PREFIX_PATH=/home/oracle/local/usr \
      -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
      -DBoost_NO_BOOST_CMAKE=ON \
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
- Build blocker: `--sysroot=/home/oracle/local` is required for compilation
  (finds `bits/wordsize.h`, `libc_nonshared.a`) but remaps linker search paths,
  causing `libzstd.a` to not be found during linking. Workaround: use
  `-L/home/oracle/local/usr/lib/x86_64-linux-gnu -L/usr/lib/x86_64-linux-gnu
  -L/lib/x86_64-linux-gnu -lssl -lcrypto -lzstd -lkrb5 -lgssapi_krb5
  -lcom_err -lkeyutils` in linker flags. Alternatively, obtain root/sudo to
  install `build-essential` system-wide.

## CMake configure flags (FIXME-ses-20261206-221002)

CMake 4.5.1 is newer than the project expects. The custom FindBoost config in
`libraries/fc/CMakeModules/Boost` conflicts with Boost 1.83's CMake packages,
and CMake < 3.10 compatibility was removed from CMake 4.5. Configure requires:

```
-DBoost_NO_BOOST_CMAKE=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.5
```

Without these flags, `cmake ..` fails with Boost-related errors. These flags
are already reflected in the verification command in WP-C0 step 6 above.
## Release signing (WP-C7)

The dual LMS + ML-DSA-87 pipeline needs a PKCS#11 token, OpenSSL 3.5, and
two pinned Python packages.

| Item | Version | Purpose |
|------|---------|---------|
| OpenSSL | 3.5.0 or newer | ML-DSA-87 key generation and signing |
| SoftHSM 2 | 2.6.1 | PKCS#11 token holding the AES-256-GCM vault key |
| pyhsslms | 2.0.1 | LMS/HSS implementation (RFC 8554, SP 800-208) |
| python-pkcs11 | 0.10.1 | PKCS#11 bindings used by the vault |

Install the Python packages with hashes:

```
python3 -m pip install --require-hashes -r tooling/requirements-release-signing.txt
```

On a host without root, extract the Debian packages locally:

```
apt-get download softhsm2 libsofthsm2
mkdir -p /opt/softhsm
dpkg-deb -x softhsm2_*.deb /opt/softhsm
dpkg-deb -x libsofthsm2_*.deb /opt/softhsm
export BTS_SOFTHSM2_UTIL=/opt/softhsm/usr/bin/softhsm2-util
export BTS_PKCS11_MODULE=/opt/softhsm/usr/lib/softhsm/libsofthsm2.so
```

SoftHSM reads the token directory from `SOFTHSM2_CONF`. The release signer
uses the system configuration in production. The test suite creates a
temporary configuration for each process.

The upgrade rule is: a new pyhsslms or python-pkcs11 version lands only
after the full release signing test suite passes on a fresh token and the
wheel hash is reviewed.
