"""
https://adventofcode.com/2026/day/2
"""

from __future__ import annotations

import itertools

lazy from aoc2026 import Part, Result, Solver


def solution(data: list[str], part: Part) -> Result | None:
    # repeating waypoint sequence and starting point
    start = "r"
    waypoints = "roygbv"

    # precompute distances
    distances: dict[tuple[str, str], int] = {
        (waypoints[i], waypoints[j]): ((j - i) % len(waypoints)) if j != i else len(waypoints)
        for i, j in itertools.product(range(len(waypoints)), repeat=2)
    }

    # get the program to run
    prog = list(data[0])

    # re-order for part b
    if part == "b":
        # since we start at the first waypoint, its color must be repeated first, followed by the remaining ones in
        # reverse order to maximize travel distance
        order = waypoints[0] + waypoints[1:][::-1]
        prog = sorted(prog, key=order.index)

    # compute sum of pairwise distances, accounting for the starting point
    return sum(distances[pair] for pair in itertools.pairwise([start, *prog]))


if __name__ == "__main__":
    solver = Solver(
        year=2026,
        day=2,
        truth_a=3_697,
        truth_b=6_109,
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
