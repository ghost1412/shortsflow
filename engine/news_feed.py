"""News sourcing for the NEWS / NEWS_SERIOUS modes: parse feeds, drop sensitive stories, rank by coverage, avoid repeats.

Pure functions (no network) so they can be tested with saved feed XML.
"""
import email.utils
import html
import json
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

ATOM = {"atom": "http://www.w3.org/2005/Atom"}
STOP = frozenset("a an the of to in on for and or at by with from as is are was were be been it its this that after over "
                 "into new says say said us".split())

# Stories a joke persona must not touch (deaths, violence, disasters, abuse, court cases, medical crises).
SENSITIVE = re.compile(
    r"\b(dead|dies|died|death|deaths|killed|killing|kills|murder\w*|shoot\w*|shot|stabb\w*|massacre|terror\w*|"
    r"attack\w*|bomb\w*|war|invasion|hostage\w*|rape\w*|assault\w*|abuse\w*|suicide|overdose|fatal\w*|crash\w*|"
    r"earthquake|tsunami|hurricane|wildfire|flood\w*|disaster|victims?|funeral|tragedy|tragic|mourn\w*|cancer|"
    r"pandemic|outbreak|missing|kidnap\w*|trial|sentenced|convicted|lawsuit|"
    r"bleed\w*|newborn\w*|infant\w*|babies|vaccin\w*|flu|virus|disease|deficiency|"
    r"trump|biden|putin|election\w*|congress|senate|democrat\w*|republican\w*|sanction\w*|"
    r"russia\w*|ukrain\w*|belarus|gaza|israel\w*|hamas|iran\w*|china|taiwan|military|troops|missile\w*)\b", re.I)


def clean_source(source):
    """A readable credit: 'Gizmodo (https://...)' -> 'Gizmodo'; a Reddit link -> 'r/worldnews (Reddit)'."""
    source = str(source or "").strip()
    m = re.search(r"reddit\.com/r/([A-Za-z0-9_]+)", source)
    if m:
        return f"r/{m.group(1)} (Reddit)"
    source = re.sub(r"\s*\(https?://[^)]*\)", "", source).strip()
    return "" if source.startswith("http") else source


def is_sensitive(text):
    return bool(SENSITIVE.search(text or ""))


# Pages that are not news: lists, quizzes, buying guides, reviews, "updated" evergreen articles.
EVERGREEN = re.compile(
    r"\b(best|top \d+|\d+ best|quiz|test your|updated|how to|guide|review\w*|deals?|sale|coupon\w*|"
    r"vs\.?|explained|things to know|what to know|ranked|ranking|horoscope\w*|giveaway)\b|\(updated\)", re.I)


def is_evergreen(text):
    return bool(EVERGREEN.search(text or ""))


def clean(text):
    """Strip tags/entities and collapse whitespace (feed descriptions are often HTML)."""
    text = html.unescape(text or "")  # feeds ship descriptions HTML-escaped, so unescape before stripping tags
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", text).strip()


def _is_fresh(dt, cutoff):
    return dt is None or dt >= cutoff


def parse_feed(xml_text, feed_url, cutoff):
    """[{headline, source, feed, description, published}] from an RSS 2.0 or Atom document.
    Items whose date cannot be read are kept (and counted as undated) instead of silently treated as fresh."""
    root = ET.fromstring(xml_text)
    out = []
    for entry in root.findall("atom:entry", ATOM):
        title = entry.find("atom:title", ATOM)
        if title is None or not (title.text or "").strip():
            continue
        link = entry.find("atom:link", ATOM)
        updated = entry.find("atom:updated", ATOM)
        dt = None
        if updated is not None and updated.text:
            try:
                dt = datetime.fromisoformat(updated.text.strip().replace("Z", "+00:00"))
            except ValueError:
                dt = None
        if _is_fresh(dt, cutoff):
            summary = entry.find("atom:summary", ATOM)
            if summary is None:
                summary = entry.find("atom:content", ATOM)
            out.append({"headline": clean(title.text), "source": link.get("href", feed_url) if link is not None else feed_url,
                        "feed": feed_url, "description": clean(summary.text) if summary is not None else "",
                        "published": dt.isoformat() if dt else None})
    for item in root.findall(".//item"):
        title = item.find("title")
        if title is None or not (title.text or "").strip():
            continue
        pub = item.find("pubDate")
        dt = None
        if pub is not None and pub.text:
            try:
                dt = email.utils.parsedate_to_datetime(pub.text.strip())
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
            except (TypeError, ValueError):
                dt = None
        if _is_fresh(dt, cutoff):
            src, link = item.find("source"), item.find("link")
            name = src.text if src is not None and src.text else "News"
            desc = item.find("description")
            out.append({"headline": clean(title.text), "source": f"{name} ({link.text if link is not None else feed_url})",
                        "feed": feed_url, "description": clean(desc.text) if desc is not None else "",
                        "published": dt.isoformat() if dt else None, "outlet": name})
    return out


def tokens(headline):
    return {w for w in re.findall(r"[a-z0-9]+", headline.lower()) if w not in STOP and len(w) > 2}


def same_story(a, b, threshold=0.5):
    ta, tb = tokens(a), tokens(b)
    return bool(ta and tb) and len(ta & tb) / min(len(ta), len(tb)) >= threshold


def cluster(headlines):
    """Group items about the same story. Each cluster: the first item plus `coverage` = number of distinct feeds/outlets."""
    groups = []
    for h in headlines:
        for g in groups:
            if same_story(h["headline"], g["items"][0]["headline"]):
                g["items"].append(h)
                break
        else:
            groups.append({"items": [h]})
    for g in groups:
        g["coverage"] = len({i.get("outlet") or i["feed"] for i in g["items"]})
        best = max(g["items"], key=lambda i: len(i.get("description") or ""))
        g["best"] = dict(g["items"][0], description=best.get("description", ""))
    return groups


