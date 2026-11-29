import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.refine_lp_target import main, run_refinement
from scripts.verify_solution import load_record, verify_record

try:
    from ortools.linear_solver import pywraplp
except ImportError:
    pywraplp = None


class RefinementTargetTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.start = self.root / 'start.json'
        self.start.write_text(json.dumps({'problem': 'tiny-observatory-in-dro',
                                         'x': [0.]*30, 'fitness': -3/441}), encoding='utf-8')

    def test_already_reached_target_does_not_start_lp_search(self):
        with patch('scripts.refine_lp_target.find_move') as move:
            summary = run_refinement(self.start, self.root / 'done', target=0.)
        move.assert_not_called()
        self.assertTrue(summary['target_reached'])
        self.assertEqual(summary['stages'], 0)
        self.assertTrue(verify_record(load_record(self.root / 'done/best.json'))['valid'])

    def test_invalid_targets_and_budgets_do_not_create_output(self):
        for index, kwargs in enumerate([{'target': -1.}, {'target': float('nan')}, {'stages': 0},
                                        {'directions': 0}, {'seed': True}, {'lp_limit': False}]):
            output = self.root / f'bad-{index}'
            with self.assertRaises(ValueError):
                run_refinement(self.start, output, **kwargs)
            self.assertFalse(output.exists())

    @unittest.skipIf(pywraplp is None, 'Optional OR-Tools LP solver is unavailable')
    def test_small_budget_retains_best_and_existing_output(self):
        output = self.root / 'run'
        with contextlib.redirect_stdout(io.StringIO()):
            summary = run_refinement(self.start, output, target=-0.1, stages=2,
                                     directions=1, lp_limit=1)
        self.assertFalse(summary['target_reached'])
        self.assertEqual(summary['stages'], 2)
        self.assertTrue(verify_record(load_record(output / 'best.json'))['valid'])
        record = (output / 'best.json').read_bytes()
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(['--start', str(self.start), '--output', str(output), '--target', '-0.1'])
        self.assertEqual((output / 'best.json').read_bytes(), record)


if __name__ == '__main__':
    unittest.main()
