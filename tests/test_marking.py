"""Unit tests for trace marking and state evaluation."""

import unittest

from src import marking, util
from src.logic import mtl, parser


class TestFiniteTrace(unittest.TestCase):
    """LTLf: `X`, `F`, and `U` need a witness inside the trace, and `G` and
    `R` ask nothing of positions past its end."""

    def _check(self, formula: str, states: str, *, expected: bool) -> None:
        trace = marking.Trace(
            [{v: v in state for v in "pq"} for state in states.split()],
            None,
        )
        parsed = parser.parse_mtl(formula)
        with self.subTest(formula=formula, states=states):
            result = marking.Marking(trace, parsed).get(parsed, 0)
            self.assertEqual(result, expected)

    def test_next_is_strong(self) -> None:
        self._check("X p", ". p", expected=True)
        self._check("X p", "p", expected=False)
        self._check("!(X p)", "p", expected=True)
        self._check("X (!p)", "p", expected=False)

    def test_eventually_needs_a_witness(self) -> None:
        for interval in ("[0,5]", "[2,3]", ""):
            self._check(f"F{interval} p", ". .", expected=False)
        self._check("F[1,5] p", ". p", expected=True)

    def test_always_ignores_positions_past_the_end(self) -> None:
        self._check("G[0,5] p", "p p", expected=True)
        self._check("G[2,3] p", ". .", expected=True)
        self._check("G p", "p .", expected=False)

    def test_until_needs_a_witness(self) -> None:
        self._check("p U[0,5] q", "p p", expected=False)
        self._check("p U q", "p p", expected=False)
        self._check("p U[0,5] q", "p q", expected=True)

    def test_release_holds_to_the_end(self) -> None:
        self._check("p R[0,5] q", "q q", expected=True)
        self._check("p R[2,3] q", ". .", expected=True)
        self._check("p R q", "q .", expected=False)


class TestUnfinishedTrace(unittest.TestCase):
    """The states that were not recorded are unknown, so a formula is marked
    true unless the recorded ones refute it."""

    def _check(self, formula: str, states: str, *, expected: bool) -> None:
        trace = marking.Trace(
            [{v: v in state for v in "pq"} for state in states.split()],
            None,
            unfinished=True,
        )
        parsed = parser.parse_mtl(formula)
        with self.subTest(formula=formula, states=states):
            result = marking.Marking(trace, parsed).get(parsed, 0)
            self.assertEqual(result, expected)

    def test_recorded_states_decide(self) -> None:
        self._check("F[0,1] p", ". .", expected=False)
        self._check("G p", "p .", expected=False)
        self._check("X p", "p .", expected=False)
        self._check("p U q", "p .", expected=False)

    def test_later_states_are_unknown(self) -> None:
        for formula in ("X X p", "F[0,2] p", "G[2,3] p", "F p", "q R[2,2] p"):
            self._check(formula, ". .", expected=True)
            self._check(formula.replace("p", "(!p)"), ". .", expected=True)

    def test_negation_of_an_unknown_is_unknown(self) -> None:
        self._check("!(X p)", ".", expected=True)
        self._check("!(!(X p))", ".", expected=True)
        self._check("(X p) -> FALSE", ".", expected=True)
        self._check("!(!p)", ".", expected=False)

    def test_constants_are_known(self) -> None:
        self._check("X FALSE", ".", expected=False)
        self._check("!(X TRUE)", ".", expected=False)

    def test_unknown_state_is_not_printed(self) -> None:
        trace = marking.Trace(
            [{"p": True}, {"p": False}],
            None,
            unfinished=True,
        )
        formula = parser.parse_mtl("X p")
        result = util.format_expect(str(marking.Marking(trace, formula)))
        expected = util.format_expect("""
                   0 1
            X (p) │ │●│
            p     │●│ │
            """)
        self.assertEqual(result, expected)


