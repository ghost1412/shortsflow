"""A small model glued "narrator" onto every name; the plan reads them as the people they are."""
import json

from engine import case_story as cs

SCRIPT = {"title": "T", "sections": [{"id": "a", "title": "A", "scene": "story", "narration": "A miller boasted to the king. The girl was afraid. The imp came."}]}


def test_the_word_narrator_is_taken_off_a_name():
    assert cs.clean_name("millernarrator") == "Miller"
    assert cs.clean_name("King Narrator") == "King"
    assert cs.clean_name("The Storyteller") == "The Storyteller"        # nothing is left of a name like that: kept as it was
    assert cs.clean_name("Narrator") == "Narrator"
    assert cs.clean_name("Maya") == "Maya"


def test_the_looks_a_small_model_glued_onto_a_name_are_taken_off():
    assert cs.clean_name("MillerTanBaldMan") == "Miller"
    assert cs.clean_name("Kingblackcrownman") == "King"
    assert cs.clean_name("kingblackcrownman") == "King"
    assert cs.clean_name("GirlLongBlackHair") == "Girl"


def test_real_names_that_look_a_little_like_looks_are_left_alone():
    for name in ("Red", "Mr. Brown", "Red Riding Hood", "Little Red", "Blue Beard", "Black Beauty", "Snow White", "Whitebeard", "Maria", "King Arthur", "The Miller", "Longfellow"):
        assert cs.clean_name(name) == name


def test_a_plan_with_narrator_names_is_read_as_the_people_it_names():
    spec = {"figure": "man"}
    reply = json.dumps({"characters": {"millernarrator": spec, "kingnarrator": spec},
                        "sections": [{"sky": "dusk", "ground": "trees", "beats": [{"sentence": 1, "character": "millernarrator", "name": "millernarrator"},
                                                                                  {"sentence": 2, "character": "kingnarrator", "name": "kingnarrator"}]}]})
    plan, problem = cs.check_plan(reply, SCRIPT, {})
    assert plan and not problem
    assert sorted(plan["characters"]) == ["King", "Miller"]
    assert [b["character"] for b in plan["sections"][0]["beats"]] == ["Miller", "King"]
