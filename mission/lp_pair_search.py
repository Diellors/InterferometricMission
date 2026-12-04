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


class PairCoverage:
    """Bitset oracle including fixed, candidate/fixed and mutual baselines."""
    def __init__(self, problem, incumbent, pools):
        self.np = numpy_module()
        self.current = FormationState(problem, incumbent)
        self.problem = problem
        if any(p is None for epoch in self.current.cells for p in epoch):
            raise ValueError('Pair coverage requires every satellite retained')
        if len(pools) != problem.n_sat:
            raise ValueError('Provide one pool per satellite')
        self.pools = [[list(state) for state in pool] for pool in pools]
        self.profiles = []
        for satellite,pool in enumerate(self.pools):
            if not pool or pool[0] != self.current.states[satellite]:
                raise ValueError('Each pool must start with the incumbent state')
            profiles = []
            for state in pool:
                if len(state) != 6:
                    raise ValueError('Candidate states must have six components')
                trial = list(incumbent)
                for j,value in enumerate(state):
                    trial[j*problem.n_sat+satellite] = value
                problem.decode(trial)
                profile = tuple(self.current._cell(state,e) for e in range(problem.n_meas))
                if None in profile:
                    raise ValueError('Candidate states must retain every satellite')
                profiles.append(profile)
            self.profiles.append(profiles)
        self.width = 2*problem.grid_size-1
        self.offset = problem.grid_size-1
        self.word_count = (self.width**2+63)//64
        self.zero = 1 << (self.offset*self.width+self.offset)
        self.old_masks = [[[self.mask(p,q,a,b) for q in self.current.cells[e]]
                           for p in self.current.cells[e]]
                          for e in range(problem.n_meas) for a,b in PLANES]
        self.cross = [[[[self.mask(profile[e],point,a,b) for point in self.current.cells[e]]
                        for e in range(problem.n_meas) for a,b in PLANES]
                       for profile in options] for options in self.profiles]

    def mask(self, p, q, a, b):
        dx,dy = p[a]-q[a], p[b]-q[b]
        return ((1 << ((dx+self.offset)*self.width+dy+self.offset)) |
                (1 << ((-dx+self.offset)*self.width-dy+self.offset)))

    def words(self, bits):
        return self.np.frombuffer(bits.to_bytes(self.word_count*8,'little'), dtype='<u8')

    def chromosome(self, left, right, li, ri):
        trial = self.current.x[:]
        for satellite,index in [(left,li),(right,ri)]:
            for j,value in enumerate(self.pools[satellite][index]):
                trial[j*self.problem.n_sat+satellite] = value
        return trial

    def totals(self, left, right):
        """Return exact integer support totals [epoch, left option, right option]."""
        if not 0 <= left < right < self.problem.n_sat:
            raise ValueError('Expected two ordered distinct satellite indices')
        np = self.np
        fixed = [j for j in range(self.problem.n_sat) if j not in (left,right)]
        base = []
        for matrix in self.old_masks:
            bits = self.zero
            for i,j in combinations(fixed,2):
                bits |= matrix[i][j]
            base.append(self.words(bits))
        contributions = []
        for satellite in (left,right):
            options = []
            for candidate in self.cross[satellite]:
                masks = []
                for values in candidate:
                    bits = self.zero
                    for j in fixed:
                        bits |= values[j]
                    masks.append(self.words(bits))
                options.append(masks)
            contributions.append(np.array(options,dtype=np.uint64))
        shape = (len(self.pools[left]),len(self.pools[right]))
        totals = np.zeros((self.problem.n_meas,)+shape,dtype=np.int32)
        for e in range(self.problem.n_meas):
            lp = np.array([profile[e] for profile in self.profiles[left]],dtype=np.int32)
            rp = np.array([profile[e] for profile in self.profiles[right]],dtype=np.int32)
            for plane,(a,b) in enumerate(PLANES):
                index = 3*e+plane
                coverage = (contributions[0][:,None,index,:] |
                            contributions[1][None,:,index,:] | base[index])
                counts = np.bitwise_count(coverage).sum(axis=2,dtype=np.int32)
                dx,dy = lp[:,None,a]-rp[None,:,a], lp[:,None,b]-rp[None,:,b]
                for position in ((dx+self.offset)*self.width+dy+self.offset,
                                 (-dx+self.offset)*self.width-dy+self.offset):
                    selected = np.take_along_axis(coverage,(position//64)[...,None],axis=2)[...,0]
                    bit = np.left_shift(np.uint64(1),(position%64).astype(np.uint64))
                    counts += ((selected & bit)==0).astype(np.int32)
                totals[e] += counts
        return totals


def search(problem, incumbent, pools, *, target=None, max_pairs=None, progress=None):
    if target is not None and (type(target) not in (int,float) or not math.isfinite(target) or target > 0):
        raise ValueError('target must be finite and nonpositive')
    if max_pairs is not None and (type(max_pairs) is not int or max_pairs < 1):
        raise ValueError('max_pairs must be positive')
    oracle = PairCoverage(problem,incumbent,pools)
    best = oracle.current
    minimum = min(sum(len(c) for c in e) for e in best.counts)
    history, changes = [best.key[0]], []
    tested, pairs = 0, 0
    reason = 'all_pairs'
    for left,right in combinations(range(problem.n_sat),2):
        if target is not None and best.key[0] <= target:
            reason = 'target_reached'
            break
        if max_pairs is not None and pairs >= max_pairs:
            reason = 'pair_limit'
            break
        totals = oracle.totals(left,right)
        values = totals.min(axis=0)
        position = oracle.np.unravel_index(values.argmax(),values.shape)
        value = int(values[position])
        tested += values.size
        pairs += 1
        if value > minimum:
            li,ri = map(int,position)
            candidate = FormationState(problem,oracle.chromosome(left,right,li,ri))
            actual = tuple(sum(len(c) for c in e) for e in candidate.counts)
            if actual != tuple(int(v) for v in totals[:,li,ri]):
                raise RuntimeError('Pair bitsets disagree with native baseline counts')
            minimum, best = value, candidate
            history.append(best.key[0])
            changes.append({'satellites': [left,right], 'choices': [li,ri],
                            'counts': list(actual), 'fitness': best.key[0]})
            if progress is not None:
                progress(best,changes[-1],tested)
    if target is not None and best.key[0] <= target:
        reason = 'target_reached'
    if problem.fitness(best.x)[0] != best.key[0]:
        raise RuntimeError('Pair result failed independent full verification')
    return {'x': best.x[:], 'fitness': best.key[0], 'initial_best': history[0],
            'history': history, 'algorithm': ALGORITHM, 'pair_search': {
                'pairs_tested': pairs, 'combinations': int(tested), 'changes': changes,
                'pool_sizes': [len(pool) for pool in pools], 'target': target,
                'max_pairs': max_pairs, 'stop_reason': reason}}
