import pytest
import json
import random
from datetime import datetime, timedelta, timezone

from engine import news_feed as nf

NOW = datetime(2026, 11, 2, 12, 0, tzinfo=timezone.utc)
CUTOFF = NOW - timedelta(hours=48)

RSS = """<rss><channel>
<item><title>Cat elected mayor of small town in Alaska</title><link>http://a/1</link><source>AP</source>
 <pubDate>Mon, 02 Nov 2026 09:00:00 GMT</pubDate><description>&lt;p&gt;The cat won 3 of 5 votes.&lt;/p&gt;</description></item>
<item><title>Old story about a cat mayor</title><link>http://a/2</link><source>AP</source>
 <pubDate>Mon, 26 Oct 2026 09:00:00 GMT</pubDate></item>
<item><title>Undated oddity</title><link>http://a/3</link></item>
</channel></rss>"""
ATOM = """<feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Alaska town elects cat as mayor</title><link href="http://r/1"/><updated>2026-11-02T10:00:00+00:00</updated>
 <summary>cat mayor</summary></entry>
<entry><title>Fatal crash kills three</title><link href="http://r/2"/><updated>2026-11-02T10:30:00Z</updated></entry>
</feed>"""


def test_parse_rss_drops_stale_keeps_undated_and_cleans_html():
    items = nf.parse_feed(RSS, "rss", CUTOFF)
    assert [i["headline"] for i in items] == ["Cat elected mayor of small town in Alaska", "Undated oddity"]
    assert items[0]["description"] == "The cat won 3 of 5 votes."
    assert items[0]["outlet"] == "AP" and items[1]["published"] is None


def test_parse_atom():
    items = nf.parse_feed(ATOM, "atom", CUTOFF)
    assert len(items) == 2 and items[0]["source"] == "http://r/1"


def test_sensitive_detection():
    assert nf.is_sensitive("Fatal crash kills three")
    assert nf.is_sensitive("Man sentenced after trial")
    assert not nf.is_sensitive("Cat elected mayor of small town")
    assert not nf.is_sensitive("Warship museum opens")  # 'war' must match whole words only


def test_same_story_and_cluster_coverage():
    items = nf.parse_feed(RSS, "rss", CUTOFF) + nf.parse_feed(ATOM, "atom", CUTOFF)
    groups = nf.cluster(items)
    cat = [g for g in groups if "cat" in g["best"]["headline"].lower()][0]
    assert cat["coverage"] == 2 and len(cat["items"]) == 2
    assert cat["best"]["description"] == "The cat won 3 of 5 votes."  # richest description wins


def test_pick_prefers_coverage_skips_sensitive_and_history():
    items = nf.parse_feed(RSS, "rss", CUTOFF) + nf.parse_feed(ATOM, "atom", CUTOFF)
    assert "cat" in nf.pick(items, rng=random.Random(1))["headline"].lower()  # most covered
    only_bad = [i for i in items if "crash" in i["headline"].lower()]
    assert nf.pick(only_bad, avoid_sensitive=True) is None
    assert nf.pick(only_bad, avoid_sensitive=False)["headline"].startswith("Fatal")
    posted = [{"headline": "Alaska town elects a cat as mayor"}]
    left = nf.pick(items, history=posted, avoid_sensitive=True, rng=random.Random(1))
    assert left is None or "cat" not in left["headline"].lower()


def test_history_roundtrip_and_expiry(tmp_path):
    p = str(tmp_path / "h.json")
    nf.remember("Old news", path=p, now=NOW - timedelta(days=30))
    nf.remember("Fresh news", path=p, now=NOW)
    assert [h["headline"] for h in nf.load_history(p, now=NOW)] == ["Fresh news"]
    assert nf.load_history(str(tmp_path / "missing.json")) == []


def test_ungrounded_numbers():
    src = "The cat won 3 of 5 votes in 2026."
    assert nf.ungrounded_numbers("The cat won 3 votes.", src) == []
    assert nf.ungrounded_numbers("The cat won 300 votes, 12 percent more.", src) == ["300", "12"]


def test_generate_funny_news_end_to_end_offline(monkeypatch, tmp_path):
    import engine.script_gen as sg

    class Resp:
        status_code = 200
        text = RSS.replace("Mon, 02 Nov 2026", datetime.now(timezone.utc).strftime("%a, %d %b %Y")).replace("Mon, 26 Oct 2026", "Mon, 01 Jan 2024")

    monkeypatch.setattr(sg.requests, "get", lambda *a, **k: Resp())
    monkeypatch.setattr(nf, "history_path", lambda: str(tmp_path / "hist.json"))
    monkeypatch.setattr(random, "choice", lambda seq: seq[0])  # tie between equally covered stories -> first one
    answers = iter([
        json.dumps({"title": "x", "hook": "h", "story": "The cat won 300 votes in a landslide that stunned the whole town today.", "search_term": "cat"}),
        json.dumps({"title": "x", "hook": "h", "story": "The cat won 3 of 5 votes in a landslide that stunned the whole town today.", "search_term": "cat"}),
    ])
    prompts = []
    monkeypatch.setattr(sg, "get_llm_response", lambda prompt, **k: (prompts.append(prompt), next(answers))[1])
    out = sg.generate_funny_news("world", tone="serious")
    assert "3 of 5" in out["story"] and out["original_headline"].startswith("Cat elected")
    assert len(prompts) == 2 and "SOURCE SUMMARY" in prompts[0] and "3 of 5 votes" in prompts[0]
    assert nf.load_history(str(tmp_path / "hist.json"))[0]["headline"].startswith("Cat elected")


