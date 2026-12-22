# Implementation report — gen-20260919T204010Z-consonance-inverse
Result: 77 tests passed at the original hand-over; the current count is in the last update. The original 42 frozen tests are unmodified (`sha256sum -c tests/FROZEN.sha256` OK). Pushed to `qualitycoding/Stream-of-consonance` main; see the update at the end for the state on 2026-11-29.

## Steps executed
| Step | Status | Notes |
|---|---|---|
| S0 verify constants | Done | Read incon/hrep (MIT) sources; all formulas/coefficients verified; real Billboard counts extracted. See research log. |
| S1 scaffold | Done | package `consonance`, pytest.ini, pyproject, NOTICE, `scripts/verify_frozen.sh` |
| S2 interference | Done | sethares (min-amp), hutchinson, vassilakis; vectorised batch |
| S3 harmonicity | Done | Milne/H&P KL harmonicity; scalar + vectorised-over-candidates |
| S4 familiarity | Done | real corpus table; 12-TET detection tolerance 20 cents; `drop`/`strict` |
| S5 composite | Done | published coefficients; `score_with_candidates`; timbre guard |
| S6/S7 sampler | Done | candidate softmax (log-sum-exp), Metropolis chords, dyad level sets, sliding-window streams, novelty prior |
| S8 checkpoint | Done | atomic `os.replace`, `.bak` fallback, schema versioning; bit-identical resume |
| S9 validation | Partly | calibration harness run (docs/CALIBRATION.md); listening test only *designed* (docs/LISTENING_PROTOCOL.md) |
| S10 docs/demo | Done | README, WAV demos (examples/out) |
| Post-freeze: pitch-mode switch | Done | `consonance/pitchset.py` + `consonance/generator.py`; new tests in `tests/test_pitch_mode.py` (NOT part of the frozen manifest) |
| GATE | Done 2026-11-29 | Opus review performed: accept with conditions, conditions met (`reviews/OPUS_REVIEW.md`, D-915) |

## Findings and deviations (honest list)
1. **Bug found by the S9 harness, fixed:** `window=w` originally scored the candidate against the last `w` notes (w+1 sounding) while calibration measured `w`. Fixed: candidate is scored with the last `w-1` notes. Frozen tests do not cover `window`, so no test change was needed (a regression test for it should be added in the *next* protocol run).
2. **Mode collapse (risk R7) confirmed** at high targets (target 2.4 for 4-note sonorities: ~3-4 distinct quarter-tone pitch classes in 30 notes). Novelty prior (`novelty_weight`) improves diversity up to target 2.0 (9 -> 13 distinct) but cannot fix targets near the attainable maximum, where few sonorities qualify (4-note random-search max ≈ 2.0). Use lower targets or smaller windows for variety.
3. **Achieved accuracy** (novelty 1.5, sigma 0.1, tol ±0.25, 3 seeds x 30 steps): 100/99/99/90/90/67% within tolerance for c* = 0.4/0.8/1.2/1.6/2.0/2.4 (re-measured 2026-11-29 after the incon-parity fixes; the original run gave 100/99/99/91/90/76); realised mean sits 0.02–0.22 *below* target at high c* (sampler bias toward the many lower-scoring candidates; reduce sigma to tighten).
4. **Langevin refinement: now implemented** (2026-11-29, `consonance/refine.py`; see the update at the end). Interference and harmonicity are smooth, familiarity is not, which is why refinement needs `familiarity_mode="off"`.
5. **Agreement with R `incon`: validated later** (see the 2026-11-29 golden-value update; at the original hand-over this was not validated). The original text follows. My harmonicity uses continuous Gaussians on a 1-cent grid, whereas hrep rounds partial positions to bins, so tiny numeric differences are expected. Qualitative ordering is sane (octave 3.06 > fifth 2.47 > major triad 2.02 > minor 1.88 > sus4 1.83 > aug 1.27 > dim 1.06 > cluster -0.36).
6. `familiarity_mode='drop'` substitutes the corpus mean log-probability (-2.34), not zero, to keep scores on the same scale; microtonal scores are therefore approximate. Perceptual validity outside 12-TET/harmonic timbres is unmeasured (risk R1).
7. Chord size effect disabled by default (incon does the same); enable via `Weights(n_notes=0.422267698605598)`.
8. Performance: 1200-candidate step with 6 held notes ≈ 0.45 s (budget 2 s) — fine offline, too slow for an audio thread; precompute or run off-thread. In free mode with a 1-cent grid (2401 candidates) and familiarity on, about 0.85 s per note, (Opus review, finding 7, attributed this to the corpus-lookup loop; profiling showed otherwise: about 75% is the pitch-class spectra in the harmonicity term and the loop is minor, so skipping it when familiarity is off changes little). Harmonicity now evaluates each distinct pitch class once (same values to 1e-15), giving about 0.53 s per note; still offline-only.
9. **Pitch-mode switch added after the freeze.** `ToneStreamGenerator(pitch_mode="standard"|"free")`; standard = equal temperament (`edo` configurable), free = 1-cent grid or a `snap_to` JI lattice. The frozen suite does not cover it, so its tests sit outside the manifest; under the protocol's rules a new generation/freeze cycle would be needed to make them frozen requirements. Accuracy by mode is in docs/PITCH_MODES.md (within ±0.25 of target, re-measured 2026-11-29: 92-100% standard 12-TET, 90-100% free, 86-100% JI lattice; all modes drift below target at high c*, up to about 0.12).
10. Pre-mortem was authored at Sonnet tier; the required higher-tier review has not happened.

