# Pitch-mode comparison

24-note streams, window 4, sigma 0.1, novelty 1.5, seeds 1-3, harmonic timbre (11 partials).

| mode | candidates | target | mean err | mean abs err | within ±0.25 |
|---|---|---|---|---|---|
| standard (12-TET) | 25 | 0.8 | +0.003 | 0.076 | 99% |
| standard (12-TET) | 25 | 1.2 | -0.026 | 0.085 | 100% |
| standard (12-TET) | 25 | 1.6 | -0.034 | 0.103 | 97% |
| standard (12-TET) | 25 | 2.0 | -0.095 | 0.119 | 92% |
| standard (31-EDO) | 62 | 0.8 | +0.008 | 0.078 | 100% |
| standard (31-EDO) | 62 | 1.2 | -0.036 | 0.078 | 99% |
| standard (31-EDO) | 62 | 1.6 | -0.103 | 0.129 | 90% |
| standard (31-EDO) | 62 | 2.0 | -0.123 | 0.154 | 81% |
| free (1-cent grid) | 2401 | 0.8 | +0.011 | 0.071 | 100% |
| free (1-cent grid) | 2401 | 1.2 | -0.038 | 0.101 | 97% |
| free (1-cent grid) | 2401 | 1.6 | -0.109 | 0.131 | 90% |
| free (1-cent grid) | 2401 | 2.0 | -0.111 | 0.130 | 96% |
| free (JI lattice) | 24 | 0.8 | +0.011 | 0.103 | 97% |
| free (JI lattice) | 24 | 1.2 | -0.022 | 0.087 | 100% |
| free (JI lattice) | 24 | 1.6 | -0.073 | 0.098 | 97% |
| free (JI lattice) | 24 | 2.0 | -0.115 | 0.138 | 86% |
