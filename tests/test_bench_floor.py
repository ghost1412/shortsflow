"""The offline benches must not slip: picker recall, reel openings and the speaker turn rule are pinned at today's numbers (gold sets are model-labelled and small:
this is a regression floor, not a score). Raise a number here only after a run shows a real gain."""
import contextlib
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))


def _run(module, argv=None):
    old = sys.argv
    sys.argv = [module.__name__] + (argv or [])
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            module.main()
    finally:
        sys.argv = old
    return out.getvalue()


def test_picker_recall_does_not_drop():
    import picker_bench
    mean = next(l for l in _run(picker_bench).splitlines() if l.startswith("MEAN"))
    recall, precision, _, at8, trails = [float(x) for x in re.findall(r"[0-9.]+", mean)][:5]
    assert recall >= 0.23 and precision >= 0.45 and at8 >= 0.36 and trails == 0       # no picked clip ends trailing off


def test_reels_open_cleanly():
    import reel_bench
    for line in _run(reel_bench).splitlines():
        if "{" in line:
            m = json.loads(line[line.index("{"):line.index("}") + 1])
            assert m["weak_open"] == 0 and m["bad_open"] == 0 and m["trails"] == 0, line[:80]


def test_the_turn_rule_keeps_the_wrong_person_off_screen():
    import speaker_bench
    files = [os.path.join(ROOT, "tests", "data", f"speaker_leonelli_clip{i}.json") for i in (1, 2)]
    out = _run(speaker_bench, ["replay"] + files)
    wrong = [json.loads(l[l.index("{"):l.index("}") + 1])["wrong"] for l in out.splitlines() if "with turns" in l]
    assert len(wrong) == 2 and wrong[0] == 0 and wrong[1] <= 0.9
