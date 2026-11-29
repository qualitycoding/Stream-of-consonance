"""Analyse returned listening-test files: python scripts/analyse_listening.py <folder of listener JSON files> [out.md]
Applies the pre-registered exclusions and model (docs/LISTENING_PROTOCOL.md). Needs pip install .[listening]."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from consonance.listening import analysis as A

folder = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else None
manifest = json.load(open(os.path.join(os.path.dirname(__file__), "..", "listening", "manifest.json")))
listeners = A.load_listeners(folder)
kept, dropped = A.apply_exclusions(listeners, manifest)
print(f"{len(listeners)} files, {len(kept)} kept, {len(dropped)} excluded")
for lid, why in dropped:
    print(f"  excluded {lid}: {why}")
if len(kept) < 5:
    sys.exit("fewer than five usable listeners: not analysing")
text = A.format_report(A.analyse(A.to_frame(kept, manifest)))
text += "\n\nExcluded: " + ("; ".join(f"{a} ({b})" for a, b in dropped) or "none") + "\n"
print(text)
if out:
    open(out, "w").write(text)
