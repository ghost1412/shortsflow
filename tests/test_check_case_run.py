import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import check_case_run as cc  # noqa: E402


def _run(tmp_path, script, video=True):
    (tmp_path / "script.json").write_text(json.dumps(script), encoding="utf-8")
    if video:
        (tmp_path / "case_9x16.mp4").write_bytes(b"x")
    return str(tmp_path)


def test_a_verified_run_with_a_long_video_passes(tmp_path):
    assert cc.problems(_run(tmp_path, {"verified": True, "dropped": []}), 20, seconds_of=lambda p: 45.0) == []


def test_each_problem_is_named(tmp_path):
    folder = _run(tmp_path, {"verified": False, "dropped": ["x"]})
    found = cc.problems(folder, 20, seconds_of=lambda p: 5.0)
    assert len(found) == 3 and "not verified" in found[0] and "dropped" in found[1] and "shorter" in found[2]
    assert cc.problems(str(tmp_path / "nowhere"), 20)[0].startswith("script.json")
