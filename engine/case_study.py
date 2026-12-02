"""Case explainer, first half: a template of sections, the sources it may use, and a script written from those sources only.

A topic (an event, a failure, a product, a scam, a historic moment, anything that can be explained in sections) goes in with 1-3 source links or pasted notes. The template says
which questions the video answers, in order. The script writer fills one section per question from the sources and nothing else:
a number or a name that no source contains is cut out of the narration, and with no sources at all the script is marked unverified.
Pure functions; the model and the web fetch are passed in, so everything here runs (and is tested) offline.
"""
import json
import os
import re

MAX_COUNTERS = 4         # counter cards that fit a portrait frame above the caption
MAX_CHECKLIST = 3        # checklist rows that fit above the caption bar
SCENES = ("timeline", "flow", "counters", "checklist", "terminal", "quote", "equation", "compare", "chart", "animation", "diagram", "illustration", "story")
# the layouts the model may choose from by itself (terminal and formula only when a template asks for them: they suit few topics)
AUTO_LAYOUTS = ("timeline", "flow", "counters", "checklist", "quote", "compare", "chart", "diagram", "illustration")
MAX_ILLUSTRATION = 4     # things in an explaining picture that stay clear of each other
MAX_NAME_WORDS = 4       # a label of the picture scene names one thing: longer ones are sentences
LAYOUT_HELP = {
    "timeline": "events in order of time; labels are short dated events",
    "flow": "the steps of one mechanism, each leading to the next; labels are the steps (terms, parts or demands that do not lead to each other are not a flow)",
    "diagram": "how things connect or happen when a plain row of steps is not enough: a process with branches, who talks to whom, states over time, how ideas relate; write Mermaid source in the section's \"diagram\" field (the on_screen labels are then only a fallback). Not for a list of parts, "
               "materials, chemicals or names: that is a picture (illustration), because a diagram would cut the names into pieces",
    "illustration": "a drawn picture that explains the idea as a small scene (a story, a cause and its effect, who did what to whom, how something looks from the inside); "
                    "labels are two to four SHORT NAMES of things that appear in that scene (like 'Attacker', 'Mail server', 'Stolen data'): each becomes a numbered "
                    "marker on the picture. Use it for the human or physical story of a section, and for what a material, a device or a place is made of or how its parts "
                    "are arranged; not for numbers or step lists",
    "counters": "two to four big numbers; labels are 'number and what it counts', like '300,000 computers'",
    "checklist": "actions (short imperative lines) or conclusions (short plain statements: an idea, a fact or a result is stated, never turned into a command like 'Note the date')",
    "compare": "two things side by side (before and after, A and B); each label is 'left | right', the FIRST label holds the two headings (what is compared, by name; 'Before | After' only for a real change over time), and every row says the same kind of thing about the left and the right one",
    "chart": "three to five quantities of the same kind compared by bar length; each label is 'Name: number' with the number exactly as the sources give it",
    "quote": "one key line that sums the section up; the first label is the line",
}

NEWS_VOICE = ("NEWS VOICE: this is a short news bulletin read by a presenter. Lead with the key fact in the first sentence. Name the outlet that reported it, taken from the source link "
              "(\"the BBC reports ...\", \"according to NPR\"), at least once, and name who said or did each thing. Past tense for what happened, present tense for what is true now. "
              "Short sentences of 8 to 16 words, one fact each. Never speak to the viewer: no \"you\", no advice, no invitation to join or visit, no questions. No opinion and no hype, "
              "and no cause or motive the sources do not state. An accusation or claim is reported as one (\"says\", \"alleges\", \"denies\"), and so is every on-screen label: never write an allegation as a fact (not \"Protects corrupt interests\" but \"Alleges corrupt interests\"). The hook is a headline: 12 words or fewer, a statement, not a question. "
              "FOOTAGE searches show the real subject of the story, the place, the object or the equipment it names (\"chemistry lab glassware\", \"wildflower meadow\"), never people, couples, selfies, calendars or offices.")


NEWS_BAD_FOOTAGE = re.compile(r"\b(couple|selfie|smiling|smile|man|men|woman|women|people|person|girl|boy|friends|family|team|group|crowd|calendar|kitchen|office|laptop|meeting)\b", re.I)


def news_footage(phrases, headline):
    """Stock-footage searches for a news video: the ones that show generic people or a stock scene are dropped (they matched nothing in the story); with none left,
    the headline's own words ("AI chemistry discovery") are searched, so the picture is at least about the subject."""
    kept = [p for p in phrases if not NEWS_BAD_FOOTAGE.search(p)]
    if kept:
        return kept[:4]
    words = [w for w in re.findall(r"[A-Za-z]+", str(headline or "")) if len(w) > 3 and w.lower() not in COMMON_WORDS]
    return [" ".join(words[:3])] if words else []


PRESETS = {
    # one section that is a single continuous Manim animation over the whole narration (`--mode ANIMATE`)
    "animation": [
        {"id": "story", "title": "The idea, animated", "scene": "animation", "sentences": "10-14",
         "question": "Explain the idea as one continuous visual story, from the first step to the conclusion, building it up piece by piece; each sentence matches one thing that appears on screen."},
    ],
    "case": [
        {"id": "what", "title": "What happened", "question": "What happened, when, to whom, in plain words?", "scene": "timeline"},
        {"id": "how", "title": "How it happened", "question": "How did it work, step by step, explained simply for a non-expert?", "scene": "diagram"},
        {"id": "impact", "title": "The impact", "question": "What was the damage: people, money, data, time?", "scene": "counters"},
        {"id": "prevent", "title": "What could change", "question": "What could have gone differently, or what should happen next?", "scene": "checklist"},
    ],
    "postmortem": [
        {"id": "what", "title": "What broke", "question": "What failed and what did people see?", "scene": "timeline"},
        {"id": "why", "title": "Why it broke", "question": "What was the root cause, step by step?", "scene": "diagram"},
        {"id": "impact", "title": "The cost", "question": "Who was affected, for how long, and what did it cost?", "scene": "counters"},
        {"id": "fix", "title": "What changed", "question": "What was fixed, and what should others do?", "scene": "checklist"},
    ],
    # a story told as drawn scenes: who is named is who is on screen (the story look, engine/case_story.py); no on-screen labels, the narration carries it
    "story": [
        {"id": "opening", "title": "How it began", "scene": "story", "sentences": "2-3",
         "question": "Where does the story begin? Open with the main person and the problem or wish that sets everything moving. Nothing that happens later."},
        {"id": "trouble", "title": "The trouble", "scene": "story", "sentences": "3-4",
         "question": "What happens first, and what goes wrong? A new person comes in only when they do something."},
        {"id": "turn", "title": "What happened next", "scene": "story", "sentences": "4-5",
         "question": "What happens next, step by step, in the order it happens? Name who acts or speaks in each sentence."},
        {"id": "climax", "title": "The turning point", "scene": "story", "sentences": "3-4",
         "question": "What is the most dangerous, clever or surprising moment, and what does the person do? Do not tell the ending yet."},
        {"id": "end", "title": "How it ended", "scene": "story", "sentences": "2-3",
         "question": "How does it end? Only what has not been told yet."},
    ],
    "history": [
        {"id": "context", "title": "The situation", "question": "What was the situation before it began?", "scene": "timeline"},
        {"id": "events", "title": "What happened", "question": "What happened, in order?", "scene": "flow"},
        {"id": "result", "title": "The result", "question": "What changed afterwards?", "scene": "counters"},
        {"id": "lesson", "title": "What we learn", "question": "What is the lesson?", "scene": "quote"},
    ],
    "explainer": [
        {"id": "what", "title": "What it is", "question": "What is it, in one clear idea?", "scene": "illustration"},
        {"id": "how", "title": "How it works", "question": "How does it work, step by step?", "scene": "diagram"},
        {"id": "why", "title": "Why it matters", "question": "Why does it matter, with real numbers if the sources have them? If they hold no numbers, say what it changes or makes possible, and for whom: the "
                    "consequences in plain words.", "scene": "counters"},
        {"id": "do", "title": "What to remember", "question": "What should the viewer remember, or do about it? For a discovery or a natural phenomenon: the one or two ideas "
                    "worth keeping, not advice. The same for an event, a law or an idea. No new trivia here.", "scene": "checklist"},
    ],
    # a recipe page: the dish, the steps in order, the quantities / temperatures / times, the tips
    # a news story: sharp, attributed, balanced (every claim belongs to the person who made it; the video takes no side)
    "news": [
        {"id": "headline", "title": "The headline", "question": "What is the single biggest thing that happened? Write it like a sharp news explainer: short punchy sentences, active verbs, the stakes first, "
                                                                "and who said or did it named. No hype the source does not back.", "scene": "quote", "sentences": "2-3"},
        {"id": "happened", "title": "What happened", "question": "What happened, in order, with who said or did each thing (name them, quote only what the source quotes)?", "scene": "timeline", "sentences": "3-4"},
        {"id": "why", "title": "Why it matters", "question": "Why does it matter, with the real numbers, amounts or dates the source gives? Attribute every claim to the person or group that made it, "
                                                              "and do not take a side.", "scene": "counters", "sentences": "2-3"},
        {"id": "next", "title": "What's next", "question": "What is still unresolved or due to happen next, according to the source? Only what the source says; no advice to the viewer.", "scene": "checklist", "sentences": "2"},
    ],
    "recipe": [
        {"id": "what", "title": "The dish", "question": "What is this dish, where is it from, and what does it taste like?", "scene": "quote"},
        {"id": "make", "title": "How to make it", "question": "What are the steps in order, with the real quantities, temperatures and times from the source?", "scene": "flow"},
        {"id": "numbers", "title": "The numbers", "question": "Which quantities, temperatures and times matter most (grams, degrees, minutes)? Use only figures the source gives, each with its unit.", "scene": "counters"},
        {"id": "tips", "title": "Tips for success", "question": "What should the cook do or avoid so it turns out well?", "scene": "checklist"},
    ],
}


