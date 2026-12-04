"""
STEP 6: Transition tables and Graphviz diagrams.
"""

from dfa_converter import set_name


def mark(state, start, finals):
    return ("→ " if state == start else "") + ("* " if state in finals else "") + state


def nfa_rows(count, finals, moves, alphabet):
    return [{"State": mark(f"q{s}", "q0", {f"q{f}" for f in finals}),
             **{a: set_name(moves.get((s, a), set())) for a in alphabet}}
            for s in range(count)]


def dfa_rows(dfa, alphabet, extra=None, extra_title=""):
    rows = []
    for s in dfa["states"]:
        row = {"State": mark(s, dfa["start"], dfa["finals"])}
        if extra:
            row[extra_title] = extra[s]
        for a in alphabet:
            row[a] = dfa["table"][(s, a)]
        rows.append(row)
    return rows


def draw(states, start, finals, edges, current=None, used=(), active=None):
    """Make a Graphviz (DOT) diagram. edges = list of (source, symbol, target).
    For the simulation: current = state we are in (yellow), used = arrows already
    travelled (orange), active = arrow being travelled now (thick red)."""
    dot = ["digraph {", "rankdir=LR;", 'size="10,4.8"; nodesep=0.3; ranksep=0.4;', 'node [shape=circle, style=filled, fillcolor=white, fontsize=18, width=0.8];',
           'edge [fontsize=18];',
           'hidden [shape=point, style=invis];', f'hidden -> "{start}";']
    for s in states:
        shape = "doublecircle" if s in finals else "circle"
        color = "palegreen" if s == start else "lightblue" if s in finals else "white"
        if s == current:
            color = "gold"
        dot.append(f'"{s}" [shape={shape}, fillcolor={color}];')
    labels = {}   # join arrows that have the same source and target
    for source, symbol, target in edges:
        labels.setdefault((source, target), []).append(symbol)
    for (source, target), symbols in labels.items():
        style = ""
        if (source, target) == active:
            style = ", color=red, fontcolor=red, penwidth=4"
        elif (source, target) in used:
            style = ", color=orange, penwidth=3"
        dot.append(f'"{source}" -> "{target}" [label="{", ".join(symbols)}"{style}];')
    return "\n".join(dot + ["}"])


def nfa_diagram(count, finals, moves):
    edges = [(f"q{s}", a, f"q{t}") for (s, a), ts in moves.items() for t in sorted(ts)]
    dot = draw([f"q{s}" for s in range(count)], "q0", {f"q{f}" for f in finals}, edges)
    # many arrows here, so pack them tighter; circles stay the same size as the DFA ones
    return dot.replace("nodesep=0.3; ranksep=0.4;", "nodesep=0.2; ranksep=0.3;")


def dead_states(dfa, alphabet):
    """Non-final states that only loop to themselves."""
    return {s for s in dfa["states"]
            if s not in dfa["finals"] and all(dfa["table"][(s, a)] == s for a in alphabet)}


def dfa_diagram(dfa, alphabet, hide_dead, **highlight):
    hidden = dead_states(dfa, alphabet) - {dfa["start"]} if hide_dead else set()
    states = [s for s in dfa["states"] if s not in hidden]
    edges = [(s, a, dfa["table"][(s, a)]) for s in states for a in alphabet
             if dfa["table"][(s, a)] not in hidden]
    return draw(states, dfa["start"], dfa["finals"], edges, **highlight)
