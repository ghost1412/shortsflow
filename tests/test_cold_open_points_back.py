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


def test_a_sentence_that_opens_on_a_connective_is_not_the_teaser():
    from engine import cold_open as co
    def words(text, start):
        out, t = [], start
        for w in text.split():
            out.append({"word": w, "start": round(t, 2), "end": round(t + 0.3, 2)}); t += 0.32
        return out
    ws = words("Welcome to the talk today everyone.", 0.0) + words("We will cover three things in this talk.", 3.0) \
        + words("And then after that, we do what every mission does.", 8.0) + words("Nobody expected this to change everything.", 14.0) + words("Thanks for listening.", 20.0)
    hook = co.pick_hook(ws, 30.0, score_fn=lambda t: 5.0 if t.startswith("And then") else 1.0)
    assert hook and not hook["text"].startswith("And then")


def test_a_clip_does_not_open_on_greetings_and_thanks():
    from engine import highlight_quality as hq
    spans = [(0.0, 2.0, "Great."), (2.2, 2.6, "Thanks."), (3.0, 3.4, "All right."), (3.5, 7.0, "Jessica saying hi from Chicago."),
             (7.5, 20.0, "Can you recall a time you saw something from up there that nobody could capture on camera?")]
    out = hq.snap_clip({"start": 0.0, "end": 22.0}, spans)
    assert out["start"] == 3.5                                                   # three chat sentences skipped
    assert hq.snap_clip({"start": 7.5, "end": 22.0}, spans)["start"] == 7.5      # a real sentence is not skipped


def test_a_line_of_trailing_off_fragments_is_a_weak_opening():
    from engine import highlight_quality as hq
    assert hq.weak_opening("... Wikimedia platforms... ...what's next...") and hq.weak_opening("...and then it started.")
    assert not hq.weak_opening("I think... maybe not.") and not hq.weak_opening("Normal sentence here.")


def test_a_stretch_of_trailing_off_fragments_is_never_a_moment():
    from engine import highlight_quality as hq
    from engine import analysis
    frag = "...but... ...here you can... ...have discussion... ...how much... ...date... ...that you want... ...different..."
    assert hq.fragment_stretch(frag) and not hq.fragment_stretch("I went there... well, maybe. It was a great day and the sun shone for hours.")
    solid = lambda a, b: {"start": a, "end": b, "text": "We talked about the plan for the new library and how people can find the books they need.", "norm_score": 0.5, "norm_audio": 0.5}   # noqa: E731
    bad = {"start": 100.0, "end": 130.0, "text": frag, "norm_score": 0.99, "norm_audio": 0.99}
    picks = analysis.signal_picks([solid(0, 30), solid(40, 70), solid(200, 230), bad], "shorts", 2, 30.0, 15)
    assert all(not (p["start"] >= 100 and p["start"] < 130) for p in picks)


def test_a_clip_does_not_open_on_a_lone_yes_or_no():
    from engine import highlight_quality as hq
    spans = [(0.0, 0.6, "Yes."), (1.0, 4.0, "And some of the things we do up here are very hard."), (4.5, 12.0, "The station is a laboratory in orbit around the Earth.")]
    out = hq.snap_clip({"start": 0.0, "end": 14.0}, spans)
    assert out["start"] >= 4.5                                      # "Yes." goes, then "And some of ..." (a connective) goes too


def test_a_stuttering_sentence_is_not_the_teaser():
    from engine import cold_open as co
    assert co._stutters("So I'm, I'm floating around here, zooming around here as if I'm thirty years old")
    assert not co._stutters("What is the physics of the zero G coffee mug?")
    def words(text, start):
        out, t = [], start
        for w in text.split():
            out.append({"word": w, "start": round(t, 2), "end": round(t + 0.3, 2)}); t += 0.32
        return out
    ws = words("Welcome to the talk today everyone.", 0.0) + words("We will cover three things in this talk.", 3.0) \
        + words("So I'm, I'm floating around here, zooming around here as if I'm thirty.", 8.0) + words("Nobody expected this to change everything.", 15.0) + words("Thanks for listening.", 21.0)
    hook = co.pick_hook(ws, 30.0, score_fn=lambda t: 5.0 if t.startswith("So I'm") else 1.0)
    assert hook and not hook["text"].startswith("So I'm")