def load_template(spec="case"):
    """Sections of a template: a preset name, or the path of a JSON file holding a list of {id, title, question, scene?}.
    Raises ValueError for an unknown name or a file that is not a usable template."""
    if spec in PRESETS:
        return [dict(s) for s in PRESETS[spec]]
    if spec and os.path.isfile(str(spec)):
        try:
            with open(spec, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            raise ValueError(f"The template file could not be read: {e}")
        rows = data.get("sections") if isinstance(data, dict) else data
        out, seen = [], set()
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict) or not row.get("id") or not row.get("question"):
                raise ValueError("Every template section needs an id and a question.")
            sid = str(row["id"])
            if sid in seen:
                raise ValueError(f"Template section id '{sid}' is used twice.")
            seen.add(sid)
            scene = row.get("scene") if row.get("scene") in SCENES else "quote"
            entry = {"id": sid, "title": str(row.get("title") or sid), "question": str(row["question"]), "scene": scene}
            if re.fullmatch(r"\d{1,2}(-\d{1,2})?", str(row.get("sentences") or "")):
                entry["sentences"] = str(row["sentences"])
            out.append(entry)
        if not out:
            raise ValueError("The template has no sections.")
        return out
    raise ValueError(f"Unknown template '{spec}'. Presets: {', '.join(PRESETS)}; or give the path of a JSON file.")


MAX_SOURCE_CHARS = 14000
MAX_SOURCES = 3


def _paragraphs(html):
    """The running text of a page: the content of its <p> elements when there are enough of them (menus, footers and cookie notices
    are not paragraphs), else None."""
    found = re.findall(r"(?is)<p(?:\s[^>]*)?>(.*?)</p>", html)
    text = " ".join(" ".join(re.sub(r"(?s)<[^>]+>", " ", p).split()) for p in found)
    return text if len(found) >= 3 and len(text) > 400 else None


_DROP_BLOCKS = r"script|style|noscript|svg|head|nav|header|footer|aside|form|select|button|dialog"
_BLOCK_TAGS = re.compile(r"(?i)</?(?:p|div|li|ul|ol|tr|td|th|h[1-6]|section|article|main|br|table|dd|dt|blockquote|pre)\b[^>]*>")


def _readable(html):
    """The running text of a page as sentences-and-bullets, menus left out: every block (paragraph, list item, heading, table cell) is one line, and a
    line that is too short to be a statement, or is mostly numbers (a menu, a list of version numbers, a language picker), is dropped. Returns ''
    when nothing is left."""
    import html as htmllib
    body = re.sub(r"(?is)<(" + _DROP_BLOCKS + r")\b.*?</\1>", " ", html)
    text = htmllib.unescape(re.sub(r"(?s)<[^>]+>", " ", _BLOCK_TAGS.sub("\n", body)))
    kept = []
    for line in text.split("\n"):
        words = line.split()
        if len(words) < 4:
            continue
        if sum(1 for w in words if any(c.isdigit() for c in w)) / len(words) > 0.6:
            continue
        kept.append(" ".join(words))
    return " ".join(x if x[-1] in ".!?:;" else x + " ." for x in kept)


def _plain(html):
    readable = _readable(html)
    if len(readable) >= 400:                       # a page with real content: that content, without its menus and footers
        return readable
    paragraphs = _paragraphs(html)
    if paragraphs:
        html = paragraphs
    html = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    for a, b in (("&nbsp;", " "), ("&amp;", "&"), ("&quot;", '"'), ("&#39;", "'"), ("&lt;", "<"), ("&gt;", ">")):
        text = text.replace(a, b)
    return " ".join(text.split())


# headings that hold the telling itself come before headings that only sum a thing up (a "Synopsis" often opens with the setting and the cast)
_STORY_HEADINGS = (re.compile(r"^(plot|plot summary|story|storyline|the story|narrative|legend|the legend)\b", re.I),
                   re.compile(r"^(synopsis|summary|mythology|myth|in mythology)\b", re.I))
_HEADING = re.compile(r"(?is)<h([2-4])\b[^>]*>(.*?)</h\1>")
LEAD_CHARS = 2500


def _story_section(html):
    """The HTML of the page's telling: what stands under its "Plot" or "Story" heading, else under "Synopsis" and the like (with the sub-headings); "" when it has
    neither. A part too short to be a telling is passed over; of several, the longest wins."""
    heads = list(_HEADING.finditer(html))
    for kind in _STORY_HEADINGS:
        best = ""
        for i, m in enumerate(heads):
            title = " ".join(re.sub(r"(?s)<[^>]+>", " ", m.group(2)).split())
            if not kind.match(title):
                continue
            end = next((h.start() for h in heads[i + 1:] if int(h.group(1)) <= int(m.group(1))), len(html))
            part = html[m.end():end]
            if len(part) > len(best) and len(_plain(part)) >= 400:
                best = part
        if best:
            return best
    return ""


def story_text(html):
    """A page's text for a story video: its opening, then its plot, then the rest. Only the first MAX_SOURCE_CHARS of a source are read, and on a long page (a film, a
    game, an epic) the plot comes after all the background, so the model never saw the story."""
    whole = _plain(html)
    part = _story_section(html)
    plot = _plain(part) if part else ""
    if not plot:
        return whole
    return whole[:LEAD_CHARS] + " " + plot + " " + whole[LEAD_CHARS:]


def default_fetch(url, timeout=15):
    import requests
    r = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0 (compatible; reader)"})
    r.raise_for_status()
    return r.text


def default_fetch_raw(url, timeout=30):
    """The bytes of a link (a PDF)."""
    import requests
    r = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0 (compatible; reader)"})
    r.raise_for_status()
    return r.content


def gather_sources(items, fetch=None, fetch_raw=None, youtube=None, workdir=None, audio=None, transcribe=None, trim=None, render=None, focus=None):
    """[{"id": "S1", "ref", "text"}] from up to three items: a web link (its paragraphs), a PDF link or file, a YouTube link (its captions), a
    caption file (.srt, .vtt), a text file, or pasted text. Items that cannot be read are skipped (the second return value lists them with the
    reason). A YouTube video without captions, and an audio or video file, are listened to by the speech model on this PC (minutes, first 40 minutes
    only). `fetch`, `fetch_raw`, `youtube`, `audio`, `transcribe`, `trim` replace the network and speech readers (tests)."""
    from engine import case_sources
    fetch = fetch or default_fetch
    fetch_raw = fetch_raw or default_fetch_raw
    sources, skipped = [], []
    for item in [str(i).strip() for i in (items or []) if str(i).strip()][:MAX_SOURCES + 5]:
        if len(sources) >= MAX_SOURCES:
            skipped.append((item[:60], f"only {MAX_SOURCES} sources are used"))
            continue
        try:
            if re.match(r"https?://\S+$", item):
                if case_sources.is_youtube(item):
                    import tempfile
                    folder = workdir or tempfile.mkdtemp(prefix="case_captions_")
                    try:
                        text = case_sources.youtube_text(item, folder, youtube)
                    except case_sources.NoCaptions:
                        print("[Log] This video has no captions: listening to its audio on this PC (this can take several minutes)...")
                        text = case_sources.transcribe_file(case_sources.youtube_audio(item, folder, audio), folder, transcribe=transcribe, trim=trim)
                elif case_sources.is_pdf_name(item):
                    text = case_sources.pdf_text(fetch_raw(item))
                else:
                    text = fetch(item)
                    if str(text).startswith("%PDF"):           # a PDF behind a link that does not end in .pdf
                        text = case_sources.pdf_text(fetch_raw(item))
                    else:
                        scripted = "<script" in str(text).lower()
                        text = story_text(text) if focus == "story" else _plain(text)
                        if len(text) < 40 and scripted:        # a page that would be skipped as empty but runs scripts: let a headless browser on this PC build it
                            print("[Log] This page has almost no text until its scripts run: opening it in a headless browser on this PC...")
                            text = _plain((render or case_sources.rendered_html)(item))
                ref = item
            elif os.path.isfile(item) and case_sources.is_audio_or_video_file(item):
                import tempfile
                print(f"[Log] Listening to {os.path.basename(item)} on this PC (this can take several minutes)...")
                text, ref = case_sources.transcribe_file(item, workdir or tempfile.mkdtemp(prefix="case_listen_"), transcribe=transcribe, trim=trim), os.path.basename(item)
            elif os.path.isfile(item):
                text, ref = _plain(case_sources.read_file(item)), os.path.basename(item)
            else:
                text, ref = " ".join(item.split()), "pasted notes"
        except Exception as e:
            skipped.append((item[:60], str(e)[:100]))
            continue
        if len(text) < 40:
            skipped.append((item[:60], "almost no text"))
            continue
        sources.append({"id": f"S{len(sources) + 1}", "ref": ref, "text": text[:MAX_SOURCE_CHARS]})
    return sources, skipped


