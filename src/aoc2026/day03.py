"""
https://adventofcode.com/2026/day/3
"""

from __future__ import annotations

lazy from aoc2026 import Part, Result, Solver


def solution(data: list[str], part: Part) -> Result | None:
    # grid dimensions
    height = len(data)
    width = len(data[0])

    # grid directions
    R, L, D, U = 1, -1, 1j, -1j

    # parse into complex plane points (real: horizontal, imag: vertical)
    points = {
        complex(real, imag)
        for imag, row in enumerate(data)
        for real, c in enumerate(row)
        if c == "#"
    }

    # count squares
    n_squares = 0
    if part == "a":
        for p in points:
            # loop over possible square edge lengths, restricted by both dims
            for n in range(1, int(min(width - p.real, height - p.imag))):
                if (
                    p + n * R in points and
                    p + n * D in points and
                    p + n * R + n * D in points
                ):
                    n_squares += 1
    else:  # b
        for p1 in points:
            # loop over possible rectangle edge lengths
            for n in range(1, height - int(p1.imag)):
                # loop over possible combinations of horizontal and vertical lengths of the rectangle edge
                x_min = max(1, n - int(p1.real))
                x_max = min(width - int(p1.real), n + 1)
                for x in range(x_min, x_max):
                    y = n - x
                    if (
                        (p2 := p1 + x * R + y * D) in points and
                        (p3 := p2 + x * D + y * L) in points and
                        p3 + x * L + y * U in points
                    ):
                        n_squares += 1

    return n_squares


if __name__ == "__main__":
    solver = Solver(
        year=2026,
        day=3,
        truth_a=309,
        truth_b=1_321,
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
