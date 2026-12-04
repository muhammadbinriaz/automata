"""
STEP 2: Remove ε-moves to get the NFA that we show and use.

    new move(q, a) = move( ε-closure(q), a )
    q is final if ε-closure(q) contains Thompson's end state
    q0 is the start; q1, q2, ... follow the symbols of the regex left to right
"""

from regex_parser import EPS


def epsilon_closure(states, moves):
    """All states reachable from 'states' using only ε-moves."""
    closure, stack = set(states), list(states)
    while stack:
        state = stack.pop()
        for nxt in moves.get((state, EPS), set()):
            if nxt not in closure:
                closure.add(nxt)
                stack.append(nxt)
    return frozenset(closure)


def move(states, symbol, moves):
    """All states reachable from 'states' by reading one symbol."""
    result = set()
    for state in states:
        result |= moves.get((state, symbol), set())
    return result


def remove_epsilon(start, end, moves, alphabet):
    # keep the start and every state reached by a symbol, in regex order
    order = [start] + sorted(t for (_, a), ts in moves.items() if a != EPS for t in ts)
    table, finals = {}, set()
    i = 0
    while i < len(order):
        closure = epsilon_closure({order[i]}, moves)
        if end in closure:
            finals.add(i)
        for a in alphabet:
            targets = set()
            for t in move(closure, a, moves):
                targets.add(order.index(t))
            if targets:
                table[(i, a)] = targets
        i += 1
    return len(order), finals, table
