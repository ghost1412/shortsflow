"""A card with nothing but a title is kept only when the title says something the narration does not simply repeat."""
from engine import case_story as cs

NARRATION = "Jack takes the hen that lays golden eggs and climbs down. The ogre wakes up."


def test_a_title_that_copies_the_narration_is_not_a_card():
    assert not cs.is_title("Jack takes the hen that lays golden eggs", NARRATION)
    assert not cs.is_title("JACK TAKES THE HEN, THAT LAYS GOLDEN EGGS", NARRATION)


def test_other_titles_still_stand():
    assert cs.is_title("The Golden Hen", NARRATION)
    assert cs.is_title("Ogre", NARRATION, cast=["Ogre"])
    assert cs.is_title("The ogre wakes", NARRATION)                       # three words: a short title, not a copied sentence
    assert cs.is_title("A Long Way Down", NARRATION)
