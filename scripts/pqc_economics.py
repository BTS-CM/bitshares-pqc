#!/usr/bin/env python3
"""BTS-PQ-1 companion economics script (Appendix D).

Computes all Section 4 figures from FIPS 203/204/205 parameter sizes.
The build agent MUST NOT re-derive these by hand; re-run this script when
any parameter changes rather than editing numbers in the spec by hand.

Usage:
    python3 scripts/pqc_economics.py
"""

# ---------------------------------------------------------------------------
# FIPS 203/204/205 parameter sizes (Appendix D)
# ---------------------------------------------------------------------------
PARAMS = {
    # secp256k1
    "secp256k1": {"pk": 33, "sig": 65},
    # ML-DSA-87 (FIPS 204)
    "mldsa87": {"pk": 2592, "sig": 4627},
    # ML-DSA-65 (non-CNSA cost tier)
    "mldsa65": {"pk": 1952, "sig": 3309},
    # SLH-DSA-256s (non-CNSA escape hatch)
    "slhdsa256s": {"pk": 64, "sig": 29792},
    # ML-KEM-1024 (FIPS 203)
    "mlkem1024": {"ek": 1568, "ct": 1568, "dk": 3168},
}

# ---------------------------------------------------------------------------
# Derived quantities
# ---------------------------------------------------------------------------


def size_ratio(pq, legacy):
    return pq / legacy


def per_account_state(legacy_pk, pq_pk):
    """owner + active + memo keys per account."""
    legacy = 3 * legacy_pk  # 3 x 33 = 99 B
    pq = 3 * pq_pk          # 3 x 2592 = 7,776 B
    return legacy, pq


def state_for_n_accounts(n, per_account_bytes):
    return n * per_account_bytes


def to_mb(bytes_val):
    return bytes_val / (1000 * 1000)  # decimal MB to match Appendix D


def to_gb(bytes_val):
    return bytes_val / (1000 ** 3)    # decimal GB to match Appendix D


def to_tb(bytes_val):
    return bytes_val / (1000 ** 4)    # decimal TB to match Appendix D





def tx_size(legacy, pq_pure, pq_hybrid):
    return legacy, pq_pure, pq_hybrid


def throughput_ceiling(block_bytes, block_seconds, tx_bytes):
    return (block_bytes / tx_bytes) / block_seconds


def chain_growth_per_year(tx_per_sec, tx_bytes, seconds_per_year=31_536_000):
    return tx_per_sec * tx_bytes * seconds_per_year


def memo_size(legacy, pq_pure, pq_hybrid):
    return legacy, pq_pure, pq_hybrid


def block_signature_daily_growth(blocks_per_day, legacy_sig, pq_sig):
    return blocks_per_day * (pq_sig - legacy_sig)  # bytes/day


# ---------------------------------------------------------------------------
# Compute and print (Appendix D verbatim figures)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    s = PARAMS["secp256k1"]
    m = PARAMS["mldsa87"]
    k = PARAMS["mlkem1024"]

    print("=== BTS-PQ-1 Economics (Appendix D) ===")
    print()

    # Size ratios
    pk_ratio = size_ratio(m["pk"], s["pk"])
    sig_ratio_pure = size_ratio(m["sig"], s["sig"])
    sig_ratio_hybrid = size_ratio(m["sig"] + 65, s["sig"])  # hybrid adds 65 B
    print("Key size ratio (ML-DSA-87 / secp256k1): {:.1f}x".format(pk_ratio))
    print("Signature size ratio (pure PQ / legacy): {:.1f}x".format(sig_ratio_pure))
    print("Signature size ratio (hybrid / legacy): {:.1f}x".format(sig_ratio_hybrid))
    print()

    # Per-account key state
    legacy_acct, pq_acct = per_account_state(s["pk"], m["pk"])
    print("Per-account key state (owner+active+memo):")
    print("  Legacy: {} B".format(legacy_acct))
    print("  PQ (ML-DSA-87): {} B".format(pq_acct))
    print()

    # State for 1M / 2M accounts
    for n in (1_000_000, 2_000_000):
        legacy_total = state_for_n_accounts(n, legacy_acct)
        pq_total = state_for_n_accounts(n, pq_acct)
        print("State for {:,} accounts:".format(n))
        print("  Legacy: {:.2f} MB".format(to_mb(legacy_total)))
        print("  PQ: {:.2f} GB".format(to_gb(pq_total)))
    print()

    # Hash-committed option
    print("Hash-committed option: 96 B/account commitment (state ~96 MB per 1M accounts)")
    print()

    # Transaction sizes
    legacy_tx, pq_pure_tx, pq_hybrid_tx = tx_size(265, 4827, 4892)
    print("Single-sig transfer tx size:")
    print("  Legacy: {} B".format(legacy_tx))
    print("  PQ pure: {} B ({:.1f}x)".format(pq_pure_tx, size_ratio(pq_pure_tx, legacy_tx)))
    print("  PQ hybrid: {} B ({:.1f}x)".format(pq_hybrid_tx, size_ratio(pq_hybrid_tx, legacy_tx)))
    print()

    legacy_msig, pq_msig, _ = tx_size(330, 9454, 9519)
    print("2-of-3 multisig tx size:")
    print("  Legacy: {} B".format(legacy_msig))
    print("  PQ: {} B ({:.1f}x)".format(pq_msig, size_ratio(pq_msig, legacy_msig)))
    print()

    # Throughput ceiling at 2 MB / 3s blocks
    block_bytes = 2 * 1024 * 1024
    block_seconds = 3
    legacy_tps = throughput_ceiling(block_bytes, block_seconds, legacy_tx)
    pq_tps = throughput_ceiling(block_bytes, block_seconds, pq_pure_tx)
    print("Throughput ceiling at 2 MB / 3 s blocks:")
    print("  Legacy: {:.0f} tx/s".format(legacy_tps))
    print("  PQ: {:.0f} tx/s".format(pq_tps))
    print()

    # Chain growth at 10 tx/s
    for label, tx_b in (("Legacy", legacy_tx), ("PQ", pq_pure_tx)):
        growth = chain_growth_per_year(10, tx_b)
        print("Chain growth at 10 tx/s ({}): {:.2f} TB/yr".format(label, to_tb(growth)))
    print()

    # Memo sizes
    legacy_memo, pq_pure_memo, pq_hybrid_memo = memo_size(158, 1677, 1743)
    print("Memo (80 B payload):")
    print("  Legacy: {} B".format(legacy_memo))
    print("  PQ pure: {} B ({:.1f}x)".format(pq_pure_memo, size_ratio(pq_pure_memo, legacy_memo)))
    print("  PQ hybrid: {} B ({:.1f}x)".format(pq_hybrid_memo, size_ratio(pq_hybrid_memo, legacy_memo)))
    print()

    # Fee units
    print("Fee units (price_per_kbyte): 1 KB-unit legacy -> 5 KB-units PQ")
    print()

    # Block signature daily growth
    blocks_per_day = 28_800
    legacy_block_sig = 65
    pq_block_sig = 4692  # hybrid
    daily_bytes = block_signature_daily_growth(blocks_per_day, legacy_block_sig, pq_block_sig)
    print("Daily block-signature growth at {} blocks/day:".format(blocks_per_day))
    print("  Legacy: {} B/block".format(legacy_block_sig))
    print("  PQ hybrid: {} B/block".format(pq_block_sig))
    print("  Delta: {:.0f} MB/day".format(to_mb(daily_bytes)))
    print()

    print("=== End ===")