def test_no_fresh_headline_raises_instead_of_a_placeholder(monkeypatch, tmp_path):
    from engine import script_gen

    class Empty:
        status_code = 200
        text = "<rss><channel></channel></rss>"

    monkeypatch.setattr(script_gen.requests, "get", lambda *a, **k: Empty())
    monkeypatch.setattr(nf, "history_path", lambda: str(tmp_path / "h.json"))
    with pytest.raises(script_gen.NoFreshNews):
        script_gen.generate_funny_news("tech", tone="funny")


def test_clean_source_and_wider_sensitive_list():
    assert nf.clean_source("Gizmodo (https://news.google.com/rss/articles/abc?oc=5)") == "Gizmodo"
    assert nf.clean_source("https://www.reddit.com/r/worldnews/comments/xyz/title/") == "r/worldnews (Reddit)"
    assert nf.clean_source("https://example.com/feed") == "" and nf.clean_source("BBC News") == "BBC News"
    for text in ("More parents decline vitamin K shots for newborns", "Crypto industry braces for Trump ties",
                 "Boeing cleared to sell jets to Belarus", "Flu strain spreads early"):
        assert nf.is_sensitive(text), text
    assert not nf.is_sensitive("Scientists discover a baby whale off Canada")


def test_evergreen_pages_are_not_news():
    for text in ("The Best New Gadgets and Hi-Fi Releases of 2026 (Updated)", "Test your pop culture: From Hollywood to the Heartland",
                 "10 best phones to buy now", "iPhone vs Pixel: which is better"):
        assert nf.is_evergreen(text), text
    assert not nf.is_evergreen("Scientists discover an unknown baby whale off Canada")


def _rss(items):
    body = "".join(f"<item><title>{t}</title><link>{l}</link><pubDate>{d}</pubDate><description>{t} in detail.</description></item>" for t, l, d in items)
    return f'<?xml version="1.0"?><rss version="2.0"><channel>{body}</channel></rss>'


def test_fetch_story_returns_the_headline_with_article_links_and_skips_video_pages():
    from datetime import datetime, timezone
    from email.utils import format_datetime
    from engine import news_feed as nf
    now = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
    stamp = format_datetime(now)
    feeds = {nf.DIRECT_FEEDS["tech"][0]: _rss([("Chipmaker unveils faster battery chip", "https://www.bbc.co.uk/news/articles/abc?at_medium=RSS", stamp),
                                               ("Watch the chip demo", "https://www.bbc.co.uk/news/videos/xyz", stamp)]),
             nf.DIRECT_FEEDS["tech"][1]: _rss([("Chipmaker unveils faster battery chip", "https://techcrunch.com/2026/12/01/chip/", stamp)])}
    headline, links, published = nf.fetch_story("tech", get=lambda url: feeds.get(url, ""), history=[], now=now)
    assert headline == "Chipmaker unveils faster battery chip"
    assert links == ["https://www.bbc.co.uk/news/articles/abc", "https://techcrunch.com/2026/12/01/chip/"]
    assert published.startswith("2026-12-01") and nf.show_date(published) == "1 Dec 2026"
    assert nf.outlet_name(links[0]) == "BBC News" and nf.outlet_name(links[1]) == "TechCrunch" and nf.outlet_name("https://example.org/a") == "example.org"


def test_fetch_story_skips_sensitive_and_used_stories_and_says_none():
    from datetime import datetime, timezone
    from email.utils import format_datetime
    from engine import news_feed as nf
    now = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
    feed = _rss([("Missile strike kills dozens", "https://www.bbc.co.uk/news/articles/a", format_datetime(now))])
    assert nf.fetch_story("world", get=lambda url: feed, history=[], now=now) is None
    ok = _rss([("Telescope spots a distant galaxy", "https://www.bbc.co.uk/news/articles/b", format_datetime(now))])
    assert nf.fetch_story("science", get=lambda url: ok, history=[{"headline": "Telescope spots a distant galaxy"}], now=now) is None


def test_news_key_picks_the_news_look_unless_the_user_chose_one():
    from types import SimpleNamespace
    from engine.modes import case
    assert case._given(SimpleNamespace(case=["news=tech", "theme=dark", "length"], case_file=None)) == {"news", "theme", "length"}
    given = case._given(SimpleNamespace(case=["news=tech", "theme=dark"], case_file=None))
    opts = {"news": "tech", "theme": "dark", "template": "case", "transition": "number", "avatar": "off"}
    opts.update({k: v for k, v in case.NEWS_LOOK.items() if k not in given})
    assert opts["theme"] == "dark" and opts["template"] == "news" and opts["avatar"] == "maya"
