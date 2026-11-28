"""The clip notes with an exact time become one-click fill-ins for the editor."""
from shortsflow import review


def card(**kw):
    base = {"can_rerender": True, "notes": [{"code": "opening", "text": "x", "set": {"start": 22.46}}, {"code": "ending", "text": "y", "set": {"end": 31.0}},
                                            {"code": "pauses", "text": "z"}]}
    base.update(kw)
    return base


def test_each_note_with_a_time_gives_a_button():
    assert review.note_edits(card()) == [("Use this start: 22.5 s", {"start": 22.5}), ("Use this end: 31.0 s", {"end": 31.0})]


def test_a_clip_that_cannot_be_rendered_again_has_no_buttons():
    assert review.note_edits(card(can_rerender=False)) == []


def test_bad_times_and_missing_notes_give_nothing():
    assert review.note_edits({"can_rerender": True, "notes": [{"text": "a", "set": {"start": "soon"}}, {"text": "b", "set": "x"}, {"text": "c"}]}) == []
    assert review.note_edits({"can_rerender": True}) == []
