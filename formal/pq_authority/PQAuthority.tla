------------------------------------------------------------------------------
-- BTS-PQ-1 Task 0.5 / R18: PQ authority satisfaction model (TLA+)
--
-- State:
--   classical_weight  total classical (secp256k1) weight in the authority
--   pq_weight         total PQ weight in the authority
--   threshold         weight required to satisfy the authority
--   used_classical    classical weight collected by the signature set
--   used_pq           PQ weight collected by the signature set
--
-- Transitions add one classical signature, one PQ signature, or one hybrid
-- signature that advances both legs. A leg advances by Step and caps at its
-- total, so a configuration with total W and step s reaches the values
-- 0, s, 2s, ..., W.
--
-- The three total/threshold variables are constants. They are kept as state
-- variables because the audit skill fixes the five-part state shape.
--
-- Invariants:
--   NoClassicalOnlySpend  audit-skill property for authorities where neither
--                         leg alone reaches the threshold
--   QuantumSafe           a classical-forging quantum adversary that controls
--                         no PQ key cannot satisfy a safe authority
--   Classification        the mirrored four-class classifier matches the
--                         class recorded in the configuration file
--   SafetyLabel           the configuration's quantum-safety flag matches the
--                         model's own safety criterion
------------------------------------------------------------------------------
---------------------------- MODULE PQAuthority ------------------------------
EXTENDS Naturals, TLC

CONSTANTS ClassicalTotal, PqTotal, Threshold, Step,
          ExpectedClass, ExpectedQuantumSafe

VARIABLES classical_weight, pq_weight, threshold, used_classical, used_pq

Min(a, b) == IF a < b THEN a ELSE b

Init ==
    /\ classical_weight = ClassicalTotal
    /\ pq_weight = PqTotal
    /\ threshold = Threshold
    /\ used_classical = 0
    /\ used_pq = 0

AddClassicalSig ==
    /\ used_classical < classical_weight
    /\ used_classical' = Min(used_classical + Step, classical_weight)
    /\ used_pq' = used_pq
    /\ UNCHANGED <<classical_weight, pq_weight, threshold>>

AddPqSig ==
    /\ used_pq < pq_weight
    /\ used_pq' = Min(used_pq + Step, pq_weight)
    /\ used_classical' = used_classical
    /\ UNCHANGED <<classical_weight, pq_weight, threshold>>

AddHybridSig ==
    /\ used_classical < classical_weight
    /\ used_pq < pq_weight
    /\ used_classical' = Min(used_classical + Step, classical_weight)
    /\ used_pq' = Min(used_pq + Step, pq_weight)
    /\ UNCHANGED <<classical_weight, pq_weight, threshold>>

Next == AddClassicalSig \/ AddPqSig \/ AddHybridSig

HasClassical == ClassicalTotal > 0
HasPq == PqTotal > 0

\* Mirrors graphene::chain::classify_authority for positive-weight keys.
\* Per A3 §4.12: pq_only = PqTotal >= Threshold regardless of classical presence.
Classify ==
    IF ~HasClassical /\ ~HasPq THEN "classical_only"   \* no keys at all
    ELSE IF PqTotal >= Threshold THEN "pq_only"         \* PQ alone suffices
    ELSE IF HasPq /\ ~HasClassical THEN "pq_only"       \* only PQ keys exist
    ELSE IF ClassicalTotal >= Threshold /\ ~HasPq THEN "classical_only"  \* only classical suffices
    ELSE IF ClassicalTotal < Threshold /\ PqTotal < Threshold
            /\ ClassicalTotal + PqTotal >= Threshold THEN "and_hybrid"  \* both needed
    ELSE "mixed"                                          \* everything else

NoClassicalOnlySpend ==
    \/ ~(threshold > classical_weight /\ threshold > pq_weight)
    \/ /\ ~(used_classical >= threshold /\ used_pq = 0)
       /\ ~(used_pq >= threshold /\ used_classical = 0)

QuantumSafe ==
    (ClassicalTotal < Threshold) =>
        ~(used_classical >= Threshold /\ used_pq = 0)

Classification == Classify = ExpectedClass

SafetyLabel == (ClassicalTotal < Threshold) = ExpectedQuantumSafe

Inv == NoClassicalOnlySpend /\ QuantumSafe /\ Classification /\ SafetyLabel

=============================================================================
