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

