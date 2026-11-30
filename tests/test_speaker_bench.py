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


def test_the_saved_interview_clip_shows_the_known_fault_and_the_turn_rule_removes_it():
    """Numbers only (no footage): a Leonelli interview clip where the interviewer asks 0-8.4 s and the guest answers from 8.9 s. Without the turn rule the camera
    stays on the interviewer (R) from 11.6 s to 14.1 s while the guest talks (2.5 s of wrong person); with it, the asker is not shown while the answer goes on."""
    data = json.load(open(DATA, encoding="utf-8"))
    truth = [tuple(x) for x in data["truth"]]
    before = sb.shots_of(data, turns=False)
    assert [(s["target"], round(s["start"], 1)) for s in before][:4] == [("R", 0.0), ("split", 8.0), ("R", 11.6), ("L", 14.1)]
    got = sb.score(before, truth, data["length"])
    assert 2.0 <= got["wrong"] <= 3.0 and got["right_pct"] >= 45
    after = sb.score(sb.shots_of(data, turns=True), truth, data["length"])
    assert after["wrong"] == 0.0 and after["right"] >= got["right"] - 0.3                 # no wrong person, no less right time
    assert after["split"] > got["split"]                                                  # the price: more of the wide shot


def test_turn_windows_find_the_answers_to_questions():
    from engine import speaker_focus as sf
    w = lambda a, b, text: {"word": text, "start": a, "end": b}              # noqa: E731
    words = [w(0.0, 0.4, "how"), w(0.4, 0.8, "come?"), w(1.3, 1.6, "Well"), w(1.6, 2.0, "because"), w(2.0, 2.4, "of"), w(3.2, 3.5, "that.")]
    assert sf.turn_windows(words) == [(1.3, 2.4, 0.8)]                         # the answer lasts to the pause after "of"
    assert sf.turn_windows([w(0.0, 0.4, "how"), w(0.4, 0.8, "come?"), w(0.9, 1.2, "and")]) == []   # no gap: the same person goes on
    assert sf.turn_windows([w(0.0, 0.4, "so"), w(1.5, 1.9, "yes.")]) == []      # not a question
    assert sf.turn_windows([{"start": 0.0, "end": 0.4, "q": True}, {"start": 1.0, "end": 1.4}]) == [(1.0, 1.4, 0.4)]     # saved numbers carry only a question flag


def test_apply_turns_takes_the_asker_off_the_screen_while_the_answer_goes_on():
    from engine import speaker_focus as sf
    times = [0.5 * i for i in range(12)]
    decisions = ["R", "R", "R", "R", None, "L", "R", "R", "L", "L", "R", "R"]
    out = sf.apply_turns(times, decisions, [(2.5, 5.0, 2.0)])
    assert out[:5] == decisions[:5] and out[5] == "L" and out[6] == "L" and out[7] == "L" and out[8] == "L" and out[10] == "R"      # only inside the window, only the asker
    assert sf.apply_turns(times, ["R"] * 12, [(2.5, 5.0, 2.0)])[6] == "split"                     # the other person is never heard in the window: doubt shows both
    assert sf.apply_turns(times, [None] * 12, [(2.5, 5.0, 2.0)]) == [None] * 12                 # nobody known to be the asker: nothing changes


def test_the_turn_rule_does_no_harm_on_the_second_saved_clip():
    """A second Leonelli stretch: the interviewer asks 1.6-3.8 s, the guest answers 4.5-18.6 s. The camera holds the guest (L) all clip, so 2.2 s of the question is on the
    wrong person with or without the rule; the rule must not make it worse."""
    data = json.load(open(os.path.join(ROOT, "tests", "data", "speaker_leonelli_clip2.json"), encoding="utf-8"))
    truth = [tuple(x) for x in data["truth"]]
    before = sb.score(sb.shots_of(data, turns=False), truth, data["length"])
    after = sb.score(sb.shots_of(data, turns=True), truth, data["length"])
    assert after["wrong"] <= before["wrong"] and after["right"] >= before["right"] - 0.3
    assert before["right_pct"] >= 80


def test_a_missing_decision_does_not_restart_the_count_toward_a_switch():
    from engine import speaker_focus as sf
    times = [0.25 * i for i in range(16)]
    decisions = ["R"] * 3 + ["split", None, "split", None, "split", "split", None, "split", "split", "split", "split", "split", "split"]
    shots = sf.shots_from_decisions(times, decisions, 4.0, min_dwell=0.5, switch_persist=0.5, split_persist=1.0)
    assert [s["target"] for s in shots] == ["R", "split"]                          # the gaps (None) no longer reset the count; before, it never reached the split
