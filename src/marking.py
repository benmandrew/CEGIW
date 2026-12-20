"""Trace state marking and boolean formula evaluation."""

from __future__ import annotations

import typing

from src.logic import mtl as m


class UniversalState:
    """A state in which all formulae are true."""

    def __getitem__(self, _key: str) -> bool:
        """Return True for any proposition lookup."""
        return True


State = dict[str, bool | int | str] | UniversalState


class VarMarkings:
    """
    A list of boolean markings for a formula over a trace.
    Indexes beyond the length of the trace return True.
    """

    def __init__(self, bs: list[bool | int]) -> None:
        """Create a marking wrapper over precomputed proposition values."""
        self.bs = bs

    def __getitem__(self, i: int) -> bool | int:
        """Return the marking at index i, defaulting to True out of range."""
        if i >= len(self.bs):
            return True
        return self.bs[i]

    def __len__(self) -> int:
        """Return the finite number of stored markings."""
        return len(self.bs)

    def __iter__(self) -> typing.Iterator[bool | int]:
        """Iterate over stored marking values in order."""
        return iter(self.bs)

    def append(self, value: bool | int) -> None:
        """Append one marking value at the end of the sequence."""
        self.bs.append(value)


def expand_trace_states(
    trace: list[dict[str, bool | int | str]],
) -> list[dict[str, bool | int | str]]:
    """
    NuXmv gives traces in a compact form, where if a variable does not change
    then its value is not included in the state. We expand the trace to
    include all variable assignments at each step.
    """
    variables = trace[0].keys()
    for i, state in enumerate(trace):
        for var in variables:
            if var not in state:
                state[var] = trace[i - 1][var]
    return trace


class Trace:
    """Finite or lasso-shaped execution trace with index mapping helpers."""

    def __init__(
        self,
        trace: list[dict[str, bool | int | str]],
        loop_start: int | None,
    ) -> None:
        """Create a trace with optional lasso loop metadata."""
        self.trace = expand_trace_states(trace)
        self.loop_start = loop_start

    def to_markings(self) -> dict[m.Mtl, list[bool | int]]:
        """Convert trace states into proposition-to-values markings."""
        markings: dict[m.Mtl, list[bool | int]] = {}
        for state in self.trace:
            for k, v in state.items():
                if not isinstance(v, (bool, int)):
                    continue
                f = m.Prop(k)
                if f not in markings:
                    markings[f] = []
                markings[f].append(v)
        return markings

    def to_var_markings(self) -> dict[m.Mtl, VarMarkings]:
        """Convert trace states into lazy-safe proposition markings."""
        markings: dict[m.Mtl, VarMarkings] = {}
        for state in self.trace:
            for k, v in state.items():
                if not isinstance(v, (bool, int)):
                    continue
                f = m.Prop(k)
                if f not in markings:
                    markings[f] = VarMarkings([])
                markings[f].append(v)
        return markings

    def idx(self, i: int) -> int:
        """Map a logical time index into the concrete lasso trace index."""
        if self.loop_start is None:
            return i
        if i >= len(self.trace):
            j = (i - self.loop_start) % (len(self.trace) - self.loop_start)
            return j + self.loop_start
        return i

    def right_idx(self, a: int) -> int:
        """Get the last position worth reading for an interval that starts at a.

        A finite trace needs one position past its end, since every later one
        is the same universal state. An interval that starts past the end needs
        only its first position.
        """
        if self.loop_start is None:
            return max(a, len(self.trace))
        if a < self.loop_start:
            return len(self.trace) - 1
        suf_len = len(self.trace) - self.loop_start
        return a + suf_len - 1

    def __len__(self) -> int:
        """Return the number of explicit states in the trace."""
        return len(self.trace)

    def __getitem__(self, i: int) -> State:
        """Return state i using lasso semantics when applicable."""
        if self.loop_start is None and i >= len(self.trace):
            return UniversalState()
        return self.trace[self.idx(i)]

    def __iter__(self) -> typing.Iterator[dict[str, bool | int | str]]:
        """Iterate over concrete trace states."""
        return iter(self.trace)


