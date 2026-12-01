"""Shape computations, observant otters and ossified ocelots (Sections 5-6).

What the paper does, in plain words
-----------------------------------
While the block engine runs, the machine often repeats the same *shape* of
configuration again and again with different exponents, e.g. for Dragon 18

    {a}0{r} 1^X (001)^Y 1      with (X, Y) = (3, 6), (8, 5), (13, 4), ...

Here X grows by 5 each time and Y shrinks by 1 (a "progressive" and a
"regressive" variable). Once we have seen 3 such configurations in a row (an
*observant otter* sequence) we guess the general rule

    1^X (001)^Y 1  ->  1^(X+5) (001)^(Y-1) 1     taking 2X+8 hops,

and (the 'shape computation') check it holds for any X and Y>=1. After that we
can jump over ALL the repetitions at once (an *ossified ocelot* transition):
Y repetitions turn X into X+5Y and take 5Y^2 + 2XY + 3Y hops.

What we simplify
----------------
The paper PROVES a shape computation symbolically (it runs the machine on
variable exponents such as X and Y-1). Here we instead VERIFY it numerically:
we run the real block engine on many concrete instances of the shape (probe
runs) and check the predicted result and hop count every time. This is not a
proof, but it catches wrong guesses and all results are cross-checked against
the naive simulator in the tests. Only unilinear sequences are supported
(progressive variables grow by a constant, m = 1 in Definition 12); the paper's
13 multilinear machines (growth like 2X+1) are not accelerated.
"""

from .blocks import BlockEngine

MIN_INSTANCES = 3  # the paper's 'working minimum' of matching configurations
PROBE_STEP_LIMIT = 5000


def config_key(eng):
    """The shape: everything except the exponents."""
    return (
        eng.state,
        eng.dir,
        tuple(i for i, _ in eng.L),
        eng.cur[0],
        tuple(i for i, _ in eng.R),
    )


def config_exps(eng):
    """The exponent vector: left elements, reference element, right elements."""
    return tuple([e for _, e in eng.L] + [eng.cur[1]] + [e for _, e in eng.R])


class Otter:
    """A verified rule: shape S --> target, with hop-count formula.

    cost(x) = base + sum(coef[i] * x[i]) is the number of hops of ONE
    repetition starting from exponents x; d[i] is the change of exponent i
    per repetition (positive = progressive, negative = regressive)."""

    def __init__(self, key, d, base_exps, base_cost, coef, thresholds):
        self.key = key
        self.d = d
        self.coef = coef
        self.const = base_cost - sum(c * x for c, x in zip(coef, base_exps))
        self.thresholds = thresholds  # {index: smallest exponent allowed}
        self.uses = 0

    def cost(self, x):
        return self.const + sum(c * v for c, v in zip(self.coef, x))

    def repetitions(self, x):
        """How many times in a row the rule applies from exponents x."""
        n = None
        for i, t in self.thresholds.items():
            l = -self.d[i]
            k = (x[i] - t) // l + 1 if x[i] >= t else 0
            n = k if n is None else min(n, k)
        return n or 0

    def total_hops(self, x, n):
        """Hops of n repetitions: an arithmetic series, so closed form."""
        slope = sum(c * di for c, di in zip(self.coef, self.d))
        return n * self.cost(x) + slope * n * (n - 1) // 2

    def after(self, x, n):
        return tuple(v + n * di for v, di in zip(x, self.d))


def variable_names(d):
    names = {}
    letters = iter("XYZUVWPQRST")
    for i, di in enumerate(d):
        if di != 0:
            names[i] = next(letters)
    return names


def describe(key, d, x=None):
    """Printable shape and target, left to right, e.g.
    '{A}[r] 000 100 (001)^X (111)^Y'  and  '... (001)^(X-3) (111)^(Y+5)'."""
    state, direction, left, cur, right = key
    names = variable_names(d)
    n_left = len(left)
    # tape order, left to right: Left stack, reference element, Right stack
    # (the Right stack keeps its nearest element last, so it is reversed here)
    order = list(range(n_left)) + [n_left] + list(range(n_left + len(right), n_left, -1))
    strings = list(left) + [cur] + list(right)
    base = x if x is not None else [1] * len(strings)

    def render(changed):
        out = []
        for i in order:
            s = strings[i]
            if i in names:
                e = names[i] + ("%+d" % d[i] if changed else "")
                e = "(%s)" % e if changed else e
            else:
                e = str(base[i])
            piece = s if e == "1" else ("(%s)^%s" % (s, e) if len(s) > 1 else "%s^%s" % (s, e))
            if i == n_left:
                piece = "{%s}[%s] %s" % (state, direction, piece)
            out.append(piece)
        return " ".join(out)

    return render(False), render(True)


