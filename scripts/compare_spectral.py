"""Effect of the spectral-distance prior on continuity, accuracy and diversity.
Usage: python scripts/compare_spectral.py [out_dir]  (writes spectral_distance.json and SPECTRAL_DISTANCE.md)"""
import json, os, sys, time, warnings
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from consonance.diversity import diversity_metrics, is_collapsed
from consonance.generator import ToneStreamGenerator
from consonance.spectral import spectral_distance

warnings.simplefilter("ignore")
TARGETS, WEIGHTS, SEEDS, N_STEPS, WINDOW, START, RES = (0.8, 1.6), (0, 10, 20, 40, 60), (1, 2, 3), 24, 3, (0.0, 700.0), 10.0


def run(out_dir):
    rows, t0 = [], time.time()
    for target in TARGETS:
        for w in WEIGHTS:
            sd, err, pcs, coll, leap = [], [], [], [], []
            for seed in SEEDS:
                g = ToneStreamGenerator(pitch_mode="free", resolution_cents=RES, window=WINDOW, spectral_weight=w, warn_validity=False)
                res, scores = g.generate(target=target, n_steps=N_STEPS, seed=seed, start=START)
                hist = list(START) + res.notes
                sd.append(np.mean([spectral_distance(hist[i - WINDOW:i], hist[i - WINDOW + 1:i + 1], g.timbre)
                                   for i in range(WINDOW, len(hist))]))
                err.append(np.mean(np.abs(np.array(scores) - target)))
                leap.append(np.mean(np.abs(np.diff(hist[1:]))))
                pcs.append(diversity_metrics(res.notes)["distinct_pcs"]); coll.append(is_collapsed(res.notes))
            rows.append({"target": target, "spectral_weight": w, "mean_spectral_distance": float(np.mean(sd)),
                         "mean_leap_cents": float(np.mean(leap)), "abs_err": float(np.mean(err)),
                         "distinct_pcs": float(np.mean(pcs)), "frac_collapsed": float(np.mean(coll))})
            print(rows[-1], flush=True)
    meta = {"grid_cents": RES, "window": WINDOW, "n_steps": N_STEPS, "seeds": list(SEEDS), "start": list(START), "seconds": time.time() - t0}
    os.makedirs(out_dir, exist_ok=True)
    json.dump({"meta": meta, "rows": rows}, open(os.path.join(out_dir, "spectral_distance.json"), "w"), indent=1)
    md = ["# Spectral-distance prior (model-consonance, not perceptual)", "", f"Setup: {json.dumps(meta)}", "",
          "Free pitch mode, novelty 1.5, no voice leading. Distance = 1 - cosine similarity of the pitch-class spectra of "
          "successive sonorities (the last 3 notes).", "",
          "| target | spectral weight | mean spectral distance | mean leap (cents) | score |err| | distinct pcs | collapsed |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['target']} | {r['spectral_weight']} | {r['mean_spectral_distance']:.3f} | {r['mean_leap_cents']:.0f} | "
                  f"{r['abs_err']:.3f} | {r['distinct_pcs']:.1f} | {r['frac_collapsed']:.0%} |")
    open(os.path.join(out_dir, "SPECTRAL_DISTANCE.md"), "w").write("\n".join(md) + "\n")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "docs")
