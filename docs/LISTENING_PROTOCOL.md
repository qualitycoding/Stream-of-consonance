# Listening-test protocol (S9b): READY TO RUN, NOT RUN

**Status.** RUN 2026-12-22 with five listeners; no more candidates (D-917: the protocol minimum of 20 was unreachable). **Closed with exceptions.** Per the pre-registered nine-condition rule the verdict is NOT ACCEPTED: inharmonic/31-EDO and inharmonic/just have slope confidence intervals spanning zero and are marked outside the validated domain; the other seven conditions pass, including all harmonic and stretched conditions across all three tunings. Full output in `listening/results-2026-12-22.md`. D-917: the acceptance gate is not marked passed; the validated-domain claim is scoped to the seven passing conditions, treated as preliminary (n=5 under minimum), and must not be extended to the two failing conditions.

## Purpose
Measure how far model consonance c* departs from perceived pleasantness, especially outside the calibration domain (12-TET
Western chords, harmonic tones): microtonal sonorities and inharmonic timbres.

## Design (as in the original protocol)
3 timbres x 3 tunings x 5 targets = 45 four-note sonorities (minimum separation 30 cents, fixed seeds), plus 3 anchors (octave, major
triad, chromatic cluster; harmonic, 12-TET), 48 sounds per listener in a random order of the listener's own. Each sound is 2.5 s, mono,
-26 dBFS RMS, rendered by additive synthesis from the same `Timbre` objects the model scores. Listeners rate "pleasantness" 1 to 7
(Harrison and Pearce's operationalisation) on headphones.

| timbre | partials |
|---|---|
| harmonic | 11 harmonics, amplitude 1/h (the model's calibration timbre); sustained |
| stretched | partial h at ratio h^1.005 (about +10 cents at partial 4, +18 at partial 8, piano-like); sustained |
| inharmonic percussive | free-free-bar ratios 1, 2.76, 5.40, 8.93, 13.34, 18.64; amplitudes 1, .8, .6, .4, .3, .2; exponential decay (the model scores a steady spectrum, so decay is a departure from it by design) |

Tunings: 12-TET, 31-EDO, and a 12-note just lattice. Notes lie within -600 to +1200 cents of 220 Hz.

## Deviations from the original protocol (D-916)
1. **Targets are adapted per condition.** A probe before any listener existed showed the fixed targets 0.4 to 2.0 cannot be reached
   in several conditions (the highest score found for four-note sonorities: stretched timbre about 1.8 to 1.9, inharmonic 1.05 to 1.47,
   harmonic 31-EDO about 2.15). Each condition keeps the protocol targets it can reach (at most its maximum minus 0.1) and fills up with
   steps of 0.4 below. The regression uses the realised model score as predictor, so unequal targets across conditions do not matter.
   Realised scores are in `listening/manifest.json`; all 45 sonorities are within 0.1 of their targets.
2. **The stretch of the stretched timbre was chosen after probing.** An exponent of 1.03 (octave +35 cents) made the model rate every
   sonority below 0.6; 1.005 keeps most of the range reachable. This choice was made from model scores, before any ratings.
3. **The anchors are rated** (as well as shown first as examples) so the analysis can report whether the listeners rank them as expected.
4. Added a headphone check (left/right beep, three of three), a volume step and an optional question on years of musical training.

## Procedure
Serve the `listening/` folder over HTTP (for example `python -m http.server` in that folder, or GitHub Pages) and send listeners the
link. Each listener: consent, headphone check, volume set with a reference sound, three example sounds, 48 rated sounds, optional
training question, then downloads a small JSON file (random code, ratings, plays, response times) and sends it back. About 15 minutes.
Put all returned files in one folder and run `python scripts/analyse_listening.py <folder>`.

**Ethics.** Listeners are anonymous and may stop at any time; the page says so. Whether your institution or the participants' country
requires formal approval for this kind of study is for you to settle before recruiting; this repository does not decide it.

## Pre-registered analysis (fixed before any data)
- **Exclusions** (never based on how ratings relate to c*): failed headphone check; fewer than 40 of 48 sounds rated; one rating throughout.
  Anchor ordering is reported as a sanity check and never used to exclude anyone.
- **Model, per condition:** rating ~ c* with a random intercept per listener (linear mixed model, REML). c* is the realised model score.
- **Acceptance (original rule):** slope > 0 with the 95% confidence interval excluding 0 in every one of the 9 conditions. A condition
  that fails is marked outside the validated domain (the `familiarity_mode='drop'` fallback is only a stop-gap).
- **Reported alongside:** slope, standard error, one-sided p (raw and Holm-adjusted across the nine conditions), marginal and
  conditional R², a pooled within-condition slope, and each condition's slope minus the reference condition's (harmonic, 12-TET) from one
  interaction model. The nine-condition acceptance rule is not multiplicity-corrected, as the original protocol stated; the Holm column is
  there to show how much that matters.
- **Not tested:** ordinal-scale models, random slopes, effects of musical training; they may be explored afterwards and must be labelled
  exploratory.

## Sample size (simulation, `consonance.listening.analysis.estimate_power`)
Probability that one condition's interval excludes zero (150 simulated studies per cell; listener intercept SD 0.7, rating noise SD 1.2;
slope in rating points per unit of c*, and c* spans about 1.6 within a condition):

| condition | true slope | 10 listeners | 20 listeners | 30 listeners |
|---|---|---|---|---|
| harmonic / 12-TET | 0.3 | 0.18 | 0.29 | 0.46 |
| harmonic / 12-TET | 0.5 | 0.39 | 0.66 | 0.81 |
| harmonic / 12-TET | 0.8 | 0.79 | 0.97 | 1.00 |
| inharmonic / 12-TET | 0.3 | 0.15 | 0.31 | 0.42 |
| inharmonic / 12-TET | 0.5 | 0.35 | 0.65 | 0.81 |
| inharmonic / 12-TET | 0.8 | 0.71 | 0.94 | 1.00 |

The protocol's 20 listeners is a minimum. Even if all nine slopes were 0.8, the chance that all nine intervals exclude zero is about
0.6 at 20 listeners (0.95 per condition, nine conditions) and close to 1 at 30. For slopes near 0.5 it is under 0.1 at 20 and about
0.15 at 30, so a failure to accept in some condition would then say little. **Recruit 30 or more.** The simulated slopes are assumptions;
no real slope is known.

## What the result can and cannot say
A condition that passes has a positive relation between model score and rating in this set of sounds; it does not show the model's
absolute values or scale are right. A condition that fails may be a model failure or too few listeners (see the table). Sounds are 2.5 s
chords played once; context, melody and register effects are untested.
