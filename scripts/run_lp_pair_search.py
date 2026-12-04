"""Build feasible LP witness pools and search simultaneous satellite pairs."""
import argparse
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
if (ROOT/'.runtime/cpsat').is_dir():
    sys.path.insert(0,str(ROOT/'.runtime/cpsat'))
from mission.lp_pair_search import build_pools, search
from mission.problems import load_problem
from scripts.seek_targets import write_json
from scripts.verify_solution import load_record, verify_record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--target',type=float)
    parser.add_argument('--seed',type=int,default=8800)
    parser.add_argument('--top-cells',type=int,default=12)
    parser.add_argument('--sampled-cells',type=int,default=12)
    parser.add_argument('--candidate-span',type=int,default=150)
    parser.add_argument('--directions',type=int,default=4)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error('Output directory already exists')
    try:
        record = load_record(args.start)
        problem = load_problem(verify_record(record)['case'])
        if args.target is not None and args.target < problem.fitness_lower_bound()-1e-12:
            raise ValueError('Target is below the counting bound')
        args.output.mkdir(parents=True,exist_ok=False)
        started = perf_counter()
        pools,settings = build_pools(problem,record['x'],seed=args.seed,top_cells=args.top_cells,
                                    sampled_cells=args.sampled_cells,candidate_span=args.candidate_span,
                                    directions=args.directions,
                                    progress=lambda i,n: print(f'pool {i}: {n} witnesses',flush=True))
        write_json(args.output/'pools.json',{'pools': pools,'resumed_from': str(args.start),
                                            'pool_generation': settings})
        def progress(best,change,tested):
            checkpoint = {'problem': record['problem'], 'x': best.x, 'fitness': best.key[0],
                          'algorithm': 'lp-pair-checkpoint', 'last_change': change,
                          'combinations': tested}
            verify_record(checkpoint)
            write_json(args.output/'checkpoint.json',checkpoint)
            print(f'Pair {change["satellites"]}: {best.key[0]:.12f}',flush=True)
        result = search(problem,record['x'],pools,target=args.target,progress=progress)
        result.update(problem=record['problem'],seed=args.seed,resumed_from=str(args.start),
                      pool_generation=settings,search_seconds=perf_counter()-started,
                      observation_totals=[o['total'] for o in problem.observations(result['x'])])
        verify_record(result)
        write_json(args.output/'result.json',result)
    except (OSError,UnicodeError,ValueError,RuntimeError,ImportError) as error:
        parser.error(str(error))
    print(f'Pair search: {result["fitness"]:.12f}; saved {args.output}',flush=True)
    return args.output


if __name__ == '__main__':
    main()