DIAGRAM_CHOICE = ("Choose the diagram type by the story: parties talking back and forth (a client and a server, an attacker and a victim, a protocol, a handshake, "
                  "a supply chain, who sends what to whom) is a sequenceDiagram with at most 4 participants and 6 messages; one chain of steps is a flowchart; "
                  "a life cycle is a stateDiagram-v2; related ideas are a mindmap.")


LENGTHS = {"short": "2-3", "standard": "4-6", "long": "6-8"}       # spoken sentences per section: about 45, 80 and 110 seconds for four sections


def section_sentences(rng, length):
    """A template's own range of sentences for a section ("4-5") scaled by the length setting: short takes 2-3 (so a story of five sections is about 60-75 seconds, not 100), standard
    keeps it, long adds one. Anything that is not 'N-M' is returned as it was."""
    m = re.fullmatch(r"(\d{1,2})-(\d{1,2})", str(rng))
    if not m:
        return rng
    lo, hi = int(m.group(1)), int(m.group(2))
    if length == "short":
        lo = min(lo, 2)
        return f"{lo}-{lo + 1}"
    if length == "long":
        return f"{lo + 1}-{hi + 1}"
    return rng


# how a told story differs from an explainer: no research-style hook, no figures, no facts ABOUT the tale, and the ending comes last
STORY_VOICE = (
    "STORY: this video TELLS a story with drawn characters, and the picture follows who is named. It must sound like a person telling it to a listener, never like "
    "someone reading a summary, a lesson or an article.\n"
    "- Tell it in the order it happens. Nothing from later may be told early: not who wins, not how it ends. Each thing is told once.\n"
    "- Only what happens INSIDE the story. Nothing about the story itself: no age, origin, author, collector, scholar, version, book or film, and no 'this is the story of'.\n"
    "- Call every character by the name the story gives them, or by who they are to the hero (the stepmother, the fairy godmother, the prince): never 'the protagonist', "
    "'a young girl' or 'a female persecutor'. The same name every time, so the picture can follow who is meant.\n"
    "- If the sources report a real event or incident (a hack, a trial, a disaster) rather than a tale: tell it as it happened to people. Follow one person or one small group "
    "(the employee who answered the phone, the attackers, the investigators) and call them by their part, not 'hackers' in general. Events in order, each one something that "
    "was done or said. Do not read out dates, clock times, or counts of accounts or money; say 'that afternoon', 'within hours', 'thousands of'.\n"
    "- Do not say the same word for a person or thing again and again ('the hackers ... the hackers ... the hackers'). Name them once in a section, then say he, she, they, "
    "the caller, the group, or what they did next. No noun more than twice in one section.\n"
    "- No introductions or biographies ('X was famous for ...'). A person is shown by what they do, say or want.\n"
    "- Short spoken sentences in everyday words, in the natural spoken form of the language (for Hindi, the Hindi people speak at home, not textbook Hindi).\n"
    "- Make the listener wonder what comes next: now and then end on 'but then ...'. The narrator TELLS: never ask a question and then answer it yourself "
    "('Why did he go? Because ...'). A question is only ever asked by a character, as direct speech.\n"
    "- Where the sources say that someone said, asked, ordered or answered something, SAY IT AS DIRECT SPEECH: who speaks, then their words in quotation marks "
    "(Maya said, \"I will stay all night.\"), never 'Maya said that she would ...'. Keep the meaning. Do not invent talk, events, feelings or motives the sources do not give.\n"
    "- Name a person when they come in and whenever someone else starts acting; in the next sentence say 'he' or 'she' or leave it out, as people do when they talk. "
    "Do not begin two sentences in a row with the same name.")
STORY_HOOK = (
    "HOOK: give a top-level \"hook\": ONE line of 12 words or fewer, in the language of the narration, that makes a listener want to hear what happens: the danger, the "
    "puzzle or the strange thing the story starts with, often as a question. Never a fact about the tale and never how it ends. The first sentence of the first "
    "section must start inside the story and must not repeat the hook word for word.")


def build_prompt(topic, template, sources, layouts="auto", length="standard"):
    story = any(s.get("scene") == "story" for s in template)
    parts = [f"Write {'a told story video' if story else 'an explainer video'} script about: {topic}", ""]
    if sources:
        parts.append("Use ONLY the facts in these sources. If a source does not say it, do not say it.")
        for s in sources:
            parts.append(f"[{s['id']}] ({s['ref']})\n{s['text']}")
    else:
        parts.append("No sources were given. Use only well-known facts you are certain about, and leave out numbers you are unsure of.")
    if story:
        parts += ["", STORY_HOOK + " " + STORY_VOICE, "", "One section per question, in this order:"]
    else:
        parts += ["", "Every section needs several specific sentences with the real names, dates and figures from the sources, not a summary of a summary. "
                  "A section about results, impact or why it matters states what the sources report was found, measured or changed (the outcomes), "
                  "not how the work was set up; if the sources hold no such outcomes, say what they do claim. "
                  "HOOK: the viewer decides in two seconds whether to keep watching. Give a top-level \"hook\": ONE line of 12 words or fewer, the most surprising or "
                  "highest-stakes fact the sources report, or a sharp question they answer; no greeting, no \"in this video\", no clickbait the sources do not back. "
                  "A definition (\"X is ...\") is not a hook, and a hook uses words a newcomer knows. "
                  "The first sentence of the first section's narration must also open with that kind of fact, not with background, and not repeat the hook word for word. "
                  "When the work is a paper, name the institution or lab at most once and never read out a list of author names. "
                  "Advice in the last section may be general, but must not add facts. "
                  "Never use funding, grant numbers, journal names, publication dates or the list of institutions as an on-screen label or as the substance of a section: "
                  "they say nothing about the subject itself. "
                  "VOICE: the narration is SPOKEN by a narrator talking to one viewer, not read from a report. Write the way a good presenter talks: short "
                  "sentences of 8 to 16 words, one idea each; contractions (it's, didn't, that's); speak to the viewer as \"you\" now and then (only the viewer: never a country, company or person in the story; do not open sections or sentence after sentence with \"You\"); "
                  "never ask a question and then answer it yourself ('Why does it matter? Because ...'): say the point itself, and never open a section by restating its question; say what a term means the first time in plain words "
                  "instead of stacking jargon; link the sentences (but, then, and) so it flows as a story. Never start two sentences in a row the "
                  "same way, and no bullet-point phrasing. Use a cause word (that's why, because, so) ONLY when the sources state that very cause, and never add a "
                  "consequence, motive or comparison the sources do not give.", "", "One section per question, in this order:"]
        if template and template[0].get("id") == "headline":          # the news template: a bulletin, not a talk to one viewer
            i = next(k for k, p in enumerate(parts) if "VOICE:" in p)
            parts[i] = parts[i][:parts[i].index("VOICE:")] + NEWS_VOICE
    for s in template:
        parts.append(f"- id \"{s['id']}\" ({s['title']}): {s['question']}  " + (f"Default layout: {s['scene']}" if layouts == "auto" else f"Scene kind: {s['scene']}")
                     + (f"  Narration length: {section_sentences(s['sentences'], length)} short sentences." if s.get("sentences") else ""))
    if layouts == "auto":
        parts += ["", "Pick the layout of each section yourself, from this list, whichever shows THAT section best, and do not use the same layout for two sections in a row (two pictures may follow each other):"]
        parts += [f"  {name}: {LAYOUT_HELP[name]}" for name in AUTO_LAYOUTS]
        parts.append("  (a section whose default layout is terminal, equation or animation keeps it)")
        parts.append("  Match the layout to the KIND of material: dated events in order are a timeline; steps that lead to each other are a diagram; real quantities about the "
                     "subject are counters or a chart; two views, parties or options are compare; terms, laws, ideas and arguments without figures are a checklist or a quote. "
                     "Never pick counters with fewer than two real figures: a year is a date, and counting the things you just named (\"2 opposing critics\") is not a figure.")
        parts.append("  Use the illustration layout for the section or two whose story is about physical things: a device, a material, a person, a place, who or what did "
                     "something to whom or what. Most videos should have at least one. For it, every on_screen label is the SHORT NAME of one thing in the picture (one to "
                     "three words, like \"Attacker\", \"Atomic film\" or \"Chip\"), a word the narration actually says, in the order the narration reaches them: never a "
                     "sentence, a number or a verb phrase. Each must be something you could SEE and point at in a drawing (an object, a device, a material, a person, a "
                     "place), not an idea or a process: \"Compressor\" and \"Cold air\" yes; \"Heat transfer\", \"External environment\" and \"Vapor compression cycle\" no.")
    parts += ["", "Return raw JSON only:",
              '{"title": "<plain title, no emoji>", "hook": "<12 words or fewer>", "sections": [{"id": "<section id>", "narration": "<' + ("the number of" if any(s.get("sentences") for s in template) else LENGTHS.get(length, LENGTHS["standard"])) + ' short spoken sentences, ' + ("told as a story to a listener (see STORY): who does what, and what happens next>" if story else "told like a presenter talking (see VOICE), concrete: who, what, when, how many, in order>") + '", '
              '"scene": "<the layout you chose for this section>", "mood": "<how the narrator should sound here: tense, excited, serious, warm or calm>", '
              '"on_screen": ["<3-5 short labels, steps or figures shown on screen, never empty>"], "cites": ["S1"], '
              '"footage": ["<3 or 4 different searches for stock video, 2-4 plain words each, one per step of this section: things a camera can film, no brand, person or place names>"], "diagram": "<Mermaid source, only when the layout is diagram>"}]}',
              'For a section whose scene kind is "equation", every on_screen item is one formula in LaTeX (for example "E = mc^2" or '
              '"\\\\frac{a}{b}"), built up step by step; it must come from the sources.',
              'For a section whose layout is diagram, add the key "diagram" with Mermaid source: the first line names the type (flowchart LR, sequenceDiagram, '
              'stateDiagram-v2, mindmap, timeline or pie); at most 6 nodes; labels of 1 to 4 words; every number and name taken from the sources; no styling lines '
              '(classDef, style, linkStyle, init directives), no HTML. Mermaid places everything itself; a flowchart direction is changed to fit the video shape. '
              + DIAGRAM_CHOICE,
              'For a section whose layout is animation, on_screen may be an empty list: the whole section is one animated picture, so write the narration '
              'as a walk through the idea in order, each sentence matching one thing that appears on screen.']
    return "\n".join(parts)


