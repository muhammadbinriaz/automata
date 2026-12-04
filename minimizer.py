"""
STEP 4: DFA Minimization with the Table-Filling Algorithm (written manually).
"""


def minimize(dfa, alphabet):
    states, table, finals = dfa["states"], dfa["table"], dfa["finals"]
    pairs = [(p, q) for i, p in enumerate(states) for q in states[i + 1:]]
    marked = {}   # pair -> reason why the two states are different

    # Rule 1: a final and a non-final state are distinguishable
    for p, q in pairs:
        if (p in finals) != (q in finals):
            marked[frozenset((p, q))] = "one is final, the other is not"

    # Rule 2: if their next states are distinguishable, so are they
    changed = True
    while changed:
        changed = False
        for p, q in pairs:
            if frozenset((p, q)) in marked:
                continue
            for a in alphabet:
                nxt = frozenset((table[(p, a)], table[(q, a)]))
                if nxt in marked:
                    n1, n2 = table[(p, a)], table[(q, a)]
                    marked[frozenset((p, q))] = f"on '{a}' they go to ({n1}, {n2}), already marked"
                    changed = True
                    break

    # Unmarked pairs are equivalent, so merge them into one group
    groups, group_of = [], {}
    for state in states:
        if state in group_of:
            continue
        group = [s for s in states if s == state or frozenset((s, state)) not in marked]
        for s in group:
            group_of[s] = f"M{len(groups)}"
        groups.append(group)

    new_table = {(f"M{i}", a): group_of[table[(g[0], a)]]
                 for i, g in enumerate(groups) for a in alphabet}
    mini = {"states": [f"M{i}" for i in range(len(groups))],
            "start": group_of[dfa["start"]],
            "finals": {group_of[s] for s in finals},
            "table": new_table}
    return mini, groups, marked
