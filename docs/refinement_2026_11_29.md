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