def history_path():
    return os.path.join(os.path.expanduser("~"), ".cache", "shortsflow", "news_history.json")


def load_history(path=None, keep_days=14, now=None):
    now = now or datetime.now(timezone.utc)
    try:
        with open(path or history_path(), "r", encoding="utf-8") as f:
            items = json.load(f)
    except (OSError, ValueError):
        return []
    cutoff = (now - timedelta(days=keep_days)).isoformat()
    return [i for i in items if isinstance(i, dict) and i.get("at", "") >= cutoff]


def remember(headline, path=None, now=None):
    now = now or datetime.now(timezone.utc)
    p = path or history_path()
    items = load_history(p, now=now) + [{"headline": headline, "at": now.isoformat()}]
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(items[-200:], f)
    except OSError:
        pass


def pick(headlines, history=None, avoid_sensitive=True, rng=None):
    """Best cluster: not posted recently, not sensitive (when asked), widest coverage, then newest. Returns the item
    (with its best description) or None."""
    import random
    rng = rng or random
    seen = [h["headline"] for h in history or []]
    groups = cluster(headlines)
    ok = [g for g in groups
          if not any(same_story(g["best"]["headline"], s) for s in seen)
          and not is_evergreen(g["best"]["headline"])
          and not (avoid_sensitive and is_sensitive(g["best"]["headline"] + " " + g["best"].get("description", "")))]
    if not ok:
        return None
    top = max(g["coverage"] for g in ok)
    best = [g for g in ok if g["coverage"] == top]
    return rng.choice(best)["best"]


def ungrounded_numbers(story, source_text):
    """Numbers in the retelling that appear nowhere in the headline/description it was written from."""
    have = set(re.findall(r"\d[\d,.]*", source_text or ""))
    have = {n.strip(",.") for n in have}
    return [n for n in (x.strip(",.") for x in re.findall(r"\d[\d,.]*", story or "")) if n and n not in have]


# Publisher feeds with direct article links (Google News links are redirects a reader cannot open). Used by `--case news=CATEGORY`.
DIRECT_FEEDS = {
    "world": ["https://feeds.bbci.co.uk/news/world/rss.xml", "https://feeds.npr.org/1004/rss.xml"],
    "tech": ["https://feeds.bbci.co.uk/news/technology/rss.xml", "https://techcrunch.com/feed/", "https://feeds.npr.org/1019/rss.xml"],
    "science": ["https://feeds.bbci.co.uk/news/science_and_environment/rss.xml", "https://feeds.npr.org/1007/rss.xml"],
}


def article_link(item):
    """The https link of a feed item ('News (https://...)' or a bare link) without its tracking query, or '' for a video or live page."""
    m = re.search(r"https?://[^\s)]+", str(item.get("source") or ""))
    if not m:
        return ""
    url = m.group(0).split("?")[0]
    return "" if re.search(r"/(videos?|live|av)/", url) else url


OUTLETS = {"bbc.co.uk": "BBC News", "bbc.com": "BBC News", "npr.org": "NPR", "techcrunch.com": "TechCrunch"}


def outlet_name(url):
    """A readable outlet name for an article link ('https://www.bbc.co.uk/news/...' -> 'BBC News'); the site name when it is not a known one."""
    host = re.sub(r"^https?://(www\.)?", "", str(url or "")).split("/")[0].lower()
    return OUTLETS.get(host) or host


def show_date(published):
    """'1 Dec 2026' for an ISO date or datetime ('2026-12-01T07:20:00+00:00'); today's date when it cannot be read."""
    try:
        d = datetime.fromisoformat(str(published).replace("Z", "+00:00"))
    except ValueError:
        d = datetime.now(timezone.utc)
    return f"{d.day} {d:%b %Y}"


def story_with_links(headlines, history=None, max_links=3):
    """(headline, [article links], published) of the best fresh, not sensitive story, with up to `max_links` links from different outlets that cover it, or None."""
    host_of = lambda url: re.sub(r"^https?://(www\.)?", "", url).split("/")[0]
    # a video or live page has no article to read: it is not a candidate; the outlet is the site, so coverage counts different sites
    headlines = [dict(h, outlet=host_of(article_link(h))) for h in headlines if article_link(h)]
    best = pick(headlines, history=history, avoid_sensitive=True)
    if best is None:
        return None
    links, hosts = [], set()
    for item in [best] + [h for h in headlines if h is not best and same_story(h["headline"], best["headline"])]:
        url = article_link(item)
        host = host_of(url)
        if url and host not in hosts:
            links.append(url)
            hosts.add(host)
    return (best["headline"], links[:max_links], best.get("published")) if links else None


def fetch_story(category, get=None, history=None, now=None):
    """(headline, links, published) for a news category from the publisher feeds (the last 2 days, then the last week), or None. `get(url)` returns the feed text."""
    if get is None:
        import requests

        def get(url):
            r = requests.get(url, timeout=10, headers={"User-Agent": "ShortsFlow/1.0 (News Aggregator)"})
            return r.text if r.status_code == 200 else ""
    now = now or datetime.now(timezone.utc)
    texts = []
    for url in DIRECT_FEEDS.get(category, []):
        try:
            text = get(url)
        except Exception:
            continue
        if text:
            texts.append((url, text))
    for hours in (48, 24 * 7):
        headlines = []
        for url, text in texts:
            try:
                headlines += parse_feed(text, url, now - timedelta(hours=hours))
            except ET.ParseError:
                pass
        found = story_with_links(headlines, history if history is not None else load_history())
        if found:
            return found
    return None
