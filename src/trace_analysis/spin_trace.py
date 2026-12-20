"""Parsing of SPIN-formatted execution traces."""

from __future__ import annotations

import json
import typing
from collections import OrderedDict

from src import marking

if typing.TYPE_CHECKING:
    from collections.abc import Iterable


def parse_variables(s: str) -> dict[str, int | str]:
    """Parse one serialized SPIN state line into a variable mapping."""
    return typing.cast("dict[str, int | str]", json.loads(s))


def expand_state(
    state: dict[str, int | str],
    state_values: OrderedDict[str, None],
) -> dict[str, int]:
    """Expand symbolic state labels into boolean proposition variables."""
    expanded: dict[str, int] = {}
    for k, v in state.items():
        if isinstance(v, int):
            expanded[k] = v
        elif isinstance(v, str):
            for val in state_values:
                expanded[f"{val}_p"] = v == val
        else:
            msg = f"Unexpected variable type: {type(v)}"
            raise TypeError(msg)
    return expanded


def clear_nonappearing_states(
    states: list[dict[str, int]],
    state_values: OrderedDict[str, None],
) -> None:
    """Remove generated state propositions that never hold in the trace."""
    state_variables = {f"{val}_p" for val in state_values}
    for var in state_variables:
        appears = any(state.get(var, 0) == 1 for state in states)
        if not appears:
            for state in states:
                state.pop(var)


def get_state_values(
    states: list[dict[str, int | str]],
) -> OrderedDict[str, None]:
    """Collect distinct symbolic state names in first-seen order."""
    state_values: OrderedDict[str, None] = OrderedDict()
    for state in states:
        for k, v in state.items():
            if isinstance(v, str) and k == "state":
                state_values[v] = None
    return state_values


def parse(s: str, state_names: Iterable[str] = ()) -> marking.Trace:
    """Parse expanded SPIN trail text into the internal trace model.

    A cycle comes back to the state that the marker follows, so the loop starts
    at the one after it. A trail without a cycle stops where it violates the
    never claim, so it is the start of an infinite run. A name in state_names
    that the trail never visits gets a proposition that is always false.
    """
    lines = s.strip().split("\n")
    states: list[dict[str, int | str]] = []
    state_i = 0
    loop_i: int | None = None
    for line in lines:
        if line.startswith("START OF CYCLE"):
            assert loop_i is None
            loop_i = state_i
        else:
            states.append(parse_variables(line))
            state_i += 1
    if loop_i == len(states):
        # The run has ended, and repeats its last state for ever.
        loop_i -= 1
    state_values = get_state_values(states)
    expanded_states = [expand_state(state, state_values) for state in states]
    clear_nonappearing_states(expanded_states, state_values)
    for name in state_names:
        for expanded in expanded_states:
            expanded.setdefault(f"{name}_p", False)
    return marking.Trace(
        typing.cast("list[dict[str, bool | int | str]]", expanded_states),
        loop_i,
        unfinished=loop_i is None,
    )
