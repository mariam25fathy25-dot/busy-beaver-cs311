"""Command line interface.

    python -m bbm list
    python -m bbm run BB5                      # all three methods side by side
    python -m bbm run 1RB1LC_1RC1RB_1RD0LE_1LA1LD_1RZ0LA --cell 3
    python -m bbm otters BB5 --cell 3          # show the rules the otter finds
    python -m bbm trace BB4 --steps 12         # first block steps of a run
"""

import argparse
import sys
import time

from .blocks import BlockEngine, run_blocks
from .library import KNOWN, get
from .machine import Machine, run_naive
from .otter import OtterEngine, run_otters


def load(arg):
    if arg in KNOWN:
        return get(arg)
    return Machine(arg)


def timed(fn):
    t = time.time()
    out = fn()
    return out, time.time() - t


def cmd_list(_):
    for name, (text, hops, ones) in KNOWN.items():
        print("%-4s %-40s hops=%s ones=%s" % (name, text, format(hops, ","), ones))


def cmd_run(a):
    m = load(a.machine)
    print("Machine:", m.name, "(%d states, %d symbols)" % (m.n_states, m.n_symbols))
    print("%-34s %-8s %16s %7s %12s %8s" % ("method", "status", "hops", "ones", "block steps", "seconds"))
    r, t = timed(lambda: run_naive(m, a.max_hops))
    print("%-34s %-8s %16s %7d %12s %8.2f" % ("naive (1 hop per step)", r.status, format(r.hops, ","), r.productivity, "-", t))
    e, t = timed(lambda: run_blocks(m, a.cell))
    print("%-34s %-8s %16s %7d %12s %8.2f" % ("block engine, cell=%d" % a.cell, e.status, format(e.hops, ","), e.ones(), format(e.steps, ","), t))
    o, t = timed(lambda: run_otters(m, a.cell))
    print("%-34s %-8s %16s %7d %12s %8.2f" % ("block + otters, cell=%d" % a.cell, o.status, format(o.hops, ","), o.ones(), format(o.steps, ","), t))
    ok = (r.hops, r.productivity) == (e.hops, e.ones()) == (o.hops, o.ones()) if r.status == "halted" else None
    if ok is not None:
        print("All three methods agree:", "YES" if (r.hops, r.productivity) == (e.hops, e.ones()) and (e.hops, e.ones()) == (o.hops, o.ones()) else "NO")


def cmd_otters(a):
    m = load(a.machine)
    o = run_otters(m, a.cell)
    print("Machine %s, cell=%d: %s after %s hops (%s block steps), %d ones" %
          (m.name, a.cell, o.status, format(o.hops, ","), format(o.steps, ","), o.ones()))
    print("Rules found (observant otters verified by probe runs):")
    for line in o.log:
        if line.startswith("found") or line.startswith("rejected"):
            print("  " + line)
    print("Jumps made:", sum(1 for l in o.log if l.startswith("jump")))
    for l in [l for l in o.log if l.startswith("jump")][:a.jumps]:
        print("  " + l)


def cmd_trace(a):
    m = load(a.machine)
    e = BlockEngine(m, a.cell)
    print("%6s %10s  %s" % ("step", "hops", "configuration"))
    print("%6d %10d  %s" % (e.steps, e.hops, e.show()))
    for _ in range(a.steps):
        if e.status != "running":
            break
        e.step()
        print("%6d %10d  %s" % (e.steps, e.hops, e.show()))
    print("status:", e.status)


def main(argv=None):
    p = argparse.ArgumentParser(prog="bbm", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    for name, fn in (("run", cmd_run), ("otters", cmd_otters), ("trace", cmd_trace)):
        s = sub.add_parser(name)
        s.add_argument("machine", help="a name from 'list' or a machine string")
        s.add_argument("--cell", type=int, default=3, help="block size k of the macro machine (default 3)")
        if name == "run":
            s.add_argument("--max-hops", type=int, default=100_000_000)
        if name == "otters":
            s.add_argument("--jumps", type=int, default=8, help="how many jumps to print")
        if name == "trace":
            s.add_argument("--steps", type=int, default=15)
        s.set_defaults(fn=fn)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()

