import contextlib
import io
import json
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

from mission.lp_grid_search import CellFeasibilityLP
from mission.protected_lp_search import search
from mission.problems import load_problem
from mission.sampling import sample_state
from mission.search_state import FormationState
from scripts.run_protected_lp import main
from scripts.verify_solution import load_record, verify_record

try:
    from ortools.linear_solver import pywraplp
except ImportError:
    pywraplp = None


@unittest.skipIf(pywraplp is None, 'Optional OR-Tools LP solver is unavailable')
class ProtectedSearchTests(unittest.TestCase):
    def test_protection_preserves_cells_and_can_be_cleared(self):
        problem = load_problem('easy')
        state = sample_state(problem, random.Random(153))
        current = FormationState(problem, [state[j] for j in range(6) for _ in range(problem.n_sat)])
        model = CellFeasibilityLP(problem, 0)
        expected = {e: current._cell(state,e) for e in [1,2]}
        model.protect_cells(expected)
        recovered = model.solve(current._cell(state,0),state)
        self.assertIsNotNone(recovered)
        self.assertTrue(all(current._cell(recovered,e)==cell for e,cell in expected.items()))
        model.protect_cells({})
        self.assertEqual(model.protected_cells,{})
        with self.assertRaises(ValueError):
            model.protect_cells({0:(0,0,0)})
        with self.assertRaises(ValueError):
            model.protect_cells({1:(99,0,0)})

    def test_all_protection_keeps_every_observation_count_monotone(self):
        problem = load_problem('easy')
        result = search(problem,[0.]*30,max_moves=2,max_lp_calls=5000)
        previous = (3,3,3)
        for change in result['protected_lp']['changes']:
            self.assertTrue(all(a>=b for a,b in zip(change['counts'],previous)))
            previous = change['counts']
        self.assertTrue(result['protected_lp']['changes'])
        self.assertEqual(result['fitness'],problem.fitness(result['x'])[0])

    def test_sampled_weakest_protection_improves_leximin_order(self):
        problem = load_problem('easy')
        result = search(problem,[0.]*30,max_moves=2,max_lp_calls=5000,
                        protection='weakest',directions=2,seed=154)
        previous = (3,3,3)
        for change in result['protected_lp']['changes']:
            order = tuple(sorted(change['counts']))
            self.assertGreater(order,previous)
            previous = order
        self.assertTrue(all(b<=a for a,b in zip(result['history'],result['history'][1:])))
        self.assertEqual(result['fitness'],problem.fitness(result['x'])[0])

    def test_budget_and_invalid_or_cropped_inputs(self):
        problem = load_problem('easy')
        result = search(problem,[0.]*30,max_lp_calls=1)
        self.assertEqual(result['x'],[0.]*30)
        self.assertEqual(result['protected_lp']['stop_reason'],'lp_limit')
        for kwargs in [{'protection':'invalid'},{'max_moves':0},{'directions':-1},{'seed':True},{'epsilon':0.},
                       {'shuffle_satellites':1},{'skip_infeasible':'yes'}]:
            with self.assertRaises(ValueError):
                search(problem,[0.]*30,**kwargs)
        cropped = [0.]*30
        cropped[0] = 1.
        with self.assertRaises(ValueError):
            search(problem,cropped)

    def test_unprotected_shuffled_search_is_reproducible_and_leximin(self):
        problem = load_problem('easy')
        options = dict(max_moves=3,max_lp_calls=5000,protection='none',directions=3,
                       seed=155,shuffle_satellites=True,skip_infeasible=True)
        first = search(problem,[0.]*30,**options)
        second = search(problem,[0.]*30,**options)
        self.assertEqual(first,second)
        previous = (3,3,3)
        self.assertTrue(first['protected_lp']['changes'])
        for change in first['protected_lp']['changes']:
            order = tuple(sorted(change['counts']))
            self.assertGreater(order,previous)
            previous = order
        self.assertEqual(first['fitness'],problem.fitness(first['x'])[0])

    def test_cli_preserves_existing_result(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            start = root/'start.json'
            start.write_text(json.dumps({'problem':'tiny-observatory-in-dro','x':[0.]*30,
                                         'fitness':-3/441}),encoding='utf-8')
            output = root/'run'
            args = ['--start',str(start),'--output',str(output),'--target','0']
            with contextlib.redirect_stdout(io.StringIO()):
                main(args)
            result = output/'result.json'
            self.assertTrue(verify_record(load_record(result))['valid'])
            original = result.read_bytes()
            with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
                main(args)
            self.assertEqual(result.read_bytes(),original)

    def test_candidate_tables_only_rebuild_accepted_formations(self):
        problem = load_problem('easy')
        calls = []
        original = FormationState.replace
        def counted(state,x):
            calls.append(1)
            return original(state,x)
        with patch.object(FormationState,'replace',counted):
            result = search(problem,[0.]*30,max_moves=3,max_lp_calls=5000,
                            protection='none',directions=8,seed=156)
        self.assertEqual(len(calls),len(result['protected_lp']['changes']))
        self.assertGreater(result['evaluations'],len(calls))
        self.assertEqual(result['fitness'],problem.fitness(result['x'])[0])


if __name__ == '__main__':
    unittest.main()
