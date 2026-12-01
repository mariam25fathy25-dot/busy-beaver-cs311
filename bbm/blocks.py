"""Block tapes and extended transitions (Section 4 of the paper).

Idea: instead of one cell per tape element, the tape is a list of blocks
(I, E) meaning "the string I repeated E times", e.g. (001, 4) = 001001001001.
A machine that walks across a block of E copies in a fixed pattern can then
cross it in ONE step instead of E steps. The big numbers that busy beavers
produce are stored as exponents, so the tape stays tiny.

Two ingredients:

1. Extended transition  <S, I, InDir, O, OutDir, S', Hops>
   "In state S at the InDir end of string I, the machine runs naively on I
   until it leaves I. It leaves in state S' heading OutDir, I has become O,
   and it took Hops hops." (Definition 7.) We compute these on demand and
   cache them.

2. Block configuration  <Left, S, (I, E), Dir, Right>   (Definition 8)
   The head is at the Dir end of the 'reference element' (I, E). Left and
   Right are the block tapes on each side. The six cases of the next-
   configuration table are in BlockEngine.step().

Simplification compared with the paper: tape elements are built from fixed
size cells of k characters (a Marxen-Buntrock "macro machine" of block size
k) and then run-length compressed. The paper lets block sizes vary freely;
here k is a parameter (try several, the best one depends on the machine).
"""

from .machine import HALT

LOOPS = "loops"


