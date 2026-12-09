"""
https://adventofcode.com/2026/day/9
"""

from __future__ import annotations

import collections
import dataclasses
from typing import ClassVar, Literal

from aoc2026 import Part, Result, Solver

type Side = Literal["l", "r", "u", "d"]


@dataclasses.dataclass
class Tile:
    pos: complex
    trace: str
    # neighbor tiles per side (None when outside the grid)
    neighbors: dict[Side, Tile | None] = dataclasses.field(default_factory=dict)

    # print times per tile
    _times: ClassVar[dict[str, int]] = dict(zip("|-F7LJ", (2, 3, 5, 7, 11, 13)))
    # trace value -> neighbor connections (keys in neighbors)
    _connections: ClassVar[dict[str, str]] = {"|": "ud", "-": "lr", "F": "rd", "7": "ld", "L": "ur", "J": "ul"}
    # neighbor connections -> trace value
    _traces: ClassVar[dict[frozenset[str], str]] = {frozenset(sides): trace for trace, sides in _connections.items()}
    # opposite side for each direction
    _opposite_side: ClassVar[dict[Side, Side]] = {"l": "r", "r": "l", "u": "d", "d": "u"}
    # direction vectors in the complex plane for each side
    _directions: ClassVar[dict[Side, complex]] = {"l": -1, "r": 1, "u": -1j, "d": 1j}

    @property
    def is_damage(self) -> bool:
        return self.trace == "."

    @property
    def is_obstruction(self) -> bool:
        return self.trace == "#"

    @property
    def is_trace(self) -> bool:
        return self.trace in self._times

    def get_time(self) -> int:
        return (
            self._times[self.trace] * (1 + int(self.pos.imag) + 1000 * int(self.pos.real))
            if self.is_trace
            else 0
        )

    def get_options(self) -> set[str]:
        # apply connection rules, meh
        l, r, u, d = (n.trace if (n := self.neighbors[side]) else "#" for side in ("l", "r", "u", "d"))  # ruff: ignore[ambiguous-variable-name]
        options = set()
        if not (u in "#-LJ" or d in "#-F7" or l in "-FL" or r in "-7J"):
            options.add("|")
        if not (l in "#|7J" or r in "#|FL" or u in "|F7" or d in "|LJ"):
            options.add("-")
        if not (r in "#|FL" or d in "#-F7" or u in "|F7" or l in "-FL"):
            options.add("F")
        if not (l in "#|7J" or d in "#-F7" or u in "|F7" or r in "-7J"):
            options.add("7")
        if not (u in "#-LJ" or r in "#|FL" or l in "-FL" or d in "|LJ"):
            options.add("L")
        if not (u in "#-LJ" or l in "#|7J" or r in "-7J" or d in "|LJ"):
            options.add("J")
        return options


def solution(data: list[str], part: Part) -> Result | None:
    # convert data into graph of tiles
    tiles = {
        complex(j, i): Tile(complex(j, i), trace)
        for i, line in enumerate(data)
        for j, trace in enumerate(line)
    }
    # connect neighbors
    for pos, tile in tiles.items():
        tile.neighbors = {side: tiles.get(pos + d) for side, d in Tile._directions.items()}

    # determine possible options for damaged tiles
    options = {pos: tile.get_options() for pos, tile in tiles.items() if tile.is_damage}

    # iteratively fill the trace values of tiles that only have a single option left
    while True:
        filled = False
        for pos in list(options):
            if (opts := options.get(pos)) and len(opts) == 1:
                filled = True
                trace = opts.pop()
                tiles[pos].trace = trace
                del options[pos]
                # update neighbor options
                for n in tiles[pos].neighbors.values():
                    if n and n.is_damage:
                        options[n.pos] = n.get_options()
        if not filled:
            break

    if part == "b":
        # fill all remaining damaged tiles to result in a single closed loop
        # strategy: decide for each pair of neighboring damaged tiles whether they can be linked; this makes use of the
        # rule that each tile must have 2 connections with neighbors; then, for yet unknown connection decisions,
        # explot that two neighbors should not form a sub-loop (see below)
        loop_tiles = [tile for tile in tiles.values() if not tile.is_obstruction]
        damaged_tiles = [tile for tile in tiles.values() if tile.is_damage]

        # dictionary to store if to tiles are connected, starting with all None's (undecided)
        # (keeps the entire state between iterations below!)
        decisions: dict[frozenset[complex], bool | None] = {
            frozenset((tile.pos, n.pos)): None
            for tile in loop_tiles
            for n in tile.neighbors.values()
            if n and not n.is_obstruction
        }

        # helper to determine if a tile connects to its neighbor at a specific side, and None if not clear yet
        def connects(tile: Tile, side: Side) -> bool | None:
            n = tile.neighbors[side]
            if n is None or n.is_obstruction:
                return False
            key = frozenset((tile.pos, n.pos))
            if decisions[key] is None and (tile.is_trace or n.is_trace):
                decisions[key] = (
                    side in Tile._connections[tile.trace]
                    if tile.is_trace
                    else Tile._opposite_side[side] in Tile._connections[n.trace]
                )
            return decisions[key]

        # iterate until all connections are decided
        while sum(connects(tile, side) is None for tile in damaged_tiles for side in tile.neighbors):
            # loop through damaged tiles and check if it already has 2 neighbor connections, or can never have 2
            # (this essentially creates loop "pieces")
            for tile in damaged_tiles:
                n_linked = 0
                unknown: list[Tile] = []
                for side, n in tile.neighbors.items():
                    if not n:
                        continue
                    linked = connects(tile, side)
                    if linked:
                        n_linked += 1
                    elif linked is None:
                        unknown.append(n)
                if unknown and n_linked in (2, 2 - len(unknown)):
                    for n in unknown:
                        decisions[frozenset((tile.pos, n.pos))] = n_linked < 2

            # before checking if loop pieces are closed (creating sub-loops), identify them by assigning them to
            # arbitrarily chosen tiles serving as seeds or starting points
            seeds: dict[complex, complex] = {}
            for start in loop_tiles:
                q = collections.deque([start])
                while q:
                    if (tile := q.pop()).pos in seeds:
                        continue
                    seeds[tile.pos] = start.pos
                    q.extend(n for side, n in tile.neighbors.items() if n and connects(tile, side))

            # for each undecided connection, pre-emptively mark it as False if it would create a sub-loop
            for tile in damaged_tiles:
                for side, n in tile.neighbors.items():
                    # skip edges or already decided connections
                    if not n or connects(tile, side) is not None:
                        continue
                    # when the neighbors have the same seed, they cannot be connected
                    if seeds[tile.pos] == seeds[n.pos]:
                        decisions[frozenset((tile.pos, n.pos))] = False

        # finally, fill all trace values
        for tile in damaged_tiles:
            # check which sides need to be connected, then lookup corresponding trace value
            sides = frozenset(side for side in tile.neighbors if connects(tile, side))
            tile.trace = Tile._traces[sides]

    # compute and return combined time
    return sum(tile.get_time() for tile in tiles.values())


if __name__ == "__main__":
    Solver(
        year=2026,
        day=9,
        truth_a=8_027_335_701,
        truth_b=8_736_555_205,
    )(
        solution,
        part="x",
        example=False,
        submit=False,
    )
