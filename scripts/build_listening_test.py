"""Build the listening-test stimuli and manifest: python scripts/build_listening_test.py [out_dir=listening]
Writes <out_dir>/manifest.json and <out_dir>/stimuli/*.wav. Deterministic (fixed seed)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from consonance.listening.design import build_manifest
from consonance.listening.audio import render_sonority

out = sys.argv[1] if len(sys.argv) > 1 else "listening"
os.makedirs(os.path.join(out, "stimuli"), exist_ok=True)
m = build_manifest()
for s in m["stimuli"]:
    render_sonority(s["cents"], s["timbre"], os.path.join(out, "stimuli", s["file"]))
with open(os.path.join(out, "manifest.json"), "w") as fh:
    json.dump(m, fh, indent=1)
# the page only needs ids, files and the anchor flag: targets and scores stay out of the page source
with open(os.path.join(out, "stimuli.js"), "w") as fh:
    fh.write("window.STIMULI = " + json.dumps([{"id": s["id"], "file": "stimuli/" + s["file"], "anchor": s["anchor"]} for s in m["stimuli"]]) + ";\n")
for name, (lo, hi) in m["attainable_ranges"].items():
    rows = [s for s in m["stimuli"] if not s["anchor"] and f"{s['timbre']}/{s['tuning']}" == name]
    print(f"{name:22s} range [{lo:5.2f}, {hi:5.2f}] targets {[r['target'] for r in rows]} realised {[round(r['score'], 2) for r in rows]} "
          f"reached {sum(r['reached'] for r in rows)}/5")
