import contextlib
import io
import json
from pathlib import Path
import random
import tempfile
import unittest

from mission.lp_grid_search import CellFeasibilityLP
from mission.problems import load_problem
from mission.sampling import sample_state
from mission.search_state import FormationState
from scripts.run_lp_vertex_probe import find_move, main
from scripts.verify_solution import load_record, verify_record

try:
    from ortools.linear_solver import pywraplp
except ImportError:
    pywraplp = None


@unittest.skipIf(pywraplp is None, 'Optional OR-Tools LP solver is unavailable')
class VertexProbeTests(unittest.TestCase):
    def test_excluded_profiles_are_not_returned_again(self):
        problem = load_problem('easy')
        source = {'problem': 'tiny-observatory-in-dro', 'x': [0.]*30, 'fitness': -3/441}
        first = find_move(problem, source, directions=1, seed=11, lp_limit=5000)
        self.assertEqual(first['lp_vertex_search']['move_type'], 'improved')
        excluded = {tuple(tuple(cells) for cells in FormationState(problem, first['x']).cells)}
        second = find_move(problem, source, directions=1, seed=11, lp_limit=5000,
                           excluded_profiles=excluded)
        self.assertEqual(second['lp_vertex_search']['move_type'], 'improved')
        profile = tuple(tuple(cells) for cells in FormationState(problem, second['x']).cells)
        self.assertNotIn(profile, excluded)

