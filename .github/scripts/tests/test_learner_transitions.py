"""Check the study moves in the exercise against the declared action-last tensor."""

import ast
import re
import unittest
from fractions import Fraction
from pathlib import Path

GNN = Path(__file__).resolve().parents[3] / "gnn"


class LearnerTransitionTest(unittest.TestCase):
    def test_study_moves(self):
        model = (GNN / "learner_perception_model.md").read_text(encoding="utf-8")
        exercise = (GNN / "map_the_model.template.md").read_text(encoding="utf-8")
        self.assertIn("b_tensor_order: next_state_previous_state_action", model)
        block = model.split("## InitialParameterization")[1].split("## Equations")[0]
        (payload,) = re.findall(r"^B=\{([^}]+)\}", block, re.MULTILINE)
        tensor = ast.literal_eval(f"({payload})")
        self.assertEqual(len(tensor), 2)
        for row in tensor:
            self.assertEqual(len(row), 2)
            self.assertTrue(all(len(pair) == 2 for pair in row))

        for previous, state in enumerate(("rooted", "floating")):
            columns = []
            for action in (0, 1):
                column = tuple(Fraction(str(row[previous][action])) for row in tensor)
                self.assertEqual(sum(column), 1)
                target = previous if action == 0 else 1 - previous
                self.assertEqual(column[target], Fraction("0.85" if action == 0 else "0.80"))
                columns.append(f"({float(column[0]):.2f}, {float(column[1]):.2f})")
            self.assertIn(f"| {state} | {columns[0]} | {columns[1]} |", exercise)
