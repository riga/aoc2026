"""
https://adventofcode.com/2026/day/1
"""

from __future__ import annotations

import collections
import functools
import operator

lazy from aoc2026 import Part, Result, Solver


def solution(data: list[str], part: Part) -> Result | None:
    # count occurrences
    counts = collections.Counter(map(int, data))

    # sort (id,count) pairs
    sign = -1 if part == "a" else 1
    pairs = sorted(counts.items(), key=lambda pair: sign * pair[1])

    # multiply first three ids
    prod = functools.reduce(operator.mul, (pair[0] for pair in pairs[:3]))

    return prod


if __name__ == "__main__":
    Solver(
        year=2026,
        day=1,
        truth_a=33_712_536,
        truth_b=39_373_224,
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
