"""
https://adventofcode.com/2026/day/5
"""

from __future__ import annotations

import collections
from collections.abc import Callable

lazy from aoc2026 import Part, Result, Solver


def solution(data: list[str], part: Part) -> Result | None:
    # parse buttons and create single-input functions
    funcs: list[Callable[..., int]] = []
    for button in (button[1:-1] for button in data[0].split()):
        match button:
            case "oct":
                funcs.append(lambda cur: int(oct(cur)[2:]))
            case "bksp":
                funcs.append(lambda cur: cur // 10)
            case _ if button.isdigit():
                funcs.append(lambda cur, a=int(button): cur * 10 + a)
            case _ if button.startswith("*") and button[1:].isdigit():
                funcs.append(lambda cur, a=int(button[1:]): cur * a)
            case _ if button.startswith("/") and button[1:].isdigit():
                funcs.append(lambda cur, a=int(button[1:]): cur // a)
            case _ if "->" in button:
                a, b = button.split("->")
                funcs.append(lambda cur, a=a, b=b: int(str(cur).replace(a, b)))
            case _:
                raise ValueError(f"unknown button: {button}")

    # for part b, cap functions to not exceed 9999
    if part == "b":
        funcs = [
            (lambda cur, func=func: out if (out := func(cur)) < 1e4 else cur)
            for func in funcs
        ]

    # BFS with node as (depth, value)
    q = collections.deque([(0, 0)])
    sum_val = 0
    seen = set()
    while q:
        depth, value = q.popleft()
        if value in seen or (part == "a" and depth > 3):
            continue
        seen.add(value)
        sum_val += value
        for func in funcs:
            q.append((depth + 1, func(value)))

    return sum_val


if __name__ == "__main__":
    solver = Solver(
        year=2026,
        day=5,
        truth_a=20_445,
        truth_b=40_091_834,
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