def primitive_root(s, cell):
    """Smallest string r such that s = r * q, made of whole cells.
    Returns (r, q). Example with cell=1: '1010' -> ('10', 2)."""
    n = len(s)
    for size in range(cell, n // 2 + 1, cell):
        if n % size == 0 and s[:size] * (n // size) == s:
            return s[:size], n // size
    return s, 1


class ExtTransition:
    __slots__ = ("state", "out", "direction", "hops", "kind")

    def __init__(self, kind, state, out, direction, hops):
        self.kind = kind  # 'exit', 'halt' or 'loops'
        self.state = state  # S'
        self.out = out  # O
        self.direction = direction  # OutDir
        self.hops = hops


class BlockEngine:
    def __init__(self, machine, cell=1):
        self.m = machine
        self.cell = cell
        self._ext = {}  # (S, I, InDir) -> ExtTransition
        self.reset()

    # ------------------------------------------------------------------
    # extended transitions
    # ------------------------------------------------------------------
    def ext(self, state, inp, indir):
        key = (state, inp, indir)
        t = self._ext.get(key)
        if t is None:
            t = self._compute_ext(state, inp, indir)
            self._ext[key] = t
        return t

    def _compute_ext(self, state, inp, indir):
        """Run the machine naively on the string `inp` (Section 4.1).
        Stops when (1) it exceeds n*k*m^k hops -> loops, (2) it halts, or
        (3) the head leaves the string."""
        m = self.m
        k = len(inp)
        limit = m.n_states * k * (m.n_symbols ** k)
        tape = list(inp)
        pos = 0 if indir == "l" else k - 1
        hops = 0
        while True:
            move = m.delta.get((state, tape[pos]))
            if move is None:  # undefined transition: halt without a hop
                return ExtTransition("halt", HALT, "".join(tape), "r", hops)
            new, out, d = move
            tape[pos] = out
            hops += 1
            if new == HALT:
                return ExtTransition("halt", HALT, "".join(tape), "r", hops)
            pos += 1 if d == "r" else -1
            state = new
            if pos < 0 or pos >= k:
                return ExtTransition("exit", state, "".join(tape), d, hops)
            if hops > limit:
                return ExtTransition(LOOPS, LOOPS, "", "r", hops)

    # ------------------------------------------------------------------
    # configuration handling
    # ------------------------------------------------------------------
    def reset(self):
        """config(0) = < blank, A, (0, 1), l, blank >. Stacks keep the element
        nearest the head at the END of the Python list."""
        self.L = []
        self.R = []
        self.state = "A"
        self.cur = ("0" * self.cell, 1)
        self.dir = "l"
        self.hops = 0
        self.steps = 0  # number of block steps (the paper's 'steps')
        self.status = "running"

    def blank(self):
        return ("0" * self.cell, 1)

    def push(self, stack, inp, exp):
        """Add (inp, exp) next to the head, keeping the tape compressed:
        reduce inp to its primitive root, merge equal neighbours, and never
        store blank blocks at the far end of the tape."""
        if exp == 0:
            return
        root, q = primitive_root(inp, self.cell)
        inp, exp = root, exp * q
        if not stack and set(inp) == {"0"}:
            return  # blank beyond the last non-blank element is implicit
        if stack and stack[-1][0] == inp:
            stack[-1] = (inp, stack[-1][1] + exp)
        else:
            stack.append((inp, exp))

    def pop(self, stack):
        """next(T) and rest(T) in the paper: take the nearest element."""
        return stack.pop() if stack else self.blank()

    # ------------------------------------------------------------------
    # one step of block execution (Definition 8)
    # ------------------------------------------------------------------
    def step(self):
        inp, exp = self.cur
        t = self.ext(self.state, inp, self.dir)
        if t.kind == LOOPS:
            self.status = "loops"
            return
        if t.kind == "halt":
            # the head stops inside this element: write the final tape back
            self.hops += t.hops
            self.steps += 1
            if self.dir == "l":
                self.push(self.L, t.out, 1)
                self.push(self.R, inp, exp - 1)
            else:
                self.push(self.R, t.out, 1)
                self.push(self.L, inp, exp - 1)
            self.cur = None
            self.state = HALT
            self.status = "halted"
            return

        same = t.state == self.state
        out = t.out
        if self.dir == "l" and t.direction == "l":
            # case 1: leaves to the left after one copy
            self.push(self.R, inp, exp - 1)
            self.push(self.R, out, 1)
            self.cur, self.dir = self.pop(self.L), "r"
            self.hops += t.hops
        elif self.dir == "r" and t.direction == "r":
            # case 2: mirror image
            self.push(self.L, inp, exp - 1)
            self.push(self.L, out, 1)
            self.cur, self.dir = self.pop(self.R), "l"
            self.hops += t.hops
        elif self.dir == "l" and t.direction == "r":
            if same:
                # case 5 (acceleration): the same state crosses all E copies
                self.push(self.L, out, exp)
                self.cur, self.dir = self.pop(self.R), "l"
                self.hops += t.hops * exp
            else:
                # case 3: move on to the next copy
                self.push(self.L, out, 1)
                self.cur = (inp, exp - 1) if exp > 1 else self.pop(self.R)
                self.dir = "l"
                self.hops += t.hops
        else:  # self.dir == 'r' and t.direction == 'l'
            if same:
                # case 6 (acceleration), mirror image of case 5
                self.push(self.R, out, exp)
                self.cur, self.dir = self.pop(self.L), "r"
                self.hops += t.hops * exp
            else:
                # case 4
                self.push(self.R, out, 1)
                self.cur = (inp, exp - 1) if exp > 1 else self.pop(self.L)
                self.dir = "r"
                self.hops += t.hops
        self.state = t.state
        self.steps += 1

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------
    def ones(self):
        total = 0
        for stack in (self.L, self.R):
            total += sum(i.count("1") * e for i, e in stack)
        if self.cur is not None:
            total += self.cur[0].count("1") * self.cur[1]
        return total

    def tape_blocks(self):
        """Whole tape as a list of (string, exponent), left to right."""
        mid = [self.cur] if self.cur is not None else []
        return list(self.L) + mid + list(reversed(self.R))

    def expand_tape(self, limit=200):
        """The tape as a plain string (only sensible for small tapes)."""
        s = "".join(i * e for i, e in self.tape_blocks())
        return s if len(s) <= limit else s[:limit] + "..."

    def show(self):
        """Human readable block configuration, e.g.  1(001)^4 {B}[l](001)^2 1"""
        def fmt(blocks):
            parts = []
            for i, e in blocks:
                if e == 1:
                    parts.append(i)
                else:
                    parts.append("(%s)^%d" % (i, e) if len(i) > 1 else "%s^%d" % (i, e))
            return " ".join(parts)
        left = fmt(self.L)
        right = fmt(reversed(self.R))
        if self.cur is None:
            return "%s {%s} %s" % (left, self.state, right)
        return "%s {%s}[%s] %s %s" % (left, self.state, self.dir, fmt([self.cur]), right)


def run_blocks(machine, cell=1, max_steps=50_000_000, max_hops=None):
    """Run a machine with extended transitions and exponent compression."""
    eng = BlockEngine(machine, cell)
    while eng.status == "running" and eng.steps < max_steps:
        if max_hops is not None and eng.hops >= max_hops:
            break
        eng.step()
    return eng

