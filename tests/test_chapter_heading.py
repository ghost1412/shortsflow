"""A chapter title written as a heading is not thrown out for its capitals."""
from engine import chapters as ch

SAID = "eye retinal issues and there are four different maladies that happen to your eyeball when you are up here for 6 months"


def test_a_short_heading_in_the_models_own_words_is_kept():
    assert ch.grounded_title("Eye Health Issues", SAID)


def test_a_heading_about_something_never_said_is_not():
    assert not ch.grounded_title("Rocket Fuel Prices", SAID)


def test_invented_numbers_and_invented_names_in_a_sentence_are_still_refused():
    assert not ch.grounded_title("Eye Issues After 9 Months", SAID)
    assert not ch.grounded_title("What happens to eyes in Houston", SAID)


def test_an_unreadable_reply_is_asked_again_and_then_said_out_loud(capsys):
    replies = ["not json", {"titles": ["Eye Health Issues"]}]
    assert ch.llm_titles([SAID], ask=lambda p: replies.pop(0)) == ["Eye Health Issues"]
    assert ch.llm_titles([SAID], ask=lambda p: "still not json") is None
    assert "using keywords" in capsys.readouterr().out


def test_a_refused_title_is_asked_for_once_more_and_only_then_replaced_by_keywords(capsys):
    highlights = [{"start": 0.0, "end": 20.0}, {"start": 30.0, "end": 50.0}, {"start": 60.0, "end": 80.0}]
    segments = [{"start": s, "end": s + 10, "text": t} for s, t in ((1.0, SAID), (31.0, "water flows along the channel to your mouth"), (61.0, "we are returning to Earth soon"))]
    replies = [{"titles": ["Eye Health Issues", "Rocket Fuel Prices", "Returning to Earth"]}, {"title": "Drinking From a Channel"}]       # the retry asks for that one chapter only
    chapters = ch.build_chapters(highlights)
    ch.title_chapters(chapters, highlights, segments, ask=lambda p: replies.pop(0))
    assert [c["title"] for c in chapters] == ["Eye Health Issues", "Drinking From a Channel", "Returning to Earth"] and not replies
    assert "Rocket Fuel Prices" in capsys.readouterr().out


def test_a_small_model_that_cannot_title_every_chapter_at_once_is_asked_for_the_refused_one_alone():
    highlights = [{"start": 0.0, "end": 20.0}, {"start": 30.0, "end": 50.0}, {"start": 60.0, "end": 80.0}]
    segments = [{"start": s, "end": s + 10, "text": t} for s, t in ((1.0, SAID), (31.0, "water flows along the channel to your mouth"), (61.0, "we are returning to Earth soon"))]
    asked = []

    def ask(prompt):
        asked.append(prompt)
        if len(asked) == 1:
            return {"titles": ["Eye Health Issues", "Rocket Fuel Prices", "Returning to Earth"]}
        return "unreadable" if len(asked) == 2 else {"title": "Water Along The Channel"}           # one unreadable answer, then a good one
    chapters = ch.build_chapters(highlights)
    ch.title_chapters(chapters, highlights, segments, ask=ask)
    assert chapters[1]["title"] == "Water Along The Channel" and len(asked) == 3                    # the other chapters were not asked for again
    assert "channel to your mouth" in asked[1] and "Eye Health" not in asked[1]


def test_junk_filler_words_are_not_keywords():
    assert ch.keyword_title("being being while around kidney kidney kidney stones stones") == "Kidney, Stones"


def test_two_chapters_never_share_a_title(monkeypatch):
    from engine import chapters as ch
    segs = [{"start": 0, "end": 60, "text": "space patents inventions astronauts"}, {"start": 60, "end": 120, "text": "exercise treadmill muscles bones"}]
    chaps = [{"start": 0.0, "end": 60.0}, {"start": 60.0, "end": 120.0}]
    monkeypatch.setattr(ch, "llm_titles", lambda texts, ask=None: ["Space patents", "Space patents"])
    monkeypatch.setattr(ch, "grounded_title", lambda title, text: True)
    monkeypatch.setattr(ch, "chapter_text", lambda c, h, s, limit=600: "exercise treadmill muscles bones" if c["start"] else "space patents inventions astronauts")
    out = ch.title_chapters(chaps, [], segs)
    assert out[0]["title"].lower() == "space patents" and out[1]["title"].lower() != out[0]["title"].lower()


def test_the_keyword_title_skips_filler_verbs_and_adverbs():
    from engine import chapters as ch
    text = "How it gets sometimes typically quiet. The airlock door and the airlock window: airlock airlock. Window light, window light."
    title = ch.keyword_title(text).lower()
    assert "airlock" in title and "window" in title
    assert not any(w in title for w in ("how", "gets", "sometimes", "typically"))
