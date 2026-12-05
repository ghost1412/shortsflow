"""Pick a fresh explainer topic for the daily workflow: the LLM suggests "how / why" science and technology questions, each with its
English Wikipedia article; the first one whose article is real, long enough, not sensitive and not used before wins.

    python scripts/pick_topic.py            prints "topic | link", or nothing when no suggestion is good enough
    python scripts/pick_topic.py --add "topic | link"     records a topic as used (after it was posted)
"""
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

USED = os.path.join("topics", "used.txt")
PROMPT = """Suggest 8 topics for a short explainer video. Each is a "how does X work" or "why does X happen" question about science, nature,
mathematics or technology, with the exact title of the English Wikipedia article that answers it. No people, politics, war, religion,
crime, disease outbreaks, medical advice, weapons or drugs. Avoid these articles, already used: {used}.
Reply with a JSON list only: [{{"question": "How ...", "article": "Exact article title"}}]"""


def used_articles(path=USED):
    """Article titles (lower case) already used, from "topic | link" lines."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return set()
    return {article_of(line.split("|", 1)[1]) for line in lines if "|" in line}


_SMALL = {"how", "why", "does", "do", "is", "are", "the", "a", "an", "of", "in", "on", "to", "and", "it", "its", "work", "works", "happen", "form", "during"}


def words(question):
    """The words that say what a question is about (plural "s" dropped)."""
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", question.lower()) if w not in _SMALL}


def used_questions(path=USED):
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    return [line.split("|", 1)[0].strip() for line in lines if "|" in line]


def asked_before(question, earlier):
    """True when an earlier question is about the same thing, whatever article answers it."""
    new = words(question)
    return any(new and len(new & words(old)) / len(new | words(old)) >= 0.5 for old in earlier)


def article_of(link):
    return urllib.parse.unquote(link.strip().rsplit("/wiki/", 1)[-1]).replace("_", " ").lower()


def parse_suggestions(text):
    match = re.search(r"\[.*\]", text or "", re.S)
    try:
        items = json.loads(match.group(0)) if match else []
    except ValueError:
        return []
    return [(str(i.get("question", "")).strip(), str(i.get("article", "")).strip()) for i in items if isinstance(i, dict)]


def summary(article, get=None):
    """The Wikipedia summary of an article, or None."""
    if get is None:
        import requests
        get = requests.get
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(article.replace(" ", "_"), safe="")
    try:
        r = get(url, headers={"User-Agent": "shortsflow-topic-check"}, timeout=20)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def choose(suggestions, used, lookup=summary, asked=()):
    """The first good (question, link), or None."""
    from engine.news_feed import is_sensitive
    for question, article in suggestions:
        if not question or not article or "|" in question or len(question) > 90:
            continue
        if asked_before(question, asked):
            print(f"[topic] no: {question} (asked before)", file=sys.stderr)
            continue
        page = lookup(article)
        # a real article (not a disambiguation page or a person's stub) with enough text to write from
        if not page or page.get("type") != "standard" or len(page.get("extract", "")) < 300:
            print(f"[topic] no: {article} (missing, not an article, or too short)", file=sys.stderr)
            continue
        link = (page.get("content_urls", {}).get("desktop", {}) or {}).get("page", "")
        if not link or article_of(link) in used or is_sensitive(question + " " + page.get("extract", "")):
            print(f"[topic] no: {article} (used before, or a sensitive subject)", file=sys.stderr)
            continue
        return question, link
    return None


def listed(used, path=os.path.join("topics", "case_weekly.txt")):
    """The first unused (question, link) of the hand-written list: the fallback when the LLM gives nothing usable."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    for line in lines:
        if "|" in line:
            question, link = (part.strip() for part in line.split("|", 1))
            if article_of(link) not in used:
                return question, link
    return None


def from_llm(used, tries=3, ask=None, lookup=summary, asked=()):
    if ask is None:
        from engine.script_gen import get_llm_response as ask
    for n in range(tries):
        try:
            text = ask(PROMPT.format(used=", ".join(sorted(used)) or "none"), system_prompt="You reply with raw JSON only.", temperature=0.9)
        except Exception as e:
            print(f"[topic] attempt {n + 1}: the model did not answer: {e}")
            continue
        text = text if isinstance(text, str) else json.dumps(text)
        suggestions = parse_suggestions(text)
        if not suggestions:
            print(f"[topic] attempt {n + 1}: no suggestions in the reply: {str(text)[:200]!r}")
        picked = choose(suggestions, used, lookup, asked)
        if picked:
            return picked
    return None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--add"]:
        with open(USED, "a", encoding="utf-8") as f:
            f.write(argv[1].strip() + "\n")
        return 0
    import contextlib
    used = used_articles()
    with contextlib.redirect_stdout(sys.stderr):      # the LLM helper logs to stdout; stdout is only the picked line
        picked = from_llm(used, asked=used_questions())
        if not picked:
            picked = listed(used)
            print("[topic] falling back to topics/case_weekly.txt" if picked else "[topic] the hand-written list is used up too")
    if picked:
        print(f"{picked[0]} | {picked[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
