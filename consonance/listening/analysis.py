"""Pre-registered analysis of the listening test (docs/LISTENING_PROTOCOL.md), validated on simulated listeners.

Per condition (timbre x tuning): rating ~ score with a random intercept per listener (linear mixed model, REML);
acceptance = slope > 0 with the 95% confidence interval excluding 0 in every condition. Requires pandas and statsmodels.
Exclusions are decided before any data and never depend on how a listener's ratings relate to the model score:
failed headphone check, fewer than 40 of 48 trials, or one rating throughout."""
from __future__ import annotations
import glob
import json
import os
import warnings
from dataclasses import dataclass, field

import numpy as np

MIN_TRIALS = 40
REFERENCE = "harmonic/12-TET"


def _cond_name(s) -> str:
    return f"{s['timbre']}/{s['tuning']}"


# ---- loading and exclusions -------------------------------------------------------------------------------------
def load_listeners(path: str) -> list:
    files = sorted(glob.glob(os.path.join(path, "*.json"))) if os.path.isdir(path) else [path]
    out = []
    for f in files:
        with open(f) as fh:
            d = json.load(fh)
        out.extend(d if isinstance(d, list) else [d])
    return out


def apply_exclusions(listeners, manifest):
    """Returns (kept, dropped) where dropped is a list of (listener_id, reason)."""
    ids = {s["id"] for s in manifest["stimuli"]}
    kept, dropped = [], []
    for L in listeners:
        trials = [t for t in L.get("trials", []) if t.get("stimulus_id") in ids and t.get("rating") is not None]
        if not L.get("headphones_ok", False):
            dropped.append((L["listener_id"], "failed the headphones check"))
        elif len({t["stimulus_id"] for t in trials}) < MIN_TRIALS:
            dropped.append((L["listener_id"], f"fewer than {MIN_TRIALS} trials"))
        elif len({t["rating"] for t in trials}) == 1:
            dropped.append((L["listener_id"], "one rating throughout"))
        else:
            kept.append(L)
    return kept, dropped


def to_frame(listeners, manifest):
    import pandas as pd
    by_id = {s["id"]: s for s in manifest["stimuli"]}
    rows = []
    for L in listeners:
        for t in L["trials"]:
            s = by_id[t["stimulus_id"]]
            rows.append({"listener": L["listener_id"], "stimulus_id": s["id"], "rating": float(t["rating"]),
                         "plays": t.get("plays", 1), "anchor": s["anchor"], "condition": _cond_name(s),
                         "score": s["score"]})
    return pd.DataFrame(rows)


# ---- statistics -------------------------------------------------------------------------------------------------
@dataclass
class ConditionResult:
    name: str
    n_obs: int
    n_listeners: int
    slope: float
    se: float
    ci_low: float
    ci_high: float
    p_one_sided: float
    p_holm: float
    r2_marginal: float
    r2_conditional: float

    @property
    def passes(self) -> bool:
        return self.ci_low > 0


@dataclass
class Report:
    conditions: list
    accepted: bool
    failing: list
    n_listeners: int
    anchor_means: dict
    pooled_slope: float
    pooled_ci: tuple
    deviations: dict = field(default_factory=dict)


def _fit(df):
    import statsmodels.formula.api as smf
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return smf.mixedlm("rating ~ score", df, groups=df["listener"]).fit(reml=True)


def _condition_result(name, df) -> ConditionResult:
    from scipy.stats import norm
    fit = _fit(df)
    slope, se = float(fit.params["score"]), float(fit.bse["score"])
    z = 1.959963984540054
    fe = np.asarray(fit.model.exog @ fit.fe_params.values)
    vf, vr, ve = float(np.var(fe)), float(fit.cov_re.iloc[0, 0]), float(fit.scale)
    tot = vf + vr + ve
    return ConditionResult(name, len(df), df["listener"].nunique(), slope, se, slope - z * se, slope + z * se,
                           float(norm.sf(slope / se)) if se > 0 else 1.0, 1.0, vf / tot, (vf + vr) / tot)


def _holm(results):
    order = sorted(range(len(results)), key=lambda i: results[i].p_one_sided)
    m, run = len(results), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * results[i].p_one_sided))
        results[i].p_holm = run


def analyse(frame, conditions=None) -> Report:
    main = frame[~frame["anchor"]]
    names = list(conditions) if conditions is not None else sorted(main["condition"].unique())
    res = [_condition_result(n, main[main["condition"] == n]) for n in names]
    _holm(res)
    failing = [r.name for r in res if not r.passes]
    anchors = frame[frame["anchor"]].groupby("stimulus_id")["rating"].mean().to_dict()
    pooled = _pooled(main)
    return Report(res, not failing and len(res) > 0, failing, int(frame["listener"].nunique()),
                  {k: float(v) for k, v in anchors.items()}, pooled[0], pooled[1], _deviations(main, names))


