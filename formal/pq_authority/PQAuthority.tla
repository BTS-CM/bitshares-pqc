--------------------------- MODULE PQAuthority -------------------------

EXTENDS Naturals, TLC, Sequences

(*******************************************************************
 * BTS-PQ-1 Task 0.5: PQ Authority Satisfaction Model (TLA+)
 *
 * Models authority satisfaction as a state transition system:
 *
 * State variables:
 *   classical_weight - total classical key weight in the authority
 *   pq_weight        - total PQ key weight in the authority
 *   threshold        - weight required to satisfy the authority
 *   used_classical   - classical weight already used
 *   used_pq          - PQ weight already used
 *
 * Transitions:
 *   AddClassicalSig  - add a classical signature
 *   AddPqSig         - add a PQ signature
 *   AddHybridSig     - add a hybrid signature (both legs)
 *
 * Property: NoClassicalOnlySpend
 *   When threshold > classical_weight AND threshold > pq_weight,
 *   no classical-only or PQ-only path reaches threshold.
 *******************************************************************)

VARIABLES classical_weight, pq_weight, threshold, used_classical, used_pq

(*******************************************************************
 * Initial state: no signatures used yet
 *******************************************************************)

Init == 
    /\ classical_weight = 60
    /\ pq_weight = 60
    /\ threshold = 100
    /\ used_classical = 0
    /\ used_pq = 0

(*******************************************************************
 * Transition: add a classical signature
 *******************************************************************)

AddClassicalSig == 
    /\ used_classical < classical_weight
    /\ used_classical' = Min(used_classical + 20, classical_weight)
    /\ used_pq' = used_pq
    /\ UNCHANGED <<classical_weight, pq_weight, threshold>>

(*******************************************************************
 * Transition: add a PQ signature
 *******************************************************************)

AddPqSig == 
    /\ used_pq < pq_weight
    /\ used_pq' = Min(used_pq + 20, pq_weight)
    /\ used_classical' = used_classical
    /\ UNCHANGED <<classical_weight, pq_weight, threshold>>

(*******************************************************************
 * Transition: add a hybrid signature (both legs)
 *******************************************************************)

AddHybridSig == 
    /\ used_classical < classical_weight
    /\ used_pq < pq_weight
    /\ used_classical' = Min(used_classical + 20, classical_weight)
    /\ used_pq' = Min(used_pq + 20, pq_weight)
    /\ UNCHANGED <<classical_weight, pq_weight, threshold>>

(*******************************************************************
 * Next-state relation: any of the three transitions
 *******************************************************************)

Next == 
    \/ AddClassicalSig
    \/ AddPqSig
    \/ AddHybridSig

(*******************************************************************
 * Invariant: NoClassicalOnlySpend
 * 
 * When threshold > classical_weight AND threshold > pq_weight,
 * no classical-only or PQ-only path reaches threshold.
 *******************************************************************)

NoClassicalOnlySpend == 
    /\ threshold > classical_weight
    /\ threshold > pq_weight
    /\ ~(used_classical >= threshold /\ used_pq = 0)
    /\ ~(used_pq >= threshold /\ used_classical = 0)

(*******************************************************************
 * Temporal property: NoClassicalOnlySpend always holds
 *******************************************************************)

Spec == Init /\ [][Next]_<<classical_weight, pq_weight, threshold, used_classical, used_pq>>

Inv == []NoClassicalOnlySpend

=============================================================================