class Marking:
    """Cached evaluator of MTL truth markings over a trace."""

    def __init__(self, trace: Trace, formula: m.Mtl) -> None:
        """Initialize cached markings for one formula over a trace."""
        self.trace = trace
        self.markings = trace.to_var_markings()
        self[formula]  # pylint: disable=pointless-statement

    def get(self, f: m.Mtl, i: int) -> bool | int:
        """Get the value of formula f at logical position i."""
        return self[f][self.trace.idx(i)]

    def _get_and(self, left: m.Mtl, right: m.Mtl) -> VarMarkings:
        """Compute pointwise conjunction markings for two subformulae."""
        return VarMarkings(
            [l and r for l, r in zip(self[left], self[right], strict=True)],
        )

    def _get_or(self, left: m.Mtl, right: m.Mtl) -> VarMarkings:
        """Compute pointwise disjunction markings for two subformulae."""
        return VarMarkings(
            [l or r for l, r in zip(self[left], self[right], strict=True)],
        )

    def _get_implies(self, left: m.Mtl, right: m.Mtl) -> VarMarkings:
        """Compute pointwise implication markings for two subformulae."""
        return VarMarkings(
            [
                (not l) or r
                for l, r in zip(self[left], self[right], strict=True)
            ],
        )

    def _window(
        self,
        i: int,
        interval: m.Interval,
        finite_end: int,
    ) -> range:
        """Positions to read for an operator at position i.

        An unbounded interval on a lasso takes one full pass from its lower
        bound, which reaches every state that can follow. On a finite trace it
        stops at finite_end.
        """
        start = i + interval[0]
        if interval[1] is not None:
            return range(start, i + interval[1] + 1)
        if self.trace.loop_start is None:
            return range(start, finite_end)
        return range(start, start + len(self.trace))

    def _get_eventually(
        self,
        operand: m.Mtl,
        interval: m.Interval,
    ) -> VarMarkings:
        """Compute bounded eventuality markings over the given interval."""
        vs = self[operand]
        bs: list[bool | int] = [False] * len(vs)
        for i in range(len(vs)):
            bs[i] = any(
                vs[self.trace.idx(j)]
                for j in self._window(i, interval, i + len(vs))
            )
        return VarMarkings(bs)

    def _get_always(self, operand: m.Mtl, interval: m.Interval) -> VarMarkings:
        """Compute bounded invariance markings over the given interval."""
        vs = self[operand]
        bs: list[bool | int] = [False] * len(vs)
        for i in range(len(vs)):
            bs[i] = all(
                vs[self.trace.idx(j)]
                for j in self._window(i, interval, i + len(vs))
            )
        return VarMarkings(bs)

    def _get_until(
        self,
        left: m.Mtl,
        right: m.Mtl,
        interval: m.Interval,
    ) -> VarMarkings:
        """Compute bounded-until markings for left and right operands."""
        rights = self[right]
        lefts = self[left]
        bs: list[bool | int] = [False] * len(rights)
        for i in range(len(rights)):
            for j in self._window(i, interval, len(rights)):
                k = self.trace.idx(j)
                if rights[k]:
                    bs[i] = True
                    break
                if not lefts[k]:
                    break
        return VarMarkings(bs)

    def _get_release(
        self,
        left: m.Mtl,
        right: m.Mtl,
        interval: m.Interval,
    ) -> VarMarkings:
        """Compute bounded-release markings for left and right operands."""
        rights = self[right]
        lefts = self[left]
        bs: list[bool | int] = [False] * len(rights)
        for i in range(len(rights)):
            for j in self._window(i, interval, len(rights)):
                k = self.trace.idx(j)
                if not rights[k]:
                    break
                if lefts[k]:
                    bs[i] = True
                    break
            else:
                # Nothing released the obligation, and it held throughout.
                bs[i] = True
        return VarMarkings(bs)

    def _get_next(self, operand: m.Mtl) -> VarMarkings:
        """Shift operand markings forward by one logical step."""
        operands = self[operand]
        return VarMarkings(
            [operands[self.trace.idx(i + 1)] for i in range(len(operands))],
        )

    def __getitem__(self, f: m.Mtl) -> VarMarkings:
        """Return cached or computed markings for formula f."""
        if f in self.markings:
            return self.markings[f]
        if isinstance(f, m.TrueBool):
            return VarMarkings([True] * len(self.trace))
        if isinstance(f, m.FalseBool):
            return VarMarkings([False] * len(self.trace))
        if isinstance(f, m.Prop):
            msg = f"Proposition '{f}' not found in markings. "
            raise TypeError(msg)
        if isinstance(f, m.Not):
            bs = VarMarkings([not v for v in self[f.operand]])
        elif isinstance(f, m.And):
            bs = self._get_and(f.left, f.right)
        elif isinstance(f, m.Or):
            bs = self._get_or(f.left, f.right)
        elif isinstance(f, m.Implies):
            bs = self._get_implies(f.left, f.right)
        elif isinstance(f, m.Eventually):
            bs = self._get_eventually(f.operand, f.interval)
        elif isinstance(f, m.Always):
            bs = self._get_always(f.operand, f.interval)
        elif isinstance(f, m.Until):
            bs = self._get_until(f.left, f.right, f.interval)
        elif isinstance(f, m.Release):
            bs = self._get_release(f.left, f.right, f.interval)
        elif isinstance(f, m.Next):
            bs = self._get_next(f.operand)
        else:
            msg = f"Unsupported MTL construct: {f}"
            raise TypeError(msg)
        self.markings[f] = bs
        return bs

    def __str__(self) -> str:
        """Render cached markings as a human-readable table."""
        list_markings = {f: self.markings[f].bs for f in self.markings}
        return markings_to_str(list_markings, self.trace.loop_start)


