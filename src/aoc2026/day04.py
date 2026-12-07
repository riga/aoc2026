"""
https://adventofcode.com/2026/day/4
"""

from __future__ import annotations

lazy from aoc2026 import Part, Result, Solver


def solution(data: list[str], part: Part) -> Result | None:
    # merge barcodes into a single one for part b
    if part == "b":
        data = ["".join(data)]

    # sum over barcodes
    n_sum = 0
    for barcode in data:
        # determine unique characters
        unique_chars = set(barcode) - {"?"}

        # the sequence must contain every known char at least once
        n_min = max(len(unique_chars), 1)
        n_max = len(barcode)

        # try each possible sequence length
        for n in range(n_min, n_max + 1):
            # in repeating sequences, the characters at positions (i, i+n, i+2n, ...) must be identical or a placeholder
            # so test if their set (without placeholder) is at most of size 1
            if all(
                len(set(barcode[i::n]) - {"?"}) <= 1
                for i in range(n)
            ):
                n_sum += n
                break

    return n_sum


if __name__ == "__main__":
    solver = Solver(
        year=2026,
        day=4,
        truth_a=7_874,
        truth_b=1_772,
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
