"""Unit tests for interval weakening computations."""

import unittest

import timeout_decorator
from src import marking, weaken
from src.logic import ctx, mtl, parser


class TestWeakenContext(unittest.TestCase):

    def test_weakening_fg(self) -> None:
        formula = parser.parse_mtl("F G[0,2] a")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
                {"a": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 1))

    def test_weakening_gf(self) -> None:
        formula = parser.parse_mtl("G F[0,4] a")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
            ],
            1,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 6))
        trace = marking.Trace(
            [
                {"a": True},
                {"a": False},
            ],
            1,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertIsNone(result)

    @timeout_decorator.timeout(1)  # type: ignore[misc]
    def test_weakening_gf_timeout(self) -> None:
        """
        Weakening should use the minimum of the interval and the trace length.
        If there is a timeout, it means we're probably
        trying to explore the entire interval here
        """
        formula = parser.parse_mtl("G[0,9999999999999999999] F[0,4] a")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
            ],
            1,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 6))

    def test_weakening_ff(self) -> None:
        formula = parser.parse_mtl("F (a & F[0,2] b)")
        context, subformula = ctx.split_formula(formula, [0, 1])
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 4))

    def test_weakening_gg(self) -> None:
        formula = parser.parse_mtl("G (a | G[0,2] b)")
        context, subformula = ctx.split_formula(formula, [0, 1])
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": False, "b": True},
                {"a": True, "b": True},
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": False, "b": True},
                {"a": False, "b": True},
                {"a": False, "b": True},
                {"a": True, "b": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 1))

    def test_weakening_gfg(self) -> None:
        formula = parser.parse_mtl("G F G[2,5] a")
        context, subformula = ctx.split_formula(formula, [0, 0])
        trace = marking.Trace(
            [
                {"a": False},
                {"a": True},
                {"a": True},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
            ],
            2,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (2, 3))

    def test_weakening_gu(self) -> None:
        formula = parser.parse_mtl("G (a U[0,2] b)")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": False, "b": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 5))

    def test_weakening_uf_right(self) -> None:
        formula = parser.parse_mtl("a U F[2,3] b")
        context, subformula = ctx.split_formula(formula, [1])
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (2, 7))
        formula = parser.parse_mtl("a U F[0,1] b")
        context, subformula = ctx.split_formula(formula, [1])
        trace = marking.Trace(
            [
                {"a": True, "b": False},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertIsNone(result)

    def test_weakening_uf_left(self) -> None:
        formula = parser.parse_mtl("F[0,1] b U a")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"a": False, "b": True},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": True, "b": True},
            ],
            3,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 2))
        trace = marking.Trace(
            [
                {"a": False, "b": True},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": True, "b": False},
            ],
            3,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertIsNone(result)
        trace = marking.Trace(
            [
                {"a": True, "b": False},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 1))
        trace = marking.Trace(
            [
                {"a": False, "b": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertIsNone(result)

    def test_weakening_gug_right(self) -> None:
        formula = parser.parse_mtl("G (a U G[1,4] b)")
        context, subformula = ctx.split_formula(formula, [0, 1])
        trace = marking.Trace(
            [
                {"a": False, "b": False},
                {"a": True, "b": True},
                {"a": True, "b": True},
                {"a": True, "b": False},
                {"a": True, "b": False},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (1, 2))

    def test_weakening_gngf(self) -> None:
        formula = parser.parse_mtl("G ! G F[0,2] p")
        context, subformula = ctx.split_formula(formula, [0, 0, 0])
        assert isinstance(
            subformula,
            (mtl.Always, mtl.Eventually, mtl.Until, mtl.Release),
        )
        context, subformula = ctx.partial_nnf(context, subformula)
        trace = marking.Trace(
            [
                {"p": False},
                {"p": False},
                {"p": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 1))

    def test_weakening_nfg(self) -> None:
        formula = parser.parse_mtl("! F G[0,1] (p | FALSE)")
        context, subformula = ctx.split_formula(formula, [0, 0])
        assert isinstance(
            subformula,
            (mtl.Always, mtl.Eventually, mtl.Until, mtl.Release),
        )
        context, subformula = ctx.partial_nnf(context, subformula)
        trace = marking.Trace(
            [
                {"p": False},
                {"p": True},
                {"p": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 2))

    def test_weakening_ng(self) -> None:
        formula = parser.parse_mtl("! G[0,1] p")
        context, subformula = ctx.split_formula(formula, [0])
        assert isinstance(
            subformula,
            (mtl.Always, mtl.Eventually, mtl.Until, mtl.Release),
        )
        context, subformula = ctx.partial_nnf(context, subformula)
        trace = marking.Trace(
            [
                {"p": True},
                {"p": True},
                {"p": False},
            ],
            2,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 2))

    def test_weakening_rg_left(self) -> None:
        formula = parser.parse_mtl("G[0,2] a R b")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"a": True, "b": True},
                {"a": True, "b": False},
                {"a": False, "b": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 1))

    def test_weakening_rf_right(self) -> None:
        formula = parser.parse_mtl("a R F[0,1] b")
        context, subformula = ctx.split_formula(formula, [1])
        trace = marking.Trace(
            [
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": True, "b": True},
                {"a": True, "b": False},
            ],
            4,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 3))
        trace = marking.Trace(
            [
                {"a": False, "b": True},
                {"a": False, "b": False},
            ],
            1,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertIsNone(result)
        trace = marking.Trace(
            [
                {"a": False, "b": False},
                {"a": False, "b": False},
                {"a": True, "b": True},
            ],
            1,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 2))

    def test_weakening_rf_left_vacuous_no_candidates(self) -> None:
        """The obligation holds over the whole covering interval and every
        recursive call fails. The vacuous first disjunct of release still
        satisfies the formula, so the original interval is returned."""
        formula = parser.parse_mtl("F[0,1] b R c")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"b": False, "c": True},
                {"b": False, "c": True},
                {"b": False, "c": True},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 1))

    def test_weakening_rf_left_vacuous_beats_candidates(self) -> None:
        """The obligation holds over the whole covering interval while the
        recursive calls also succeed. The original interval is strongest, so
        it must be preferred over the strictly weaker candidates."""
        formula = parser.parse_mtl("F[0,0] b R[1,2] c")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"b": False, "c": True},
                {"b": False, "c": True},
                {"b": False, "c": True},
                {"b": True, "c": True},
            ],
            3,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        # The candidates from the recursive calls are (0, 2) and (0, 1).
        self.assertTupleEqual(result, (0, 0))

    def test_weakening_rf_left_break_still_none(self) -> None:
        """When the obligation fails part-way through the covering interval
        the vacuous disjunct does not apply, so an empty candidate list still
        means no weakening exists."""
        formula = parser.parse_mtl("F[0,1] b R c")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"b": False, "c": True},
                {"b": False, "c": False},
                {"b": False, "c": False},
            ],
            0,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertIsNone(result)

    def test_weakening_rf_right_offset_interval(self) -> None:
        """The releaser must be tested at `trace_idx + i`, not offset again by
        the left bound of the release interval."""
        formula = parser.parse_mtl("p R[1,3] F[0,1] q")
        context, subformula = ctx.split_formula(formula, [1])
        trace = marking.Trace(
            [
                {"p": False, "q": False},
                {"p": True, "q": True},
                {"p": False, "q": False},
                {"p": False, "q": False},
                {"p": False, "q": True},
            ],
            4,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        # `p` releases at index 1, so the scan stops there. Adding the left
        # bound twice would read `p` at index 2, run on, and return (0, 2).
        self.assertTupleEqual(result, (0, 1))


class TestWeakenDirect(unittest.TestCase):

    def test_weaken_direct_release_1(self) -> None:
        formula = parser.parse_mtl("b R[0,2] a")
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": False, "b": False},
            ],
            0,
        )
        result = weaken.Weaken(
            ctx.Hole(),
            formula,
            trace,
        ).weaken()
        self.assertEqual(result, (0, 1))
        formula = parser.parse_mtl("a R[0,2] b")
        result = weaken.Weaken(
            ctx.Hole(),
            formula,
            trace,
        ).weaken()
        self.assertIsNone(result)

    def test_weaken_direct_release_2(self) -> None:
        formula = parser.parse_mtl("b R[0,2] a")
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": True},
                {"a": False, "b": False},
            ],
            0,
        )
        result = weaken.Weaken(
            ctx.Hole(),
            formula,
            trace,
        ).weaken()
        self.assertEqual(result, (0, 2))


