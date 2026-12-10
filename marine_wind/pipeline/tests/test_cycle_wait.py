"""Offline tests for the cycle check and the ENS wait in build.py (run: python3 -m pytest marine_wind/pipeline/tests)."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("MARINE_DOMAIN", "glob")
import build  # noqa: E402

NOW = dt.datetime(2026, 12, 10, 19, 35)


def posted(complete, models_only=()):
    """exists() for a world where cycles in `complete` are fully posted and cycles in
    `models_only` have GFS, IFS and AIFS but no ENS."""
    have = set()
    for c in complete:
        models, ens = build._last_urls(c[:8], c[8:])
        have.update(models + [ens])
    for c in models_only:
        have.update(build._last_urls(c[:8], c[8:])[0])

    def ex(url):
        return url in have
    return ex


def test_newest_cycle():
    assert build.newest_cycle(NOW, posted(["2026121006", "2026121000"])) == "2026121006"


def test_ens_pending():
    ex = posted(["2026121006"], ["2026121012"])
    assert build.ens_pending("2026121006", NOW, ex) == "2026121012"
    assert build.ens_pending("2026121012", NOW, ex) is None
    assert build.ens_pending("2026121006", NOW, posted(["2026121006"])) is None


def test_wait_returns_when_ens_lands():
    state = {"t": 0.0, "ens": False}

    def ex(url):
        if url == build._last_urls("20261210", "12")[1]:
            return state["ens"]
        return posted(["2026121006"], ["2026121012"])(url)

    def sleep(s):
        state["t"] += s
        state["ens"] = state["t"] >= 480    # ENS lands 8 min later

    got = build.wait_for_new_cycle("2026121006", timeout=1800, now=NOW, exists=ex, sleep=sleep, clock=lambda: state["t"])
    assert got == "2026121012" and state["t"] == 480


def test_no_wait_when_nothing_pending():
    calls = []
    got = build.wait_for_new_cycle("2026121006", now=NOW, exists=posted(["2026121006"]), sleep=calls.append, clock=lambda: 0)
    assert got == "2026121006" and calls == []


def test_gives_up_after_timeout():
    t = {"t": 0}

    def sleep(s):
        t["t"] += s
    got = build.wait_for_new_cycle("2026121006", timeout=300, every=60, now=NOW,
                                   exists=posted(["2026121006"], ["2026121012"]), sleep=sleep, clock=lambda: t["t"])
    assert got == "2026121006" and t["t"] == 300