_NUMBER = re.compile(r"\d[\d,.]*\d|\d")
_NAME = re.compile(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-zA-Z0-9]{3,}\b")


_ORDINAL = re.compile(r"\b(?:step|stage|phase|part|point|number|no\.?)\s*\d+\b[:.)-]?|^\s*\d+[.)]\s", re.I)


def _digits(s):
    return re.sub(r"\D", "", s)


def unsupported(sentence, source_text):
    """The numbers and capitalised names in `sentence` that the sources never mention (case-insensitive; numbers compared by digits)."""
    low = source_text.lower()
    for sign, word in (("°f", " fahrenheit"), ("°c", " celsius")):      # a page writes "81 °F", the narrator says "81 degrees Fahrenheit"
        if sign in low.replace("°\u00a0", "°").replace("° ", "°"):
            low += word
    source_numbers = {_digits(n) for n in _NUMBER.findall(source_text)}
    sentence = _ORDINAL.sub(" ", sentence)         # "Step 2:" numbers the steps of a diagram; it is not a claim about the world
    out = []
    for n in _NUMBER.findall(sentence):
        if _digits(n) not in source_numbers:
            out.append(n)
    for name in _NAME.findall(sentence):
        if name.lower() not in low:
            out.append(name)
    return out


SENTENCE_BREAK = re.compile(r"(?<=[.!?\u0964\u0965\u2026])[\"')\]]*\s+|(?<=[\u3002\uff01\uff1f])[\"')\]\u300d\u300f]*\s*")


def split_sentences(text):
    """The sentences of a narration in any of the scripts the video can show, in order."""
    return [s.strip() for s in SENTENCE_BREAK.split(str(text or "").strip()) if s and s.strip()]


def clean_narration(text, source_text):
    """(narration, dropped): `text` without the sentences that hold something the sources do not."""
    sentences = split_sentences(text)
    kept, dropped = [], []
    for s in sentences:
        bad = unsupported(s, source_text)
        (dropped if bad else kept).append((s, bad) if bad else s)
    return " ".join(kept), dropped


def pick_layout(default, chosen, previous, layouts="auto"):
    """The layout of a section: the template's `default`, or the model's `chosen` one when layouts are "auto", it is one the model may pick, and
    it is not the same as the section before (then the default is used, and failing that the choice is kept). A section whose default is
    terminal or equation keeps it; so does a section whose default is the picture: the template means it to be one (the model once overrode "What it is" with
    a timeline of discovery dates, and the video then had no picture at all). When its labels are not things, they are asked for again (picture_names_for)."""
    if layouts != "auto" or default in ("terminal", "equation", "animation", "illustration", "story") or chosen not in AUTO_LAYOUTS:
        return default
    if default == "diagram" and chosen == "flow":      # a drawn diagram is the better way to show a process than a plain row of boxes
        return default
    if chosen == previous and chosen != "illustration" and default != previous:       # two pictures in a row are fine: their content differs
        return default
    return chosen


_POWERS = {3: "thousand", 6: "million", 9: "billion", 12: "trillion"}


_SUPERSCRIPT = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def spell_powers(label):
    """"3 x 10^9 cycles" (also "3 × 10^9", "3e9") as "3 billion cycles": a counter reads it like a number, not a formula. Any other power is written with real
    superscripts ("2 × 10^25" as "2 × 10²⁵", "m^2" as "m²") instead of a caret, which no one reads on a screen."""
    def repl(m):
        word = _POWERS.get(int(m.group(2)))
        return f"{m.group(1)} {word}" if word else m.group(0)
    spelled = re.sub(r"(\d+(?:\.\d+)?)\s*(?:[x×]|\\times)\s*10\s*\^\s*\{?(\d+)\}?", repl, str(label))
    return re.sub(r"\^\s*\{?(-?\d+)\}?", lambda m: m.group(1).translate(_SUPERSCRIPT), spelled)


def label_spoken(label, narration):
    """Whether the narration says a content word of the label (a plural counts as the same word): the label's icon can pop in as the narrator reaches it."""
    from engine import case_render
    said = re.findall(r"[a-z][a-z']+", str(narration).lower())
    return any(case_render._word_matches(w, s) for w in re.findall(r"[a-z][a-z']+", str(label).lower()) if len(w) >= 4 for s in said)


def fit_layout(scene, labels, previous=None):
    """Counters show big numbers: with fewer than two labels that start with a number (or hold a short figure) the cards would be long sentences
    crowding each other, so the section becomes a checklist (a timeline when the section before is one)."""
    if scene == "illustration":
        names = [str(x).strip() for x in labels if str(x).strip()]
        # a picture needs at least two things to mark, and each label is a short name (a sentence cannot be a badge's label)
        return scene if len(names) >= 2 and all(len(x.split()) <= MAX_NAME_WORDS and not re.search(r"\d", x) for x in names) else "checklist"
    if scene != "counters":
        return scene
    leads = [re.match(r"\s*([$€£]?)(\d[\d,]*(?:\.\d+)?)\s*(%|[a-zA-Z]+)?", x) for x in labels]
    figures = [m for m in leads if m and is_figure(m)]
    counts = [int(m.group(2)) for m in leads if m and re.fullmatch(r"\d+", m.group(2))]
    enumeration = len(counts) == len(labels) and counts == list(range(1, len(labels) + 1))     # "1 Law", "2 Algorithms": a numbered list, not data
    if len(figures) >= 2 and not enumeration:
        return scene
    return "timeline" if previous == "checklist" else "checklist"


