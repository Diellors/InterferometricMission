import unittest

from mission.lp_grid_search import catalog_key, search
from mission.problems import load_problem
from scripts.run_lp_vertex_probe import find_move

try:
    from ortools.linear_solver import pywraplp
except ImportError:
    pywraplp = None


@unittest.skipIf(pywraplp is None, 'Optional OR-Tools LP solver is unavailable')
class CatalogCacheTests(unittest.TestCase):
    def test_completed_catalog_is_reused_across_search_methods(self):
        problem = load_problem('easy')
        x = [0.]*30
        cache = {}
        first = search(problem, x, max_lp_calls=3000, catalog_cache=cache)
        self.assertTrue(cache)
        self.assertGreaterEqual(first['lp_grid_search']['lp_calls'], problem.grid_size**3)
        second = search(problem, x, max_lp_calls=10, catalog_cache=cache)
        self.assertEqual(second['lp_grid_search']['catalog_reuses'], 1)
        self.assertLessEqual(second['lp_grid_search']['lp_calls'], 10)
        self.assertLessEqual(second['fitness'], problem.fitness(x)[0])
        source = {'problem': 'tiny-observatory-in-dro', 'x': x, 'fitness': problem.fitness(x)[0]}
        result = find_move(problem, source, directions=1, lp_limit=10, catalog_cache=cache)
        self.assertTrue(result['lp_vertex_search']['catalog_reused'])
        self.assertEqual(result['fitness'], problem.fitness(result['x'])[0])

    def test_partial_catalogs_are_not_cached(self):
        problem = load_problem('easy')
        cache = {}
        search(problem, [0.]*30, max_lp_calls=1, catalog_cache=cache)
        self.assertEqual(cache, {})
        source = {'problem': 'tiny-observatory-in-dro', 'x': [0.]*30, 'fitness': -3/441}
        find_move(problem, source, lp_limit=1, catalog_cache=cache)
        self.assertEqual(cache, {})

    def test_keys_separate_model_epochs_and_boundary_margins(self):
        easy, hard = load_problem('easy'), load_problem('hard')
        key = catalog_key(easy, 0, 1e-5)
        self.assertNotEqual(key, catalog_key(easy, 1, 1e-5))
        self.assertNotEqual(key, catalog_key(easy, 0, 1e-6))
        self.assertNotEqual(key, catalog_key(hard, 0, 1e-5))


if __name__ == '__main__':
    unittest.main()
