"""A cold open never starts on a line that is about somebody the viewer has not heard of yet."""
from engine import cold_open


def line(start, text):
    return [{"word": w, "start": start + 0.5 * i, "end": start + 0.5 * i + 0.45} for i, w in enumerate(text.split())]


def test_a_line_starting_with_they_or_it_is_passed_over_for_one_that_stands_alone():
    words = (line(0.0, "Here is how we started.") + line(6.0, "It took a long while.") + line(12.0, "They've now called it the secret pillar!")
             + line(18.0, "Why would anyone hide the data?") + line(24.0, "That was the end of it."))
    score = lambda t: 10.0 if "secret" in t else 5.0 if "hide" in t else 1.0      # noqa: E731
    assert "hide the data" in cold_open.pick_hook(words, 30.0, score_fn=score)["text"]
    only_back = line(0.0, "Here is how we started.") + line(6.0, "It took a long while.") + line(12.0, "They've now called it the secret pillar!")
    assert cold_open.pick_hook(only_back, 20.0, score_fn=score) is None


def test_the_clips_own_last_sentence_is_never_the_cold_open():
    words = (line(0.0, "Here is how we started.") + line(6.0, "It took a long while.") + line(12.0, "Why would anyone hide the data?")
             + line(18.0, "Nobody ever answered that question properly!"))
    score = lambda t: 10.0 if "properly" in t else 1.0       # noqa: E731  (the last line would win on score and lateness)
    hook = cold_open.pick_hook(words, 21.5, score_fn=score)
    assert hook is not None and "properly" not in hook["text"] and "hide the data" in hook["text"]
    only_last = cold_open.pick_hook(line(0.0, "Here is how we started.") + line(6.0, "It took a long while.") + line(12.0, "Nobody ever answered that question properly!"), 15.9, score_fn=score)
    assert only_last is None


def test_a_clip_that_opens_on_a_pronoun_starts_one_sentence_earlier():
    from engine import highlight_quality as hq
    spans = [(0.0, 4.0, "The attackers wanted something only Twitter staff had."), (4.5, 9.0, "It was the admin tools, which can change any account."),
             (9.5, 14.0, "So they went looking for the people who could open them.")]
    moved = hq.snap_clip({"start": 4.6, "end": 14.0}, spans)
    assert moved["start"] == 0.0                                                    # "It was ..." leans on the sentence before it
    assert hq.snap_clip({"start": 4.6, "end": 14.0}, spans, target=10)["start"] == 4.5   # the clip would pass its asked length: stays
    nothing = [(0.0, 4.0, "Okay."), (4.5, 9.0, "It was the admin tools, which can change any account.")]
    assert hq.snap_clip({"start": 4.6, "end": 14.0}, nothing)["start"] >= 4.5          # a weak opening before it is no better: not used
    assert hq.snap_clip({"start": 4.6, "end": 14.0, "lead_trim": True}, spans)["start"] == 4.6     # a clip already trimmed is left alone
