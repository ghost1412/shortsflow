import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import speaker_bench as sb          # noqa: E402

DATA = os.path.join(ROOT, "tests", "data", "speaker_leonelli_clip1.json")


def test_the_truth_text_is_read_and_the_score_counts_talking_time():
    assert sb.parse_truth("0-8.4:R, 8.9-end:L", 21.0) == [(0.0, 8.4, "R"), (8.9, 21.0, "L")]
    shots = [{"start": 0.0, "end": 5.0, "target": "R"}, {"start": 5.0, "end": 10.0, "target": "split"}]
    got = sb.score(shots, [(0.0, 10.0, "R")], 10.0)
    assert abs(got["right"] - 5.0) < 0.2 and abs(got["split"] - 5.0) < 0.2 and got["wrong"] == 0.0 and 48 <= got["right_pct"] <= 52
    wrong = sb.score([{"start": 0.0, "end": 10.0, "target": "L"}], [(0.0, 10.0, "R")], 10.0)
    assert wrong["wrong_pct"] == 100


def test_the_saved_interview_clip_shows_the_known_fault():
    """Numbers only (no footage): a Leonelli interview clip where the interviewer asks 0-8.4 s and the guest answers from 8.9 s. Today the camera stays on the
    interviewer (R) from 11.6 s to 14.1 s while the guest talks: that is the wrong-person time this bench exists to bring down."""
    data = json.load(open(DATA, encoding="utf-8"))
    shots = sb.shots_of(data)
    got = sb.score(shots, [tuple(x) for x in data["truth"]], data["length"])
    assert [(s["target"], round(s["start"], 1)) for s in shots][:4] == [("R", 0.0), ("split", 8.8), ("R", 11.6), ("L", 14.1)]
    assert 2.0 <= got["wrong"] <= 3.0 and got["right_pct"] >= 45
