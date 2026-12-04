"""
Theory of Automata - Semester Project (Project 55)
RE -> NFA -> DFA -> Minimized DFA converter with string simulation

Name : Muhammad Bin Riaz
SAP  : 65256

Install : pip install streamlit
Run     : streamlit run app.py

Notation:  +  means union (OR)      *  means Kleene star (zero or more)
           () means grouping        writing symbols side by side means concatenation

Files   : regex_parser.py   error checking + Thompson's Construction
          nfa_converter.py  removes ε-moves
          dfa_converter.py  Subset Construction
          minimizer.py      Table-Filling
          simulator.py      string simulation
          diagrams.py       tables and diagrams
          app.py            the screen (this file)
"""

import time

import streamlit as st

from dfa_converter import subset_construction
from diagrams import dfa_diagram, dfa_rows, nfa_diagram, nfa_rows
from minimizer import minimize
from nfa_converter import remove_epsilon
from regex_parser import EPS, RegexError, Thompson
from simulator import path_of, simulate

DEFAULT_RE = "(s + sc*c + cs*s)*(ds + sd*)c"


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
                                      used=used, active=active), width="content")


def main():
    st.set_page_config(page_title="RE → NFA → DFA Converter", layout="wide")
    # size of the letters in all diagrams: change 20px to make them bigger or smaller
    st.markdown("<style>[data-testid='stGraphVizChart'] svg text "
                "{font-size: 16px !important;}</style>", unsafe_allow_html=True)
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
    count, nfa_finals, nfa = remove_epsilon(start, end, moves, alphabet)
    dfa, meaning, subset_steps = subset_construction(nfa_finals, nfa, alphabet)
    mini, groups, marked = minimize(dfa, alphabet)

    st.success(f"Valid expression. Alphabet Σ = {{{', '.join(alphabet)}}}")
    c1, c2, c3 = st.columns(3)
    c1.metric("NFA states", count)
    c2.metric("DFA states", len(dfa["states"]))
    c3.metric("Minimized DFA states", len(mini["states"]))
    st.caption("→ start state,  * final state,  ∅ empty set")
    hide_dead = st.checkbox("Hide dead state in diagrams (cleaner picture)", value=True)

    tab1, tab2, tab3, tab4 = st.tabs(
        ["1. NFA", "2. DFA (Subset)", "3. Minimized DFA", "4. Simulation"])

    with tab1:
        st.write("Built with Thompson's Construction, then the ε-moves are removed.")
        st.subheader("NFA transition table")
        st.dataframe(nfa_rows(count, nfa_finals, nfa, alphabet), hide_index=True)
        st.subheader("NFA diagram")
        st.graphviz_chart(nfa_diagram(count, nfa_finals, nfa), width="content")
        with st.expander("Thompson construction steps"):
            st.dataframe(builder.steps, hide_index=True)

    with tab2:
        st.info("D0 = {q0}, the start state of the NFA")
        st.subheader("Subset construction steps")
        st.dataframe(subset_steps, hide_index=True)
        st.subheader("DFA transition table (before minimization)")
        st.dataframe(dfa_rows(dfa, alphabet, meaning, "NFA states"), hide_index=True)
        st.subheader("DFA diagram")
        st.graphviz_chart(dfa_diagram(dfa, alphabet, hide_dead), width="content")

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
        st.graphviz_chart(dfa_diagram(mini, alphabet, hide_dead), width="content")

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