UNITS = {"k", "m", "b", "bn", "x", "ms", "s", "kb", "mb", "gb", "tb", "hz", "mhz", "ghz", "km", "kg", "mph", "million", "billion", "trillion",
         "thousand", "hundred", "times", "percent", "seconds", "minutes", "hours", "days", "weeks", "months", "years", "users", "people",
         "devices", "servers", "sites", "websites", "computers", "dollars", "euros", "records", "accounts", "bits", "bytes",
         "customers", "patients", "cases", "deaths", "victims", "votes", "cars", "vehicles", "workers", "employees", "students", "homes", "houses", "buildings",
         "items", "units", "tons", "miles", "meters", "metres", "litres", "liters", "degrees", "calories", "volts", "watts", "kwh", "pounds", "kilometers"}


_NUMBER_LEAD = re.compile(r"\s*([$€£]?)(\d[\d,]*(?:\.\d+)?)\s*(%|[a-zA-Z]+)?")


def is_year(m):
    """Whether a label's leading number is a calendar year ("1672 year", "1913 home invention", "2013"): a bare four-digit number from 1000 to 2100 that is not
    followed by a unit of quantity (UNITS: "1500 servers", "1500 years", "1500 degrees" and "1,500" are quantities). A word that is not a unit ("home invention",
    "discovery") makes it a date: a point in time, not a number a counter can show."""
    sign, num, unit = m.group(1), m.group(2), (m.group(3) or "").lower()
    if not sign and m.group(3) in ("BC", "BCE", "AD", "CE") and num.isdigit():      # "3700 BC", "800 AD": a date whatever its size ("30 ad campaigns" is not)
        return True
    return not sign and bool(re.fullmatch(r"\d{4}", num)) and 1000 <= int(num) <= 2100 and unit not in UNITS and unit != "%"


def has_power(label):
    """Whether a label holds an exponent, as a caret ("10^-5") or as superscripts ("10⁻⁵"): a card would show only the "10" as its big number."""
    return bool(re.search(r"\^|[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]", str(label)))


_MONTHS = "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
_DATE_LEAD = re.compile(rf"\s*(?:\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{_MONTHS})\.?,?\s+\d{{3,4}}|(?:{_MONTHS})\.?\s+(?:\d{{1,2}}(?:st|nd|rd|th)?,?\s+)?\d{{3,4}})\b", re.I)


def is_dated(label):
    """Whether a label starts with a date: a calendar year (`is_year`) or a full date ("28 June 1919", "June 28, 1919", "March 1918"): a point in time, not a quantity."""
    m = _NUMBER_LEAD.match(str(label))
    return bool(m and is_year(m)) or bool(_DATE_LEAD.match(str(label)))


def bad_counter_label(label):
    """Whether a label cannot be a counter card: it starts with a calendar year (`is_year`) or holds an exponent (`has_power`)."""
    return has_power(label) or is_dated(label)


def drop_years(labels):
    """The labels without the ones that start with a calendar year (see `is_year`): a counter card of "1672" says nothing. The labels are returned as they are
    when every one is a year (something is better than nothing)."""
    kept = [x for x in labels if not is_dated(x)]
    return kept or list(labels)


def drop_unreadable(labels):
    """The counter labels without the ones that hold a raw exponent ("2 x 10^25 molecules", "10^-5 fraction": a card cannot show that as a big number). The labels are
    returned as they are when every one has one."""
    kept = [x for x in labels if not has_power(x)]
    return kept or list(labels)


def is_figure(m):
    """Whether a label's leading number (a match of fit_layout's pattern) is a real figure: money, a percentage, a decimal or thousands separator,
    a value of 10 or more, or a number with a unit. A bare small number ("2 Algorithms") is a count of things, not a figure, and a year is a date."""
    sign, num, unit = m.group(1), m.group(2), (m.group(3) or "").lower()
    if is_year(m):
        return False
    if sign or unit == "%" or "." in num or "," in num or unit in UNITS:
        return True
    return int(num.replace(",", "")) >= 10


def _undouble(text):
    """Single quote marks where a model wrote two at the start or the end of a string (`[""Like this.""]`, `[""Like this."]`, `["Like this.""]`)."""
    text = re.sub(r'(\[\s*|(?m:^\s*)|,\s*)""(?=[^",\]\s])', lambda m: m.group(1) + '"', text)
    return re.sub(r'(?<=[^",\[\s])""(?=\s*(?:[\],]|$))', '"', text, flags=re.M)


def parse_reply(reply):
    """The JSON object in a model's answer, or None. A small model often doubles the quote marks around a quoted line
    (`[""Like this?""]`), which is not valid JSON: such a line is repaired once before giving up."""
    match = re.search(r"\{.*\}", str(reply), re.S)
    if not match:
        return None
    text = match.group(0)
    for candidate in (text, _undouble(text)):
        try:
            return json.loads(candidate)
        except ValueError:
            continue
    return None


def resolve_diagram(raw, source_text, ask, title, check=None):
    """The Mermaid source for a diagram section, or '' when none can be made: the model's text is cleaned, held to the sources (a number or name in
    a label that no source holds), and parsed by Mermaid; a problem is sent back to the model once. `check(code)` returns (ok, reason)."""
    from engine import case_mermaid
    check = check or case_mermaid.check
    code = case_mermaid.clean(raw)
    for attempt in (1, 2):
        problem = ""
        if not code:
            problem = "there is no Mermaid source (start with a line such as flowchart LR)"
        else:
            bad = case_mermaid.unsupported(code, source_text) if source_text else []
            if bad:
                problem = "these numbers or names are not in the sources, so remove them: " + ", ".join(bad[:4])
            else:
                ok, reason = check(code)
                if ok:
                    return code
                problem = "Mermaid could not read it: " + reason
        print(f"[Log] Diagram for '{str(title)[:40]}', try {attempt}: {problem[:200]}")
        if attempt == 2:
            break
        try:
            code = case_mermaid.clean(ask("Fix this Mermaid diagram for the section '" + str(title) + "'. Problem: " + problem
                                          + "\n\nDiagram:\n" + str(raw or "")[:1500] + "\n\nReturn ONLY the corrected Mermaid source, no explanation, no code fence."))
        except Exception:
            return ""
    return ""


def diagram_for(section, topic, ask, source_text=None, check=None):
    """Mermaid source for an existing section (its narration and labels in, a diagram out), or '' when none can be made valid and grounded. Used to turn a
    section into a diagram after the script is written."""
    labels = "; ".join(str(x) for x in section.get("on_screen") or [])
    nl = "\n"
    reply = ask("Draw ONE Mermaid diagram that explains this part of an explainer video about: " + str(topic) + nl + nl + "Section: " + str(section.get("title", ""))
                + nl + "What the narrator says over it: " + str(section.get("narration", "")) + nl + "Key labels: " + labels
                + nl + nl + DIAGRAM_CHOICE + " Rules: the first line names the type (flowchart LR, sequenceDiagram, stateDiagram-v2, mindmap or timeline); at most 6 nodes; labels of 1 to 4 words; "
                "every number and name taken from the narration above; no styling lines (classDef, style, linkStyle, init directives), no HTML. "
                "Return ONLY the Mermaid source, no explanation, no code fence.")
    return resolve_diagram(reply, source_text, ask, section.get("title", ""), check)


# words that make a label an idea or a process, not something you could point at in a drawing
ABSTRACT = {"process", "cycle", "transfer", "effect", "environment", "system", "concept", "method", "technique", "phenomenon", "principle", "theory", "reaction",
            "analysis", "efficiency", "dynamics", "mechanism", "relationship", "approach", "strategy", "model", "framework", "compression", "evolution", "interaction"}
ABSTRACT_HEADS = {"liberty", "freedom", "justice", "rights", "terms", "law", "policy", "idea", "history", "growth", "demand"}        # only as the last word: "Law book" is a thing
_ABSTRACT_ENDINGS = ("tion", "sion", "ity", "ness")
_CONCRETE = {"station", "nation", "section", "junction", "intersection", "reception", "television", "mansion", "population", "collection", "plantation",
             "city", "university", "cavity", "facility", "community", "celebrity", "electricity", "witness", "harness"}


def abstract_label(label):
    """True when a picture label is an idea, not a thing you could point at in a drawing: a sentence (over MAX_NAME_WORDS words), a label with a digit, one with a word
    of ABSTRACT, or one whose last word (the thing it names) is an idea: ABSTRACT_HEADS or an ending like -tion and -ity. "Mechanical digestion" is an idea, "Fermentation
    tank" a thing. A word list is a guess, so it only ever asks for other names. The scorecard uses the same definition."""
    words = re.findall(r"[a-z][a-z']+", str(label or "").lower())
    if len(words) > MAX_NAME_WORDS or re.search(r"\d", str(label)) or any(w in ABSTRACT for w in words):
        return True
    last = words[-1] if words else ""
    return last in ABSTRACT_HEADS or (last.endswith(_ABSTRACT_ENDINGS) and last not in _CONCRETE)


