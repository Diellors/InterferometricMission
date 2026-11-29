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


def find_move(problem, source, *, directions=24, seed=6000, allow_sideways=False,
              lp_limit=50000, epsilon=1e-5, progress=None, excluded_profiles=None):
    validate_settings(directions, seed, lp_limit)
    best = FormationState(problem, source['x'])
    epoch = min(range(problem.n_meas), key=best.totals.__getitem__)
    model = CellFeasibilityLP(problem, epoch, epsilon)
    catalog = []
    for cell in product(range(problem.grid_size), repeat=3):
        if model.calls >= lp_limit:
            break
        if model.solve(cell) is not None:
            catalog.append(cell)
    rng = random.Random(seed)
    minimum = min(sum(len(c) for c in planes) for planes in best.counts)
    scores = 1
    def result(candidate, move_type, detail=None):
        if problem.fitness(candidate.x)[0] != candidate.key[0]:
            raise RuntimeError('LP vertex witness failed full verification')
        return {'problem': source['problem'], 'x': candidate.x, 'fitness': candidate.key[0],
                'algorithm': 'random-objective-lp-grid-search-v1', 'initial_best': best.key[0],
                'history': [best.key[0], candidate.key[0]], 'seed': seed, 'evaluations': scores,
                'verification_evaluations': 1, 'lp_vertex_search': {
                    'move_type': move_type, 'directions': directions, 'allow_sideways': allow_sideways,
                    'lp_calls': model.calls, 'lp_limit': lp_limit, 'epsilon': epsilon,
                    'epoch': epoch, 'catalog_size': len(catalog), 'detail': detail}}
    if model.calls >= lp_limit:
        return result(best, 'lp_limit')
    for satellite in range(problem.n_sat):
        tables = plane_tables(remove(best, [satellite]), epoch)
        ranked = sorted(((tables[0][x,y]+tables[1][x,z]+tables[2][y,z], (x,y,z))
                         for x,y,z in catalog), reverse=True)
        for count, cell in ranked:
            if count < minimum or (count == minimum and not allow_sideways):
                break
            for direction in range(directions):
                if model.calls >= lp_limit:
                    return result(best, 'lp_limit')
                objective = model.solver.Objective()
                objective.Clear()
                for variable in model.variables:
                    objective.SetCoefficient(variable, rng.gauss(0., 1.))
                objective.SetMinimization()
                moved = model.solve(cell)
                if moved is None:
                    continue
                trial = best.x[:]
                for j, value in enumerate(moved):
                    trial[j*problem.n_sat+satellite] = value
                candidate = best.replace(trial)
                scores += 1
                improved = candidate.key[0] < best.key[0]-1e-12
                sideways = (allow_sideways and candidate.key[0] <= best.key[0]
                            and candidate.cells != best.cells)
                profile = profile_key(candidate)
                if excluded_profiles is not None and profile in excluded_profiles:
                    continue
                if improved or sideways:
                    detail = {'satellite': satellite, 'cell': list(cell), 'direction': direction}
                    return result(candidate, 'improved' if improved else 'sideways', detail)
        if progress is not None:
            progress(satellite, scores)
    return result(best, 'no_move')


