"""
STEP 5: Run a string on a DFA, one symbol at a time.
"""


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


def path_of(dfa, alphabet, word):
    """List of states visited while reading the word."""
    path = [dfa["start"]]
    for symbol in word:
        if symbol not in alphabet:
            break
        path.append(dfa["table"][(path[-1], symbol)])
    return path
