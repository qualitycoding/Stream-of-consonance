# Golden reference values

`incon_reference.csv` holds the output of the R package **incon** 0.5.0 (commit 818a3a8) with **hrep** (commit 461f98d) and
**abcR** (commit ddb23ba), all MIT-licensed (Peter Harrison; see NOTICE), for 36 chords given as MIDI numbers (fractional
values are microtones): `hutch_78_roughness`, `har_18_harmonicity`, `har_19_corpus` (this is -log P) and `har_19_composite`,
each with 11 harmonics and roll-off 1. The corpus and composite models need integer chords, so they are `NA` for the 7
microtonal chords.

Regenerate with `Rscript scripts/make_golden_incon.R tests/golden/incon_reference.csv` (R 4.3.3, packages installed from
those commits; the CRAN packages `hht` and `numbers`, imported by incon but unused by these models, were replaced by empty
stand-ins because CRAN was unreachable). Never edit the CSV by hand.
