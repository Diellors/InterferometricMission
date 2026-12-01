"""Run LP ascent while protecting other observation cell profiles."""
import argparse
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if (ROOT / '.runtime/cpsat').is_dir():
    sys.path.insert(0, str(ROOT / '.runtime/cpsat'))
from mission.protected_lp_search import search
from mission.problems import load_problem
from scripts.seek_targets import write_json
from scripts.verify_solution import load_record, verify_record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--target', type=float)
    parser.add_argument('--moves', type=int, default=30)
    parser.add_argument('--lp-limit', type=int, default=250000)
    parser.add_argument('--protection', choices=['all','weakest','none'], default='all')
    parser.add_argument('--shuffle-satellites', action='store_true')
    parser.add_argument('--skip-infeasible', action='store_true')
    parser.add_argument('--directions', type=int, default=0)
    parser.add_argument('--seed', type=int, default=9100)
    parser.add_argument('--epsilon', type=float, default=1e-5)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f'Output directory already exists: {args.output}')
    try:
        source = load_record(args.start)
        problem = load_problem(verify_record(source)['case'])
        if args.target is not None and args.target < problem.fitness_lower_bound()-1e-12:
            raise ValueError('Target is below the counting bound')
        args.output.mkdir(parents=True, exist_ok=False)
        def progress(current, change, calls):
            checkpoint = {'problem': source['problem'], 'x': current.x, 'fitness': current.key[0],
                          'algorithm': 'protected-lp-checkpoint', 'lp_calls': calls, 'last_change': change}
            verify_record(checkpoint)
            write_json(args.output / 'checkpoint.json', checkpoint)
            print(f'lp_calls={calls}, fitness={current.key[0]:.12f}, counts={change["counts"]}', flush=True)
        started = perf_counter()
        result = search(problem, source['x'], target=args.target, max_moves=args.moves,
                        max_lp_calls=args.lp_limit, protection=args.protection, directions=args.directions,
                        seed=args.seed, epsilon=args.epsilon, progress=progress,
                        shuffle_satellites=args.shuffle_satellites, skip_infeasible=args.skip_infeasible)
        result.update(problem=source['problem'], resumed_from=str(args.start),
                      search_seconds=perf_counter()-started,
                      observation_totals=[o['total'] for o in problem.observations(result['x'])])
        verify_record(result)
        write_json(args.output / 'result.json', result)
    except (OSError, UnicodeError, ValueError, RuntimeError, ImportError) as error:
        parser.error(str(error))
    print(f'Protected LP: {result["fitness"]:.12f}; saved {args.output}', flush=True)
    return args.output


if __name__ == '__main__':
    main()
