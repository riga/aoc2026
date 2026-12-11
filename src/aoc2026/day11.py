"""
https://adventofcode.com/2026/day/11
"""

from __future__ import annotations

from collections.abc import Callable

from aoc2026 import Part, Result, Solver

type Op = Callable[[int], int]
type Cond = Callable[[int], bool]


def solution(data: list[str], part: Part) -> Result | None:
    # parse instructions into (operation, reverse operation, condition | None, condition range | None)
    instructions: list[tuple[Op, Op, Cond | None, slice | None]] = []
    for line in data:
        # parse operations
        match (parts := line.split())[:5]:
            case ["acc", "=", "acc", "+", n]:
                op = lambda acc, n=int(n): acc + n
                rop = lambda acc, n=int(n): acc - n
            case ["acc", "=", n, "-", "acc"]:
                op = rop = lambda acc, n=int(n): int(n) - acc
            case _:
                raise ValueError(f"unsupported: '{line}'")
        # parse conditions if any
        cond = None
        cond_range = None
        if len(parts) > 5:
            m = int(parts[8])
            gt = parts[7] == ">"
            cond = (lambda acc, m=m: acc > m) if gt else (lambda acc, m=m: acc < m)
            cond_range = slice(m + 1, None) if gt else slice(None, m)
        instructions.append((op, rop, cond, cond_range))

    # part a: pass through initial value
    if part == "a":
        val = 2026
        for op, _, cond, _ in instructions:
            if cond is None or cond(val):
                val = op(val)
        return val

    # part b: propagate allowed intervals through reverse instructions
    # (this requires some helpers to work with intervals)

    # apply an operation to an interval
    def apply(op: Op, r: slice) -> slice:
        a, b = op(r.start), op(r.stop - 1)
        return slice(a, b + 1) if a <= b else slice(b, a + 1)

    # intersect two intervals if possible, or return None
    def intersection(r1: slice, r2: slice) -> slice | None:
        start = r1.start if r2.start is None else max(r1.start, r2.start)
        stop = r1.stop if r2.stop is None else min(r1.stop, r2.stop)
        return slice(start, stop) if start < stop else None

    # subtract r2 from r1
    def difference(r1: slice, r2: slice) -> list[slice]:
        # parts of r1 outside of r2
        parts = []
        if r2.start is not None and r1.start < r2.start:
            parts.append(slice(r1.start, min(r1.stop, r2.start)))
        if r2.stop is not None and r1.stop > r2.stop:
            parts.append(slice(max(r1.start, r2.stop), r1.stop))
        return parts

    # merge intervals
    def union(ranges: list[slice]) -> list[slice]:
        merged: list[slice] = []
        for r in sorted(ranges, key=lambda r: r.start):
            if merged and r.start <= merged[-1].stop:
                merged[-1] = slice(merged[-1].start, max(merged[-1].stop, r.stop))
            else:
                merged.append(r)
        return merged

    # start propagating in reverse
    intervals = [slice(2026, 2027)]
    for _, rop, _, cond_range in instructions[::-1]:
        new_intervals: list[slice] = []
        for itv in intervals:
            if cond_range is None:
                # just apply
                new_intervals.append(apply(rop, itv))
            else:
                # independent of the operation, the part of the interval outside the condition range is always included
                new_intervals.extend(difference(itv, cond_range))
                # apply the operation to the interval and keep the intersection with the condition range
                if (r := intersection(apply(rop, itv), cond_range)) is not None:
                    new_intervals.append(r)
        # streamline intervals for next iteration
        intervals = union(new_intervals)

    # just count individual values
    return sum(itv.stop - itv.start for itv in intervals)


if __name__ == "__main__":
    Solver(
        year=2026,
        day=11,
        truth_a=9_201_697_943_388,
        truth_b=162_176_449_077_284,
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
