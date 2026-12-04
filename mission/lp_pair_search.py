"""Exact two-satellite exchange over finite pools of feasible LP witnesses."""
from itertools import combinations, product
import math
import random

from .alns import remove
from .lp_grid_search import CellFeasibilityLP, plane_tables
from .search_state import FormationState

ALGORITHM = 'lp-witness-vectorized-pair-search-v1'
PLANES = ((0, 1), (0, 2), (1, 2))


def numpy_module():
    try:
        import numpy as np
    except ImportError as error:
        raise ImportError('Pair search requires: python -m pip install -r requirements-pair.txt') from error
    if not hasattr(np, 'bitwise_count'):
        raise ImportError('Pair search requires NumPy 2: install requirements-pair.txt')
    return np


def build_pools(problem, incumbent, *, seed=8800, top_cells=12, sampled_cells=12,
                candidate_span=150, directions=4, progress=None):
    """Sample witnesses near coverage-ranked cells at the weakest observation."""
    for name, value, minimum in [('top_cells', top_cells, 1), ('sampled_cells', sampled_cells, 0),
                                  ('candidate_span', candidate_span, top_cells), ('directions', directions, 0)]:
        if type(value) is not int or value < minimum:
            raise ValueError(f'{name} must be an integer >= {minimum}')
    if type(seed) is not int:
        raise ValueError('seed must be an integer')
    current = FormationState(problem, incumbent)
    if any(p is None for epoch in current.cells for p in epoch):
        raise ValueError('Pair search requires every satellite retained')
    epoch = min(range(problem.n_meas), key=current.totals.__getitem__)
    model = CellFeasibilityLP(problem, epoch)
    catalog = {}
    for cell in product(range(problem.grid_size), repeat=3):
        state = model.solve(cell)
        if state is not None:
            catalog[cell] = state
    rng = random.Random(seed)
    pools = []
    for satellite in range(problem.n_sat):
        tables = plane_tables(remove(current, [satellite]), epoch)
        ranked = sorted(((tables[0][x,y]+tables[1][x,z]+tables[2][y,z], (x,y,z))
                         for x,y,z in catalog), reverse=True)
        cells = [cell for _,cell in ranked[:top_cells]]
        rest = ranked[top_cells:candidate_span]
        cells += [cell for _,cell in rng.sample(rest, min(sampled_cells, len(rest)))]
        pool = [current.states[satellite][:]]
        seen = {tuple(e[satellite] for e in current.cells)}
        for cell in cells:
            objective = model.solver.Objective()
            objective.Clear()
            objective.SetCoefficient(model.solver.LookupVariable('distance'), 1.)
            objective.SetMinimization()
            states = [model.solve(cell, current.states[satellite]), catalog[cell]]
            for _ in range(directions):
                objective.Clear()
                for variable in model.variables:
                    objective.SetCoefficient(variable, rng.gauss(0., 1.))
                objective.SetMinimization()
                states.append(model.solve(cell))
            for state in states:
                if state is None:
                    continue
                profile = tuple(current._cell(state,e) for e in range(problem.n_meas))
                if None not in profile and profile not in seen:
                    seen.add(profile)
                    pool.append(state)
        pools.append(pool)
        if progress is not None:
            progress(satellite, len(pool))
    return pools, {'seed': seed, 'epoch': epoch, 'top_cells': top_cells,
                   'sampled_cells': sampled_cells, 'candidate_span': candidate_span,
                   'directions': directions, 'lp_calls': model.calls, 'catalog_size': len(catalog)}


