"""The narrator tells; it does not ask a question and answer it itself."""
from engine import case_study as study


def test_a_question_answered_by_the_narrator_is_found():
    assert study.self_answers("Why did he go? Because he was hungry. He walked all night.") == 1
    assert study.self_answers("Why? Because. How? Like this.") == 2


def test_a_characters_question_in_quotes_is_allowed():
    assert study.self_answers("The old man asked, \"Why did you come?\" Jack did not answer.") == 0
    assert study.self_answers("She said, \u201cWhere is the key?\u201d He pointed at the door.") == 0


def test_plain_telling_and_a_closing_question_are_not_flagged():
    assert study.self_answers("He went home. He was hungry. He ate everything.") == 0
    assert study.self_answers("He opened the door. Who was standing there?") == 0


def test_the_prompts_forbid_it_and_no_longer_ask_for_it():
    story = study.STORY_VOICE
    assert "never ask a question and then answer it yourself" in story and "a question the next sentences answer" not in story
    prompt = study.build_prompt("x", study.preset("explainer") if hasattr(study, "preset") else [{"id": "a", "title": "A", "question": "q?", "scene": "checklist"}], [])
    assert "never ask a question and then answer it yourself" in prompt and "quick question and answer it" not in prompt


def test_a_hook_is_one_sentence_but_an_abbreviation_does_not_make_two():
    assert study.check_hook("Who will win the race? The fast hare or the slow tortoise?")[0] == ""
    assert "one sentence" in study.check_hook("A boy cried wolf. Nobody came.")[1]
    for ok in ("Can you spin straw into gold?", "Dr. Smith found a cure for it.", "J. R. R. Tolkien wrote it first.", "In 2023, three million heat pumps were sold."):
        assert study.check_hook(ok)[0] == ok
