"""Turing machines and the naive (one hop at a time) execution method.

A machine is written in the common "bbchallenge" text format, for example the
5-state champion (Dragon 18 in the paper):

    1RB1LC_1RC1RB_1RD0LE_1LA1LD_1RZ0LA

Rows are states A, B, C, ... (A is the start state). Each row has one
3-character group per tape symbol (0, 1, ...): <write><direction><next state>.
The halting state is Z. "---" means "no transition", which also halts.

This matches Definition 1 of the paper: delta is a partial function from
(state, symbol) to (new state, output symbol, direction).
"""

HALT = "Z"


class Machine:
    def __init__(self, text, name=""):
        self.text = text
        self.name = name or text
        rows = text.strip().split("_")
        self.states = [chr(ord("A") + i) for i in range(len(rows))]
        self.n_states = len(rows)
        self.n_symbols = len(rows[0]) // 3
        self.delta = {}  # (state, symbol) -> (new_state, output, direction)
        for state, row in zip(self.states, rows):
            if len(row) != 3 * self.n_symbols:
                raise ValueError("row %r has the wrong length" % row)
            for sym in range(self.n_symbols):
                cell = row[3 * sym:3 * sym + 3]
                if cell == "---":
                    continue
                out, direction, new = cell[0], cell[1], cell[2]
                if direction not in "LR":
                    raise ValueError("bad direction in %r" % cell)
                self.delta[(state, str(sym))] = (new, out, direction.lower())

    def __repr__(self):
        return "Machine(%s)" % self.name


class Result:
    """Outcome of a run: status is 'halted' or 'running' (step limit hit)."""

    def __init__(self, status, hops, productivity, state=None):
        self.status = status
        self.hops = hops
        self.productivity = productivity  # number of 1s on the tape
        self.state = state

    def __repr__(self):
        return "Result(%s, hops=%d, ones=%d)" % (self.status, self.hops, self.productivity)


def run_naive(machine, max_hops=100_000_000):
    """Execute the machine one transition (hop) at a time on a sparse tape.

    The tape is a dict {position: symbol}; every missing cell is blank ("0").
    This is the 'naive computation' of Section 3 of the paper. Returns a Result.
    """
    tape = {}
    state, pos, hops = "A", 0, 0
    delta = machine.delta
    while hops < max_hops:
        sym = tape.get(pos, "0")
        move = delta.get((state, sym))
        if move is None:  # no transition: the machine halts (not counted as a hop)
            return Result("halted", hops, _ones(tape), state)
        new_state, out, direction = move
        tape[pos] = out
        pos += 1 if direction == "r" else -1
        state = new_state
        hops += 1
        if state == HALT:
            return Result("halted", hops, _ones(tape), state)
    return Result("running", hops, _ones(tape), state)


def _ones(tape):
    return sum(1 for v in tape.values() if v == "1")


def tape_string(tape):
    """Pretty tape contents from the smallest to the largest non-blank cell."""
    cells = [p for p, v in tape.items() if v != "0"]
    if not cells:
        return ""
    return "".join(tape.get(p, "0") for p in range(min(cells), max(cells) + 1))

