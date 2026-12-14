# Plan: Python PQ Status Methods Local Computation

**Spec:** docs/working/specs/r8ad229-python-status-methods-local-computation-spec.md  
**Depends on:** None (standalone Python module)  
**Status:** Draft  

## Task Index

| Task | Outcome | Depends on |
|------|---------|------------|
| T-1 | Investigate JS pq-status.js semantics and Python bitsharesnoderpc.py current state | none |
| T-2 | Create repos/python-bitshares/bitsharesbase/pq/status.py with pure parsing functions | T-1 |
| T-3 | Update bitsharesapi/bitsharesnoderpc.py status methods to compute locally | T-2 |
| T-4 | Write unit tests for all parsing functions | T-2 |
| T-5 | Run tests and verify all pass | T-4 |
| T-6 | Commit all changes | T-5 |

## Task Details

### T-1: Investigation (already done)
- Read JS pq-status.js — 5 pure functions: readPqParameters, migrationClass, computeSchemeStatus, computeProtectionStatus, parseAnchorStatus
- Read Python bitsharesnoderpc.py — 4 methods are thin RPC forwards
- Read JS ChainStore.js — shows how status methods are called from ChainStore

### T-2: Create pq-status.py
Create `repos/python-bitshares/bitsharesbase/pq/status.py` with:
- `read_pq_parameters(chain_parameters)` — extracts 5 PQ fields from extensions
- `migration_class(chain_parameters)` — "classical-only" or "and-hybrid"
- `compute_scheme_status(chain_parameters)` — per-scheme enablement dict
- `compute_protection_status(chain_parameters, account)` — per-account status dict
- `parse_anchor_status(block_header, block_num)` — state anchor status dict
- Constants: HARDFORK_BTS_PQ_1_TIME, PQ_SCHEMES list

Handle `pq_gated` wrapper: `{"value": ...}` or direct value. Handle `extensions` as `{"value": {...}}` or `{...}` directly.

### T-3: Update bitsharesnoderpc.py
Update `get_protection_status`, `get_scheme_status`, `get_anchor_status` to:
1. Fetch `get_global_properties` and extract chain_parameters.extensions
2. Compute locally using status.py functions
3. Fall back to RPC only if local data unavailable (backward compatibility)

### T-4: Unit tests
Create `tests/test_pq_status.py` with tests for:
- read_pq_parameters with various extension formats
- migration_class before/after activation
- compute_scheme_status with various bit masks
- compute_protection_status with/without protected profile
- parse_anchor_status with bare hex, {value: ...}, Uint8Array, absent anchor

### T-5: Run tests
Run `PYTHONPATH=. python3 -m pytest tests/test_pq_status.py -q`

### T-6: Commit
Commit pq-status.py, updated bitsharesnoderpc.py, new test file

## Evidence Rules
Each task records: command, exit code, last 20 lines of output, test count.
