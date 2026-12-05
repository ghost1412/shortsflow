import importlib.util
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_topic_choice_skips_used_missing_and_thin_articles():
    pick = _load("pick_topic")
    pages = {"Tide": "Tide", "Rainbow": "Rainbow", "Soap": "Soap"}

    def lookup(article):
        if article not in pages:
            return None
        return {"type": "standard", "extract": "water " * (10 if article == "Soap" else 100),
                "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/" + article}}}

    suggestions = pick.parse_suggestions('x [{"question": "How X", "article": "Nothing"}, {"question": "How soap works", "article": "Soap"},'
                                         ' {"question": "How tides work", "article": "Tide"}, {"question": "How rainbows form", "article": "Rainbow"}]')
    assert pick.choose(suggestions, {"tide"}, lookup) == ("How rainbows form", "https://en.wikipedia.org/wiki/Rainbow")
    assert pick.choose(suggestions, {"tide", "rainbow"}, lookup) is None


def test_post_sends_the_title_sources_and_privacy(tmp_path):
    post = _load("post_case_run")
    (tmp_path / "case_9x16.mp4").write_bytes(b"x")
    (tmp_path / "script.json").write_text(json.dumps({"title": "Tides", "hook": "Why?", "sources": [{"ref": "https://en.wikipedia.org/wiki/Tide"}]}),
                                          encoding="utf-8")
    sent = {}

    class Fake:
        def authenticate(self):
            return True

        def upload_video(self, path, title, description, tags, privacy):
            sent.update(title=title, description=description, privacy=privacy)
            return "abc"

    assert post.main([str(tmp_path), "--privacy", "public"], uploader=Fake()) == 0
    assert sent["title"] == "Tides" and sent["privacy"] == "public"
    assert "wikipedia.org/wiki/Tide" in sent["description"] and "CC BY-SA" in sent["description"] and "AI" in sent["description"]


def test_only_a_passed_check_posts_in_the_workflow():
    text = open(os.path.join(ROOT, ".github", "workflows", "weekly_case.yml"), encoding="utf-8").read()
    assert text.index("check_case_run.py") < text.index("post_case_run.py") < text.index("pick_topic.py --add")


def test_topic_falls_back_to_the_list_when_the_model_gives_nothing(tmp_path):
    pick = _load("pick_topic")
    answers = iter(["no json here", RuntimeError("quota"), "[]"])

    def ask(prompt, **kw):
        item = next(answers)
        if isinstance(item, Exception):
            raise item
        return item

    assert pick.from_llm(set(), ask=ask) is None
    listing = tmp_path / "list.txt"
    listing.write_text("A | https://en.wikipedia.org/wiki/Tide\nB | https://en.wikipedia.org/wiki/Soap\n", encoding="utf-8")
    assert pick.listed({"tide"}, str(listing)) == ("B", "https://en.wikipedia.org/wiki/Soap")
    assert pick.listed({"tide", "soap"}, str(listing)) is None


def test_the_same_question_is_not_asked_again_under_another_article():
    pick = _load("pick_topic")
    earlier = ["Why does the sky appear blue during the day?"]
    assert pick.asked_before("Why is the sky blue?", earlier)
    assert not pick.asked_before("Why is the sunset red?", earlier)
    assert not pick.asked_before("How do tides work?", earlier)
