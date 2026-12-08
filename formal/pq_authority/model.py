#!/usr/bin/env python3
"""BTS-PQ-1 Task 0.5: PQ Authority Satisfaction Model (Python BFS).

Models authority satisfaction as a state exploration problem:

State: (classical_weight, pq_weight, threshold, used_classical, used_pq)
- classical_weight: total classical key weight in the authority
- pq_weight: total PQ key weight in the authority
- threshold: weight required to satisfy the authority
- used_classical: classical weight already used in the current signature set
- used_pq: PQ weight already used in the current signature set

Transitions:
- Add classical signature: used_classical += classical_weight_of_sig
- Add PQ signature: used_pq += pq_weight_of_sig
- Add hybrid signature: used_classical += classical_weight AND used_pq += pq_weight

Property: NoClassicalOnlySpend
When threshold > classical_weight AND threshold > pq_weight, no classical-only
or PQ-only path reaches threshold. A hybrid signature (both legs) is required.
"""

from collections import deque
from typing import Set, Tuple


def bfs_authority_states(
    classical_weight: int,
    pq_weight: int,
    threshold: int,
    max_classical_sigs: int = 10,
    max_pq_sigs: int = 10,
) -> Set[Tuple[int, int, int, int, int]]:
    """BFS over authority satisfaction states.

    Returns the set of all distinct reachable states.
    """
    # State: (used_classical, used_pq, classical_sigs_used, pq_sigs_used)
    start = (0, 0, 0, 0)
    visited: Set[Tuple[int, int, int, int]] = set()
    queue = deque([start])

    while queue:
        state = queue.popleft()
        if state in visited:
            continue
        visited.add(state)

        used_c, used_p, cs_used, pq_used = state

        # Add classical signature (if we haven't used all classical sig weight)
        if cs_used < max_classical_sigs and used_c < classical_weight:
            new_used_c = min(used_c + classical_weight // max_classical_sigs, classical_weight)
            new_state = (new_used_c, used_p, cs_used + 1, pq_used)
            if new_state not in visited:
                queue.append(new_state)

        # Add PQ signature
        if pq_used < max_pq_sigs and used_p < pq_weight:
            new_used_p = min(used_p + pq_weight // max_pq_sigs, pq_weight)
            new_state = (used_c, new_used_p, cs_used, pq_used + 1)
            if new_state not in visited:
                queue.append(new_state)

        # Add hybrid signature (both legs)
        if cs_used < max_classical_sigs and pq_used < max_pq_sigs:
            new_used_c = min(used_c + classical_weight // max_classical_sigs, classical_weight)
            new_used_p = min(used_p + pq_weight // max_pq_sigs, pq_weight)
            new_state = (new_used_c, new_used_p, cs_used + 1, pq_used + 1)
            if new_state not in visited:
                queue.append(new_state)

    return visited


def check_no_classical_only_spend(
    classical_weight: int,
    pq_weight: int,
    threshold: int,
    max_classical_sigs: int = 10,
    max_pq_sigs: int = 10,
) -> bool:
    """Check the NoClassicalOnlySpend invariant.

    When threshold > classical_weight AND threshold > pq_weight, no
    classical-only or PQ-only path should reach threshold. A hybrid
    signature (both legs) is required.

    Returns True if the invariant holds, False otherwise.
    """
    if threshold <= classical_weight or threshold <= pq_weight:
        # Not applicable: classical or PQ alone can reach threshold
        return True

    visited = bfs_authority_states(
        classical_weight, pq_weight, threshold,
        max_classical_sigs, max_pq_sigs,
    )

    # Check: no state where only classical or only PQ reaches threshold
    for used_c, used_p, cs_used, pq_used in visited:
        classical_only = used_c >= threshold and used_p == 0
        pq_only = used_p >= threshold and used_c == 0
        if classical_only or pq_only:
            return False

    return True


def count_distinct_states(
    classical_weight: int,
    pq_weight: int,
    threshold: int,
    max_classical_sigs: int = 10,
    max_pq_sigs: int = 10,
) -> int:
    """Count the number of distinct states reachable from the initial state."""
    return len(bfs_authority_states(
        classical_weight, pq_weight, threshold,
        max_classical_sigs, max_pq_sigs,
    ))


if __name__ == "__main__":
    # Example: mixed authority where neither classical nor PQ alone reaches
    # threshold, but hybrid does.
    classical_weight = 60
    pq_weight = 60
    threshold = 100

    count = count_distinct_states(classical_weight, pq_weight, threshold)
    holds = check_no_classical_only_spend(classical_weight, pq_weight, threshold)

    print(f"Distinct states: {count}")
    print(f"NoClassicalOnlySpend holds: {holds}")