## Update 2026-11-29 (outstanding-issues pass)
Counts below come from `pytest --collect-only -q` per file in the same run.

| Area | Count |
|---|---|
| Original frozen tranche (`FROZEN.sha256`): interference 11, harmonicity 8, sampler 7, composite 6, stream and checkpoint 6, chord MH and level set 2, operational 2 | 42 |
| Frozen regression tranche R2 (`FROZEN-R2.sha256`): `test_regressions.py` | 8 |
| Not frozen: pitch mode 7, pitch grid 10, validity 6, diversity 4 | 27 |
| Total | 77 |

Fixed: finding 1 now has frozen regression tests (window semantics, checkpoint rotation), shown to fail when each bug is
reintroduced. `pip install .` works (`packages = ["consonance"]`); the duplicate `pitchgrid.py` is merged into `pitchset.py`;
CI runs the frozen-hash check before pytest; a `ValidityWarning` flags out-of-domain setups; `docs/S6_DIVERSITY_DESIGN.md`
fixes numeric diversity thresholds (written after S7, deviation D-910, provisional).

Still open at that point: golden-value comparison with R `incon` (no R here); the listening test (protocol only); Langevin
refinement; sequential terms; the Opus review gate.

## Update 2026-11-29 (voice leading and Langevin refinement)
| Area | Count |
|---|---|
| Original frozen tranche | 42 |
| Frozen regression tranche R2 | 8 |
| Frozen tranche R3: `test_voice_leading.py` 12, `test_langevin.py` 22 | 34 |
| Not frozen: pitch mode 7, pitch grid 10, validity 6, diversity 4 | 27 |
| Total | 111 |

Implemented: voice-leading prior (`voice_leading_weight`), `consonance/refine.py` (`project_to_level_set` and a
Metropolis-adjusted `mala`), generator `refine=` and `refine_note`, and `familiarity_mode="off"`. Measured effects are in
`docs/VOICE_LEADING_REFINEMENT.md`: leaps fall 2.5 to 6 times at weight 1 to 2 (accuracy unchanged at weight 1, somewhat
worse at weight 2 for target 1.6), and projection cuts realised error 2 to 3 times when familiarity is off. A first probe
showed projection making the full-score error worse while the familiarity step function was on, so the generator now
refuses `refine` without `familiarity_mode="off"` (D-912). Three seeds and one configuration, so these are indications.

