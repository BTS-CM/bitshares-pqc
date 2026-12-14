# Spec: Python PQ Status Methods Local Computation (FIXME-ses-20261211-000229)

**Status:** Draft  
**Related TODO:** FIXME-ses-20261211-000229  
**Spec Sections:** Spec v2.0 Sections 4.14 and 13.1

## Problem

Python `bitsharesapi/bitsharesnoderpc.py` methods `get_protection_status`, `get_scheme_status`, and `get_anchor_status` are thin RPC forwards:
```python
def get_protection_status(self, **kwargs):
    return self.connection.get_protection_status(**kwargs)
```
They fail at runtime unless core exposes these RPCs. Unlike JS `ChainStore.getProtectionStatus` which parses `get_global_properties` locally via `pq-status.js`, Python has no local computation.

Spec §13.1 requires these methods with local computation so client libraries can discover PQ authority status without depending on unverified core RPCs.

## Requirements

### Functional

1. Create `repos/python-bitshares/bitsharesbase/pq/status.py` with pure Python parsing functions mirroring JS `pq-status.js`:
   - `read_pq_parameters(chain_parameters)` — reads PQ fields from chain_parameters.extensions
   - `migration_class(chain_parameters)` — returns "classical-only" or "and-hybrid"
   - `compute_scheme_status(chain_parameters)` — per-scheme enablement from disabled_pq_schemes bit set
   - `compute_protection_status(chain_parameters, account)` — per-account protected-account status
   - `parse_anchor_status(block_header, block_num)` — state anchor from block header

2. Update `bitsharesapi/bitsharesnoderpc.py` methods `get_protection_status`, `get_scheme_status`, `get_anchor_status` to compute locally from `get_global_properties` and `get_block_header` RPC results, falling back to RPC only if local data unavailable.

### Non-functional

1. Must match JS pq-status.js semantics exactly (same output for same input).
2. No network calls for local computation.
3. Pure functions — unit-testable without a node connection.
4. Handle `pq_gated` wrapper format: `{"value": ...}` or direct value.
5. Handle `extensions` as either `{"value": {...}}` or `{...}` directly.

## Wire Format Reference (from JS pq-status.js)

Chain parameters extensions (from `global_properties.parameters.extensions`):
- `pq_serialization_active` (bool): PQ wire serialization latched on
- `pq_emergency_sunset` (bool): one-way emergency sunset latch
- `disabled_pq_schemes` (uint32): bit set over pq_public_key_type tags
- `pq_authority_deadline` (uint32): legacy authority sunset, 0 = disabled
- `pq_protected_profile_active` (bool): protected-profile enforcement is on

PQ schemes by tag (Spec Appendix F.3):
- Tag 0: ML-DSA-87 (implemented: true)
- Tag 1: ML-DSA-65 (implemented: false)
- Tag 2: SLH-DSA (implemented: true)
- Tag 3: SHA-256 commitment (implemented: true)

Hard fork activation constant: HARDFORK_BTS_PQ_1_TIME = 1893456000 (2030-01-01T00:00:00Z)

State anchor: `fc::raw::pq_gated<fc::sha256>` — may be absent in legacy format, 32-byte state hash in current format. RPC responses may give bare hex string or `{value: ...}` wrapper.

## Acceptance Criteria

1. `read_pq_parameters` correctly extracts all 5 PQ fields from chain_parameters extensions
2. `migration_class` returns "and-hybrid" when serialization active, "classical-only" otherwise
3. `compute_scheme_status` correctly computes per-scheme enablement from bit mask
4. `compute_protection_status` correctly computes per-account status with profile
5. `parse_anchor_status` handles bare hex, `{value: ...}`, Uint8Array, and absent anchor
6. Python status methods compute locally and don't require RPC for local data
7. Unit tests pass for all parsing functions
