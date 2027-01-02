"""Regression tests for the replay checks. Run with python -m unittest tools.test_check_moves."""
from collections import Counter
import unittest

import chess

from .check_moves import check_output


def line(san, uci, **kwargs):
    return dict(f=chess.STARTING_FEN, n=0, s=san.split(), m=uci.split(), **kwargs)


class CheckMovesTest(unittest.TestCase):
    def check(self, lines, md=""):
        return check_output(lines, [("test.md", md)], Counter())

    def test_after_omission(self):
        moves = line("e4 (생략) e5", "e2e4 0000 e4e5")
        self.assertFalse(self.check({"1": moves}))
        moves["m"][-1] = "e4e6"
        self.assertTrue(self.check({"1": moves}))

    def test_check_cannot_be_omitted(self):
        moves = line("e4 d5 Bb5+ (생략)", "e2e4 d7d5 f1b5 0000")
        self.assertTrue(self.check({"1": moves}))
        moves["s"][-1], moves["m"][-1] = "c6", "c7c6"
        moves["examples"] = [3]
        self.assertFalse(self.check({"1": moves}))

    def test_side_that_just_moved_cannot_be_in_check(self):
        bad = line("", "")
        bad["f"] = "4k3/8/8/8/8/8/4R3/4K3 w - - 0 1"
        self.assertTrue(self.check({"1": bad}))
        bad["f"] = "8/8/8/8/8/8/4R3/4K3 w - - 0 1"
        self.assertFalse(self.check({"1": bad}))  # 개념 설명용 부분 도해

    def test_false_check_marker(self):
        self.assertTrue(self.check({"1": line("e4+", "e2e4")}))

    def test_return_with_shared_prefix(self):
        lines = {"1": line("e4 d5", "e2e4 d7d5"),
                 "2": line("e4 c5", "e2e4 c7c5", u=[1, 1])}
        self.assertFalse(self.check(lines))
        lines["2"]["u"] = [1, 2]
        self.assertTrue(self.check(lines))

    def test_cycles(self):
        lines = {"1": line("e4", "e2e4", u=[2, 0]), "2": line("d4", "d2d4", u=[1, 0])}
        self.assertTrue(self.check(lines))

    def test_links_in_this_volume(self):
        lines = {"1": line("Nf3", "g1f3")}
        fig = f"::: board #g1 line=1.0\nfen: {chess.STARTING_BOARD_FEN}\n:::"
        self.assertFalse(self.check(lines, fig + "\n[1.Nf3!](m:1.1)"))
        for text in [fig.replace("=1.0", "=2.0"), fig.replace("=1.0", "=1.1"),
                     "[Nf3](m:1.2)", "[Nf6](m:1.1)", "[2.Nf3](m:1.1)"]:
            with self.subTest(text=text):
                self.assertTrue(self.check(lines, text))
