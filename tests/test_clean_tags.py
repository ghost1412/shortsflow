"""Tags that only name the format of a clip are padding."""
from engine import social_gen as sg


def test_tags_made_only_of_format_words_are_dropped():
    tags = ["open science", "podcast clip", "Interview Extract", "talk excerpt", "research assessment", "short", "video clip highlights"]
    assert sg.clean_tags(tags) == ["open science", "research assessment"]


def test_a_tag_with_a_real_topic_word_stays_even_when_it_has_a_format_word():
    assert sg.clean_tags(["interview with Marie Curie", "podcast on sleep", "short story"]) == ["interview with Marie Curie", "podcast on sleep", "short story"]


def test_duplicates_ignoring_case_go_and_bad_input_is_safe():
    assert sg.clean_tags(["Open Science", "open science", "OPEN  SCIENCE"]) == ["Open Science"]
    assert sg.clean_tags(None) == [] and sg.clean_tags([None, "", 3, "ok"]) == ["ok"]
