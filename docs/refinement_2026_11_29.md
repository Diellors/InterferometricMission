# Refinement on 29 November 2026

The new records are Medium **-1.9018441403926234** and Hard
**-1.5508625817965496**. Both match independent full scoring after transition
matrices are recomputed at integration tolerance 1e-12. All 40 satellites remain
at every observation in both cases. The objective and dynamics are unchanged.

## Hard trajectory

| Stage | Fitness | Preserved state |
| --- | ---: | --- |
| Previous published LP result | -1.5365853658536586 | solutions/starts/hard_1_536585.json |
| Five further LP improvements | -1.544913741820345 | solutions/starts/hard_1_544913.json |
| Further LP descent | -1.5484830458060679 | solutions/starts/hard_1_548483.json |
| Random linear-objective witness | -1.5496728138013087 | solutions/starts/hard_1_549672.json |
| Another random linear-objective witness | -1.5508625817965496 | solutions/hard.json |

For each promising critical cell, the new runner minimizes several seeded random
linear objectives in the six whitened state coordinates. Different LP vertices
can have different coverage at other observation epochs even though they occupy
the same target cell. Each recovered candidate is checked with the full scorer.
The final stage uses seed 6000 and 24 directions per target cell.

```bash
python scripts/run_lp_vertex_probe.py --start solutions/starts/hard_1_549672.json --output results/nov29-reproduce-hard.json
python scripts/verify_solution.py results/nov29-reproduce-hard.json
```

## Medium trajectory

| Stage | Fitness | Preserved state |
| --- | ---: | --- |
| Previous published SA result | -1.8875669244497324 | solutions/starts/medium_1_887566.json |
| Changed profile with equal primary fitness | -1.8875669244497324 | solutions/starts/medium_1_887566_sideways.json |
| LP descent | -1.889946460440214 | solutions/starts/medium_1_889946.json |
| Final ALNS stage | -1.9018441403926234 | solutions/medium.json |

The sideways move is not an improvement. It changes the formation's grid profile
without worsening primary fitness, allowing subsequent LP descent to reach a new
state. The optional --allow-sideways mode labels its result explicitly. The
Python API also accepts excluded_profiles to prevent revisiting saved profiles.

The winning final ALNS stage used seed 7100, groups of 2–4 satellites, pool size
16, initial temperature 0.002 and the default final temperature 0.00005. It
started from the archived -1.889946 state. The planned budget was 100000 scores;
it stopped after 70374 scores and 1445 complete destroy/repair iterations because
fitness passed the -1.90 target. Those counts include partial-formation scores,
not only complete formations; final verification is additional.

```bash
python scripts/run_alns.py --start solutions/starts/medium_1_889946.json --target -1.9 --evaluations 100000 --pool-size 16 --min-destroy 2 --max-destroy 4 --initial-temperature 0.002 --seed 7100 --output results/nov29-reproduce-medium
python scripts/verify_solution.py results/nov29-reproduce-medium/result.json
```

Earlier stages can be repeated with the LP runner and the vertex runner:

```bash
python scripts/run_lp_vertex_probe.py --start solutions/starts/medium_1_887566.json --allow-sideways --output results/nov29-medium-sideways.json
python scripts/run_lp_grid_search.py --start solutions/starts/medium_1_887566_sideways.json --improvements 5 --output results/nov29-medium-lp
```

The archived original resumed_from paths refer to local experiment locations;
use the tracked state copies in these commands. Warm-start discovery precedes
the final-stage budgets. These are not equal-total-work comparisons from zero.

## Other trials and validation

LP variants with a smaller boundary epsilon did not add an improvement. Three
low-temperature SA attempts starting at the old Medium record did not improve
it. Five completed SA attempts starting at -1.889946 also retained that score;
the next attempt was stopped. A vertex-only strict scan and a signed block-swap
scan did not improve the old Medium record. The plateau-enabled sequence did.

A separate plateau/descent sequence retained -1.889946 and was stopped. A
continuation from an intermediate ALNS checkpoint with LP reached -1.8982748364
before a full scan found no further improvement. The final ALNS run above is
the one that crossed -1.90. These other trials are not attributed the winning
final score and interrupted work is not counted as a completed search budget.

All 112 tests passed in the isolated publication tree with optional LP dependencies
enabled. Four new tests
cover LP vertex recovery, exclusion of visited profiles, truthful budget exits,
input validation and safe output protection. Tests do not prove global optimality.
The numerical boundary epsilon remains a search restriction, not a change to
the evaluator. Random LP directions and a finite witness list remain heuristic.