Still open at that point: golden-value comparison with R `incon` (done later); the listening test; the spectral-distance sequential term (done later); the Opus
review gate (done later). Refinement is unvalidated perceptually: it hits the model's target more tightly, which says nothing about
how it sounds.

## Update 2026-11-29 (comparison with the R reference)
`tests/golden/incon_reference.csv` holds output of the R packages incon 0.5.0 and hrep for 36 chords (generated by
`scripts/make_golden_incon.R`; provenance in `tests/golden/README.md`). Comparing found two real departures from the published
model, both invisible to the original tests, which only checked orderings and identities:
1. **Coincident partials were not merged.** hrep merges partials at the same pitch (incoherent sum) before the Hutchinson-Knopoff
   roughness; this package kept them separate. Roughness differed by up to 0.02 for chords with octave relations.
2. **Octave doublings were counted twice in harmonicity.** incon reduces a chord to its set of pitch classes first. Harmonicity
   differed by up to 0.064, the composite by up to 0.084.
Both are fixed (D-913). The corpus term already matched to 1e-14. After the fix, roughness matches to 2e-8 in every case. With
`CompositeModel(snap_partials=True)`, which rounds partial positions to whole cents as hrep does, harmonicity matches to 4e-15 and the
composite to 3e-8. The default continuous mode keeps exact partial positions and stays within 0.008 (harmonicity) and 0.014 (composite)
of R. Calibration tables were regenerated; the 2.4-target accuracy fell from 76% to 67%, other conclusions are unchanged.
Test count after this update: 187 (160 frozen in four tranches, 27 not). Not covered by the golden set: non-harmonic timbres, other roll-offs, and chords above six notes.

## Update 2026-11-29 (spectral-distance term)
`consonance/spectral.py`, `ToneStreamGenerator(spectral_weight=...)` and a generic `prior_fn` hook in `generate_stream`. Frozen
tranche R5 (13 tests). Test count: 200 (173 frozen in five tranches, 27 not). Measurements in `docs/SPECTRAL_DISTANCE.md`: weight 20
roughly halves the distance between successive sonorities with accuracy unchanged; weights of 40 and above collapse the stream.
The plan's S6 row is now fully implemented. Perceptual effect is untested.

## Update 2026-11-29 (Opus review)
The independent Opus review is recorded in `reviews/OPUS_REVIEW.md` with the disposition of each finding. Verdict: accept with
conditions. All four conditions are met: checkpoints now identify the model (`energy_tag`, SHA-256 of the candidates); the
calibration script defaults to the committed novelty (1.5); the diversity-flag caveats are written into the two derived documents
and the "useful range" is narrowed; the two discontinuities are documented, tested and, for familiarity, controllable
(`familiarity_tolerance_cents`). Tranche R6 (20 tests) is frozen. Test count: 220 (193 frozen in six tranches, 27 not). The
listening test remains undone. Not fixed: real-time speed (finding 7 was misdiagnosed by the reviewer; the cost is in the harmonicity spectra and was cut by about 20%), and the
default 20-cent tolerance (changing it would alter every calibration table; D-915).

## Update 2026-11-29 (listening-test tooling)
The listening test needs 20 or more human listeners, so only its tooling could be built (D-916): `consonance/listening/` (design, audio,
analysis), `listening/` (page, manifest, 48 stimuli), `scripts/build_listening_test.py`, `scripts/analyse_listening.py`, frozen tranche R7
(40 tests; 4 more page tests in headless Chromium are not frozen). Findings: the protocol's fixed targets are unreachable in several conditions
(the model's highest score for four-note sonorities: about 1.9 for the stretched timbre, 1.05 to 1.5 for the inharmonic one), so targets were
adapted per condition; the model is very sensitive to stretching (an exponent of 1.03 left nothing above 0.6). The analysis was validated on
simulated listeners, never on real ratings. The power simulation says 20 listeners is too few for the nine-condition rule. Test count: 264
(233 frozen in seven tranches, 31 not). The listening test itself remains undone; no claim about perception follows from anything here.
