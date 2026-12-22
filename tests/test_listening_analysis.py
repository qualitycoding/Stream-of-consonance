# FROZEN (tranche R7) — do not modify.
# Pre-registered analysis of the listening test, validated on simulated listeners (no human data exist yet).
import json
import os

import numpy as np
import pytest

pytest.importorskip("pandas")
pytest.importorskip("statsmodels")

from consonance.listening import analysis as A
from consonance.listening import design as D

ROOT = os.path.join(os.path.dirname(__file__), "..", "listening")


@pytest.fixture(scope="module")
def manifest():
    with open(os.path.join(ROOT, "manifest.json")) as fh:
        return json.load(fh)


def sim(manifest, slopes, n=24, seed=0, noise=1.2, listener_sd=0.7):
    return A.simulate_listeners(manifest, n_listeners=n, slopes=slopes, seed=seed, noise_sd=noise, listener_sd=listener_sd)


ALL = {c.name: 0.8 for c in D.CONDITIONS}


def test_simulated_listeners_follow_the_stated_record_format(manifest):
    ls = sim(manifest, ALL, n=3)
    assert len(ls) == 3
    for L in ls:
        assert {"listener_id", "headphones_ok", "trials"} <= set(L)
        assert len(L["trials"]) == 48
        assert {t["stimulus_id"] for t in L["trials"]} == {s["id"] for s in manifest["stimuli"]}
        assert all(1 <= t["rating"] <= 7 and t["plays"] >= 1 for t in L["trials"])


def test_recovers_a_common_slope_and_accepts_when_every_condition_has_one(manifest):
    rep = A.analyse(A.to_frame(sim(manifest, ALL), manifest))
    assert len(rep.conditions) == 9
    for r in rep.conditions:
        assert abs(r.slope - 0.8) < 3 * r.se + 0.05, r.name         # within three standard errors of the truth
        assert r.ci_low > 0
    assert rep.accepted and rep.failing == []


def test_a_condition_with_no_or_negative_effect_fails_acceptance_and_is_named(manifest):
    slopes = dict(ALL)
    slopes["stretched/just"] = -0.5
    rep = A.analyse(A.to_frame(sim(manifest, slopes), manifest))
    assert not rep.accepted
    assert rep.failing == ["stretched/just"]


def test_the_confidence_interval_rarely_excludes_zero_when_the_true_slope_is_zero(manifest):
    hits = 0
    for seed in range(40):
        slopes = dict(ALL)
        slopes["harmonic/12-TET"] = 0.0
        rep = A.analyse(A.to_frame(sim(manifest, slopes, n=20, seed=100 + seed), manifest),
                        conditions=["harmonic/12-TET"])
        hits += rep.conditions[0].ci_low > 0
    assert hits <= 4                                                  # nominal 2.5%; 4 of 40 is a loose ceiling


def test_marginal_r2_is_between_zero_and_conditional_r2_and_one(manifest):
    rep = A.analyse(A.to_frame(sim(manifest, ALL), manifest))
    for r in rep.conditions:
        assert 0.0 <= r.r2_marginal <= r.r2_conditional <= 1.0


def test_anchor_ordering_is_reported_but_never_used_to_exclude(manifest):
    ls = sim(manifest, ALL, n=10)
    frame = A.to_frame(ls, manifest)
    rep = A.analyse(frame)
    assert set(rep.anchor_means) == {"A1", "A2", "A3"}
    assert rep.n_listeners == 10


# ---- exclusions (decided before any data, and none depends on the ratings' relation to c*) ----------------------------
def test_listener_failing_the_headphone_check_is_excluded(manifest):
    ls = sim(manifest, ALL, n=4)
    ls[0]["headphones_ok"] = False
    kept, dropped = A.apply_exclusions(ls, manifest)
    assert len(kept) == 3 and dropped[0][0] == ls[0]["listener_id"] and "headphones" in dropped[0][1]


def test_listener_with_too_few_trials_is_excluded(manifest):
    ls = sim(manifest, ALL, n=4)
    ls[1]["trials"] = ls[1]["trials"][:39]
    kept, dropped = A.apply_exclusions(ls, manifest)
    assert [d[0] for d in dropped] == [ls[1]["listener_id"]] and len(kept) == 3


def test_listener_giving_one_rating_throughout_is_excluded(manifest):
    ls = sim(manifest, ALL, n=4)
    for t in ls[2]["trials"]:
        t["rating"] = 4
    kept, dropped = A.apply_exclusions(ls, manifest)
    assert [d[0] for d in dropped] == [ls[2]["listener_id"]]


def test_exclusion_never_looks_at_anchor_ordering(manifest):
    ls = sim(manifest, ALL, n=4)
    for t in ls[3]["trials"]:                              # a listener who rates the cluster above the octave stays
        if t["stimulus_id"] == "A3":
            t["rating"] = 7
        if t["stimulus_id"] == "A1":
            t["rating"] = 1
    kept, dropped = A.apply_exclusions(ls, manifest)
    assert dropped == [] and len(kept) == 4


# ---- design power (reported in the protocol) ------------------------------------------------------------------------
def test_power_estimate_is_monotone_in_listeners_and_in_slope(manifest):
    p_small = A.estimate_power(manifest, "harmonic/12-TET", slope=0.3, n_listeners=10, n_sims=30, seed=1)
    p_more = A.estimate_power(manifest, "harmonic/12-TET", slope=0.3, n_listeners=30, n_sims=30, seed=1)
    p_steep = A.estimate_power(manifest, "harmonic/12-TET", slope=0.9, n_listeners=10, n_sims=30, seed=1)
    assert p_more >= p_small and p_steep >= p_small and 0.0 <= p_small <= 1.0


def test_report_text_states_the_verdict_and_every_condition(manifest):
    rep = A.analyse(A.to_frame(sim(manifest, ALL, n=8), manifest))
    txt = A.format_report(rep)
    assert "ACCEPTED" in txt or "NOT ACCEPTED" in txt
    for c in D.CONDITIONS:
        assert c.name in txt


def test_acceptance_needs_the_interval_to_exclude_zero_not_just_a_positive_slope(manifest):
    saw_positive_but_uncertain = False
    for seed in range(20):
        slopes = dict(ALL)
        slopes["harmonic/12-TET"] = 0.0
        rep = A.analyse(A.to_frame(sim(manifest, slopes, n=12, seed=300 + seed), manifest), conditions=["harmonic/12-TET"])
        r = rep.conditions[0]
        if r.slope > 0 and r.ci_low <= 0:
            saw_positive_but_uncertain = True
            assert not rep.accepted and rep.failing == ["harmonic/12-TET"]
    assert saw_positive_but_uncertain
