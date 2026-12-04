"""
STEP 3: Subset Construction (NFA -> DFA).
"""

from nfa_converter import move


DEAD = "∅"


def set_name(states):
    return "{" + ", ".join(f"q{s}" for s in sorted(states)) + "}" if states else DEAD


def subset_construction(nfa_finals, moves, alphabet):
    """Each DFA state is a SET of NFA states. NFA start state is q0."""
    subsets = [frozenset({0})]                    # DFA start state D0
    table, steps = {}, []
    i = 0
    while i < len(subsets):                       # the list grows while we work
        for symbol in alphabet:
            target = frozenset(move(subsets[i], symbol, moves))
            if target not in subsets:             # empty set becomes the dead state
                subsets.append(target)
            j = subsets.index(target)
            table[(f"D{i}", symbol)] = f"D{j}"
            steps.append({"DFA state": f"D{i}", "Symbol": symbol, "From NFA states": set_name(subsets[i]),
                          "move()": set_name(target), "Goes to": f"D{j}"})
        i += 1
    states = [f"D{i}" for i in range(len(subsets))]
    finals = {f"D{i}" for i, subset in enumerate(subsets) if subset & nfa_finals}
    meaning = {f"D{i}": set_name(subset) for i, subset in enumerate(subsets)}
    dfa = {"states": states, "start": "D0", "finals": finals, "table": table}
    return dfa, meaning, steps
