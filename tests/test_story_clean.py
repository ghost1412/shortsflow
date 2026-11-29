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


def test_a_sentence_with_a_clock_time_is_cut_from_a_told_story():
    from engine import case_study as cs
    text = "A group of attackers wanted the tools. Between 8 and 10 PM UTC they posted. The first tweet went out at 20:17. Then the money poured in."
    assert cs.story_clean(text) == "A group of attackers wanted the tools. Then the money poured in."
    assert cs.story_clean("They posted at 8:15 PM.") == "They posted at 8:15 PM."          # nothing else to say: kept as it was
    assert cs.story_clean("The club had 20 members. It met in 2020.") == "The club had 20 members. It met in 2020."


def test_repeated_words_counts_a_noun_that_comes_back_too_often():
    from engine import case_study as cs
    text = "The hackers called an employee. The hackers asked for a password. Then the hacker logged in, and the hackers posted."
    assert cs.repeated_words(text) == [("hacker", 4)]
    assert cs.repeated_words("The attacker called. They asked. The attacker waited.") == []        # twice is allowed
    assert cs.repeated_words("") == []


def test_the_decisions_report_lists_words_that_come_back_too_often():
    from engine import case_report
    script = {"title": "T", "hook": "h", "sections": [{"id": "a", "title": "One", "scene": "story", "narration": "The hackers came. The hackers stayed. The hackers left.", "on_screen": []}]}
    assert "Words that come back too often" in case_report.build(script) and '"hacker" x3' in case_report.build(script)
