# Calibration report (model-consonance, not perceptual)

Setup: {"timbre": "harmonic, 11 partials, amp 1/h", "sigma": 0.1, "tolerance": 0.25, "window": 4, "novelty_weight": 1.5, "n_steps": 30, "seeds": [1, 2, 3], "candidates": "-600..1795 cents re 220 Hz, 5-cent grid", "seconds": 79.37811160087585}

| target c* | mean err | std | mean abs err | within ±0.25 | distinct pcs (quarter-tone bins, of 30 notes) | max pc share | collapsed streams |
|---|---|---|---|---|---|---|---|
| 0.4 | +0.046 | 0.092 | 0.087 | 100% | 17.3 | 11% | 0% |
| 0.8 | -0.020 | 0.091 | 0.073 | 99% | 20.0 | 10% | 0% |
| 1.2 | -0.045 | 0.096 | 0.087 | 99% | 19.7 | 9% | 0% |
| 1.6 | -0.093 | 0.114 | 0.118 | 90% | 15.3 | 16% | 0% |
| 2.0 | -0.137 | 0.103 | 0.145 | 90% | 13.0 | 14% | 0% |
| 2.4 | -0.216 | 0.086 | 0.218 | 67% | 5.7 | 38% | 100% |

Attainable model-consonance by sonority size (1500 random chords each, so extremes are underestimated):

| notes | min | p5 | median | p95 | max |
|---|---|---|---|---|---|
| 2 | 0.46 | 0.91 | 1.88 | 2.29 | 3.06 |
| 3 | -0.11 | 0.53 | 1.28 | 1.80 | 2.98 |
| 4 | -0.68 | 0.17 | 0.81 | 1.29 | 2.02 |
