"""
Theory of Automata - Semester Project (Project 55)
RE -> NFA -> DFA -> Minimized DFA converter with string simulation

Name : Muhammad Bin Riaz
SAP  : 65256

Install : pip install streamlit
Run     : streamlit run toa_project.py

Notation:  +  means union (OR)      *  means Kleene star (zero or more)
           () means grouping        writing symbols side by side means concatenation
"""

import time

import streamlit as st

DEFAULT_RE = "(s + sc*c + cs*s)*(ds + sd*)c"
EPS = "ε"
DEAD = "∅"


# =====================================================================
# 1. ERROR DETECTION + THOMPSON'S CONSTRUCTION
#
# The parser follows this grammar (lowest priority first):
#     union  -> concat ('+' concat)*
#     concat -> star star*
#     star   -> atom '*'?
#     atom   -> symbol | '(' union ')'
# While reading the expression it builds the NFA piece by piece.
# Every piece (fragment) has exactly one start and one end state.
# =====================================================================
class RegexError(Exception):
    pass


class Thompson:
    def __init__(self, regex):
        # keep the original position of every character, ignore spaces
        self.chars = [(c, i + 1) for i, c in enumerate(regex) if not c.isspace()]
        self.length = len(regex)
        self.pos = 0
        self.count = 0          # number of NFA states created
        self.moves = {}         # (state, symbol) -> set of next states
        self.steps = []         # log of construction steps

    # ---------- helpers ----------
    def peek(self):
        return self.chars[self.pos][0] if self.pos < len(self.chars) else None

    def where(self):
        return self.chars[self.pos][1] if self.pos < len(self.chars) else self.length

    def new_state(self):
        self.count += 1
        return self.count - 1

    def add(self, source, symbol, target):
        self.moves.setdefault((source, symbol), set()).add(target)

    def log(self, rule, text, start, end):
        self.steps.append({"Step": len(self.steps) + 1, "Rule": rule, "Expression": text,
                           "Start": f"q{start}", "End": f"q{end}"})

    # ---------- main ----------
    def build(self):
        if not self.chars:
            raise RegexError("Regular Expression is empty.")
        start, end, _ = self.union()
        if self.peek() is not None:     # only an extra ')' can be left over
            raise RegexError(f"Unmatched closing parenthesis at position {self.where()}.")
        return start, end

    def union(self):                    # R + S
        start, end, text = self.concat()
        while self.peek() == "+":
            self.pos += 1
            start2, end2, text2 = self.concat()
            s, e = self.new_state(), self.new_state()
            self.add(s, EPS, start)
            self.add(s, EPS, start2)
            self.add(end, EPS, e)
            self.add(end2, EPS, e)
            start, end, text = s, e, f"{text}+{text2}"
            self.log("Union", text, start, end)
        return start, end, text

    def concat(self):                   # RS
        start, end, text = self.star()
        while self.peek() not in (None, "+", ")"):
            start2, end2, text2 = self.star()
            self.add(end, EPS, start2)  # join end of R to start of S
            end, text = end2, text + text2
            self.log("Concatenation", text, start, end)
        return start, end, text

    def star(self):                     # R*
        start, end, text = self.atom()
        if self.peek() == "*":
            self.pos += 1
            s, e = self.new_state(), self.new_state()
            self.add(s, EPS, start)     # enter the loop
            self.add(s, EPS, e)         # or skip it (zero times)
            self.add(end, EPS, start)   # repeat
            self.add(end, EPS, e)       # leave
            start, end, text = s, e, text + "*"
            self.log("Kleene Star", text, start, end)
            if self.peek() == "*":
                raise RegexError(f"Invalid repetition '**' at position {self.where()}.")
        return start, end, text

    def atom(self):                     # a   or   (R)
        c, where = self.peek(), self.where()
        if c is None:
            raise RegexError(f"Expression ends unexpectedly at position {where}.")
        if c == "(":
            self.pos += 1
            start, end, text = self.union()
            if self.peek() != ")":
                raise RegexError(f"Missing closing parenthesis at position {self.where()}.")
            self.pos += 1
            return start, end, f"({text})"
        if c.isascii() and c.isalnum():
            self.pos += 1
            s, e = self.new_state(), self.new_state()
            self.add(s, c, e)
            self.log("Symbol", c, s, e)
            return s, e, c
        if c in "+*)":
            raise RegexError(f"Unexpected '{c}' at position {where}. A symbol or '(' was expected.")
        raise RegexError(f"Invalid character '{c}' at position {where}.")


