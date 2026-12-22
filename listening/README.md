# Listening test

Open `index.html` through a web server (`python -m http.server` in this folder, or GitHub Pages); a `file://` page cannot always play
audio. Rebuild the sounds with `python scripts/build_listening_test.py listening` (deterministic). Protocol, deviations and the
pre-registered analysis: `docs/LISTENING_PROTOCOL.md`. Analyse returned files with `python scripts/analyse_listening.py <folder>`.

`manifest.json` holds each sound's model score and target for the analysis. It is not loaded by the page, and `stimuli.js` carries
only identifiers and file names, so the listener's browser source does not show scores. Do not publish the manifest next to the
page until data collection is over if you want listeners kept blind to it.