def cut_labels(labels, narration, cut):
    """The labels without those whose number stood only in a sentence the source check removed (`cut`): the screen would show a figure the narrator never says."""
    said = {_digits(n) for n in _NUMBER.findall(narration)}
    gone = {_digits(n) for sentence, _ in cut for n in _NUMBER.findall(sentence)} - said
    return [x for x in labels if not any(_digits(n) in gone for n in _NUMBER.findall(x))]


def checklist_lines_for(title, narration, topic, ask, source_text=None):
    """Two or three short takeaway lines for a section that was meant to show big numbers but holds none (its labels are cut-up figures like "1 treaty signed"): each is
    2 to 6 words, is said by the narration (a content word, and every figure) and, with sources, passes the same source check. [] when the model gives fewer than two."""
    reply = ask("Give the 3 short on-screen lines that sum up this part of a video about: " + str(topic) + "\n\nSection: " + str(title) + "\nNarration: " + str(narration)
                + "\n\nEach line is 2 to 6 words, a plain conclusion, consequence or fact the narration states, in the order the narration says them. No full sentences, no "
                "number fragments, nothing the narration does not say. Reply with raw JSON only: {\"lines\": [\"...\", \"...\", \"...\"]}")
    data = parse_reply(reply)
    lines = data.get("lines") if isinstance(data, dict) else None
    said = {_digits(n) for n in _NUMBER.findall(narration)}
    good = []
    for raw in lines if isinstance(lines, list) else []:
        line = " ".join(str(raw or "").split())
        if (2 <= len(line.split()) <= 6 and label_spoken(line, narration) and all(_digits(n) in said for n in _NUMBER.findall(line))
                and not (source_text and unsupported(line, source_text)) and not bad_counter_label(line) and line not in good):
            good.append(line[0].upper() + line[1:])
    return good[:MAX_CHECKLIST] if len(good) >= 2 else []


def picture_names_for(title, narration, topic, ask):
    """Two to four short names of the things a picture for this section shows, or [] when the model gives none that fit: each is one to MAX_NAME_WORDS words, has no
    digits, and is a word the narration actually says (so the picture's icons can pop in as the narrator reaches them). Used when a section is meant to be a picture
    but the labels the model wrote are sentences or numbers."""
    reply = ask("Name the things a viewer should SEE in a cartoon picture for this part of a video about: " + str(topic) + "\n\nSection: " + str(title) + "\nNarration: "
                + str(narration) + "\n\nGive 3 names (2 to 4 at most) of physical things the narration mentions: a device, a material, a person, a place, something you could point at in a drawing "
                "(not an idea or a process like \"heat transfer\"). Each name is one to "
                "three words, in the order the narration reaches them; no sentences, no numbers, no verbs. Reply with raw JSON only: {\"names\": [\"...\", \"...\", \"...\"]}")
    data = parse_reply(reply)
    names = data.get("names") if isinstance(data, dict) else None
    if not isinstance(names, list):
        return []
    heard = re.sub(r"[^a-z0-9 ]+", " ", str(narration).lower())
    good = []
    for raw in names:
        name = " ".join(str(raw or "").split())
        stems = [w[:5] for w in re.findall(r"[a-z]+", name.lower()) if len(w) >= 4]
        if name and len(name.split()) <= MAX_NAME_WORDS and not re.search(r"\d", name) and stems and any(st in heard for st in stems) and name not in good:
            good.append(name)
    return good[:MAX_ILLUSTRATION] if len(good) >= 2 else []


MIN_NARRATION = {"short": 20, "standard": 35, "long": 50}       # spoken words a section needs at each length (the scorecard calls fewer thin)


def repeated_copy(text, sections):
    """True when `text` has the same words as an earlier section's narration."""
    return norm_words(text) in {norm_words(s["narration"]) for s in sections}


def norm_words(text):
    """A section's words without case or punctuation: two narrations with the same value are the same text."""
    return " ".join(re.findall(r"[a-z0-9']+", str(text).lower()))


def refill_narration(title, kept, topic, source_text, ask, length="standard"):
    """A longer narration for a thin section (written short, or cut by the source check): the model is asked for more sentences, and each new one goes
    through the same check. Returns the new checked text when it is longer than `kept`, else `kept` unchanged."""
    reply = ask("Write more narration for the section \"" + str(title) + "\" of a video about: " + str(topic) + "\n\nSo far it says: " + (kept or "(nothing yet)")
                + "\n\nWrite " + LENGTHS.get(length, "4-6") + " spoken sentences in total, using ONLY facts the source text below states; no number or name the source does not hold."
                + "\n\nSource text:\n" + str(source_text)[:MAX_SOURCE_CHARS] + "\n\nReply with raw JSON only: {\"narration\": \"...\"}")
    data = parse_reply(reply)
    text = str(data.get("narration") or "").strip() if isinstance(data, dict) else ""
    more, _ = clean_narration(text, source_text) if text else ("", [])
    return more if len(more.split()) > len(str(kept).split()) else kept