# =====================================================================
# 2. SUBSET CONSTRUCTION  (NFA -> DFA)
# =====================================================================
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


def set_name(states):
    return "{" + ", ".join(f"q{s}" for s in sorted(states)) + "}" if states else DEAD


def subset_construction(start, end, moves, alphabet):
    """Each DFA state is a SET of NFA states."""
    subsets = [epsilon_closure({start}, moves)]   # DFA start state D0
    table, steps = {}, []
    i = 0
    while i < len(subsets):                       # the list grows while we work
        for symbol in alphabet:
            moved = move(subsets[i], symbol, moves)
            target = epsilon_closure(moved, moves)
            if target not in subsets:             # empty set becomes the dead state
                subsets.append(target)
            j = subsets.index(target)
            table[(f"D{i}", symbol)] = f"D{j}"
            steps.append({"DFA state": f"D{i}", "Symbol": symbol, "move()": set_name(moved),
                          "ε-closure(move)": set_name(target), "Goes to": f"D{j}"})
        i += 1
    states = [f"D{i}" for i in range(len(subsets))]
    finals = {f"D{i}" for i, subset in enumerate(subsets) if end in subset}
    meaning = {f"D{i}": set_name(subset) for i, subset in enumerate(subsets)}
    dfa = {"states": states, "start": "D0", "finals": finals, "table": table}
    return dfa, meaning, steps


# =====================================================================
# 3. DFA MINIMIZATION  (Table-Filling Algorithm, written manually)
# =====================================================================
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


def dead_states(dfa, alphabet):
    """Non-final states that only loop to themselves."""
    return {s for s in dfa["states"]
            if s not in dfa["finals"] and all(dfa["table"][(s, a)] == s for a in alphabet)}


# =====================================================================
# 4. STRING SIMULATION
# =====================================================================
def simulate(dfa, alphabet, text):
    state, lines = dfa["start"], []
    for symbol in text:
        if symbol not in alphabet:
            lines.append(f"'{symbol}' is not in the alphabet")
            return False, lines
        nxt = dfa["table"][(state, symbol)]
        lines.append(f"{state} --{symbol}--> {nxt}")
        state = nxt
    accepted = state in dfa["finals"]
    kind = "a Final State" if accepted else "not a Final State"
    lines.append(f"{state} is {kind} → String {'Accepted' if accepted else 'Rejected'}")
    return accepted, lines


# =====================================================================
# 5. TABLES AND DIAGRAMS
# =====================================================================
def mark(state, start, finals):
    return ("→ " if state == start else "") + ("* " if state in finals else "") + state


def nfa_rows(count, start, end, moves, alphabet):
    rows = []
    for s in range(count):
        row = {"State": mark(f"q{s}", f"q{start}", {f"q{end}"})}
        for a in alphabet + [EPS]:
            row[a] = set_name(moves.get((s, a), set()))
        rows.append(row)
    return rows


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