class TestTrace(unittest.TestCase):
    def test_trace_idx(self) -> None:
        trace = marking.Trace(
            [
                {"a": True},
                {"a": True},
                {"a": True},
                {"a": True},
            ],
            2,
        )
        self.assertEqual(trace.idx(0), 0)
        self.assertEqual(trace.idx(1), 1)
        self.assertEqual(trace.idx(2), 2)
        self.assertEqual(trace.idx(3), 3)
        self.assertEqual(trace.idx(4), 2)
        self.assertEqual(trace.idx(5), 3)
        self.assertEqual(trace.idx(6), 2)

    def test_trace_right_idx(self) -> None:
        trace = marking.Trace(
            [
                {"a": True},
                {"a": True},
                {"a": True},
                {"a": True},
                {"a": True},
            ],
            2,
        )
        self.assertEqual(trace.idx(trace.right_idx(0, 0)), 4)
        self.assertEqual(trace.idx(trace.right_idx(1, 0)), 4)
        self.assertEqual(trace.idx(trace.right_idx(2, 0)), 4)
        self.assertEqual(trace.idx(trace.right_idx(3, 0)), 2)
        self.assertEqual(trace.idx(trace.right_idx(4, 0)), 3)
        self.assertEqual(trace.idx(trace.right_idx(5, 0)), 4)
        self.assertEqual(trace.idx(trace.right_idx(6, 0)), 2)

    def test_right_idx_of_a_finite_trace(self) -> None:
        """The result is an offset, so it shrinks as the position moves on."""
        trace = marking.Trace([{"a": True}, {"a": True}, {"a": True}], None)
        self.assertEqual(trace.right_idx(0, 0), 2)
        self.assertEqual(trace.right_idx(0, 2), 0)
        self.assertEqual(trace.right_idx(5, 0), 2)


