"""A told story's narration: nothing about the tale itself, and no quotation mark left open."""
from engine import case_study as st


def test_a_sentence_about_the_tale_itself_is_removed():
    text = "The hare wakes up. The tortoise has won. Despite the ambiguity of its moral, the fable teaches us that perseverance wins."
    assert st.story_clean(text) == "The hare wakes up. The tortoise has won."
    assert st.story_clean("A girl lived in a house. This story has many versions of the ending.") == "A girl lived in a house."


def test_a_narration_that_is_only_about_the_tale_is_kept_as_it_was():
    text = "The fable teaches us a lesson."
    assert st.story_clean(text) == text


def test_the_ordinary_words_of_a_tale_are_not_removed():
    text = "The fairy godmother waved her wand. Cinderella told the story of her night to the mice. The prince followed the trail."
    assert st.story_clean(text) == text                                   # 'fairy godmother' and 'the story of her night' are not about the tale
    assert st.story_clean("The wolf said, \"I'll huff and I'll puff.\" The pig did not move.") == "The wolf said, \"I'll huff and I'll puff.\" The pig did not move."


def test_an_open_quotation_mark_is_closed_after_the_speech():
    got = st.story_clean('"I\'ll huff, and I\'ll puff, and I\'ll blow your house in! The wolf tries to blow down the brick house but fails.')
    assert got.count('"') == 2 and got.startswith('"I\'ll huff') and 'house in!" The wolf tries' in got
    assert st.story_clean('He said "wait') == 'He said "wait"'


def test_the_cleanup_only_runs_for_a_story_template_and_the_prompt_scene_kinds_are_unchanged():
    import json
    reply = json.dumps({"sections": [{"id": "a", "narration": "The hare naps. The tortoise wins. The moral of the fable is patience. " + "Words here. " * 12, "on_screen": []}]})
    story_t = [{"id": "a", "title": "A", "question": "q", "scene": "story"}]
    plain_t = [{"id": "a", "title": "A", "question": "q", "scene": "checklist"}]
    assert "moral" not in st.write_script("t", story_t, [], lambda p: reply)["sections"][0]["narration"]
    assert "moral" in st.write_script("t", plain_t, [], lambda p: reply)["sections"][0]["narration"]


def test_a_sentence_about_other_versions_or_the_protagonist_is_removed():
    from engine import case_study as cs
    out = cs.story_clean("The stepmother keeps her in the kitchen. In other versions, she is driven from home. The protagonist is a young girl.")
    assert out == "The stepmother keeps her in the kitchen."


def test_a_sentence_that_says_she_will_be_blessed_is_cut_before_the_last_section():
    from engine import case_study as cs
    text = "A girl lives in the kitchen of her stepmother. But then, she is suddenly blessed with remarkable fortune."
    assert cs.story_clean(text, final=False) == "A girl lives in the kitchen of her stepmother."
    assert cs.story_clean(text, final=True) == text
