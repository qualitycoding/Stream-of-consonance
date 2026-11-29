# Voice leading and Langevin refinement (model-consonance, not perceptual)

Setup: {"grid_cents": 10.0, "window": 3, "n_steps": 20, "seeds": [1, 2, 3], "start": [0.0, 700.0], "seconds": 87.67612886428833}

Free pitch mode, novelty 1.5. `full` = the composite score the sampler targets; `smooth` = the same without the corpus-familiarity step function, which is what refinement targets. With familiarity `off` the two are identical.


**Collapse flag caveat.** The collapse thresholds (docs/S6_DIVERSITY_DESIGN.md) were derived for window 4, a 5-cent grid and 30 notes. This table uses window 3, a 10-cent grid and 20 notes, so the flag is indicative only. The 0% entries say only that no stream crossed the thresholds, not that diversity matches the calibration setting.

| target | voice-leading weight | refine | familiarity | mean leap (cents) | full-score |err| | smooth-score |err| | distinct pcs | collapsed |
|---|---|---|---|---|---|---|---|---|
| 0.8 | 0 | none | drop | 819 | 0.079 | 0.267 | 15.0 | 0% |
| 0.8 | 1 | none | drop | 203 | 0.073 | 0.101 | 15.3 | 0% |
| 0.8 | 2 | none | drop | 142 | 0.093 | 0.122 | 15.7 | 0% |
| 0.8 | 0 | none | off | 690 | 0.102 | 0.102 | 15.7 | 0% |
| 0.8 | 1 | none | off | 178 | 0.106 | 0.106 | 15.0 | 0% |
| 0.8 | 2 | none | off | 143 | 0.091 | 0.091 | 17.0 | 0% |
| 0.8 | 0 | project | off | 701 | 0.043 | 0.043 | 15.0 | 0% |
| 0.8 | 1 | project | off | 189 | 0.038 | 0.038 | 12.7 | 0% |
| 0.8 | 2 | project | off | 143 | 0.033 | 0.033 | 14.0 | 0% |
| 1.6 | 0 | none | drop | 918 | 0.076 | 0.080 | 15.7 | 0% |
| 1.6 | 1 | none | drop | 359 | 0.080 | 0.083 | 13.3 | 0% |
| 1.6 | 2 | none | drop | 309 | 0.114 | 0.123 | 12.7 | 0% |
| 1.6 | 0 | none | off | 928 | 0.088 | 0.088 | 14.3 | 0% |
| 1.6 | 1 | none | off | 362 | 0.090 | 0.090 | 12.7 | 0% |
| 1.6 | 2 | none | off | 292 | 0.109 | 0.109 | 13.7 | 0% |
| 1.6 | 0 | project | off | 872 | 0.027 | 0.027 | 15.7 | 0% |
| 1.6 | 1 | project | off | 375 | 0.028 | 0.028 | 14.3 | 0% |
| 1.6 | 2 | project | off | 281 | 0.048 | 0.048 | 13.3 | 0% |
