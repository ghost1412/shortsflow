"""What a small model gets wrong in a plan and the names settle: an imp-like man is an imp, and only a royal wears a crown."""
from engine import story_review as sr


def test_the_noun_before_man_and_like_decides_what_to_draw():
    assert sr._read_from_name("imp-like man", "", []) == ("human", ["horns", "fangs"])
    assert sr._read_from_name("little imp-like man", "", []) == ("human", ["horns", "fangs"])
    assert sr._read_from_name("Ogre", "", []) == ("human", ["fangs"])
    assert sr._read_from_name("Ogre's wife", "", []) == ("", [])                  # "wife" decides: a woman
    assert sr._read_from_name("old man", "", []) == ("", [])                       # nothing to read from the name
    assert sr._read_from_name("golden hen", "", []) == ("bird", [])


def test_a_crown_stays_only_on_a_royal_name():
    plan = {"characters": {"Miller": {"headgear": "crown"}, "King": {"headgear": "crown"}, "The Queen Mother": {"headgear": "crown"}, "Girl": {"headgear": "none"}}}
    report = {}
    sr.crowns_only_on_royals(plan, report)
    assert plan["characters"]["Miller"]["headgear"] == "none" and report["crowns"] == ["Miller"]
    assert plan["characters"]["King"]["headgear"] == "crown" and plan["characters"]["The Queen Mother"]["headgear"] == "crown"
