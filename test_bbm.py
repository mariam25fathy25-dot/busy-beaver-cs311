import random
import unittest

from bbm.blocks import BlockEngine, run_blocks, primitive_root
from bbm.library import KNOWN, get
from bbm.machine import Machine, run_naive
from bbm.otter import Otter, run_otters


def naive_tape_at(machine, n):
    """State, head position and tape after exactly n hops (naive)."""
    tape, state, pos = {}, "A", 0
    for _ in range(n):
        new, out, d = machine.delta[(state, tape.get(pos, "0"))]
        tape[pos] = out
        pos += 1 if d == "r" else -1
        state = new
    return state, pos, tape


class TestMachine(unittest.TestCase):
    def test_parse(self):
        m = Machine("1RB1LB_1LA1RZ")
        self.assertEqual(m.n_states, 2)
        self.assertEqual(m.delta[("A", "0")], ("B", "1", "r"))
        self.assertEqual(m.delta[("B", "1")], ("Z", "1", "r"))

    def test_bad_row(self):
        with self.assertRaises(ValueError):
            Machine("1RB1LB_1LA")

    def test_undefined_transition_halts(self):
        r = run_naive(Machine("1RB---_1LA1RB"))
        self.assertEqual(r.status, "halted")

    def test_non_halting_machine_hits_limit(self):
        r = run_naive(Machine("1RA1RA"), max_hops=1000)
        self.assertEqual(r.status, "running")


class TestKnownChampions(unittest.TestCase):
    def check(self, result_hops, result_ones, name):
        _, hops, ones = KNOWN[name]
        self.assertEqual(result_hops, hops, name)
        self.assertEqual(result_ones, ones, name)

    def test_naive(self):
        for name in ("BB2", "BB3", "BB4", "BB5"):
            r = run_naive(get(name))
            self.assertEqual(r.status, "halted")
            self.check(r.hops, r.productivity, name)

    def test_block_engine_all_cell_sizes(self):
        for name in ("BB2", "BB3", "BB4", "BB5"):
            for cell in (1, 2, 3, 4):
                e = run_blocks(get(name), cell=cell)
                self.assertEqual(e.status, "halted")
                self.check(e.hops, e.ones(), name)

    def test_otter_engine(self):
        for name in ("BB2", "BB3", "BB4", "BB5"):
            for cell in (1, 3, 6):
                e = run_otters(get(name), cell=cell)
                self.assertEqual(e.status, "halted", (name, cell))
                self.check(e.hops, e.ones(), name)

    def test_otters_make_bb5_fast(self):
        plain = run_blocks(get("BB5"), cell=3)
        fast = run_otters(get("BB5"), cell=3)
        self.assertLess(fast.steps, plain.steps / 10)
        self.assertTrue(fast.otters)


class TestPaperExamples(unittest.TestCase):
    """Facts stated in Section 5 of the paper about Dragon 18."""

    def test_configuration_at_hop_131(self):
        state, pos, tape = naive_tape_at(get("BB5"), 131)
        lo = min(tape)
        text = "".join(tape.get(i, "0") for i in range(min(lo, pos), max(tape) + 1))
        self.assertEqual(state, "A")
        self.assertEqual(text, "0" + "111" + "001" * 6 + "1")  # {a}0 1^3 (001)^6 1

    def test_234_hops_from_X3_Y6(self):
        X, Y = 3, 6
        self.assertEqual(5 * Y * Y + 2 * X * Y + 3 * Y, 234)
        state, pos, tape = naive_tape_at(get("BB5"), 365)
        text = "".join(tape.get(i, "0") for i in range(min(tape) - 1, max(tape) + 1))
        self.assertEqual(state, "A")
        self.assertEqual(text.strip("0"), "1" * (X + 5 * Y) + "1")  # 1^(X+5Y) 1
        self.assertEqual(365 - 131, 234)

    def test_formula_5Y2_2XY_3Y_matches_the_series(self):
        # one repetition costs 2X+8 hops and X grows by 5 each time
        for X in range(0, 20, 3):
            for Y in range(1, 15):
                total = sum(2 * (X + 5 * j) + 8 for j in range(Y))
                self.assertEqual(total, 5 * Y * Y + 2 * X * Y + 3 * Y)

    def test_otter_closed_form_series(self):
        # same rule written as an Otter object: cost = 2X + 8, X += 5, Y -= 1
        key = ("A", "r", ("1",), "001", ("1",))
        o = Otter(key, (5, -1, 0), (3, 6, 1), 2 * 3 + 8, [2, 0, 0], {1: 1})
        self.assertEqual(o.repetitions((3, 6, 1)), 6)
        self.assertEqual(o.total_hops((3, 6, 1), 6), 234)
        self.assertEqual(o.after((3, 6, 1), 6), (33, 0, 1))

    def test_dragon18_extended_transition(self):
        # Figure 3: <b, 001, l, 111, l, d, 5>
        eng = BlockEngine(get("BB5"), cell=3)
        t = eng.ext("B", "001", "l")
        self.assertEqual((t.out, t.direction, t.state, t.hops), ("111", "l", "D", 5))


class TestBlocks(unittest.TestCase):
    def test_primitive_root(self):
        self.assertEqual(primitive_root("1010", 1), ("10", 2))
        self.assertEqual(primitive_root("111", 1), ("1", 3))
        self.assertEqual(primitive_root("001", 1), ("001", 1))
        self.assertEqual(primitive_root("1111", 2), ("11", 2))

    def test_block_tape_matches_naive_tape(self):
        m = get("BB4")
        e = BlockEngine(m, cell=1)
        while e.status == "running":
            e.step()
        _, _, tape = naive_tape_at(m, 107)
        self.assertEqual(sum(1 for v in tape.values() if v == "1"), e.ones())


class TestRandomMachines(unittest.TestCase):
    """The accelerated engines must agree with the naive simulator."""

    @staticmethod
    def random_machine(rng, n_states):
        rows = []
        for _ in range(n_states):
            row = ""
            for _sym in range(2):
                if rng.random() < 0.05:
                    row += "---"
                else:
                    target = rng.choice([chr(65 + i) for i in range(n_states)] + ["Z"])
                    row += rng.choice("01") + rng.choice("LR") + target
            rows.append(row)
        return Machine("_".join(rows))

    def test_agreement(self):
        rng = random.Random(311)
        compared = 0
        for _ in range(400):
            m = self.random_machine(rng, rng.choice([2, 3, 4, 5]))
            ref = run_naive(m, max_hops=20_000)
            if ref.status != "halted":
                continue
            for cell in (1, 2, 3):
                e = run_blocks(m, cell=cell)
                self.assertEqual((e.status, e.hops, e.ones()), ("halted", ref.hops, ref.productivity), (m.text, cell))
                o = run_otters(m, cell=cell)
                self.assertEqual((o.status, o.hops, o.ones()), ("halted", ref.hops, ref.productivity), (m.text, cell))
            compared += 1
        self.assertGreater(compared, 50)


if __name__ == "__main__":
    unittest.main()
