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

    def test_linear_objective_changes_keep_target_cell_and_bounds(self):
        problem = load_problem('hard')
        state = sample_state(problem, random.Random(112))
        cache = FormationState(problem, [state[j] for j in range(6) for _ in range(problem.n_sat)])
        epoch = 1
        cell = cache._cell(state, epoch)
        model = CellFeasibilityLP(problem, epoch)
        rng = random.Random(113)
        for _ in range(4):
            objective = model.solver.Objective()
            objective.Clear()
            for variable in model.variables:
                objective.SetCoefficient(variable, rng.gauss(0., 1.))
            objective.SetMinimization()
            moved = model.solve(cell)
            self.assertIsNotNone(moved)
            self.assertEqual(cache._cell(moved, epoch), cell)
            trial = cache.x[:]
            for j, value in enumerate(moved):
                trial[j*problem.n_sat] = value
            problem.decode(trial)
            candidate = cache.replace(trial)
            self.assertEqual(candidate.key[0], problem.fitness(trial)[0])

    def test_tiny_budget_does_not_claim_an_improvement(self):
        problem = load_problem('easy')
        source = {'problem': 'tiny-observatory-in-dro', 'x': [0.]*30, 'fitness': -3/441}
        result = find_move(problem, source, lp_limit=1, allow_sideways=True)
        self.assertEqual(result['x'], source['x'])
        self.assertEqual(result['lp_vertex_search']['move_type'], 'lp_limit')
        self.assertEqual(result['lp_vertex_search']['lp_calls'], 1)
        self.assertTrue(verify_record(result)['valid'])

    def test_validation_and_output_overwrite_protection(self):
        problem = load_problem('easy')
        source = {'problem': 'tiny-observatory-in-dro', 'x': [0.]*30, 'fitness': -3/441}
        for kwargs in [{'directions': 0}, {'lp_limit': False}, {'seed': True}]:
            with self.assertRaises(ValueError):
                find_move(problem, source, **kwargs)
        with tempfile.TemporaryDirectory() as folder:
            start = Path(folder) / 'start.json'
            start.write_text(json.dumps(source), encoding='utf-8')
            output = Path(folder) / 'result.json'
            args = ['--start', str(start), '--output', str(output), '--lp-limit', '1']
            with contextlib.redirect_stdout(io.StringIO()):
                main(args)
            original = output.read_bytes()
            self.assertTrue(verify_record(load_record(output))['valid'])
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(args)
            self.assertEqual(output.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
