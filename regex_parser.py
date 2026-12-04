"""
STEP 1: Error detection and Thompson's Construction (Regex -> NFA with ε).

Grammar (lowest priority first):
    union  -> concat ('+' concat)*
    concat -> star star*
    star   -> atom '*'?
    atom   -> symbol | '(' union ')'
"""


EPS = "ε"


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
