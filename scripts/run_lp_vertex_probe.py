"""Generate a strict improvement or an optional plateau move with LP vertices.

A plateau move is not reported as an improvement; it can seed a subsequent
LP-grid search. Continuous witnesses are rechecked by the full mission evaluator.
"""
import argparse
from itertools import product
from pathlib import Path
import random
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if (ROOT / '.runtime/cpsat').is_dir():
    sys.path.insert(0, str(ROOT / '.runtime/cpsat'))
from mission.lp_grid_search import CellFeasibilityLP, plane_tables
from mission.alns import remove
from mission.problems import load_problem
from mission.search_state import FormationState
from scripts.seek_targets import write_json
from scripts.verify_solution import load_record, verify_record


def profile_key(state):
    """Hash the projected formation, independent of continuous representatives."""
    return tuple(tuple(cells) for cells in state.cells)


def validate_settings(directions, seed, lp_limit):
    for name, value in [('directions', directions), ('lp_limit', lp_limit)]:
        if type(value) is not int or value < 1:
            raise ValueError(f'{name} must be a positive integer')
    if type(seed) is not int:
        raise ValueError('seed must be an integer')