def write_script(topic, template, sources, ask, layouts="auto", check_diagram=None, length="standard"):
    """The script: {"title", "verified", "sources": [{id, ref}], "sections": [{id, title, scene, narration, on_screen, cites}],
    "dropped": [{section, sentence, unsupported}]}. `ask(prompt)` returns the model's text. Raises ValueError when the answer holds no
    usable section. With sources, a sentence holding a number or name no source contains is dropped; without, nothing can be checked
    and "verified" is False."""
    reply = ask(build_prompt(topic, template, sources, layouts, length))
    data = parse_reply(reply)
    rows = data.get("sections") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ValueError("The model's answer had no sections.")
    by_id = {str(r.get("id")): r for r in rows if isinstance(r, dict)}
    source_text = " ".join(s["text"] for s in sources)
    sections, dropped = [], []
    previous = None
    for sec in template:
        row = by_id.get(sec["id"])
        if not row:
            continue
        narration = str(row.get("narration") or "").strip()
        if any(s.get("scene") == "story" for s in template):
            narration = story_clean(narration, final=sec is template[-1])
        repeated = bool(narration) and any(s.get("scene") == "story" for s in template) and norm_words(narration) in {norm_words(s["narration"]) for s in sections}
        about_only = bool(narration) and any(s.get("scene") == "story" for s in template) and bool(ABOUT_THE_TALE.search(narration))     # story_clean keeps a section that is ALL about the tale ("in some versions ...")
        written = narration
        if repeated or about_only:
            repeated = True
            narration = ""                    # the model gave this section the words of an earlier one (the last section copying the first), or only talk about the tale: ask for its own
        if sources:
            narration, cut = clean_narration(narration, source_text)
            dropped += [{"section": sec["id"], "sentence": s, "unsupported": bad} for s, bad in cut]
            if (narration or cut or repeated) and len(narration.split()) < MIN_NARRATION.get(length, 35):      # too little, cut by the check or written short: one more try, each new sentence checked again
                narration = refill_narration(sec["title"], narration, topic, source_text, ask, length)
        if repeated and not narration and written and not repeated_copy(written, sections):
            narration = clean_narration(written, source_text)[0] if sources else written                # the second try gave nothing: the model's own words are better than a missing section
        labels = [str(x).strip()[:80] for x in (row.get("on_screen") or []) if str(x).strip()][:6] if isinstance(row.get("on_screen"), list) else []
        if sources:
            labels = cut_labels([x for x in labels if not unsupported(x, source_text)], narration, cut)
        labels = [spell_powers(x) for x in labels]
        if not narration:
            continue
        known = {s["id"] for s in sources}
        cites = [c for c in (row.get("cites") or []) if c in known] if isinstance(row.get("cites"), list) else []
        raw_footage = row.get("footage")
        raw_footage = raw_footage if isinstance(raw_footage, list) else [raw_footage]
        footage = [p for p in (" ".join(re.findall(r"[A-Za-z0-9]+", str(x or "")))[:60] for x in raw_footage) if p][:4]
        if template[0].get("id") == "headline":
            footage = news_footage(footage, topic)
        scene = pick_layout(sec["scene"], row.get("scene"), previous, layouts)
        wants_picture = scene == "illustration"
        wants_counters = scene == "counters"
        if wants_counters and layouts == "auto" and len(labels) >= 3 and previous != "timeline" and all(is_dated(x) for x in labels):
            scene, wants_counters = "timeline", False            # every label is a dated event: a timeline, not big numbers
        if scene == "counters":
            labels = drop_unreadable(drop_years(labels))     # a year is a date, and a raw exponent is not a number to show big
            if layouts == "auto" and len([x for x in labels if not bad_counter_label(x)]) < 2:
                scene = "checklist"                          # fewer than two readable figures left (every label was a date or an exponent): plain lines, not big cards
        if layouts == "auto":
            scene = fit_layout(scene, labels, previous)
            if scene == "counters":
                labels = [x for x in labels if re.search(r"\d|hundred|thousand|illion", x, re.I)]       # a card without a number ("Purchasing power erodes") shows nothing big
            elif wants_counters:                                  # the cards were dates or cut-up figures: real takeaway lines instead
                labels = checklist_lines_for(sec["title"], narration, topic, ask, source_text if sources else None) or labels
        if wants_picture and scene != "illustration" or (wants_picture and not [x for x in labels if x.strip()]):
            names = picture_names_for(sec["title"], narration, topic, ask)      # a picture section whose labels were sentences or numbers: ask for names of things
            if names:
                scene, labels = "illustration", names
        if scene == "illustration":
            # a label the narration never says pops in off the voice, and an idea cannot be drawn: ask once for other names, taken only when more of them are
            # said and things (or as many, with fewer that are not)
            def rank(names, spoken=narration):
                good = sum(label_spoken(x, spoken) and not abstract_label(x) for x in names)
                return good, good - len(names)
            if rank(labels)[1] < 0:
                names = picture_names_for(sec["title"], narration, topic, ask)
                if names and rank(names) > rank(labels):
                    labels = names
        diagram = ""
        if scene == "diagram":
            grounding = source_text if sources else None
            if row.get("diagram"):
                diagram = resolve_diagram(row.get("diagram"), grounding, ask, sec["title"], check_diagram)
            if not diagram:                        # the model picked the layout but wrote no usable diagram: ask for one from the section's own text
                diagram = diagram_for({"title": sec["title"], "narration": narration, "on_screen": labels}, topic, ask, grounding, check_diagram)
            if not diagram:
                print(f"[Warning] No usable diagram for '{sec['title']}'; it uses the plain flow (Manim animation) instead.")
                scene = "flow"                     # the diagram could not be made valid and grounded: the plain row of steps shows the labels
        previous = scene
        if scene == "counters":
            labels = labels[:MAX_COUNTERS]
        if scene == "illustration":
            labels = labels[:MAX_ILLUSTRATION]
        if scene == "checklist":
            labels = labels[:MAX_CHECKLIST]       # more rows run into the caption bar
        mood = str(row.get("mood") or "").strip().lower()
        sections.append({"id": sec["id"], "title": sec["title"], "scene": scene, "narration": narration,
                         "on_screen": labels, "cites": cites, "footage": footage})
        if mood in MOODS:
            sections[-1]["mood"] = mood             # how the expressive narrator should sound (engine/expressive_voice.py)
        if diagram:
            sections[-1]["diagram"] = diagram
    if not sections:
        raise ValueError("Nothing usable was left in the script" + (" after the unsupported claims were removed." if dropped else "."))
    if any(s.get("scene") == "story" for s in template):         # again, now that the source check and the refill (which asks the model for more sentences) are done
        for i, sec in enumerate(sections):
            sec["narration"] = story_clean(sec["narration"], final=(i == len(sections) - 1))
        for i, sec in enumerate(sections):
            sec["narration"] = vary_repeats(sec, topic, source_text if sources else None, ask, final=(i == len(sections) - 1))
    hook = make_hook(data.get("hook"), sections, source_text if sources else None, ask)
    for sec in sections:
        if self_answers(sec["narration"]):
            print(f"[Warning] The narration of '{sec['title']}' asks a question and answers it itself; it reads like a script. Edit it, or write the script again.")
    return {"title": str(data.get("title") or topic).strip()[:120], "hook": hook, "verified": bool(sources),
            "sources": [{"id": s["id"], "ref": s["ref"]} for s in sources], "sections": sections, "dropped": dropped}


ABOUT_THE_TALE = re.compile(r"\b(?:morals?|fables?|lessons?|teaches us|this (?:is )?(?:the )?(?:story|tale)|folk ?tales?|fairy ?tales?|versions? of|retellings?|(?:other|some|many|different) (?:versions|variants|tellings)|variants? of|the protagonist)\b", re.I)


CLOCK_TIME = re.compile(r"\b\d{1,2}(?::\d{2})?\s?(?:a\.?m\.?|p\.?m\.?)(?!\w)|\b\d{1,2}:\d{2}\b|\b(?:UTC|GMT)\b", re.I)       # "8 PM", "20:17", "UTC": a clock time is read out like a report, not told


LITTLE_DOES = re.compile(r",?\s*(?:\b(?:however|but|and|yet|still|though)\b,?)?\s*little does \w+ know\b[^.!?]*", re.I)
FORESHADOW = re.compile(r"\b(?:will|would) (?:eventually|later|soon|one day|someday)\b|\bin the end\b|\bultimately\b|\beventually\b|\bhappily ever after\b|\bas we will see\b|\bsuddenly (?:blessed|rewarded|fortunate)\b|\bremarkable fortune\b", re.I)


def story_clean(narration, final=True):
    """A told story's narration without what the story rules forbid and a small model writes anyway: sentences about the tale itself ("the fable teaches us ...",
    "despite the ambiguity of its moral"), and a quotation mark that was opened and never closed (the speech then runs into the narration: it is closed after the
    sentence that holds the speech). Before the last section (`final` False) it also cuts foreshadowing, which tells the ending early: the clause "but little does
    she know ..." and sentences with "will eventually", "in the end", "happily ever after". Always keeps something: a narration that is only about the tale (or
    only foreshadowing) is returned as it was."""
    text = str(narration or "").strip()
    original = text
    if not final:
        text = LITTLE_DOES.sub("", text).strip()
        text = re.sub(r"\s+([.!?])", r"\1", text)
        text = re.sub(r"([.!?])(?:\s*[.!?])+", r"\1", text)             # a sentence that was only the clause leaves a stray full stop behind
        if text and not re.search(r"[.!?]$", text):
            text += "."
    parts = [s for s in re.split(r"(?<=[.!?])\s+", text) if s]
    kept = [s for s in parts if not ABOUT_THE_TALE.search(s) and not CLOCK_TIME.search(s) and (final or not FORESHADOW.search(s))]
    text = " ".join(kept) if kept else original
    if text.count('"') % 2 == 1:
        start = text.rfind('"')
        end = next((m.end() for m in re.finditer(r"[.!?]", text[start:])), None)
        text = text[:start + end] + '"' + text[start + end:] if end else text + '"'
    return text


COMMON_WORDS = frozenset("""the and that this with from they their them then there were was have has had been will would could should about into over after before when what which while where because
than also just only very more most some many much each every other another those these here his her him she its our your you not but for are can did does done say said says like even still now out off back down""".split())


def repeated_words(narration, limit=2):
    """[(word, times)] for a content word (not a small word) that one narration uses more than `limit` times ("the hackers ... the hackers ..."): how often the same noun
    comes back, most often first. Plural and singular count as one word."""
    counts = {}
    for w in re.findall(r"[a-z']+", str(narration or "").lower()):
        w = w.strip("'")
        if len(w) < 4 or w in COMMON_WORDS:
            continue
        counts[w[:-1] if w.endswith("s") and len(w) > 4 else w] = counts.get(w[:-1] if w.endswith("s") and len(w) > 4 else w, 0) + 1
    return sorted(((w, n) for w, n in counts.items() if n > limit), key=lambda x: (-x[1], x[0]))


REWRITE_PROMPT = ('Rewrite this narration of the section "{title}" of a video about: {topic}' + chr(10) + chr(10) + "Narration:" + chr(10) + "{text}" + chr(10) + chr(10)
    + "The word(s) {words} come back too often. Keep every fact and the order of events; say each person or thing once by its name or role, then say he, she, they, "
    "the caller, the group or what they did next. Do not add any fact. About the same length. Reply with raw JSON only: {{\"narration\": \"...\"}}")


REPEAT_LIMIT = 3      # a noun used more often than this in one section is asked to be said another way, once
PERSON_NOUNS = frozenset("attacker hacker thief employee caller victim customer manager guard worker criminal scammer".split())     # a person said by role: asked after 2