def _lasso(states: str, loop: int | None) -> marking.Trace:
    """A trace from one word per state, naming the propositions that hold.
    Without a loop, the trace is finite."""
    return marking.Trace(
        [{v: v in state for v in "pqr"} for state in states.split()],
        loop,
    )


class TestWeakenFuzzed(unittest.TestCase):
    """Counterexamples found by fuzzing against the MTL semantics. A dot is a
    state in which nothing holds."""

    def _check(
        self,
        formula: str,
        indices: list[int],
        trace: marking.Trace,
        expected: mtl.Interval | None,
    ) -> None:
        context, subformula = ctx.split_formula(
            parser.parse_mtl(formula),
            indices,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertEqual(result, expected)

    def test_release_holds_without_a_releaser(self) -> None:
        """`q` never holds, and `r` holds throughout."""
        trace = _lasso("r pr", 1)
        self._check("F[0,0] p & (q R[0,1] r)", [0], trace, (0, 1))
        self._check("F[0,0] p & (q R r)", [0], trace, (0, 1))

    def test_interval_past_the_end_of_a_finite_trace(self) -> None:
        """No state is left to read, so `G` and `R` hold, and `F` and `U`
        cannot."""
        trace = _lasso(". . .", None)
        self._check("G[5,6] (F[0,1] p)", [0], trace, (0, 1))
        self._check("(F[0,1] p) R[5,6] q", [0], trace, (0, 1))
        self._check("q R[5,6] (F[0,1] p)", [1], trace, (0, 1))
        self._check("G[5,7] p", [], trace, (5, 7))
        self._check("F[5,6] (F[0,1] p)", [0], trace, None)
        self._check("(F[0,1] p) U[5,6] q", [0], trace, None)
        self._check("F[5,7] p", [], trace, None)

    def test_next_at_the_end_of_a_finite_trace(self) -> None:
        self._check("X (G[0,1] p)", [0], _lasso("p", None), None)
        self._check("X (G[0,1] p)", [0], _lasso(". p", None), (0, 1))

    def test_negated_next_at_the_end_of_a_finite_trace(self) -> None:
        """`!X` holds at the last state, where `X !` does not."""
        context, subformula = ctx.split_formula(
            parser.parse_mtl("!(X (F[0,1] p))"),
            [0, 0],
        )
        assert isinstance(subformula, mtl.Eventually)
        context, subformula = ctx.partial_nnf(context, subformula)
        trace = _lasso("p", None)
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertEqual(result, (0, 1))

    def test_finite_trace_is_weakened_up_to_its_end(self) -> None:
        self._check("F[0,0] p", [], _lasso(". p .", None), (0, 1))
        self._check("F[0,0] p", [], _lasso(". .", None), None)
        self._check("G[0,5] p", [], _lasso("p p", None), (0, 5))
        self._check("G[0,2] p", [], _lasso("p . p", None), (0, 0))

    def test_unfinished_trace_is_weakened_into_its_unknown_states(self) -> None:
        """LTLf gives None here, but a later state can still have `p`."""
        trace = _lasso("p . . .", None)
        trace = marking.Trace(trace.trace, None, unfinished=True)
        self._check("G ((!p) | F[1,2] p)", [0, 1], trace, (1, 4))
        self._check("F[1,5] p", [], trace, (1, 5))
        self._check("G[0,5] p", [], trace, (0, 0))
        self._check("G[1,5] p", [], trace, None)

    def test_unbounded_until_wraps_round_the_loop(self) -> None:
        trace = _lasso("r pq", 0)
        self._check("F[0,0] p & G (q U r)", [0], trace, (0, 1))

    def test_unbounded_always_with_a_lower_bound_reads_every_state(
        self,
    ) -> None:
        """`r` is false at state 0, which comes round again at position 2."""
        trace = _lasso(". pr", 0)
        self._check("F[0,0] p & G[1,∞] r", [0], trace, None)

    def test_unbounded_eventually_with_a_lower_bound_reads_every_state(
        self,
    ) -> None:
        trace = _lasso("q p", 0)
        self._check("F[0,0] p & F[1,∞] q", [0], trace, (0, 1))

    def test_next_above_the_weakened_operator(self) -> None:
        self._check("X (F[0,0] p)", [0], _lasso(". . p", 0), (0, 1))
        self._check("X (F[0,0] p)", [0], _lasso(".", 0), None)

    def test_release_with_a_lower_bound_on_the_right(self) -> None:
        trace = _lasso(". p", 0)
        self._check("!p R[1,2] (p R[0,0] p)", [1], trace, None)

    def test_unbounded_release_is_contracted(self) -> None:
        """Leaving the interval alone is only right if every position allows it."""
        trace = _lasso(". r . q", 0)
        self._check("G[0,1] (r R[1,∞] !q)", [0], trace, (1, 1))


class TestWeakenFinite(unittest.TestCase):

    def test_weaken_f(self) -> None:
        formula = parser.parse_mtl("F[0,1] a")
        context, subformula = ctx.split_formula(formula, [])
        trace = marking.Trace(
            [
                {"a": False},
                {"a": False},
                {"a": False},
            ],
            None,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertIsNone(result)

    def test_weaken_gf(self) -> None:
        formula = parser.parse_mtl("G F[0,2] a")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"a": True},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
                {"a": False},
                {"a": True},
            ],
            None,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 3))

    def test_weaken_gu(self) -> None:
        formula = parser.parse_mtl("G (a U[0,2] b)")
        context, subformula = ctx.split_formula(formula, [0])
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": True, "b": False},
            ],
            None,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertIsNone(result)

    def test_weaken_r(self) -> None:
        formula = parser.parse_mtl("a R[0,2] b")
        context, subformula = ctx.split_formula(formula, [])
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": True, "b": False},
            ],
            None,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        self.assertIsNone(result)
        trace = marking.Trace(
            [
                {"a": False, "b": True},
                {"a": False, "b": True},
                {"a": False, "b": True},
            ],
            None,
        )
        result = weaken.Weaken(context, subformula, trace).weaken()
        assert result is not None
        self.assertTupleEqual(result, (0, 2))


if __name__ == "__main__":
    unittest.main()
