# WP-X4 Emergency Sunset-Guard Drill

## Purpose

This procedure exercises the emergency sunset guard without actually sunsetting legacy signatures or freezing any account. The guard is a configurable rejection of legacy-only signatures at time T, disabled by default and enabled by governance (BSIP-144). The drill proves the mechanism can be armed, triggered, and disarmed on command, so it is ready if a classical ECC break forces an early sunset.

## What the sunset guard does

Per BSIP-144, the emergency sunset guard rejects legacy-only signatures at time T. It is disabled by default. Governance can enable it and advance T rapidly in an emergency, such as a classical ECC break. Historical blocks still verify against libsecp256k1, so replay always works.

## How to test without sunsetting

The drill uses a test-only guard flag and a simulated sunset time:

1. The rehearsal coordinator sets a simulated sunset time T_sim in the future, well after the rehearsal window ends.
2. The guard is armed in dry-run mode: it logs what would be rejected but does not reject any signature.
3. A test transaction signed with a legacy key is submitted. The node logs that it would be rejected at T_sim but accepts it because T_sim has not arrived and the guard is in dry-run mode.
4. The guard is disarmed. The simulated time is cleared.

No account is frozen. No legacy signature is rejected. The chain state is unchanged.

## Procedure

### Step 1: Arm the guard in dry-run mode

A governance proposal or testnet config flag arms the emergency sunset guard with T_sim set to a time after the rehearsal. Dry-run mode is on, so rejections are logged only.

### Step 2: Submit a legacy-signed test transaction

Submit a transaction signed with a legacy secp256k1 key. Verify the node accepts it and logs a would-be-rejection notice for T_sim.

### Step 3: Simulate the trigger

Advance the simulated clock to T_sim in a controlled test harness, not on the live testnet. Verify the guard logic rejects legacy-only signatures in the harness.

### Step 4: Disarm and reset

Disarm the guard. Clear T_sim. Verify the node accepts legacy signatures normally.

### Step 5: Verify the freeze-recovery path

Walk through the BSIP-144 freeze-recovery path on a throwaway test account with no real funds: demonstrate control through a signed legacy message or the account brainkey, trigger a one-time assisted migration to PQ authorities, and confirm the account can transact again.

## Success criterion

The guard arms, logs would-be rejections, rejects legacy signatures in the simulated trigger, and disarms cleanly, with no change to any live account state. The freeze-recovery path completes on the test account. This satisfies Gate G2(c).
