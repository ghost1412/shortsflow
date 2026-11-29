"""A cast member comes back on screen in each section whose narration names them (a wolf is drawn when it kills the sheep, not only at its first mention)."""
from engine import story_review as sr

SCRIPT = {"sections": [
    {"narration": "A shepherd boy tricked the villagers. He shouted wolf for fun."},
    {"narration": "The wolf came for real. The wolf ate the sheep."},
    {"narration": "The boy cried for help. Nobody came."},
]}


def beat(sentence, character):
    return {"sentence": sentence, "character": character, "name": character, "role": "", "emblem": "", "big": "", "label": ""}


def plan():
    return {"characters": {"Boy": {"figure": "child"}, "Wolf": {"creature": "x.svg"}, "Villager": {"figure": "man"}},
            "sections": [{"beats": [beat(1, "Boy"), beat(2, "Wolf")], "props": []},
                         {"beats": [beat(1, "Boy")], "props": []},
                         {"beats": [beat(1, "Boy")], "props": []}]}


def test_a_card_that_names_a_drawn_creature_shows_it_and_not_a_symbol():
    p = {"characters": {"Boy": {"figure": "child"}, "Wolf": {"creature": "x.svg"}},
         "sections": [{"beats": [{"sentence": 1, "character": None, "name": "Wolf", "emblem": "spear", "big": "", "label": ""},
                                 {"sentence": 2, "character": None, "name": "Dawn", "emblem": "sun", "big": "", "label": ""},
                                 {"sentence": 3, "character": None, "name": "Wolf", "emblem": "", "big": "2024", "label": ""}], "props": []}]}
    report = {}
    sr.creatures_as_figures(p, report)
    first, other, dated = p["sections"][0]["beats"]
    assert first["character"] == "Wolf" and first["emblem"] == "" and report["figures"][0]["was"] == "spear"
    assert other["emblem"] == "sun" and not other["character"]                 # a card for something else keeps its symbol
    assert dated["big"] == "2024" and not dated["character"]                   # a card that shows a date is left alone


def test_the_sentence_where_the_wolf_is_the_subject_beats_an_earlier_mention_and_a_one_sentence_section_is_left_alone():
    script = {"sections": [{"narration": "Hello there. Fine."},
                           {"narration": "When the boy cried wolf for real, nobody came. The wolf easily killed the sheep."},
                           {"narration": "The real wolf appeared, and the boy cried for help."}]}
    p = {"characters": {"Boy": {"figure": "child"}, "Wolf": {"creature": "x.svg"}},
         "sections": [{"beats": [beat(1, "Wolf")], "props": []}, {"beats": [beat(1, "Boy")], "props": []}, {"beats": [beat(1, "Boy")], "props": []}]}
    report = {}
    sr.show_again(p, script, report)
    assert [(b["sentence"], b["character"]) for b in p["sections"][1]["beats"]] == [(1, "Boy"), (2, "Wolf")]        # "The wolf easily killed ...", not "cried wolf"
    assert [b["character"] for b in p["sections"][2]["beats"]] == ["Boy"]                                             # one sentence: kept as it was
    assert [(a["section"], a["sentence"]) for a in report["again"]] == [(2, 2)]


def test_a_possessive_names_somebody_else_the_ogres_wife_is_not_the_ogre():
    script = {"sections": [{"narration": "Jack climbs it and finds a house with an ogre's wife. She warns him."},
                           {"narration": "The ogre returns. Jack hides."}]}
    p = {"characters": {"Jack": {"figure": "child"}, "Ogre": {"creature": "x.svg"}},
         "sections": [{"beats": [beat(1, "Jack")], "props": []}, {"beats": [beat(1, "Jack")], "props": []}]}
    report = {}
    sr.show_again(p, script, report)
    assert [b["character"] for b in p["sections"][0]["beats"]] == ["Jack"]                   # section 1 only names the ogre's wife
    assert [(a["name"], a["section"]) for a in report["again"]] == [("Ogre", 2)]


def test_the_wolf_is_shown_in_the_section_where_it_comes_for_real():
    p, report = plan(), {}
    sr.show_again(p, SCRIPT, report)
    second = {b["sentence"]: b["character"] for b in p["sections"][1]["beats"]}
    assert second[1] == "Wolf"                                         # "The wolf came for real."
    assert [(a["name"], a["section"], a["sentence"]) for a in report["again"]][0] == ("Wolf", 2, 1)


def test_the_face_before_comes_back_after_the_sentence_that_was_given_to_the_wolf():
    p = plan()
    sr.show_again(p, SCRIPT, {})
    assert [b["character"] for b in p["sections"][1]["beats"]] == ["Wolf", "Boy"]


