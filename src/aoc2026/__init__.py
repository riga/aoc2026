from __future__ import annotations

import copy
import os
import time
from collections.abc import Callable, Sequence
from typing import Any, Literal, Self, TypeAlias

lazy import aocd

this_dir = os.path.dirname(os.path.abspath(__file__))
proj_dir = os.path.dirname(os.path.dirname(this_dir))
data_dir = os.path.join(proj_dir, "data")

# set the aoc session when missing
if not os.getenv("AOC_SESSION", ""):
    session_file = os.path.join(proj_dir, ".aoc_session")
    if os.path.exists(session_file):
        with open(session_file, encoding="utf-8") as f:
            os.environ["AOC_SESSION"] = f.read().strip()


Part = Literal["a", "b", "x"]


class Solver:
    """
    Puzzle solver class, helping with repeated tasks like input fetching and solution submission. Requires the
    ``AOC_SESSION`` env var to be set. Use as:

    .. code-block:: python

        def solution(data: list[str], part: Part) -> int | None:
            # return None to download input but skip result handling / submission, and integer otherwise
            return None

        Solver(year=..., day=...).solve(solution, part="a")
    """

    def __init__(
        self,
        *,
        year: int,
        day: int,
        truth_a: int | str | None = None,
        truth_b: int | str | None = None,
    ) -> None:
        super().__init__()

        # attributes
        self.year = year
        self.day = day
        self.truth_a = truth_a
        self.truth_b = truth_b

        # deferred aocd puzzle handle
        self._puzzle: aocd.models.Puzzle | None = None

    @property
    def puzzle(self) -> aocd.models.Puzzle:
        if self._puzzle is None:
            self._puzzle = aocd.get_puzzle(year=self.year, day=self.day)
        return self._puzzle

    @property
    def has_puzzle(self) -> bool:
        return self._puzzle is not None

    @property
    def has_session(self) -> bool:
        return bool(os.getenv("AOC_SESSION", ""))

    def __call__(self, *args, **kwargs) -> None:
        return self.solve(*args, **kwargs)

    def solve(
        self,
        func:
            Callable[[list[str], Part], int | str | None] |
            tuple[Callable[[list[str]], int | str | None], Callable[[list[str]], int | str | None]],
        /,
        *,
        part: Part,
        submit: bool = True,
        example: int | bool | Sequence[int | bool] = False,
        strip: bool = True,
        strip_empty: bool = True,
        data: list[str] | None = None,
    ) -> None:
        assert part in ("a", "b", "x")

        if isinstance(example, Sequence):
            for i, _example in enumerate(example):
                self.solve(
                    func,
                    part=part,
                    submit=submit,
                    example=_example,
                    strip=strip,
                    strip_empty=strip_empty,
                    data=data,
                )
                if i < len(example) - 1:
                    print("")
            return

        # get example index if set
        example_orig = example
        example_index = 0
        if not isinstance(example, bool):
            example_index = example
            example = True

        # fetch data from local file, fallback to aocd
        if data is None:
            data_name = f"example{example_index or ''}" if example else "data"
            data_name = f"{data_name}{self.day:02d}.txt"
            data_path = os.path.join(data_dir, data_name)
            if os.path.exists(data_path):
                with open(data_path, encoding="utf-8") as f:
                    data_raw = f.read()
            else:
                data_raw = (self.puzzle.examples[example_index] if example else self.puzzle).input_data
                with open(data_path, "w", encoding="utf-8") as f:
                    f.write(data_raw)

            # split into lines
            data = data_raw.splitlines()
            if strip:
                data = [line for line in (line.strip() for line in data) if not strip_empty or line]

        # solve both parts when "x" is given
        if part == "x":
            self.solve(func, part="a", submit=submit, example=example_orig, data=data)
            print("")
            self.solve(func, part="b", submit=submit, example=example_orig, data=data)
            return

        # puzzle identifier
        puzzle_id = f"{self.year}_{self.day:02d}_{part}"
        if example:
            puzzle_id += f"_example{example_index or ''}"

        # header
        header = f"🎄 {puzzle_id}"
        if self.has_session:
            header += f"  ─  {self.puzzle.title}"
        header += f"  ─  {len(data):_} data line{'' if len(data) == 1 else 's'}"
        header += " 🎄"
        width = max(len(header) + 2, 40)
        print(f"{'━' * width}\n{header}\n{'─' * width}")

        # get the correct solution function to call in case there are two
        _func: Callable
        if isinstance(func, tuple):
            if len(func) != 2:
                raise ValueError("when providing a tuple of solution functions, it must have exactly two elements")
            _func = func[0] if part == "a" else func[1]
            pass_part = False
        else:
            _func = func
            pass_part = True

        # run the solution function
        args = (copy.deepcopy(data),) + ((part,) if pass_part else ())
        t1 = time.perf_counter()
        try:
            result = _func(*args)  # type: ignore[arg-type]
        except BaseException:
            print(f"🚫 exception after {human_time_diff(time.perf_counter() - t1)}")
            raise
        runtime = time.perf_counter() - t1

        # handle the result
        if result is None:
            print("❗️ no solution provided")
            return
        fmt_num = lambda x: f"{x:_}" if isinstance(x, (int, float)) else str(x)
        print(f"✨ solution : {fmt_num(result)}")
        if not example and (truth := getattr(self, f"truth_{part}")) is not None:
            print(f"{'✅' if result == truth else '❌'} truth    : {fmt_num(truth)}")
        print(f"⏰ runtime  : {human_time_diff(runtime)}")

        # check if submission is an option
        if example:
            submit = False
        if submit:
            if not self.has_puzzle and not self.has_session:
                print("🚫 submission requires AOC_SESSION")
                submit = False
            elif self.puzzle.answered(part):
                print("🎖️ puzzle already submitted")
                submit = False

        # optionally stop
        if not submit:
            return

        # get interactive confirmation
        inp = ""
        try:
            while inp not in ("y", "n"):
                inp = input("⤴️  submit? (y/n): ").lower()
            submit = inp == "y"
        except KeyboardInterrupt:
            print("aborted")
            return

        # optionally stop
        if not submit:
            return

        # actual submission
        val = aocd.utils.coerce(result, warn=True)
        if getattr(self.puzzle, f"answer_{part}", None) != val:
            self.puzzle._submit(value=val, part=part, reopen=False)