def draw(states, start, finals, edges, current=None, used=(), active=None,
         direction="LR"):
    """Make a Graphviz (DOT) diagram. edges = list of (source, symbol, target).
    For the simulation: current = state we are in (yellow), used = arrows already
    travelled (orange), active = arrow being travelled now (thick red)."""
    dot = ["digraph {", f"rankdir={direction};", 'node [shape=circle, style=filled, fillcolor=white, fontsize=18, width=0.8];',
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


def dfa_diagram(dfa, alphabet, hide_dead, **highlight):
    hidden = dead_states(dfa, alphabet) - {dfa["start"]} if hide_dead else set()
    states = [s for s in dfa["states"] if s not in hidden]
    edges = [(s, a, dfa["table"][(s, a)]) for s in states for a in alphabet
             if dfa["table"][(s, a)] not in hidden]
    return draw(states, dfa["start"], dfa["finals"], edges, **highlight)


# =====================================================================
# 6. ANIMATED SIMULATION (one picture per transition)
# =====================================================================
def path_of(dfa, alphabet, word):
    """List of states visited while reading the word."""
    path = [dfa["start"]]
    for symbol in word:
        if symbol not in alphabet:
            break
        path.append(dfa["table"][(path[-1], symbol)])
    return path


def show_step(box, dfa, alphabet, word, path, step):
    """Draw the picture after 'step' symbols have been read."""
    used = {(path[i], path[i + 1]) for i in range(step)}
    active = (path[step - 1], path[step]) if step else None
    with box.container():
        read, rest = word[:step], word[step:]
        st.markdown(f"### Read: `{read or EPS}`  |  Remaining: `{rest or EPS}`")
        if step:
            st.info(f"Step {step}:  {path[step - 1]} --{word[step - 1]}--> {path[step]}")
        else:
            st.info(f"Start in state {path[0]}")
        if step == len(path) - 1:       # no more moves: show the result
            accepted, lines = simulate(dfa, alphabet, word)
            (st.success if accepted else st.error)(lines[-1] if len(path) > len(word)
                                                   else f"{lines[-1]} → String Rejected")
        st.graphviz_chart(dfa_diagram(dfa, alphabet, False, current=path[step],
                                      used=used, active=active), width="stretch")


# =====================================================================
# 7. STREAMLIT GUI
# =====================================================================
def main():
    st.set_page_config(page_title="RE → NFA → DFA Converter", layout="wide")
    st.title("RE → NFA → DFA → Minimized DFA")
    st.caption("Theory of Automata Project 55 | Muhammad Bin Riaz | SAP 65256")

    regex = st.text_input("Regular Expression  ( + union,  * star,  ( ) group )", DEFAULT_RE)

    try:
        builder = Thompson(regex)
        start, end = builder.build()
    except RegexError as error:
        st.error(f"Invalid Regular Expression: {error}")
        return
    except RecursionError:
        st.error("Invalid Regular Expression: too deeply nested.")
        return

    moves = builder.moves
    alphabet = sorted({symbol for (_, symbol) in moves if symbol != EPS})
    dfa, meaning, subset_steps = subset_construction(start, end, moves, alphabet)
    mini, groups, marked = minimize(dfa, alphabet)

    st.success(f"Valid expression. Alphabet Σ = {{{', '.join(alphabet)}}}")
    c1, c2, c3 = st.columns(3)
    c1.metric("NFA states", builder.count)
    c2.metric("DFA states", len(dfa["states"]))
    c3.metric("Minimized DFA states", len(mini["states"]))
    st.caption("→ start state,  * final state,  ∅ empty set")
    hide_dead = st.checkbox("Hide dead state in diagrams (cleaner picture)", value=True)

    tab1, tab2, tab3, tab4 = st.tabs(
        ["1. NFA (Thompson)", "2. DFA (Subset)", "3. Minimized DFA", "4. Simulation"])

    with tab1:
        st.subheader("Construction steps")
        st.dataframe(builder.steps, hide_index=True)
        st.subheader("NFA transition table")
        st.dataframe(nfa_rows(builder.count, start, end, moves, alphabet), hide_index=True)
        st.subheader("NFA diagram")
        edges = [(f"q{s}", a, f"q{t}") for (s, a), targets in moves.items() for t in sorted(targets)]
        states = [f"q{s}" for s in range(builder.count)]
        st.caption("Drawn top to bottom so the states stay large. Scroll down to follow it.")
        st.graphviz_chart(draw(states, f"q{start}", {f"q{end}"}, edges, direction="TB"),
                          width="content")

    with tab2:
        st.info(f"D0 = ε-closure(q{start}) = {meaning['D0']}")
        st.subheader("Subset construction steps")
        st.dataframe(subset_steps, hide_index=True)
        st.subheader("DFA transition table (before minimization)")
        st.dataframe(dfa_rows(dfa, alphabet, meaning, "NFA states"), hide_index=True)
        st.subheader("DFA diagram")
        st.graphviz_chart(dfa_diagram(dfa, alphabet, hide_dead), width="stretch")

    with tab3:
        st.subheader("Table-filling: pairs that are distinguishable")
        names = dfa["states"]
        grid = [{"State": p, **{q: ("X" if frozenset((p, q)) in marked else "=") if j < i else ""
                                for j, q in enumerate(names[:-1])}}
                for i, p in enumerate(names) if i > 0]
        st.dataframe(grid, hide_index=True)
        st.caption("X = different states,  = means equivalent (will be merged)")
        with st.expander("Why was each pair marked?"):
            st.dataframe([{"Pair": ", ".join(sorted(pair, key=lambda s: int(s[1:]))), "Reason": why}
                          for pair, why in marked.items()], hide_index=True)

        st.subheader("Merged states")
        merged = {f"M{i}": ", ".join(g) for i, g in enumerate(groups)}
        for name, group in zip(mini["states"], groups):
            if len(group) > 1:
                st.warning(f"{', '.join(group)} are equivalent → merged into {name}")
        if len(groups) == len(dfa["states"]):
            st.info("No equivalent states: this DFA was already minimal.")

        left, right = st.columns(2)
        left.subheader("Before")
        left.dataframe(dfa_rows(dfa, alphabet), hide_index=True)
        right.subheader("After")
        right.dataframe(dfa_rows(mini, alphabet, merged, "Merged from"), hide_index=True)
        st.subheader("Minimized DFA diagram")
        st.graphviz_chart(dfa_diagram(mini, alphabet, hide_dead), width="stretch")

    with tab4:
        st.subheader("Watch the DFA read a string")
        example = "sdddc" if regex == DEFAULT_RE else ""
        word = st.text_input("String to simulate", example).strip()
        word = "" if word == EPS else word
        path = path_of(mini, alphabet, word)
        left, right = st.columns(2)
        speed = left.slider("Seconds per step", 0.3, 3.0, 1.0, 0.1)
        # the key changes with the input, so the step goes back to 0
        step = 0
        if len(path) > 1:
            step = right.slider("Move step by step", 0, len(path) - 1, 0, key=f"{regex}|{word}")
        play = st.button("▶ Play animation", type="primary")
        box = st.empty()
        if play:
            for i in range(len(path)):
                show_step(box, mini, alphabet, word, path, i)
                time.sleep(speed)
        else:
            show_step(box, mini, alphabet, word, path, step)
        st.caption("Yellow = current state,  red = arrow being used now,  orange = arrows already used")

        st.divider()
        st.subheader("Test many strings at once")
        st.write("Enter one string per line. An empty box tests the empty string (ε).")
        text = st.text_area("Test strings", "sc\ndsc\nsdddc\ncssdsc\nds")
        for line in text.split("\n"):
            word = line.strip()
            word = "" if word == EPS else word
            accepted, trace = simulate(mini, alphabet, word)
            result = "Accepted ✅" if accepted else "Rejected ❌"
            with st.expander(f"{word or EPS}  :  {result}", expanded=False):
                st.code("\n".join(trace), language=None)


if __name__ == "__main__":
    main()