def test_a_section_that_does_not_name_a_character_is_left_alone():
    p = plan()
    sr.show_again(p, SCRIPT, {})
    assert [b["character"] for b in p["sections"][2]["beats"]] == ["Boy"]          # nothing about the wolf or the villagers there


def test_a_sentence_that_already_shows_a_thing_is_never_taken_over():
    p = plan()
    p["sections"][1]["beats"][0]["emblem"] = "sword"
    sr.show_again(p, SCRIPT, {})
    assert p["sections"][1]["beats"][0]["character"] == "Boy"


def test_the_number_of_extra_appearances_is_limited():
    many = {"sections": [{"narration": "The wolf howled. " * 2} for _ in range(10)]}
    p = {"characters": {"Wolf": {"creature": "x.svg"}}, "sections": [{"beats": [beat(1, "Wolf")], "props": []}] + [{"beats": [beat(1, "Other")], "props": []} for _ in range(9)]}
    report = {}
    sr.show_again(p, many, report)
    assert len(report["again"]) <= sr.MAX_AGAIN


def test_a_creature_named_again_and_again_joins_the_cast_when_the_model_left_it_out():
    script = {"sections": [{"narration": "A boy shouted wolf for fun. Nobody came."},
                           {"narration": "The wolf ate the sheep. The boy cried. The wolf came back."}]}
    p = {"characters": {"Boy": {"figure": "child"}}, "sections": [{"beats": [beat(1, "Boy"), beat(2, "Boy")], "props": []}, {"beats": [beat(1, "Boy")], "props": []}]}
    report = {}
    sr.add_named_creatures(p, script, report)
    assert "Wolf" in p["characters"] and p["characters"]["Wolf"]["species"] == "wolf" and report["named_creatures"][0]["name"] == "Wolf"
    sr.show_again(p, script, report)
    assert [b["character"] for b in p["sections"][1]["beats"]][0] == "Wolf"                  # the sentence where the wolf is the subject


def test_a_creature_named_once_or_already_in_the_cast_is_not_added():
    script = {"sections": [{"narration": "A bird sang. The wolf ran away."}, {"narration": "The wolf was gone. The dog slept. The dog woke."}]}
    p = {"characters": {"Boy": {}, "Dog": {"species": "dog"}}, "sections": []}
    report = {}
    sr.add_named_creatures(p, script, report)
    assert "Dog" in p["characters"] and "Bird" not in p["characters"]                         # the bird is named once; the dog was already there
    assert [r["name"] for r in report["named_creatures"]] == ["Wolf"] and len(p["characters"]) == 3


def test_the_character_a_sentence_names_first_stays_on_screen_when_another_is_named_later_in_it():
    # "The wolf ate the sheep": the sheep was taking over the wolf's beat (the cloud-planned wolf story lost its wolf this way)
    script = {"sections": [{"narration": "The boy cried. The wolf easily killed and ate the sheep."}]}
    p = {"characters": {"Boy": {"figure": "child"}, "Wolf": {"creature": "x.svg"}, "Sheep": {"creature": "y.svg"}},
         "sections": [{"beats": [beat(1, "Boy"), beat(2, "Wolf")], "props": []}]}
    sr.show_again(p, script, {})
    assert [b["character"] for b in p["sections"][0]["beats"]] == ["Boy", "Wolf"]
    assert sr._put_on_screen(p, {"section": 0, "sentence": 2, "count": 2, "said": "The wolf easily killed and ate the sheep."}, "Sheep") is False


def test_a_character_named_before_the_one_on_screen_still_takes_the_sentence():
    p = {"characters": {"Boy": {}, "Wolf": {"creature": "x.svg"}}, "sections": [{"beats": [beat(1, "Boy"), beat(2, "Boy")], "props": []}]}      # a creature replaces a person
    said = "The real wolf appeared and the boy cried."
    assert sr._put_on_screen(p, {"section": 0, "sentence": 2, "count": 2, "said": said}, "Wolf") is True
    assert [b["character"] for b in p["sections"][0]["beats"]] == ["Boy", "Wolf"]
    assert sr._first_at("Shepherd boy", "A shepherd boy played.") == 2 and sr._first_at("Wolf", "no one here") is None


