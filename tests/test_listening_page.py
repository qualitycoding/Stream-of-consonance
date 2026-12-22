# Not frozen: end-to-end test of the listening page in headless Chromium (skipped when playwright is not installed).
import json
import os
import threading
import functools
import http.server

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(__file__), "..", "listening")


@pytest.fixture(scope="module")
def server():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}/index.html"
    httpd.shutdown()


def run_session(url, ratings_fn, wrong_headphones=False):
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        pg = b.new_page()
        pg.add_init_script("window.LT_TEST = {rate: 16}")
        pg.goto(url)
        pg.check("#consent"); pg.click("#go-intro")
        for _ in range(3):
            pg.click("#hp-play")
            side = pg.evaluate("LT.hpSide")
            answer = ("right" if side == "left" else "left") if wrong_headphones else side
            pg.click(f"#hp-{answer}")
        if wrong_headphones:
            msg = pg.inner_text("#hp-msg"); b.close(); return msg
        pg.click("#go-vol"); pg.click("#go-fam")
        for i in range(48):
            assert pg.is_disabled("#scale button[data-r='4']")           # cannot rate before the sound has been heard
            pg.click("#play")
            pg.wait_for_function("!document.querySelector('#scale button').disabled", timeout=8000)
            pg.click(f"#scale button[data-r='{ratings_fn(i)}']")
        pg.fill("#training", "7"); pg.click("#finish")
        data = json.loads(pg.inner_text("#json"))
        b.close()
        return data


def test_full_session_produces_a_record_the_analysis_accepts(server):
    d = run_session(server, lambda i: 1 + i % 7)
    assert d["headphones_ok"] and d["training_years"] == 7 and len(d["trials"]) == 48
    ids = [t["stimulus_id"] for t in d["trials"]]
    manifest = json.load(open(os.path.join(ROOT, "manifest.json")))
    assert sorted(ids) == sorted(s["id"] for s in manifest["stimuli"])        # every stimulus exactly once
    assert all(1 <= t["rating"] <= 7 and t["plays"] == 1 for t in d["trials"])
    from consonance.listening.analysis import apply_exclusions
    kept, dropped = apply_exclusions([d], manifest)
    assert len(kept) == 1 and not dropped


def test_two_sessions_present_the_sounds_in_different_orders(server):
    a = [t["stimulus_id"] for t in run_session(server, lambda i: 4 - i % 2)["trials"]]
    b = [t["stimulus_id"] for t in run_session(server, lambda i: 3 + i % 2)["trials"]]
    assert a != b


def test_wrong_answers_fail_the_headphone_check(server):
    assert "not passed" in run_session(server, None, wrong_headphones=True)


def test_page_source_does_not_reveal_targets_or_scores(server):
    src = open(os.path.join(ROOT, "index.html")).read() + open(os.path.join(ROOT, "stimuli.js")).read()
    assert "score" not in src.lower() and "target" not in src.lower()
