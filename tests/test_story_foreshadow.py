"""Before the last section a told story does not give its ending away."""
import json

from engine import case_study as st


def test_the_clause_little_does_she_know_is_cut_and_the_rest_of_the_sentence_stays():
    text = "Beauty volunteers to go and save her father, but little does she know that her act will release a prince from a beastly curse. She leaves at dawn."
    assert st.story_clean(text, final=False) == "Beauty volunteers to go and save her father. She leaves at dawn."


def test_sentences_that_foreshadow_are_dropped_before_the_last_section_only():
    text = "The hare naps. The tortoise will eventually win the race. The tortoise keeps walking. They lived happily ever after."
    assert st.story_clean(text, final=False) == "The hare naps. The tortoise keeps walking."
    assert st.story_clean(text, final=True) == text                       # the ending may say it


def test_a_narration_that_is_only_foreshadowing_is_kept_as_it_was():
    text = "In the end the hare loses."
    assert st.story_clean(text, final=False) == text


def test_only_a_story_template_and_not_its_last_section_is_cleaned_this_way():
    body = "Words here. " * 12
    reply = json.dumps({"sections": [{"id": "a", "narration": "The hare naps. The tortoise will eventually win. " + body, "on_screen": []},
                                     {"id": "b", "narration": "The tortoise wins. They lived happily ever after. " + body, "on_screen": []}]})
    template = [{"id": "a", "title": "A", "question": "q", "scene": "story"}, {"id": "b", "title": "B", "question": "q", "scene": "story"}]
    sections = st.write_script("t", template, [], lambda p: reply)["sections"]
    assert "eventually" not in sections[0]["narration"] and "happily ever after" in sections[1]["narration"]


def test_a_connective_before_little_does_he_know_goes_with_it_and_leaves_no_stray_full_stop():
    text = "The Hare laughs and agrees. However, little does he know that his overconfidence will lead to his downfall."
    assert st.story_clean(text, final=False) == "The Hare laughs and agrees."


def test_what_the_refill_adds_is_cleaned_too(monkeypatch):
    # a section cut short by the source check asks the model for more sentences; those must not bring the foreshadowing back
    monkeypatch.setattr(st, "refill_narration", lambda *a, **k: "The hare naps in the sun. " * 10 + "However, little does he know that he will lose the race.")
    reply = json.dumps({"sections": [{"id": "a", "narration": "The hare naps.", "on_screen": []},
                                     {"id": "b", "narration": "The tortoise wins. " + "Words here. " * 12, "on_screen": []}]})
    template = [{"id": "a", "title": "A", "question": "q", "scene": "story"}, {"id": "b", "title": "B", "question": "q", "scene": "story"}]
    sources = [{"id": "S1", "ref": "x", "text": "The hare naps in the sun and the tortoise wins the race."}]
    sections = st.write_script("t", template, sources, lambda p: reply)["sections"]
    assert "little does" not in sections[0]["narration"] and "lose the race" not in sections[0]["narration"]