def test_a_card_whose_symbol_does_not_fit_its_title_shows_the_drawing_of_what_it_names():
    from engine import case_story as cs
    beat = {"sentence": 1, "character": None, "name": "Phone Numbers", "role": "", "mood": "", "emblem": "box", "big": "", "label": ""}
    fits = {"sentence": 2, "character": None, "name": "Treasure Chest", "role": "", "mood": "", "emblem": "box", "big": "", "label": ""}
    plan = {"sections": [{"beats": [beat, fits], "props": []}]}
    assert cs.misfit_cards(plan) == ["phone numbers"]
    assert "phone numbers" in cs.wanted_drawings(plan, {})
    cs.use_drawings_for_misfits(plan, {"phone numbers": "x.svg", "treasure chest": "y.svg"})
    assert beat["emblem"] == "custom:phone numbers" and fits["emblem"] == "box"


def test_a_misfit_card_with_no_drawing_gives_the_screen_back_to_the_speaker():
    from engine import story_review as sr
    speak = {"sentence": 1, "character": "Employee", "name": "Employee", "role": "", "mood": "", "emblem": "", "big": "", "label": ""}
    card = {"sentence": 2, "character": None, "name": "Quiet Night", "role": "", "mood": "", "emblem": "box", "big": "", "label": ""}
    plan = {"characters": {"Employee": {}}, "sections": [{"beats": [speak, card], "props": []}]}
    report = {}
    sr.drop_unrelated_symbols(plan, report)
    assert report["symbols"][0]["name"] == "Quiet Night" and all(b.get("emblem") != "box" for b in plan["sections"][0]["beats"])


def test_a_saved_first_name_is_not_taken_for_a_person_with_that_first_name_and_a_surname():
    from engine import case_story as cs
    assert cs.clearly_named("Jack", "Jack climbed the beanstalk. Jack ran home.")
    assert not cs.clearly_named("Jack", "That night, Jack Dorsey said it was bad.")
    assert cs.clearly_named("Jack", "Jack Dorsey spoke. Then Jack went home.")


def test_a_dropped_card_gives_the_screen_to_the_face_before_it_not_to_one_named_later():
    from engine import story_review as sr
    face = lambda n, s: {"sentence": s, "character": n, "name": n, "role": "", "mood": "", "emblem": "", "big": "", "label": ""}
    card = {"sentence": 1, "character": None, "name": "Quiet Night", "role": "", "mood": "", "emblem": "box", "big": "", "label": ""}
    plan = {"characters": {}, "sections": [{"beats": [face("Elon Musk", 1)]}, {"beats": [card, face("Jack Dorsey", 4)]}]}
    assert sr._nearest_face(plan, 1, 0)["character"] == "Elon Musk"                # the earlier section's face, not Jack who is only named in sentence 4
    plan2 = {"characters": {}, "sections": [{"beats": [card, face("Jack Dorsey", 4)]}]}
    assert sr._nearest_face(plan2, 0, 0)["character"] == "Jack Dorsey"             # nobody before: the one after


def test_a_dropped_card_does_not_bring_back_the_face_the_last_section_ended_on():
    from engine import story_review as sr
    face = lambda n, s: {"sentence": s, "character": n, "name": n, "role": "", "mood": "", "emblem": "", "big": "", "label": ""}
    card = lambda s: {"sentence": s, "character": None, "name": "Quiet Night", "role": "", "mood": "", "emblem": "box", "big": "", "label": ""}
    plan = {"characters": {}, "sections": [{"beats": [face("Elon Musk", 1)]}, {"beats": [card(1), face("Jack Dorsey", 4)]}]}
    sr.drop_unrelated_symbols(plan, {})
    first = plan["sections"][1]["beats"][0]
    assert first["character"] is None and first["emblem"] == "" and first["name"] == "Quiet Night"        # Musk just left the screen
    other = {"characters": {}, "sections": [{"beats": [face("Elon Musk", 1)]}, {"beats": [face("Employee", 1), card(2)]}]}
    sr.drop_unrelated_symbols(other, {})
    assert other["sections"][1]["beats"][1]["character"] == "Employee"                                      # the speaker before it in its section keeps the screen
    far = {"characters": {}, "sections": [{"beats": [face("Employee", 1)]}, {"beats": [face("Elon Musk", 1)]}, {"beats": [card(1)]}]}
    sr.drop_unrelated_symbols(far, {})
    assert far["sections"][2]["beats"][0]["character"] == "Elon Musk" or far["sections"][2]["beats"][0]["character"] is None


def test_places_and_events_are_not_sent_to_the_object_drawer():
    from engine import case_story as cs
    assert cs.is_place("kitchen") and cs.is_place("Grand Ball") and not cs.is_place("glass slipper") and not cs.is_place("")
    plan = {"sections": [{"beats": [], "props": [{"object": "kitchen", "sentence": 1}, {"object": "grand ball", "sentence": 2}, {"object": "pumpkin coach", "sentence": 3}]}]}
    assert cs.wanted_drawings(plan, {}) == ["pumpkin coach"]
