"""Alternate cached LP vertex moves and LP descent toward a fitness target."""
import argparse
import math
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if (ROOT / '.runtime/cpsat').is_dir():
    sys.path.insert(0, str(ROOT / '.runtime/cpsat'))
from mission.lp_grid_search import search
from mission.problems import load_problem
from mission.search_state import FormationState
from scripts.run_lp_vertex_probe import find_move, profile_key
from scripts.seek_targets import write_json
from scripts.verify_solution import load_record, verify_record


def run_refinement(start, output, *, target=-1.57, stages=50, directions=48,
                   seed=8200, lp_limit=60000, descent_improvements=10):
    if type(target) not in (int, float) or not math.isfinite(target) or target > 0:
        raise ValueError('target must be finite and nonpositive')
    for name, value in [('stages', stages), ('directions', directions), ('lp_limit', lp_limit),
                        ('descent_improvements', descent_improvements)]:
        if type(value) is not int or value < 1:
            raise ValueError(f'{name} must be a positive integer')
    if type(seed) is not int:
        raise ValueError('seed must be an integer')
    source = Path(start)
    current = best = load_record(source)
    problem = load_problem(verify_record(current)['case'])
    if target < problem.fitness_lower_bound()-1e-12:
        raise ValueError('Target is below the counting bound')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / 'start.json', current)
    write_json(output / 'best.json', best)
    visited = {profile_key(FormationState(problem, current['x']))}
    cache = {}
    completed = 0
    def save_summary():
        summary = {'target': target, 'best_fitness': best['fitness'],
                   'target_reached': best['fitness'] <= target, 'stages': completed,
                   'max_stages': stages, 'directions': directions, 'seed': seed,
                   'lp_limit_per_phase': lp_limit, 'descent_improvements': descent_improvements,
                   'start_file': str(start), 'best_file': 'best.json',
                   'visited_profiles': len(visited), 'cached_catalogs': len(cache)}
        write_json(output / 'summary.json', summary)
        return summary
    save_summary()
    for stage in range(stages):
        if best['fitness'] <= target:
            break
        started = perf_counter()
        candidate = find_move(problem, current, directions=directions, seed=seed+stage,
                              allow_sideways=True, lp_limit=lp_limit, excluded_profiles=visited,
                              catalog_cache=cache)
        candidate.update(resumed_from=str(source), search_seconds=perf_counter()-started)
        verify_record(candidate)
        source = output / f'{stage:02d}-vertex.json'
        write_json(source, candidate)
        current = candidate
        visited.add(profile_key(FormationState(problem, current['x'])))
        if current['fitness'] < best['fitness']-1e-12:
            best = current
            write_json(output / 'best.json', best)
        print(f'VERTEX {stage}: {candidate["lp_vertex_search"]["move_type"]}, best={best["fitness"]:.12f}', flush=True)
        completed = stage+1
        save_summary()
        if best['fitness'] <= target:
            break
        started = perf_counter()
        candidate = search(problem, current['x'], max_improvements=descent_improvements,
                           max_lp_calls=lp_limit, catalog_cache=cache)
        candidate.update(problem=current['problem'], resumed_from=str(source), search_seconds=perf_counter()-started)
        verify_record(candidate)
        source = output / f'{stage:02d}-descent.json'
        write_json(source, candidate)
        current = candidate
        visited.add(profile_key(FormationState(problem, current['x'])))
        if current['fitness'] < best['fitness']-1e-12:
            best = current
            write_json(output / 'best.json', best)
        print(f'DESCENT {stage}: best={best["fitness"]:.12f}', flush=True)
        save_summary()
    return save_summary()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--target', type=float, default=-1.57)
    parser.add_argument('--stages', type=int, default=50)
    parser.add_argument('--directions', type=int, default=48)
    parser.add_argument('--seed', type=int, default=8200)
    parser.add_argument('--lp-limit', type=int, default=60000)
    parser.add_argument('--descent-improvements', type=int, default=10)
    args = parser.parse_args(argv)
    try:
        summary = run_refinement(args.start, args.output, target=args.target, stages=args.stages,
                                 directions=args.directions, seed=args.seed, lp_limit=args.lp_limit,
                                 descent_improvements=args.descent_improvements)
    except (OSError, UnicodeError, ValueError, RuntimeError, ImportError) as error:
        parser.error(str(error))
    print(f'Best={summary["best_fitness"]:.12f}; target reached={summary["target_reached"]}', flush=True)
    return summary


if __name__ == '__main__':
    main()
