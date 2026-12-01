# Analysing Busy Beaver Machines in Python

CS311 Introduction to Theoretical Computer Science, individual final project (Phase 2).

**Student:** Mariam Mahmoud, ID 24030116

## The paper

James Harland, *Analysing Busy Beaver Machines (Or How to Find Ossified Ocelots)*,
arXiv:2611.17742 [cs.FL], 2026. Link: https://arxiv.org/abs/2611.17742

## What the project does

Busy beaver Turing machines halt after a huge number of steps and leave huge
numbers on the tape. The 5-state champion (Dragon 18 in the paper) runs for
47,176,870 hops and leaves 4,098 ones. Some larger machines produce numbers with
thousands of digits, so you cannot run them one hop at a time.

The paper's idea is to run the machine on a *compressed tape* and to recognise
repeating patterns so that many repetitions can be skipped in one step.
This repository implements that idea in three layers, so each can be compared
with the others:

| Layer | Where | What it does |
|---|---|---|
| 1. Naive execution | `bbm/machine.py` | One hop at a time (Section 3). The reference answer. |
| 2. Extended transitions + block tape | `bbm/blocks.py` | Tape elements are `(string, exponent)`, a machine crosses a whole block of E copies in one step (Section 4). |
| 3. Observant otters and ossified ocelots | `bbm/otter.py` | Detects the repeating shape `1^X (001)^Y 1 -> 1^(X+5) (001)^(Y-1) 1`, checks it, and skips all repetitions at once (Sections 5 and 6). |

Result for the 5-state champion with block size 3: the naive run needs 47,176,870
hops, the block engine 26,528 steps, and with otters only 330 steps. All three
give exactly the same answer (see `examples/sample_output.txt`).

## How to run

```
python -m bbm list                 # known machines
python -m bbm run BB5              # naive vs block vs block+otters, side by side
python -m bbm run BB4 --cell 1
python -m bbm otters BB5 --cell 3  # print the rules the otter detector found
python -m bbm trace BB4 --cell 1 --steps 12
python -m bbm run 1RB1LB_1LA1RZ    # any machine in bbchallenge text format
```

Machine format: one group of 3 characters per (state, symbol):
`<write symbol><L or R><next state>`, states A, B, C, ... separated by `_`,
Z is the halting state, `---` is "no transition" (the machine halts).
Example, the 5-state champion: `1RB1LC_1RC1RB_1RD0LE_1LA1LD_1RZ0LA`.

Run the tests (about 15 seconds):

```
python -m unittest discover -s tests -v
```

## Main functions

* `machine.run_naive(machine)`: hop by hop simulation on a sparse tape.
* `BlockEngine.ext(state, I, direction)` (`blocks.py`): computes and caches an extended transition (Definition 7).
* `BlockEngine.step()`: one step on block configurations, the six cases of Definition 8.
* `BlockEngine.push()`: keeps the tape compressed (merges equal neighbours, reduces `1010` to `(10)^2`).
* `OtterEngine._try_otter()`: after 3 configurations of the same shape with linear exponents, proposes a rule (observant otter, Definitions 11 and 12).
* `OtterEngine._verify()`: the shape computation check. It fits the hop count formula and finds the smallest exponent for which the rule holds.
* `OtterEngine._jump()`: the ossified ocelot transition. Re-checks the rule, then skips n repetitions and adds the hops in closed form `n*cost + slope*n(n-1)/2`.

## Test cases

`tests/test_bbm.py` contains:

* The known champions for 2, 3, 4 and 5 states (hops and ones) with all three methods and several block sizes.
* Facts from the paper about Dragon 18: the configuration at hop 131 is `{a}0 1^3 (001)^6 1`; from it the machine reaches `1^33 1` after 234 more hops; and 234 = 5Y^2 + 2XY + 3Y for X=3, Y=6.
* The extended transition `<b, 001, l, 111, l, d, 5>` from Figure 3.
* 400 random machines with 2 to 5 states: every machine that halts must give the same hops and number of ones with naive, block and otter execution.

## Sample inputs and outputs

See `examples/sample_output.txt` (generated with the commands above). Short version:

```
$ python -m bbm run BB5 --cell 3
method                             status               hops    ones  block steps  seconds
naive (1 hop per step)             halted         47,176,870    4098            -     6.78
block engine, cell=3               halted         47,176,870    4098       26,528     0.02
block + otters, cell=3             halted         47,176,870    4098          330     0.01
All three methods agree: YES
```

## Differences from the paper (simplifications)

1. **Fixed block size.** The paper allows tape elements of any length. Here the tape
   is cut into cells of `k` characters (a Marxen-Buntrock macro machine, `--cell k`)
   and then compressed with exponents. The best `k` depends on the machine
   (k=3 suits Dragon 18). With k=1 or 2 the otter patterns do not appear.
2. **Numerical check instead of a symbolic proof.** The paper proves a shape computation
   by running the machine on variable exponents such as `Y-1`. Here the rule is checked by
   running the real block engine on many concrete exponents (to fit the hop formula, to find
   the smallest valid exponent, and again right before every jump). This is not a proof,
   but wrong rules are detected: during development a rule that held only for some
   exponents was caught this way, and all results are compared with the naive simulator in the tests.
3. **Only unilinear patterns.** Progressive variables must grow by a constant (X to X+5).
   Multilinear growth such as X to 2X+1 (13 machines in the paper) is not accelerated; those machines still run correctly, just without the jump.
4. **No rotations.** The paper also treats rotated tape representations such as `1(001)^4` = `(100)^4 1`. Here the fixed cell size takes care of alignment instead.
5. **Not the 240-machine benchmark.** The paper evaluates 240 machines. Here the tests use the champions and random small machines.
6. **Hop counts include the halting transition.** This matches the published values 47,176,870 and 4,098.

## References

* J. Harland, arXiv:2611.17742 (the paper above).
* T. Rado, *On non-computable functions*, 1962 (the busy beaver problem).
* H. Marxen and J. Buntrock, *Attacking the Busy Beaver 5*, 1990 (macro machines).
* The bbchallenge.org text format for Turing machines is used for input.

