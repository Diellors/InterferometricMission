"""LP coordinate ascent with protected cell profiles and leximin acceptance."""
from itertools import product
import math
import random

from .alns import remove
from .lp_grid_search import CellFeasibilityLP, plane_tables
from .search_state import FormationState

ALGORITHM = 'protected-cell-leximin-lp-v1'


def support_counts(state):
    return tuple(sum(len(c) for c in planes) for planes in state.counts)


def search(problem, incumbent, *, target=None, max_moves=30, max_lp_calls=250000,
           protection='all', directions=0, seed=9100, epsilon=1e-5, progress=None,
           shuffle_satellites=False, skip_infeasible=False):
    for name, value, minimum in [('max_moves', max_moves, 1), ('max_lp_calls', max_lp_calls, 1),
                                 ('directions', directions, 0)]:
        if type(value) is not int or value < minimum:
            raise ValueError(f'{name} must be an integer >= {minimum}')
    if protection not in ['all', 'weakest', 'none']:
        raise ValueError('protection must be all, weakest or none')
    if type(shuffle_satellites) is not bool or type(skip_infeasible) is not bool:
        raise ValueError('Search switches must be boolean')
    if type(seed) is not int:
        raise ValueError('seed must be an integer')
    if not math.isfinite(epsilon) or not 0 < epsilon < 1/(4*problem.grid_size):
        raise ValueError('epsilon must be positive and smaller than 1/(4*grid_size)')
    if target is not None and (type(target) not in (int, float) or not math.isfinite(target) or target > 0):
        raise ValueError('target must be finite and nonpositive')
    current = FormationState(problem, incumbent)
    if any(point is None for cells in current.cells for point in cells):
        raise ValueError('Protected-cell search requires every satellite retained initially')
    history, changes = [current.key[0]], []
    models, catalogs = {}, {}
    calls, evaluations = 0, 1
    rng = random.Random(seed)
    reason = 'move_limit'
    class BudgetExhausted(Exception):
        pass
    def query(model, cell, reference=None):
        nonlocal calls
        if calls >= max_lp_calls:
            raise BudgetExhausted
        calls += 1
        return model.solve(cell, reference)
    try:
        for step in range(max_moves):
            if target is not None and current.key[0] <= target:
                reason = 'target_reached'
                break
            counts = support_counts(current)
            improved = False
            for epoch in sorted(range(problem.n_meas), key=counts.__getitem__):
                if epoch not in models:
                    model = CellFeasibilityLP(problem, epoch, epsilon)
                    catalog = []
                    for cell in product(range(problem.grid_size), repeat=3):
                        if query(model, cell) is not None:
                            catalog.append(cell)
                    models[epoch], catalogs[epoch] = model, catalog
                model = models[epoch]
                other_epochs = [e for e in range(problem.n_meas) if e != epoch]
                protected = set(other_epochs if protection == 'all' else
                                ([min(other_epochs, key=counts.__getitem__)] if protection == 'weakest' else []))
                satellites = list(range(problem.n_sat))
                if shuffle_satellites:
                    rng.shuffle(satellites)
                for satellite in satellites:
                    model.protect_cells({e: current.cells[e][satellite] for e in protected})
                    partial = remove(current, [satellite])
                    tables = plane_tables(partial, epoch)
                    epoch_tables = {epoch: tables}
                    ranked = sorted(((tables[0][x,y]+tables[1][x,z]+tables[2][y,z], (x,y,z))
                                     for x,y,z in catalogs[epoch]), reverse=True)
                    for count, cell in ranked:
                        if count <= counts[epoch]:
                            break
                        selected, selected_counts, selected_order = None, None, tuple(sorted(counts))
                        for direction in range(directions+1):
                            if calls >= max_lp_calls:
                                break
                            objective = model.solver.Objective()
                            objective.Clear()
                            if direction == 0:
                                objective.SetCoefficient(model.solver.LookupVariable('distance'), 1.)
                            else:
                                for variable in model.variables:
                                    objective.SetCoefficient(variable, rng.gauss(0., 1.))
                            objective.SetMinimization()
                            failures = model.statuses[model.solver.INFEASIBLE]
                            state = query(model, cell, current.states[satellite])
                            # Changing an objective cannot make an infeasible domain feasible.
                            # Numerical recovery failures still permit another direction.
                            if skip_infeasible and model.statuses[model.solver.INFEASIBLE] > failures:
                                break
                            if state is None:
                                continue
                            evaluations += 1
                            cells = [current._cell(state,e) for e in range(problem.n_meas)]
                            if any(cell is None for cell in cells):
                                continue
                            if any(cells[e] != current.cells[e][satellite] for e in protected):
                                continue
                            actual = []
                            for e,(x,y,z) in enumerate(cells):
                                if e not in epoch_tables:
                                    epoch_tables[e] = plane_tables(partial,e)
                                t = epoch_tables[e]
                                actual.append(t[0][x,y]+t[1][x,z]+t[2][y,z])
                            if actual[epoch] != count:
                                raise RuntimeError('Protected LP score table disagrees with the formation')
                            order = tuple(sorted(actual))
                            if actual[epoch] > counts[epoch] and order > selected_order:
                                selected, selected_counts, selected_order = state, tuple(actual), order
                        if selected is not None:
                            trial = current.x[:]
                            for j,value in enumerate(selected):
                                trial[j*problem.n_sat+satellite] = value
                            current = current.replace(trial)
                            if support_counts(current) != selected_counts:
                                raise RuntimeError('Insertion tables disagree with accepted full counts')
                            history.append(current.key[0])
                            changes.append({'epoch': epoch, 'satellite': satellite, 'cell': list(cell),
                                            'counts': list(support_counts(current)), 'fitness': current.key[0]})
                            improved = True
                            if progress is not None:
                                progress(current, changes[-1], calls)
                            if calls >= max_lp_calls:
                                raise BudgetExhausted
                            break
                        if calls >= max_lp_calls:
                            raise BudgetExhausted
                    if improved:
                        break
                if improved:
                    break
            if not improved:
                reason = 'no_leximin_move'
                break
    except BudgetExhausted:
        reason = 'lp_limit'
    if target is not None and current.key[0] <= target:
        reason = 'target_reached'
    if problem.fitness(current.x)[0] != current.key[0]:
        raise RuntimeError('Protected LP result failed independent full verification')
    return {'x': current.x[:], 'fitness': current.key[0], 'initial_best': history[0],
            'history': history, 'algorithm': ALGORITHM, 'seed': seed, 'evaluations': evaluations,
            'verification_evaluations': 1, 'protected_lp': {'protection': protection,
                'directions': directions, 'epsilon': epsilon, 'target': target, 'max_moves': max_moves,
                'shuffle_satellites': shuffle_satellites, 'skip_infeasible': skip_infeasible,
                'max_lp_calls': max_lp_calls, 'lp_calls': calls, 'changes': changes,
                'catalog_sizes': {str(e): len(c) for e,c in catalogs.items()}, 'stop_reason': reason}}
