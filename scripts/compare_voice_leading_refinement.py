"""Effect of the voice-leading prior and Langevin projection on accuracy, leaps and diversity.
Usage: python scripts/compare_voice_leading_refinement.py [out_dir]  (writes voice_leading_refinement.json and VOICE_LEADING_REFINEMENT.md)"""
import json, os, sys, time, warnings
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from consonance.diversity import diversity_metrics, is_collapsed
from consonance.generator import ToneStreamGenerator

warnings.simplefilter("ignore")
TARGETS, SEEDS, N_STEPS, WINDOW, START, RES = (0.8, 1.6), (1, 2, 3), 20, 3, (0.0, 700.0), 10.0
# (voice-leading weight, refine, familiarity_mode). Refinement requires familiarity_mode="off".
CONFIGS = [(0.0, "none", "drop"), (1.0, "none", "drop"), (2.0, "none", "drop"),
           (0.0, "none", "off"), (1.0, "none", "off"), (2.0, "none", "off"),
           (0.0, "project", "off"), (1.0, "project", "off"), (2.0, "project", "off")]


def run(out_dir):
    rows, t0 = [], time.time()
    for target in TARGETS:
        for vl, ref, fm in CONFIGS:
            leaps, ferr, serr, pcs, coll = [], [], [], [], []
            for seed in SEEDS:
                g = ToneStreamGenerator(pitch_mode="free", resolution_cents=RES, window=WINDOW, voice_leading_weight=vl,
                                        refine=ref, familiarity_mode=fm, warn_validity=False)
                res, scores = g.generate(target=target, n_steps=N_STEPS, seed=seed, start=START)
                state, sm = list(START), []
                for n in res.notes:
                    state = (state + [n])[-WINDOW:]
                    sm.append(g._smooth(state))
                leaps.append(np.mean(np.abs(np.diff([START[-1]] + res.notes))))
                ferr.append(np.mean(np.abs(np.array(scores) - target)))
                serr.append(np.mean(np.abs(np.array(sm) - target)))
                pcs.append(diversity_metrics(res.notes)["distinct_pcs"])
                coll.append(is_collapsed(res.notes))
            rows.append({"target": target, "voice_leading": vl, "refine": ref, "familiarity": fm, "mean_leap_cents": float(np.mean(leaps)),
                         "full_score_abs_err": float(np.mean(ferr)), "smooth_score_abs_err": float(np.mean(serr)),
                         "distinct_pcs": float(np.mean(pcs)), "frac_collapsed": float(np.mean(coll))})
            print(rows[-1], flush=True)
    meta = {"grid_cents": RES, "window": WINDOW, "n_steps": N_STEPS, "seeds": list(SEEDS), "start": list(START),
            "seconds": time.time() - t0}
    os.makedirs(out_dir, exist_ok=True)
    json.dump({"meta": meta, "rows": rows}, open(os.path.join(out_dir, "voice_leading_refinement.json"), "w"), indent=1)
    md = ["# Voice leading and Langevin refinement (model-consonance, not perceptual)", "", f"Setup: {json.dumps(meta)}", "",
          "Free pitch mode, novelty 1.5. `full` = the composite score the sampler targets; `smooth` = the same without the "
          "corpus-familiarity step function, which is what refinement targets. With familiarity `off` the two are identical.", "",
          "| target | voice-leading weight | refine | familiarity | mean leap (cents) | full-score |err| | smooth-score |err| | distinct pcs | collapsed |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['target']} | {r['voice_leading']:g} | {r['refine']} | {r['familiarity']} | {r['mean_leap_cents']:.0f} | {r['full_score_abs_err']:.3f} | "
                  f"{r['smooth_score_abs_err']:.3f} | {r['distinct_pcs']:.1f} | {r['frac_collapsed']:.0%} |")
    open(os.path.join(out_dir, "VOICE_LEADING_REFINEMENT.md"), "w").write("\n".join(md) + "\n")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "docs")