def _pooled(main):
    """Slope over all conditions together, with a random intercept per listener and a fixed intercept per condition."""
    import statsmodels.formula.api as smf
    d = main.copy()
    d["score_c"] = d["score"] - d.groupby("condition")["score"].transform("mean")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = smf.mixedlm("rating ~ score_c", d, groups=d["listener"]).fit(reml=True)
    b, se = float(fit.params["score_c"]), float(fit.bse["score_c"])
    return b, (b - 1.96 * se, b + 1.96 * se)


def _deviations(main, names):
    """Slope of each condition minus the reference condition's, from one model with a condition-by-score interaction."""
    if REFERENCE not in names or len(names) < 2:
        return {}
    import statsmodels.formula.api as smf
    d = main[main["condition"].isin(names)].copy()
    d["score_c"] = d["score"] - d.groupby("condition")["score"].transform("mean")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit = smf.mixedlm(f"rating ~ C(condition, Treatment('{REFERENCE}')) * score_c", d, groups=d["listener"]).fit(reml=True)
    except Exception:
        return {}
    out = {}
    for k in fit.params.index:
        if ":score_c" in k and "condition" in k:
            name = k.split("[T.")[1].split("]")[0]
            b, se = float(fit.params[k]), float(fit.bse[k])
            out[name] = (b, b - 1.96 * se, b + 1.96 * se)
    return out


# ---- reporting --------------------------------------------------------------------------------------------------
def format_report(rep: Report) -> str:
    lines = [f"# Listening-test analysis ({rep.n_listeners} listeners)", "",
             f"Verdict: **{'ACCEPTED' if rep.accepted else 'NOT ACCEPTED'}**"
             + ("" if rep.accepted else f" - outside the validated domain: {', '.join(rep.failing)}"), "",
             "| condition | obs | listeners | slope (rating per unit c*) | 95% CI | p one-sided (Holm) | R² marginal | R² conditional | slope minus reference (95% CI) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rep.conditions:
        dev = rep.deviations.get(r.name)
        d = f"{dev[0]:+.2f} ({dev[1]:+.2f}, {dev[2]:+.2f})" if dev else ("reference" if r.name == REFERENCE else "n/a")
        lines.append(f"| {r.name} | {r.n_obs} | {r.n_listeners} | {r.slope:.3f} | ({r.ci_low:.3f}, {r.ci_high:.3f}) | "
                     f"{r.p_one_sided:.4f} ({r.p_holm:.4f}) | {r.r2_marginal:.3f} | {r.r2_conditional:.3f} | {d} |")
    lines += ["", f"Pooled within-condition slope: {rep.pooled_slope:.3f} ({rep.pooled_ci[0]:.3f}, {rep.pooled_ci[1]:.3f}).",
              "Anchor means (sanity check only, never used to exclude): "
              + ", ".join(f"{k} {v:.2f}" for k, v in sorted(rep.anchor_means.items())) + "."]
    return "\n".join(lines)


# ---- simulation (validation of the pipeline and of the design's power) ------------------------------------------------
def simulate_listeners(manifest, n_listeners, slopes, seed=0, noise_sd=1.2, listener_sd=0.7) -> list:
    rng = np.random.default_rng(seed)
    st = manifest["stimuli"]
    means = {}
    for s in st:
        if not s["anchor"]:
            means.setdefault(_cond_name(s), []).append(s["score"])
    means = {k: float(np.mean(v)) for k, v in means.items()}
    out = []
    for i in range(n_listeners):
        b0 = rng.normal(0.0, listener_sd)
        order = rng.permutation(len(st))
        trials = []
        for j, idx in enumerate(order):
            s = st[idx]
            if s["anchor"]:
                mu = 4.0 + b0 + slopes.get(REFERENCE, 0.8) * (s["score"] - 1.0)
            else:
                c = _cond_name(s)
                mu = 4.0 + b0 + slopes[c] * (s["score"] - means[c])
            r = int(np.clip(np.round(mu + rng.normal(0.0, noise_sd)), 1, 7))
            trials.append({"trial_index": j, "stimulus_id": s["id"], "rating": r, "plays": 1})
        out.append({"listener_id": f"sim{seed}-{i}", "headphones_ok": True, "trials": trials})
    return out


def estimate_power(manifest, condition, slope, n_listeners, n_sims=200, seed=0, noise_sd=1.2, listener_sd=0.7) -> float:
    slopes = {f"{s['timbre']}/{s['tuning']}": 0.0 for s in manifest["stimuli"]}
    slopes[condition] = slope
    hits = 0
    for k in range(n_sims):
        ls = simulate_listeners(manifest, n_listeners, slopes, seed=seed * 100003 + k, noise_sd=noise_sd, listener_sd=listener_sd)
        rep = analyse(to_frame(ls, manifest), conditions=[condition])
        hits += rep.conditions[0].passes
    return hits / n_sims