def human_time_diff(seconds: float) -> str:
    """
    Convert a time in seconds to a human-readable string.
    """
    if seconds < 1e-6:
        return f"{seconds * 1e9:.1f} ns"
    if seconds < 1e-3:
        return f"{seconds * 1e6:.1f} μs"
    if seconds < 1:
        return f"{seconds * 1e3:.1f} ms"
    return f"{seconds:.2f} s"


class Point:

    InterpretableTypes: TypeAlias = (
        int |
        float |
        complex |
        list[int | float] |
        tuple[int | float, int | float]
    )

    @classmethod
    def _cast_tuple(cls, other: Any) -> tuple[int, int] | Exception:
        if isinstance(other, Point):
            return other.i, other.j
        if isinstance(other, int):
            # interpret as i value
            return other, 0
        if isinstance(other, float):
            if not other.is_integer():
                return ValueError(f"invalid value for {cls.__name__}: {other}")
            return int(other), 0
        if isinstance(other, complex):
            # parts must be integers
            if not other.real.is_integer() or not other.imag.is_integer():
                return ValueError(f"invalid value for {cls.__name__}: {other}")
            return int(other.real), int(other.imag)
        if isinstance(other, (list, tuple)) and len(other) == 2:
            i, j = other
            if isinstance(i, float):
                if not i.is_integer():
                    return ValueError(f"invalid value for {cls.__name__}: {other}")
                i = int(i)
            elif not isinstance(i, int):
                return TypeError(f"invalid value for {cls.__name__}: {other}")
            if isinstance(j, float):
                if not j.is_integer():
                    return ValueError(f"invalid value for {cls.__name__}: {other}")
                j = int(j)
            elif not isinstance(j, int):
                return TypeError(f"invalid value for {cls.__name__}: {other}")
            return i, j
        return TypeError(f"invalid value for {cls.__name__}: {other}")

    def __init__(
        self,
        i: Point | InterpretableTypes | None = None,
        j: int | None = None,
        /,
    ) -> None:
        super().__init__()

        # rearrange values under certain conditions
        if j is None:
            if i is None:
                i = j = 0
            else:
                tpl = self._cast_tuple(i)
                if isinstance(tpl, Exception):
                    raise tpl
                i, j = tpl

        # final validation
        if not isinstance(i, int):
            raise TypeError(f"invalid i value for {self.__class__.__name__}: {i}")
        if not isinstance(j, int):
            raise TypeError(f"invalid j value for {self.__class__.__name__}: {j}")

        # store values
        self.i = i
        self.j = j

    def __repr__(self) -> str:
        return f"({self.i}, {self.j})"

    def __str__(self) -> str:
        return self.__repr__()

    def __hash__(self) -> int:
        return hash((self.i, self.j))

    def __bool__(self) -> bool:
        return self.i != 0 or self.j != 0

    def __eq__(self, other: Any) -> bool:
        tpl = self._cast_tuple(other)
        return False if tpl is None else tpl == (self.i, self.j)

    def __neg__(self) -> Self:
        return self.__class__(-self.i, -self.j)

    def __add__(self, other: Point | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for +: '{type(self)}' and '{type(other)}'")
        return self.__class__(self.i + tpl[0], self.j + tpl[1])

    def __radd__(self, other: Point | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for +: '{type(other)}' and '{type(self)}'")
        return self.__class__(tpl[0] + self.i, tpl[1] + self.j)

    def __iadd__(self, other: Point | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for +: '{type(self)}' and '{type(other)}'")
        self.i += tpl[0]
        self.j += tpl[1]
        return self

    def __sub__(self, other: Point | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for -: '{type(self)}' and '{type(other)}'")
        return self.__class__(self.i - tpl[0], self.j - tpl[1])

    def __rsub__(self, other: Point | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for -: '{type(other)}' and '{type(self)}'")
        return self.__class__(tpl[0] - self.i, tpl[1] - self.j)

    def __isub__(self, other: Point | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for -: '{type(self)}' and '{type(other)}'")
        self.i -= tpl[0]
        self.j -= tpl[1]
        return self

    def __mul__(self, other: Point | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for *: '{type(self)}' and '{type(other)}'")
        return self.__class__(self.i * tpl[0], self.j * tpl[1])

    def __rmul__(self, other: Point | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for *: '{type(other)}' and '{type(self)}'")
        return self.__class__(tpl[0] * self.i, tpl[1] * self.j)

    def __imul__(self, other: Point | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for *: '{type(self)}' and '{type(other)}'")
        self.i *= tpl[0]
        self.j *= tpl[1]
        return self

    @property
    def complex(self) -> complex:
        return complex(self.i, self.j)

    @property
    def area(self) -> int:
        return self.i * self.j

    def scale(self, factor: Point | InterpretableTypes, inplace: bool = False) -> Self:
        if inplace:
            self *= factor
            return self
        return self * factor


class Dim(Point):
    pass


class Direction(Point):
    pass


class Area(Point):
    pass


class Point3:

    InterpretableTypes: TypeAlias = (
        list[int | float] |
        tuple[int | float, int | float, int | float]
    )

    @classmethod
    def _cast_tuple(cls, other: Any) -> tuple[int, int, int] | Exception:
        if isinstance(other, Point3):
            return other.i, other.j, other.k
        if isinstance(other, (list, tuple)) and len(other) == 3:
            i, j, k = other
            if isinstance(i, float):
                if not i.is_integer():
                    return ValueError(f"invalid value for {cls.__name__}: {other}")
                i = int(i)
            elif not isinstance(i, int):
                return TypeError(f"invalid value for {cls.__name__}: {other}")
            if isinstance(j, float):
                if not j.is_integer():
                    return ValueError(f"invalid value for {cls.__name__}: {other}")
                j = int(j)
            elif not isinstance(j, int):
                return TypeError(f"invalid value for {cls.__name__}: {other}")
            if isinstance(k, float):
                if not k.is_integer():
                    return ValueError(f"invalid value for {cls.__name__}: {other}")
                k = int(k)
            elif not isinstance(k, int):
                return TypeError(f"invalid value for {cls.__name__}: {other}")
            return i, j, k
        return TypeError(f"invalid value for {cls.__name__}: {other}")

    def __init__(
        self,
        i: Point3 | InterpretableTypes | int | None = None,
        j: int | None = None,
        k: int | None = None,
        /,
    ) -> None:
        super().__init__()

        # rearrange values under certain conditions
        if j is None and k is None:
            if i is None:
                i = j = k = 0
            else:
                tpl = self._cast_tuple(i)
                if isinstance(tpl, Exception):
                    raise tpl
                i, j, k = tpl

        # final validation
        if not isinstance(i, int):
            raise TypeError(f"invalid i value for {self.__class__.__name__}: {i}")
        if not isinstance(j, int):
            raise TypeError(f"invalid j value for {self.__class__.__name__}: {j}")
        if not isinstance(k, int):
            raise TypeError(f"invalid k value for {self.__class__.__name__}: {k}")

        # store values
        self.i = i
        self.j = j
        self.k = k

    def __repr__(self) -> str:
        return f"({self.i}, {self.j}, {self.k})"

    def __str__(self) -> str:
        return self.__repr__()

    def __hash__(self) -> int:
        return hash((self.i, self.j, self.k))

    def __bool__(self) -> bool:
        return self.i != 0 or self.j != 0 or self.k != 0

    def __eq__(self, other: Any) -> bool:
        tpl = self._cast_tuple(other)
        return False if tpl is None else tpl == (self.i, self.j, self.k)

    def __neg__(self) -> Self:
        return self.__class__(-self.i, -self.j, -self.k)

    def __add__(self, other: Point3 | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for +: '{type(self)}' and '{type(other)}'")
        return self.__class__(self.i + tpl[0], self.j + tpl[1], self.k + tpl[2])

    def __radd__(self, other: Point3 | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for +: '{type(other)}' and '{type(self)}'")
        return self.__class__(tpl[0] + self.i, tpl[1] + self.j, tpl[2] + self.k)

    def __iadd__(self, other: Point3 | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for +: '{type(self)}' and '{type(other)}'")
        self.i += tpl[0]
        self.j += tpl[1]
        self.k += tpl[2]
        return self

    def __sub__(self, other: Point3 | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for -: '{type(self)}' and '{type(other)}'")
        return self.__class__(self.i - tpl[0], self.j - tpl[1], self.k - tpl[2])

    def __rsub__(self, other: Point3 | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for -: '{type(other)}' and '{type(self)}'")
        return self.__class__(tpl[0] - self.i, tpl[1] - self.j, tpl[2] - self.k)

    def __isub__(self, other: Point3 | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for -: '{type(self)}' and '{type(other)}'")
        self.i -= tpl[0]
        self.j -= tpl[1]
        self.k -= tpl[2]
        return self

    def __mul__(self, other: Point3 | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for *: '{type(self)}' and '{type(other)}'")
        return self.__class__(self.i * tpl[0], self.j * tpl[1], self.k * tpl[2])

    def __rmul__(self, other: Point3 | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for *: '{type(other)}' and '{type(self)}'")
        return self.__class__(tpl[0] * self.i, tpl[1] * self.j, tpl[2] * self.k)

    def __imul__(self, other: Point3 | InterpretableTypes) -> Self:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for *: '{type(self)}' and '{type(other)}'")
        self.i *= tpl[0]
        self.j *= tpl[1]
        self.k *= tpl[2]
        return self

    @property
    def volume(self) -> int:
        return self.i * self.j * self.k

    def scale(self, factor: Point3 | InterpretableTypes, inplace: bool = False) -> Self:
        if inplace:
            self *= factor
            return self
        return self * factor

    def distance(self, other: Point3 | InterpretableTypes) -> float:
        tpl = self._cast_tuple(other)
        if isinstance(tpl, Exception):
            raise TypeError(f"unsupported operand type(s) for distance: '{type(self)}' and '{type(other)}'")
        return ((self.i - tpl[0])**2 + (self.j - tpl[1])**2 + (self.k - tpl[2])**2)**0.5
