from types import SimpleNamespace

from engine.highlights_options import HIGHLIGHTS


def test_cold_open_is_on_for_the_highlights_video_unless_switched_off():
    assert HIGHLIGHTS.parse()["cold_open"] is True
    assert HIGHLIGHTS.parse(["cold_open=off"])["cold_open"] is False
    assert HIGHLIGHTS.from_args(SimpleNamespace(highlights=["cold_open=off"], highlights_file=None))["cold_open"] is False
    assert HIGHLIGHTS.from_args(SimpleNamespace())["cold_open"] is True


def test_the_command_line_has_two_highlights_flags():
    import re
    from pathlib import Path
    main = (Path(__file__).resolve().parents[1] / "shortsflow" / "_main.py").read_text(encoding="utf-8")
    assert sorted(re.findall(r'add_argument\("(--highlights\w*)"', main)) == ["--highlights", "--highlights_file"]