class TestMarkingLasso(unittest.TestCase):

    def setUp(self) -> None:
        super().setUp()
        self.addTypeEqualityFunc(str, self.assertMultiLineEqual)

    def test_fmt_markings_gf(self) -> None:
        formula = parser.parse_mtl("G (F[0, 4] (trigger))")
        trace = marking.Trace(
            [
                {"trigger": False},
                {"trigger": False},
                {"trigger": False},
                {"trigger": False},
                {"trigger": False},
                {"trigger": False},
                {"trigger": True},
            ],
            1,
        )
        expected = util.format_expect(
            """
                                   0 1 2 3 4 5 6
            G (F[0, 4] (trigger)) │ │ │ │ │ │ │ │
            F[0, 4] (trigger)     │ │ │●│●│●│●│●│
            trigger               │ │ │ │ │ │ │●│
            =Lasso=                  └─────────┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)
        formula = parser.parse_mtl("G (F[0, 4] (a))")
        trace = marking.Trace(
            [
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
            ],
            0,
        )
        expected = util.format_expect(
            """
                             0 1 2 3 4
            G (F[0, 4] (a)) │●│●│●│●│●│
            F[0, 4] (a)     │●│●│●│●│●│
            a               │ │ │ │ │●│
            =Lasso=          └───────┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)

    def test_fmt_markings_f(self) -> None:
        formula = parser.parse_mtl("F ((a | b))")
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": False, "b": True},
            ],
            0,
        )
        expected = util.format_expect(
            """
                         0 1
            F ((a | b)) │●│●│
            (a | b)     │●│●│
            b           │ │●│
            a           │●│ │
            =Lasso=      └─┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)

    def test_fmt_markings_gfg(self) -> None:
        formula = parser.parse_mtl("G (F[0, 4] (G[0, 2] (a)))")
        trace = marking.Trace(
            [
                {"a": True},
                {"a": True},
                {"a": True},
                {"a": False},
                {"a": False},
                {"a": True},
                {"a": True},
                {"a": False},
                {"a": False},
                {"a": True},
            ],
            9,
        )
        expected = util.format_expect(
            """
                                       0 1 2 3 4 5 6 7 8 9
            G (F[0, 4] (G[0, 2] (a))) │ │ │ │ │ │●│●│●│●│●│
            F[0, 4] (G[0, 2] (a))     │●│ │ │ │ │●│●│●│●│●│
            G[0, 2] (a)               │●│ │ │ │ │ │ │ │ │●│
            a                         │●│●│●│ │ │●│●│ │ │●│
            =Lasso=                                      ⊔
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)
        trace = marking.Trace(
            [
                {"a": True},
                {"a": True},
                {"a": True},
                {"a": False},
                {"a": True},
                {"a": True},
                {"a": True},
                {"a": False},
                {"a": False},
                {"a": True},
            ],
            9,
        )
        expected = util.format_expect(
            """
                                       0 1 2 3 4 5 6 7 8 9
            G (F[0, 4] (G[0, 2] (a))) │●│●│●│●│●│●│●│●│●│●│
            F[0, 4] (G[0, 2] (a))     │●│●│●│●│●│●│●│●│●│●│
            G[0, 2] (a)               │●│ │ │ │●│ │ │ │ │●│
            a                         │●│●│●│ │●│●│●│ │ │●│
            =Lasso=                                      ⊔
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)
        formula = parser.parse_mtl("G (F (G[2, 5] (a)))")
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
        expected = util.format_expect(
            """
                                 0 1 2 3 4 5 6
            G (F (G[2, 5] (a))) │ │ │ │ │ │ │ │
            F (G[2, 5] (a))     │ │ │ │ │ │ │ │
            G[2, 5] (a)         │ │ │ │ │ │ │ │
            a                   │ │●│●│ │ │ │●│
            =Lasso=                  └───────┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)

    def test_fmt_markings_fg(self) -> None:
        formula = parser.parse_mtl("F (G[0, 1] (a))")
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
        markings = marking.Marking(trace, formula)
        formula = parser.parse_mtl("F (G[0, 2] (a))")
        expected = util.format_expect(
            """
                             0 1 2 3 4
            F (G[0, 2] (a)) │ │ │ │ │ │
            G[0, 2] (a)     │ │ │ │ │ │
            F (G[0, 1] (a)) │●│●│●│●│●│
            G[0, 1] (a)     │ │ │ │●│ │
            a               │ │ │ │●│●│
            =Lasso=          └───────┘
        """,
        )
        markings[formula]  # pylint: disable=pointless-statement
        self.assertEqual(util.format_expect(str(markings)), expected)

    def test_fmt_markings_fu(self) -> None:
        formula = parser.parse_mtl("F[0, 2] ((p U[1, 2] q))")
        trace = marking.Trace(
            [
                {"p": True, "q": False},
                {"p": True, "q": False},
                {"p": True, "q": True},
                {"p": False, "q": False},
            ],
            0,
        )
        expected = util.format_expect(
            """
                                     0 1 2 3
            F[0, 2] ((p U[1, 2] q)) │●│●│●│●│
            (p U[1, 2] q)           │●│●│ │ │
            q                       │ │ │●│ │
            p                       │●│●│●│ │
            =Lasso=                  └─────┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)

    def test_fmt_markings_ngu(self) -> None:
        formula = parser.parse_mtl("!G[0, 3] ((p U[1, 3] q))")
        trace = marking.Trace(
            [
                {"p": True, "q": False},
                {"p": True, "q": False},
                {"p": True, "q": True},
                {"p": True, "q": False},
                {"p": False, "q": False},
            ],
            0,
        )
        expected = util.format_expect(
            """
                                        0 1 2 3 4
            !(G[0, 3] ((p U[1, 3] q))) │●│●│●│●│●│
            G[0, 3] ((p U[1, 3] q))    │ │ │ │ │ │
            (p U[1, 3] q)              │●│●│ │ │●│
            q                          │ │ │●│ │ │
            p                          │●│●│●│●│ │
            =Lasso=                     └───────┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)

    def test_fmt_markings_r(self) -> None:
        formula = parser.parse_mtl("(b R[0, 2] a)")
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": False},
                {"a": False, "b": False},
            ],
            0,
        )
        expected = util.format_expect(
            """
                           0 1 2
            (b R[0, 2] a) │ │ │ │
            a             │●│●│ │
            =Lasso=        └───┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)
        trace = marking.Trace(
            [
                {"a": True, "b": False},
                {"a": True, "b": True},
                {"a": False, "b": False},
            ],
            0,
        )
        expected = util.format_expect(
            """
                           0 1 2
            (b R[0, 2] a) │●│●│ │
            b             │ │●│ │
            a             │●│●│ │
            =Lasso=        └───┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)

    def test_fmt_markings_ugf(self) -> None:
        formula = parser.parse_mtl("(G (F[0, 1] (b)) U a)")
        trace = marking.Trace(
            [
                {"a": False, "b": False},
                {"a": False, "b": True},
                {"a": False, "b": False},
                {"a": False, "b": True},
                {"a": True, "b": False},
            ],
            4,
        )
        expected = util.format_expect(
            """
                               0 1 2 3 4
        (G (F[0, 1] (b)) U a) │ │ │ │ │●│
        G (F[0, 1] (b))       │ │ │ │ │ │
        F[0, 1] (b)           │●│●│●│●│ │
        b                     │ │●│ │●│ │
        a                     │ │ │ │ │●│
        =Lasso=                        ⊔
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)
        formula = mtl.Until(
            mtl.Eventually(mtl.Prop("b"), (0, 1)),
            mtl.Prop("a"),
        )
        expected = util.format_expect(
            """
                           0 1 2 3 4
        (F[0, 1] (b) U a) │●│●│●│●│●│
        F[0, 1] (b)       │●│●│●│●│ │
        b                 │ │●│ │●│ │
        a                 │ │ │ │ │●│
        =Lasso=                    ⊔
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)

    def test_fmt_markings_long_bool(self) -> None:
        formula = parser.parse_mtl("(TRUE | a)")
        trace = marking.Trace(
            [
                {"a": True},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
                {"a": True},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": False},
                {"a": True},
            ],
            20,
        )
        expected = util.format_expect(
            """
                                        1 1 1 1 1 1 1 1 1 1 2 2 2 2 2 2 2 2 2 2 3 3 3
                    0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2
        (TRUE | a) │●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│●│
        a          │●│ │ │ │ │ │ │ │●│ │ │ │ │ │ │●│ │ │ │ │ │ │ │●│●│ │ │ │ │ │ │ │●│
        =Lasso=                                             └───────────────────────┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)
        formula = parser.parse_mtl("(FALSE | a)")
        expected = util.format_expect(
            """
                                         1 1 1 1 1 1 1 1 1 1 2 2 2 2 2 2 2 2 2 2 3 3 3
                     0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2
        (FALSE | a) │●│ │ │ │ │ │ │ │●│ │ │ │ │ │ │●│ │ │ │ │ │ │ │●│●│ │ │ │ │ │ │ │●│
        a           │●│ │ │ │ │ │ │ │●│ │ │ │ │ │ │●│ │ │ │ │ │ │ │●│●│ │ │ │ │ │ │ │●│
        =Lasso=                                              └───────────────────────┘
        """,
        )
        result = util.format_expect(str(marking.Marking(trace, formula)))
        self.assertEqual(result, expected)

    def test_fmt_markings_timer(self) -> None:
        trace = marking.Trace(
            [
                {"a": False, "b": False, "timer": 2},
                {"a": False, "b": True, "timer": 1},
                {"a": False, "b": False, "timer": 2},
                {"a": False, "b": True, "timer": 5},
                {"a": True, "b": False, "timer": 100},
            ],
            1,
        )
        expected = util.format_expect(
            """
               0 1 2 3 4
        timer │2│1│2│5│*│
        b     │ │●│ │●│ │
        a     │ │ │ │ │●│
        """,
        )
        result = util.format_expect(
            marking.markings_to_str(trace.to_markings(), None),
        )
        self.assertEqual(result, expected)
        expected = util.format_expect(
            """
                 0 1 2 3 4
        timer   │2│1│2│5│*│
        b       │ │●│ │●│ │
        a       │ │ │ │ │●│
        =Lasso=    └─────┘
        """,
        )
        result = util.format_expect(
            marking.markings_to_str(trace.to_markings(), trace.loop_start),
        )
        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()
