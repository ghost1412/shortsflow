"""A card with nothing but a title is kept only when the title says something the narration does not simply repeat."""
from engine import case_story as cs

NARRATION = "Jack takes the hen that lays golden eggs and climbs down. The ogre wakes up."


def test_a_title_that_copies_the_narration_is_not_a_card():
    assert not cs.is_title("Jack takes the hen that lays golden eggs", NARRATION)
    assert not cs.is_title("JACK TAKES THE HEN, THAT LAYS GOLDEN EGGS", NARRATION)


def test_other_titles_still_stand():
    assert cs.is_title("The Golden Hen", NARRATION)
    assert cs.is_title("Ogre", NARRATION, cast=["Ogre"])
    assert cs.is_title("The Ogre Wakes", NARRATION)                       # three words written as a title
    assert not cs.is_title("The ogre wakes", NARRATION)                   # the same words as a piece of the narration, written like it
    assert cs.is_title("A Long Way Down", NARRATION)


TOLD = "A miller boasted to the king that his daughter could turn straw into gold. The king, intrigued, challenged her to prove it. On the third day, the girl is desperate. The Golden Hen came home."


def test_a_fragment_copied_from_another_section_is_found_because_the_whole_script_is_searched():
    assert not cs.is_title("challenged her to prove it", "Something else is said here.", told=TOLD)          # five words, verbatim
    assert not cs.is_title("The king, intrigued", "Something else is said here.", told=TOLD)                 # three words, not written as a title
    assert not cs.is_title("On the third day, the girl is desperate", "x", told=TOLD)


def test_a_real_title_is_kept_even_when_its_words_are_in_the_narration():
    assert cs.is_title("The Golden Hen", "x", told=TOLD)                    # written as a title
    assert not cs.copies_the_narration("The Imp", TOLD)                     # two words are never a copy
