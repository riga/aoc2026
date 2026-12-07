"""
https://adventofcode.com/2026/day/7
"""

from __future__ import annotations

import numpy as np

lazy from aoc2026 import Part, Result, Solver


def solution(data: list[str], part: Part) -> Result | None:
    # parse location instructions into
    # - a mapping of location names to increasing indices
    # - a list of constraints in the form of (coefficients, complex number) with coefficients chosen to encode the type
    #   of relation between the locations in the coefficiens, e.g.
    #   ({loc: 1}, xy)                    -> known location
    #   ({loc: 1, ref: -1}, d)            -> same as "loc - ref = d <=> loc = ref + d"
    #   ({loc: 2, ref1: -1, ref2: -1}, 0) -> same as "2 loc - ref1 - ref2 = 0 <=> loc = (ref1 + ref2) / 2"
    indices: dict[str, int] = {}
    idx = lambda name: indices.setdefault(name, len(indices))
    constraints: list[tuple[dict[int, int], complex]] = []
    for line in data:
        match line.replace(",", " ").split():
            case [name, "is", "at", x, y]:
                constraints.append(({idx(name): 1}, complex(int(x), int(y))))
            case [name, "is", dx, dy, "from", r]:
                constraints.append(({idx(name): 1, idx(r): -1}, complex(int(dx), int(dy))))
            case [name, "is", "between", a, "and", b]:
                constraints.append(({idx(name): 2, idx(a): -1, idx(b): -1}, 0))
            case _:
                raise ValueError(f"unsupported: '{line}'")

    # set up system A @ x = y, and solve for x
    A = np.zeros((len(constraints), len(indices)))  # (C, I)
    y = np.zeros(len(constraints), dtype=complex)  # (C, 1)
    for i, (coeffs, c) in enumerate(constraints):
        for j, v in coeffs.items():
            A[i, j] += v
        y[i] = c
    x = np.linalg.lstsq(A, y)  # (I, 1)

    # lookup at the requested location
    loc = x[0][idx("SHOVEL" if part == "a" else "X")]
    return round(loc.real), round(loc.imag)


if __name__ == "__main__":
    solver = Solver(
        year=2026,
        day=7,
        truth_a=(10599, 11485),
        truth_b=(14464, 16258),
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
