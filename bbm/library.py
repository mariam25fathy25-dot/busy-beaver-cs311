"""Well-known machines. Expected values are the published champion results
(productivity = number of 1s left on the tape, activity = number of hops)."""

from .machine import Machine

# name: (machine text, expected hops, expected ones)
KNOWN = {
    "BB2": ("1RB1LB_1LA1RZ", 6, 4),
    "BB3": ("1RB1RZ_1LB0RC_1LC1LA", 21, 5),
    "BB4": ("1RB1LB_1LA0LC_1RZ1LD_1RD0RA", 107, 13),
    # The 5-state champion; "Dragon 18" in the paper (Figure 3).
    "BB5": ("1RB1LC_1RC1RB_1RD0LE_1LA1LD_1RZ0LA", 47_176_870, 4098),
}


def get(name):
    text, _, _ = KNOWN[name]
    return Machine(text, name)

