# Spectral-distance prior (model-consonance, not perceptual)

Setup: {"grid_cents": 10.0, "window": 3, "n_steps": 24, "seeds": [1, 2, 3], "start": [0.0, 700.0], "seconds": 85.55709433555603}

Free pitch mode, novelty 1.5, no voice leading. Distance = 1 - cosine similarity of the pitch-class spectra of successive sonorities (the last 3 notes).


**Collapse flag caveat.** The collapse thresholds (docs/S6_DIVERSITY_DESIGN.md) were derived for window 4, a 5-cent grid and 30 notes. This table uses window 3, a 10-cent grid and 24 notes, so the flag is indicative only. At weight 20 the mean is 9.3 distinct pitch classes against a threshold of 8, a marginal pass; the safe range is therefore about 5 to 15.

| target | spectral weight | mean spectral distance | mean leap (cents) | score |err| | distinct pcs | collapsed |
|---|---|---|---|---|---|---|
| 0.8 | 0 | 0.298 | 798 | 0.088 | 17.3 | 0% |
| 0.8 | 10 | 0.225 | 819 | 0.082 | 14.0 | 0% |
| 0.8 | 20 | 0.106 | 826 | 0.088 | 9.3 | 0% |
| 0.8 | 40 | 0.010 | 867 | 0.068 | 3.7 | 100% |
| 0.8 | 60 | 0.000 | 728 | 0.111 | 3.0 | 100% |
| 1.6 | 0 | 0.283 | 935 | 0.078 | 17.0 | 0% |
| 1.6 | 10 | 0.231 | 893 | 0.087 | 16.0 | 0% |
| 1.6 | 20 | 0.114 | 831 | 0.067 | 11.3 | 0% |
| 1.6 | 40 | 0.005 | 837 | 0.084 | 3.3 | 100% |
| 1.6 | 60 | 0.000 | 808 | 0.092 | 3.0 | 100% |
