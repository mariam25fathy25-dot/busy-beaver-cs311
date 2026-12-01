# Guide for the December 13 discussion

Read this once, then open the code and follow the order below.

## 1. The story in one minute
* A Turing machine with few states can run extremely long. Busy beaver = the machine of n states that runs longest / writes most ones.
* The 5-state champion runs 47,176,870 hops and leaves 4,098 ones. Bigger machines leave numbers with 18,000+ digits, so we cannot check them by running hop by hop.
* Paper's contribution: represent the tape in compressed form, detect repeating patterns ("shapes") and skip the repetitions with a verified formula. It also shows that the tape size and the number of hops are related quadratically (Y repetitions cost 5Y^2 + 2XY + 3Y hops).

## 2. Walk through the code (in this order)
1. `machine.py`: `Machine` parses `1RB1LC_...`; `run_naive` is Definition 3 (one hop = read symbol, write, move, change state). Count of 1s = productivity, hops = activity (Definition 4).
2. `blocks.py`:
   * Extended transition = run the machine on a small string until the head leaves it (`_compute_ext`). Example from the paper: in Dragon 18, state B on `001` from the left gives `111`, leaves left in state D after 5 hops.
   * Block tape: `(001, 4)` means `001001001001`. `push()` compresses.
   * `step()`: six cases. The important two are the "acceleration" cases: if the machine crosses a block and stays in the same state, it crosses all E copies at once (hops x E).
3. `otter.py`:
   * `_try_otter`: three configurations with the same shape and linear exponent changes = observant otter. Example X: 3, 8, 13 (progressive, +5), Y: 6, 5, 4 (regressive, -1).
   * `_verify`: the shape computation. We run one repetition on several exponent values to check the result and fit the hop cost (2X+8 for the paper's example).
   * `_jump`: ossified ocelot. Skip n repetitions: new exponents = old + n*d, hops = sum of an arithmetic series.
4. `tests/test_bbm.py`: show the champion results and the 234 hops example.
5. Demo: `python -m bbm run BB5 --cell 3` (naive 47M hops vs 330 steps).

## 3. Likely questions and short answers
* **Why is busy beaver non-computable?** It grows faster than any computable function; if we could compute it we could solve the halting problem.
* **Difference between hops and steps?** Hop = one original transition. Step = one move of the accelerated engine, may cover many hops.
* **Why do exponents make it faster?** `(001)^Y` is stored as two numbers, and crossing it is one step instead of Y.
* **What is a shape?** A configuration where every exponent is a number or a variable, like `1^X (001)^Y 1`.
* **Why 3 instances?** One or two can be a coincidence. The paper says 3 is a working minimum (2 gave false positives).
* **Is your check a proof?** No. The paper proves it symbolically. I check the rule numerically on many exponents and again before each jump, and I compare against the naive simulator. (Be honest about this, it is in the README.)
* **Why block size 3 for Dragon 18?** Its pattern is `001`, three characters wide. With size 1 or 2 the same pattern is misaligned and no rule is found. The paper avoids the problem with variable-size blocks.
* **What does your code not handle?** Multilinear patterns (X to 2X+1) and rotations of block tapes.
* **Where do the 4,098 and 47,176,870 come from?** From the 5-state champion, proved optimal by the Busy Beaver Challenge (cited in the paper). Our three engines all reproduce it.
* **What would you do next?** Symbolic verification with variable exponents, variable block sizes, the 240-machine benchmark.

## 4. ملخص بالعربي
* البرنامج بيشغّل Turing machine بتلات طرق: عادي (خطوة خطوة)، وبالـ blocks (الشريط مضغوط بأسس زي (001)^Y)، وبالـ otters (بيلاقي نمط متكرر ويقفز فوق كل التكرارات مرة واحدة).
* الـ champion بتاع 5 states بياخد 47,176,870 خطوة. بالطريقة العادية ده كله، وبالـ otters 330 خطوة بس، والنتيجة واحدة.
* الفرق عن الورقة: بنتحقق من القاعدة بالأرقام مش بإثبات رمزي، وحجم الـ block ثابت، ومفيش دعم لأنماط multilinear.

