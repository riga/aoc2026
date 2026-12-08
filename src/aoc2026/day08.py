"""
https://adventofcode.com/2026/day/8
"""

from __future__ import annotations

import math

from aoc2026 import Part, Result, Solver


def solution(data: list[str], part: Part) -> Result | None:
    # parse input
    seed = data[0].split()[-1]
    start = int(data[1].split()[-1]) + (100_000_000_000_000 if part == "b" else 0)
    length = int(data[2].split()[-1])
    n = len(seed)

    # strategy: instead of building the password, use the deterministic rules of the algorithm to trace back from which
    # position in seed any final password position came from; this uses that after step i, the password length is
    # n + i * (i - 1) / 2, so the step number can be inferred for some final position, and the reverse of the pw rule
    # can be applied iteratively
    pw = ""
    for idx in range(start - 1, start - 1 + length):
        # loop through steps until the position is within the seed
        while idx >= n:
            # determine step index and position of the character using the growth formula from above:
            # n + i * (i - 1) / 2 <= idx, and we want the largest i, so i_max = (1 + sqrt(1 + 8 * (idx - n))) / 2
            i = (1 + math.floor(math.sqrt(1 + 8 * (idx - n)))) // 2
            # find the offset within the block, which is "rest" of the inequality
            offset = idx - (n + i * (i - 1) // 2)
            # do a single backwards step
            idx = 2 * (i - 1) - offset
        pw += seed[idx]

    return pw


if __name__ == "__main__":
    solver = Solver(
        year=2026,
        day=8,
        truth_a="kmtfcdmtqtqwcdmk",
        truth_b="cftmkfqwmdcmkfqw",
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
