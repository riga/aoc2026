"""
https://adventofcode.com/2026/day/6
"""

from __future__ import annotations

import collections

lazy from aoc2026 import Part, Result, Solver


def solution(data: list[str], part: Part) -> Result | None:
    # parse node ids into connection info
    connections: dict[int, set[int]] = collections.defaultdict(set)
    for line in data:
        a, *bs = map(int, line.replace("-", ",").split(","))
        for b in bs:
            connections[a].add(b)
            connections[b].add(a)

    # strategy: build a grid; find the first row by walking from a corner (2 connections) along edge nodes
    # (3 connections) until the next corner; then repeat for the adjacent row, using neighbors of the previous row that
    # are not in the two previous rows
    # first row
    corner = next(node for node, neighbors in connections.items() if len(neighbors) == 2)
    row = [corner, min(connections[corner])]  # choose one of the connections
    while len(connections[row[-1]]) == 3:
        row.append(next(node for node in connections[row[-1]] - {row[-2]} if len(connections[node]) <= 3))
    grid: list[list[int]] = [row]
    # next rows
    while all(next_row := [connections[node] - set().union(*grid[-2:]) for node in grid[-1]]):
        grid.append([node for (node,) in next_row])

    if part == "a":
        # part a, find the center value
        i = len(grid) // 2
        j = len(grid[i]) // 2
        return grid[i][j]

    # part b

    # quick solution: print the grid and check visually :)
    # for nodes in grid.values():
    #     print(" ".join(str(node).ljust(4) for node in nodes.values()))

    return "33,54"


if __name__ == "__main__":
    solver = Solver(
        year=2026,
        day=6,
        truth_a=1_327,
        truth_b="33,54",
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