class OtterEngine(BlockEngine):
    """BlockEngine that spots otter patterns and jumps over them."""

    def __init__(self, machine, cell=1, accelerate=True):
        super().__init__(machine, cell)
        self.accelerate = accelerate
        self.hist = {}  # shape -> last few (exps, hops) instances
        self.fails = {}
        self.otters = {}  # shape -> verified Otter
        self.log = []  # one line per jump, for the demo output

    # ---- running -----------------------------------------------------
    def step(self):
        super().step()
        if self.status != "running" or not self.accelerate:
            return
        key = config_key(self)
        exps = config_exps(self)
        otter = self.otters.get(key)
        if otter is not None and self._jump(key, otter, exps):
            return
        h = self.hist.setdefault(key, [])
        h.append((exps, self.hops))
        if len(h) > MIN_INSTANCES:
            h.pop(0)
        if len(h) == MIN_INSTANCES and key not in self.otters and self.fails.get(key, 0) < 3:
            self._try_otter(key, h)
        if len(self.hist) > 20000:
            self.hist.clear()

    # ---- detection: observant otter sequence ---------------------------
    def _try_otter(self, key, h):
        (x1, h1), (x2, h2), (x3, h3) = h
        d = tuple(b - a for a, b in zip(x1, x2))
        if d != tuple(b - a for a, b in zip(x2, x3)):
            return  # not linear: no pattern (yet)
        if not any(di < 0 for di in d):
            return  # nothing regressive: repetition would never end
        otter = self._verify(key, d, x3)
        if otter is None:
            self.fails[key] = self.fails.get(key, 0) + 1
            return
        self.otters[key] = otter
        shape, target = describe(key, d, x=x3)
        self.log.append("found otter: %s  -->  %s   [hops/rep = %s]"
                        % (shape, target, self._cost_text(otter, d)))

    @staticmethod
    def _cost_text(otter, d):
        names = variable_names(d)
        terms = ["%d%s" % (c, names[i]) for i, c in enumerate(otter.coef) if c and i in names]
        return " + ".join(terms + [str(otter.const)]) if terms or otter.const else "0"

    # ---- shape computation (numerical check) ---------------------------
    def _probe(self, key, exps):
        """Run ONE repetition from the given shape and exponents.
        Returns (exponents_after, hops) or None if the shape is not reached
        again (halt, different shape, too long)."""
        sim = BlockEngine(self.m, self.cell)
        sim._ext = self._ext  # share the cache of extended transitions
        state, direction, left, cur, right = key
        nl = len(left)
        sim.L = [(s, exps[i]) for i, s in enumerate(left)]
        sim.cur = (cur, exps[nl])
        sim.R = [(s, exps[nl + 1 + i]) for i, s in enumerate(right)]
        sim.state, sim.dir = state, direction
        for _ in range(PROBE_STEP_LIMIT):
            sim.step()
            if sim.status != "running":
                return None
            if config_key(sim) == key:
                return config_exps(sim), sim.hops
        return None

    def _check(self, key, d, x):
        r = self._probe(key, x)
        if r is None:
            return None
        after, hops = r
        if after != tuple(v + di for v, di in zip(x, d)):
            return None
        return hops

    def _verify(self, key, d, x3):
        n = len(x3)
        moving = [i for i in range(n) if d[i] != 0]
        base = self._check(key, d, x3)
        if base is None:
            return None
        # 1. fit hops = const + sum(coef * x): perturb each variable by one
        coef = [0] * n
        for i in moving:
            x = list(x3)
            x[i] += 1
            c = self._check(key, d, tuple(x))
            if c is None:
                return None
            coef[i] = c - base
        otter = Otter(key, d, x3, base, coef, {})
        # 2. test the formula on other instances (two perturbations)
        for bump in (1, 2):
            x = tuple(v + bump * (i + 1) if i in moving else v for i, v in enumerate(x3))
            c = self._check(key, d, x)
            if c is None or c != otter.cost(x):
                return None
        # 3. find the smallest value of each regressive variable where it works
        for i in moving:
            if d[i] > 0:
                continue
            l = -d[i]
            start = x3[i] % l
            while start < 1:
                start += l
            found = None
            for q in range(0, 12):
                v = start + q * l
                if v > x3[i]:
                    break
                ok = True
                for w in (v, v + l, v + 2 * l):
                    x = list(x3)
                    x[i] = w
                    if w > x3[i]:
                        x[i] = x3[i]
                    c = self._check(key, d, tuple(x))
                    if c is None or c != otter.cost(x):
                        ok = False
                        break
                if ok:
                    found = v
                    break
            if found is None:
                return None
            otter.thresholds[i] = found
        return otter

    # ---- ossified ocelot: jump over all repetitions --------------------
    def _jump(self, key, otter, exps):
        n = otter.repetitions(exps)
        if n < 2:
            return False
        # Re-check the rule on THIS instance before trusting it: the first and
        # the last repetition we are about to skip (and the middle one). A rule
        # whose conditions are linear inequalities holds on the whole range
        # exactly when it holds at the two ends, so this catches rules that
        # only worked for the exponents seen when they were found.
        for j in sorted({0, n // 2, n - 1}):
            x = otter.after(exps, j)
            if self._check(key, otter.d, x) != otter.cost(x):
                del self.otters[key]
                self.fails[key] = self.fails.get(key, 0) + 1
                self.log.append("rejected a rule at jump time (it only held for some exponents)")
                return False
        self.hops += otter.total_hops(exps, n)
        new = otter.after(exps, n)
        nl = len(self.L)
        self.L = [(s, new[i]) for i, (s, _) in enumerate(self.L)]
        self.cur = (self.cur[0], new[nl])
        self.R = [(s, new[nl + 1 + i]) for i, (s, _) in enumerate(self.R)]
        self.steps += 1
        otter.uses += 1
        if len(self.log) < 400:
            self.log.append("jump: %d repetitions at once, +%d hops" % (n, otter.total_hops(exps, n)))
        self.hist.pop(key, None)
        return True


def run_otters(machine, cell=1, max_steps=5_000_000, accelerate=True):
    eng = OtterEngine(machine, cell, accelerate)
    while eng.status == "running" and eng.steps < max_steps:
        eng.step()
    return eng

