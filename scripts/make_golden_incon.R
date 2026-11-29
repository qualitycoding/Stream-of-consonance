# Generates tests/golden/incon_reference.csv from the R package incon (Harrison & Pearce, MIT; see NOTICE).
# Usage: Rscript scripts/make_golden_incon.R tests/golden/incon_reference.csv
# Needs incon 0.5.0 and hrep installed. Chords are MIDI note numbers (fractional values are quarter/micro-tones).
suppressMessages(library(incon))
out <- commandArgs(trailingOnly = TRUE)[1]
chords <- list(
  c(60, 64, 67), c(60, 63, 67), c(60, 63, 66), c(60, 64, 68), c(60, 67), c(60, 66), c(60, 61), c(60, 62), c(60, 64),
  c(60, 63), c(60, 65), c(60, 69), c(60, 71), c(60, 72), c(48, 60), c(60, 64, 67, 72), c(60, 64, 67, 70),
  c(60, 64, 67, 71), c(60, 63, 66, 69), c(60, 61, 62), c(60, 61, 62, 63), c(60, 62, 64, 66, 68), c(55, 60, 64),
  c(52, 60, 67), c(48, 55, 64, 67), c(60, 65, 67), c(60, 62, 67), c(60, 64, 66), c(36, 43, 52, 60),
  c(60, 64.5), c(60, 63.5, 67), c(60, 64.86), c(60, 67.02), c(60, 66.5, 71), c(60, 61.5, 63), c(60, 62.5, 65.5, 69.5)
)
one <- function(x, model) {
  tryCatch(unname(incon(x, model = model, num_harmonics = 11L, roll_off = 1)), error = function(e) NA_real_)
}   # the corpus and composite models need integer MIDI chords; they give NA for microtonal chords
rows <- lapply(chords, function(x) {
  data.frame(midi = paste(x, collapse = " "), hutch_78_roughness = one(x, "hutch_78_roughness"),
             har_18_harmonicity = one(x, "har_18_harmonicity"), har_19_corpus = one(x, "har_19_corpus"),
             har_19_composite = one(x, "har_19_composite"), stringsAsFactors = FALSE)
})
res <- do.call(rbind, rows)
write.csv(res, out, row.names = FALSE)
print(res, digits = 6)