def _get_trace_indices_str(trace_len: int, max_len: int) -> str:
    """Build the two-line numeric header shown above marking columns."""
    out = ""
    if trace_len > 10:  # noqa: PLR2004
        out += " " + " " * max_len
        for i in range(trace_len):
            tens = i // 10
            out += f" {tens if tens > 0 else ' '}"
        out += "\n"
    out += " " + " " * max_len
    for i in range(trace_len):
        out += f" {i % 10}"
    return out + "\n"


def _marking_char(marking: bool | int) -> str:
    """Convert one marking value into a single-character table cell."""
    if isinstance(marking, bool):
        return "●" if marking else " "
    string = str(marking)
    return string if len(string) == 1 else "*"


LOOP_STR = "=Lasso="


def _get_loop_str(loop_start: int, max_formula_len: int, trace_len: int) -> str:
    """Render the ASCII lasso indicator for looped traces."""
    out = f"{LOOP_STR:<{max_formula_len}}  "
    for i in range(trace_len):
        if i == loop_start and i == trace_len - 1:
            out += "⊔"
        elif i == loop_start:
            out += "└─"
        elif i == trace_len - 1:
            out += "┘"
        elif i > loop_start:
            out += "──"
        else:
            out += "  "
    return out + "\n"


def _marking_all_false(f: m.Mtl, marking: list[bool | int]) -> bool:
    """Return whether a proposition marking contains only False values."""
    if not isinstance(f, m.Prop):
        return False
    return all(isinstance(v, bool) and v is False for v in marking)


def _is_constant(formula_s: str) -> bool:
    """Return whether a formula label is a generated uppercase constant."""
    return all(c.isupper() or c == "_" for c in formula_s)


def markings_to_str(
    markings: dict[m.Mtl, list[bool | int]],
    loop_start: int | None,
    filter_all_false: bool = True,
) -> str:
    """Render markings as an aligned table for human inspection."""
    subformulae = list(markings.keys())
    trace_len = len(markings[subformulae[0]])
    max_formula_len = max(len(m.to_string(f)) for f in subformulae)
    if loop_start is not None:
        max_formula_len = max(max_formula_len, len(LOOP_STR))
    out = _get_trace_indices_str(trace_len, max_formula_len)
    for f in reversed(subformulae):
        f_marking = markings[f]
        s = m.to_string(f)
        if _is_constant(s):
            continue
        if filter_all_false and _marking_all_false(f, f_marking):
            continue
        out += f"{s:<{max_formula_len}} "
        for marking in f_marking:
            out += f"│{_marking_char(marking)}"
        out += "│\n"
    if loop_start is not None:
        out += _get_loop_str(loop_start, max_formula_len, trace_len)
    return out
