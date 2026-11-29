# Hard beyond the 1.57 target

Hard improved from **-1.5508625817965496** to **-1.5710886377156454**.
Both the ordinary evaluator and transition matrices recomputed at tolerance
1e-12 produce the new fitness. All 40 satellites remain at all three epochs.
The mission model, grid rules and normalization are unchanged. Medium remains
-1.9018441403926234. These are local model results, not portal submissions.

## Improving trajectory

| Stage | Fitness | Preserved state |
| --- | ---: | --- |
| Previous published Hard result | -1.5508625817965496 | solutions/starts/hard_1_550862.json |
| Intermediate ALNS checkpoint, seed 8101 | -1.5568114217727542 | solutions/starts/hard_1_556811_lp_input.json |
| LP descent | -1.561570493753718 | solutions/starts/hard_1_561570.json |
| Further LP descent | -1.5627602617489589 | solutions/starts/hard_1_562760.json |
| Cached vertex/LP continuation | -1.5663295657346819 | solutions/starts/hard_1_566329.json |
| Final ALNS, seed 8300 | -1.5710886377156454 | solutions/hard.json |

The first ALNS checkpoint was frozen while its search was running. Its exact
state matters: the final record of that earlier run has the same primary
fitness but can have different coordinates or secondary coverage. LP descent
and the next continuation used the preserved checkpoint, not an interchangeable
formation with the same fitness.

The vertex/LP continuation used 48 directions per promising target cell, seeds
starting at 8200, sideways moves, visited-profile exclusions and cached catalogs.
Its intermediate best state at -1.566329 was frozen as the final ALNS input.

## Catalog reuse

LP cell feasibility depends on the orbital transition matrices, bounds,
observation epoch, grid and interior margin, not on the other satellites'
positions. Completed catalogs can therefore be reused across vertex probing
and LP descent for the same model. The cache key contains the full matrices,
decision bounds, inflation factor, grid size, epoch and epsilon.

Both search APIs accept an optional catalog_cache mapping. The default remains
uncached, preserving existing workflows. Incomplete catalogs are never cached.
Recovered candidates still undergo the original feasibility and full-score
checks. Metadata records catalog reuse separately from actual LP calls.

Caching avoids repeated G^3 catalog LP solves. It does not change fitness or
itself prove a quality improvement. It made it cheaper to explore more profiles;
the final quality gain came from the continuation and the final ALNS stage.

`scripts/refine_lp_target.py` provides a bounded, checkpointed runner combining
vertex probing, sideways moves, exclusions and cached descent. It records the
best archive and phase inputs; a reached target stops further stages. Its
default target is -1.57. A finite run can also end without reaching the target.

## Reproduce the winning final stage

```bash
python -m pip install -r requirements-lp.txt
python scripts/run_alns.py --start solutions/starts/hard_1_566329.json --target -1.57 --evaluations 100000 --pool-size 16 --min-destroy 2 --max-destroy 4 --initial-temperature 0.002 --seed 8300 --output results/hard157-reproduce
python scripts/verify_solution.py results/hard157-reproduce/result.json
```

The final stage stopped at the target after **3464 search scores and 71 ALNS
iterations**. These scores include partial destroy/repair formations; they are
not the total work of discovering the warm start. Final and runner verification
are extra. Repeating this stage from the archived input reproduced the exact
formation vector, fitness and history in the same environment.

The original resumed_from path in the saved final record refers to a local
experiment file. solutions/summary.json links reproduction_start to the preserved
input above. Earlier states provide the warm-start trajectory; they do not imply
that the entire search cost only 3464 evaluations.

The combined continuation can be run separately, for example:

```bash
python scripts/refine_lp_target.py --start solutions/starts/hard_1_562760.json --target -1.57 --stages 50 --directions 48 --seed 8200 --output results/cached-hard157
```

This command explores the continuation; it is not a claim that the continuation
alone reaches the target. The recorded successful path then used ALNS from the
frozen -1.566329 state.

## Validation and limits

118 tests passed in the isolated publication tree with optional LP dependencies
enabled. Three new cache tests
check cross-method reuse, model/epoch/margin separation and rejection of partial
catalog caching. Three runner tests check early target termination, invalid
budgets and targets, bounded unsuccessful searches and safe output protection.

One ALNS trial from the old record was stopped without improvement. Another
completed its budget at -1.556811. An uncached vertex/descent walk was stopped
after reaching -1.561570. These are not attributed the final winning score.
The cached walk was stopped after its warm state enabled the successful ALNS
run. Concurrent experiment timings are not an equal-resource speed benchmark.

The vertex sampling and finite neighborhoods remain heuristic. No global
optimality or general superiority over other algorithms is claimed. A tighter
integration check confirms this saved record's score, not nonlinear propagation
accuracy or equivalence with an external evaluator.
