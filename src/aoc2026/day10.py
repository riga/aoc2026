"""
https://adventofcode.com/2026/day/10
"""

from __future__ import annotations

import collections
import dataclasses
import heapq
import itertools
from typing import Any, Self

from aoc2026 import Part, Result, Solver

directions = (1, -1, 1j, -1j)


@dataclasses.dataclass
class Maze:
    fields: set[complex]
    start: complex
    end: complex

    @classmethod
    def from_lines(cls, lines: list[str]) -> Self:
        fields: set[complex] = set()
        start: complex = -1
        end: complex = -1
        for v, line in enumerate(lines):
            for h, c in enumerate(line):
                f = complex(h, v)
                if c != "#":
                    fields.add(f)
                if c == "@":
                    start = f
                elif c == "S":
                    end = f
        assert start != -1, "start not found"
        assert end != -1, "end not found"
        return cls(fields, start, end)


def solution(data: list[str], part: Part) -> Result | None:
    # parse into mazes
    mazes: list[list[Maze]] = []
    in_block = False
    maze_lines: list[str] = []
    for line in data:
        maze_lines.append(line)
        if set(line) == {"#"}:
            if in_block:
                # divide into mazes at vertical walls
                wall_indices = [i for i in range(len(maze_lines[0])) if {line[i] for line in maze_lines} == {"#"}]
                mazes.append([
                    Maze.from_lines([line[i:j + 1] for line in maze_lines])
                    for i, j in itertools.pairwise(wall_indices)
                ])
                # restart
                maze_lines = []
                in_block = False
            else:
                in_block = True

    # helper to solve a maze with plain BFS
    def solve_single(maze: Maze) -> int:
        # payload: current pos, steps taken
        q = collections.deque([(maze.start, 0)])
        seen: set[complex] = set()
        while q:
            pos, steps = q.popleft()
            if pos == maze.end:
                return steps
            seen.add(pos)
            # get next locations, prefering shortest paths
            next_positions = [
                (n, steps + 1)
                for d in directions
                if (n := pos + d) in maze.fields and n not in seen
            ]
            next_positions.sort(key=lambda p: -p[1])
            q.extendleft(next_positions)
        assert False, "no path found"

    # helper to solve multiple mazes in broadcast style with A*
    def solve_broadcast(mazes: list[Maze]) -> int:
        # strategy:
        # - the playload for the A* heap will be (heuristic estimate, steps so far, state)
        # - the state will be a tuple of the current positions in all mazes
        # - a tuple subclass is needed to satistfy comparability, as we use complex numbers

        class State(tuple):
            def __lt__(self, other: Any) -> bool:
                # arbitrary decision as it serves only as a tie-breaker in the heap if the heuristic and steps are equal
                return False

        # heuristic function as the maximum of straight distances (no diagonal moves) from all current maze positions to
        # their respective ends (as a lower boundary on the remaining steps needed to reach the end on all mazes)
        def heuristic(state: tuple[complex, ...]) -> float:
            distances = ((maze.end - pos) for maze, pos in zip(mazes, state))
            return max((abs(dist.real) + abs(dist.imag)) for dist in distances)

        # create the heap and start the search
        start = State(maze.start for maze in mazes)
        end = State(maze.end for maze in mazes)
        heap: list[tuple[float, int, State]] = [(heuristic(start), 0, start)]
        best_steps = {start: 0}
        while heap:
            _, steps, state = heapq.heappop(heap)
            if state == end:
                return steps
            # discard state with number of steps that already exceeds the best
            if steps > best_steps[state]:
                continue
            # populate next states
            for d in directions:
                next_state = State(
                    n if (n := pos + d) in maze.fields else pos  # walk or stay
                    for maze, pos in zip(mazes, state)
                )
                steps_ = steps + 1
                # only consider this next state if it improves the best known steps for it
                if steps_ < best_steps.get(next_state, steps_ + 1):
                    best_steps[next_state] = steps_
                    heapq.heappush(heap, (steps_ + heuristic(next_state), steps_, next_state))
        assert False, "no instruction sequence found"

    # solve each maze and calculate result
    prod_steps = 1
    for mazes_ in mazes:
        prod_steps *= sum(map(solve_single, mazes_)) if part == "a" else solve_broadcast(mazes_)

    return prod_steps


if __name__ == "__main__":
    Solver(
        year=2026,
        day=10,
        truth_a=41_844_940_800,
        truth_b=837_496_800,
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
