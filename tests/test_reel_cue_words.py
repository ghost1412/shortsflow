"""A highlights video's subtitle file holds only the words said inside each moment."""
from engine import reel_captions


def seg(text, start, step=0.5):
    words = text.split()
    return {"start": start, "end": start + step * len(words), "text": " " + text,
            "words": [{"word": " " + w, "start": start + step * i, "end": start + step * i + step - 0.05} for i, w in enumerate(words)]}


def test_a_moment_that_begins_after_the_first_words_of_a_sentence_does_not_show_them():
    data = {"segments": [seg("And how is the movement changing things", 10.0)]}          # "And" is 10.0-10.45; the moment starts at 10.5
    cues = reel_captions.reel_cues([(10.5, 20.0, 9.5)], data)
    assert [c["text"] for c in cues] == ["how is the movement changing things"]


def test_words_after_the_end_of_the_moment_are_left_out():
    data = {"segments": [seg("one two three four five six", 100.0)]}                      # the moment ends at 102.0
    cues = reel_captions.reel_cues([(99.0, 102.0, 3.0)], data)
    assert [c["text"] for c in cues] == ["one two three four"]


def test_a_segment_without_word_times_keeps_its_text():
    cues = reel_captions.reel_cues([(0.0, 10.0, 10.0)], {"segments": [{"start": 1.0, "end": 4.0, "text": " Hello there"}]})
    assert [c["text"] for c in cues] == ["Hello there"]
