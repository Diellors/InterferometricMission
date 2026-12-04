import itertools
import json
from pathlib import Path
import random
import unittest

from mission.lp_pair_search import PairCoverage, build_pools, numpy_module, search
from mission.problems import load_problem
from mission.sampling import sample_state
from mission.search_state import FormationState

try:
    numpy_module()
    NUMPY = True
except ImportError:
    NUMPY = False


@unittest.skipUnless(NUMPY, 'Optional NumPy 2 is unavailable')
class PairSearchTests(unittest.TestCase):
    def make_pools(self):
        problem = load_problem('easy')
        rng = random.Random(16400)
        pools = [[[0.]*6,sample_state(problem,rng),sample_state(problem,rng)]
                 for _ in range(problem.n_sat)]
        return problem,[0.]*30,pools

    def test_all_pair_option_counts_match_full_model(self):
        problem,x,pools = self.make_pools()
        oracle = PairCoverage(problem,x,pools)
        for left,right in itertools.combinations(range(problem.n_sat),2):
            totals = oracle.totals(left,right)
            for li,ri in itertools.product(range(3),repeat=2):
                trial = oracle.chromosome(left,right,li,ri)
                native = FormationState(problem,trial)
                expected = [sum(len(c) for c in e) for e in native.counts]
                self.assertEqual(list(totals[:,li,ri]),expected)
                self.assertEqual(native.key[0],problem.fitness(trial)[0])

    def test_search_matches_exhaustive_finite_pool_optimum(self):
        problem,x,pools = self.make_pools()
        oracle = PairCoverage(problem,x,pools)
        expected = min(problem.fitness(oracle.chromosome(l,r,li,ri))[0]
                       for l,r in itertools.combinations(range(problem.n_sat),2)
                       for li,ri in itertools.product(range(3),repeat=2))
        result = search(problem,x,pools)
        self.assertEqual(result['fitness'],expected)
        self.assertEqual(result['pair_search']['combinations'],90)
        self.assertEqual(result['pair_search']['pairs_tested'],10)
        self.assertEqual(result['pair_search']['stop_reason'],'all_pairs')

    def test_invalid_pools_and_limits(self):
        problem,x,pools = self.make_pools()
        for bad in [pools[:-1], [[]]+pools[1:], [[[1.]*6]]+pools[1:]]:
            with self.assertRaises(ValueError):
                PairCoverage(problem,x,bad)
        bad = [[state[:] for state in pool] for pool in pools]
        bad[0].append([float('nan')]*6)
        with self.assertRaises(ValueError):
            PairCoverage(problem,x,bad)
        bad[0][-1] = [1.,0.,0.,0.,0.,0.]
        with self.assertRaises(ValueError):
            PairCoverage(problem,x,bad)
        for kwargs in [{'max_pairs':0},{'target':float('nan')},{'target':1.}]:
            with self.assertRaises(ValueError):
                search(problem,x,pools,**kwargs)
        result = search(problem,x,pools,max_pairs=1)
        self.assertEqual(result['pair_search']['pairs_tested'],1)
        result = search(problem,x,pools,target=0.)
        self.assertEqual(result['pair_search']['combinations'],0)
        self.assertEqual(result['pair_search']['stop_reason'],'target_reached')

    def test_hard_winning_pair_regression(self):
        root = Path(__file__).resolve().parents[1]
        fixture = json.loads((root/'tests/fixtures/hard_pair_160.json').read_text())
        record = json.loads((root/fixture['start']).read_text())
        problem = load_problem('hard')
        current = FormationState(problem,record['x'])
        pools = [[state[:]] for state in current.states]
        for i,state in zip(fixture['satellites'],fixture['states']):
            pools[i].append(state)
        oracle = PairCoverage(problem,record['x'],pools)
        left,right = fixture['satellites']
        trial = oracle.chromosome(left,right,1,1)
        native = FormationState(problem,trial)
        self.assertEqual(list(oracle.totals(left,right)[:,1,1]),
                         [sum(len(c) for c in e) for e in native.counts])
        self.assertEqual(problem.fitness(trial)[0],fixture['fitness'])
        self.assertLess(fixture['fitness'],-1.60)
        self.assertTrue(all(all(p is not None for p in e) for e in native.cells))

    def test_small_lp_pool_generation_is_reproducible(self):
        try:
            from ortools.linear_solver import pywraplp
        except ImportError:
            self.skipTest('Optional OR-Tools is unavailable')
        problem = load_problem('easy')
        options = dict(top_cells=1,sampled_cells=0,candidate_span=1,directions=0,seed=16401)
        first,meta = build_pools(problem,[0.]*30,**options)
        second,other = build_pools(problem,[0.]*30,**options)
        self.assertEqual((first,meta),(second,other))
        self.assertEqual(len(first),problem.n_sat)
        self.assertGreater(meta['lp_calls'],problem.grid_size**3)
        PairCoverage(problem,[0.]*30,first)


if __name__ == '__main__':
    unittest.main()