def vary_repeats(section, topic, source_text, ask, final=False):
    """The section's narration, rewritten once when one word comes back more than REPEAT_LIMIT times ("the attackers ... the attackers ..."): the model is asked to keep every
    fact and to say he, she, they or what was done instead. The rewrite is taken only when it holds fewer repeats, still passes the source check and the story rules, and is
    not much shorter; any failure keeps the narration as it was."""
    text = section.get("narration", "")
    found = repeated_words(text, REPEAT_LIMIT) + [x for x in repeated_words(text, 2) if x[0] in PERSON_NOUNS and x[1] <= REPEAT_LIMIT]
    if not found:
        return text
    words = ", ".join(w for w, _ in found[:3])
    try:
        reply = ask(REWRITE_PROMPT.format(title=section.get("title", ""), topic=topic, text=text, words=words))
        data = parse_reply(reply)
        new = str(data.get("narration") or "").strip() if isinstance(data, dict) else ""
    except Exception:
        return text
    if not new:
        return text
    new = story_clean(new, final=final)
    if source_text:
        new, cut = clean_narration(new, source_text)
        if cut:
            return text
    if len(new.split()) < 0.8 * len(text.split()) or sum(n for _, n in repeated_words(new, REPEAT_LIMIT)) >= sum(n for _, n in found):
        return text
    return new


def self_answers(narration):
    """How many times the narrator asks a question outside quotation marks and answers it in the next sentence ("Why did he go? Because he was hungry.")."""
    text = re.sub(r"[\"\u201c][^\"\u201d]*[\"\u201d]", " ", str(narration or ""))             # a character's question, in quotes, is allowed
    found = 0
    parts = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
    for first, second in zip(parts, parts[1:]):
        if first.strip().endswith("?") and second.strip() and not second.strip().endswith("?"):
            found += 1
    return found


HOOK_WORDS = 14
MOODS = ("tense", "excited", "serious", "warm", "calm")


def check_hook(text, source_text=None):
    """(hook, '') when `text` can open the video, else ('', why): it must exist, be one short line, and hold nothing the sources do not say."""
    hook = " ".join(str(text or "").split()).strip().strip('"').strip()
    if hook and (sum(c.isalpha() for c in hook) < 2 or hook[0] in "{[<"):              # letters of any alphabet
        return "", "it is not a line of words"                       # a stray bracket from a JSON answer is not a hook
    if not hook:
        return "", "the model gave none"
    if len(hook.split()) > HOOK_WORDS:
        return "", f"it is {len(hook.split())} words (at most {HOOK_WORDS})"
    probe = re.sub(r"\b(?:Mr|Mrs|Ms|Dr|St|Jr|Sr|vs|etc|No)\.|\b[A-Z]\.|\b(?:e\.g|i\.e|U\.S|U\.K)\.", "", hook)       # an abbreviation or an initial does not end a sentence
    if re.search(r"[.!?][\"')\]]?\s+[A-Zऀ-ॿ]", probe):
        return "", "it is more than one sentence (a hook is one line)"
    bad = unsupported(hook, source_text) if source_text else []
    if bad:
        return "", "it holds " + ", ".join(bad[:3]) + ", which the sources do not"
    return hook[:110], ""


def hook_line(reply):
    """The line in a model's answer to "write the opening line": the text itself, or the string inside a JSON answer ({"hook": "..."}, which some providers
    always return), whichever it is; '' when there is none."""
    text = str(reply or "").strip()
    if not text:
        return ""
    if text[0] in "{[":
        data = parse_reply(text)
        values = [v for v in (data.values() if isinstance(data, dict) else []) if isinstance(v, str) and v.strip()]
        if not values:
            try:
                parsed = json.loads(text)
                values = [v for v in (parsed if isinstance(parsed, list) else []) if isinstance(v, str) and v.strip()]
            except ValueError:
                values = []
        return " ".join(values[0].split()) if values else ""
    return text.splitlines()[0]


def make_hook(first, sections, source_text, ask):
    """The opening line of the video. The model's hook when it passes `check_hook`; else one more ask, written from the (already checked) narration;
    else the first sentence of the narration when it is short enough; else none. Every step that fails says why in the log."""
    hook, why = check_hook(first, source_text)
    if hook:
        return hook
    print(f"[Warning] Hook left out: {why}. Asking for another one from the script.")
    told = " ".join(s["narration"] for s in sections)[:2500]
    try:
        reply = ask("Write the opening line of a short explainer video: ONE line of 12 words or fewer that makes a viewer keep watching (a surprising "
                    "fact, a number, a stake or a question). Use ONLY facts, numbers and names from this narration:\n\n" + told
                    + "\n\nWrite it in the same language and script as the narration. Return only the line, no quotes, no explanation.")
    except Exception as e:                      # the model is busy: fall back below
        reply, why = "", f"the model did not answer ({str(e)[:80]})"
    hook, why2 = check_hook(hook_line(reply), source_text)
    if hook:
        print(f"[Log] Hook: {hook}")
        return hook
    first_sentence = (split_sentences(sections[0]["narration"]) or [""])[0] if sections else ""
    hook, _ = check_hook(first_sentence, source_text)
    if hook:
        print(f"[Log] Hook: the first sentence of the narration ({why2 or why}).")
        return hook
    print(f"[Warning] No hook: {why2 or why}; the cover shows the title.")
    return ""


def script_to_text(script):
    """The script as plain text a person can edit (the review step): a TITLE line, then one block per section.

        TITLE: ...
        == 1. What happened [timeline]
        FOOTAGE: server room; computer screen
        NARRATION:
        The spoken text, as many lines as needed.
        LABELS:
        - first thing shown on screen
        - second thing
    """
    lines = [f"TITLE: {script.get('title', '')}", f"HOOK: {script.get('hook', '')}", ""]
    for n, sec in enumerate(script["sections"], start=1):
        footage = sec.get("footage") or []
        footage = [footage] if isinstance(footage, str) else footage
        lines += [f"== {n}. {sec.get('title', '')} [{sec.get('scene', 'quote')}]", f"FOOTAGE: {'; '.join(footage)}", "NARRATION:",
                  str(sec.get("narration", "")).strip(), "LABELS:"]
        lines += [f"- {x}" for x in sec.get("on_screen") or []]
        if sec.get("diagram"):
            lines += ["DIAGRAM:", str(sec["diagram"]).strip()]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def script_from_text(text, base):
    """The script after a person's edits: `base` with the title, and each block's heading, scene, footage phrases, narration and labels taken
    from `text`. A block is matched to its section by its number; a section whose block was deleted is dropped, and sources, citations and
    the verified flag are kept. Raises ValueError when nothing usable is left or a block has no narration."""
    blocks = re.split(r"(?m)^==\s*", str(text or ""))
    head, blocks = blocks[0], blocks[1:]
    title = re.search(r"(?m)^TITLE:\s*(.+)$", head)
    out = dict(base)
    out["title"] = (title.group(1).strip() if title else str(base.get("title", "")))[:120]
    hook = re.search(r"(?m)^HOOK:[ \t]*(.*)$", head)
    out["hook"] = (" ".join(hook.group(1).split()) if hook else str(base.get("hook", "")))[:110]
    sections = []
    for block in blocks:
        first, _, rest = block.partition("\n")
        m = re.match(r"(\d+)\.\s*(.*?)\s*(?:\[(\w+)\])?\s*$", first.strip())
        if not m or not (1 <= int(m.group(1)) <= len(base["sections"])):
            raise ValueError(f"A section heading must look like '== 2. Title [scene]' with a number from 1 to {len(base['sections'])}: '{first.strip()[:40]}'.")
        sec = dict(base["sections"][int(m.group(1)) - 1])
        if m.group(2):
            sec["title"] = m.group(2)
        if m.group(3) in SCENES:
            sec["scene"] = m.group(3)
        footage = re.search(r"(?m)^FOOTAGE:[ \t]*(.*)$", rest)
        if footage:
            sec["footage"] = [p.strip() for p in footage.group(1).split(";") if p.strip()][:4]
        narration = re.search(r"(?ms)^NARRATION:[ \t]*\n?(.*?)(?=^LABELS:|\Z)", rest)
        sec["narration"] = " ".join((narration.group(1) if narration else "").split())
        if not sec["narration"]:
            raise ValueError(f"Section {m.group(1)} ('{sec.get('title', '')}') has no narration.")
        diagram = re.search(r"(?ms)^DIAGRAM:[ \t]*\n(.*)\Z", rest)
        if diagram:
            from engine import case_mermaid
            code = case_mermaid.clean(diagram.group(1))
            if code:
                sec["diagram"] = code
            rest = rest[:diagram.start()]
        labels = re.search(r"(?ms)^LABELS:[ \t]*\n?(.*)\Z", rest)
        sec["on_screen"] = [x.strip()[:80] for x in re.findall(r"(?m)^\s*-\s*(.+)$", labels.group(1) if labels else "") if x.strip()][:6]
        sections.append(sec)
    if not sections:
        raise ValueError("The script has no sections left.")
    out["sections"] = sections
    out["edited"] = True
    return out
