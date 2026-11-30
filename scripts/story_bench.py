"""Offline numbers for finished story runs: no model, no render, no network.

    python scripts/story_bench.py RUN_FOLDER [RUN_FOLDER ...]      (each holds script.json and story_plan.json)

Per run: sections, words per section, words that come back too often in one section (the repeat rule), sections whose plan has no beats,
beats with no character, characters in the plan. Use it before and after a change to the story rules, on runs you already have."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def hook_spoils(script):
    """Content words the hook shares with the LAST section (2 or more of them: the hook probably gives the ending away)."""
    from engine import case_study as cs
    secs = script.get("sections", [])
    words = lambda t: {w for w in re.findall(r"[a-z']+", str(t).lower()) if len(w) > 3 and w not in cs.COMMON_WORDS}
    return len(words(script.get("hook", "")) & words(secs[-1].get("narration", ""))) if secs else 0


def measure(script, plan):
    from engine import case_study as cs
    secs = script.get("sections", [])
    words = [len(str(s.get("narration", "")).split()) for s in secs]
    plan_secs = (plan.get("plan") or plan).get("sections", [])
    beats = [b for s in plan_secs for b in s.get("beats", [])]
    return {
        "sections": len(secs),
        "words_min": min(words, default=0), "words_max": max(words, default=0),
        "repeats": sum(len(cs.repeated_words(s.get("narration", ""), cs.REPEAT_LIMIT)) for s in secs),
        "role_repeats": sum(1 for s in secs for w, _ in cs.repeated_words(s.get("narration", ""), 2) if w in cs.PERSON_NOUNS),
        "about_the_tale": sum(1 for s in secs for x in re.split(r"(?<=[.!?])\s+", str(s.get("narration", ""))) if cs.ABOUT_THE_TALE.search(x)),
        "foreshadowing": sum(1 for s in secs[:-1] for x in re.split(r"(?<=[.!?])\s+", str(s.get("narration", ""))) if cs.FORESHADOW.search(x)),
        "hook_spoils": hook_spoils(script),
        "hook_is_question": str(script.get("hook", "")).strip().endswith("?"),
        "empty_plan_sections": sum(1 for s in plan_secs if not s.get("beats")),
        "beats": len(beats), "beats_without_character": sum(1 for b in beats if not b.get("character") and not b.get("name")),
        "characters": len((plan.get("plan") or plan).get("characters", {})),
    }


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for folder in sys.argv[1:]:
        try:
            script = json.load(open(os.path.join(folder, "script.json"), encoding="utf-8"))
            plan = json.load(open(os.path.join(folder, "story_plan.json"), encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(os.path.basename(folder.rstrip("/\\")).ljust(16), "unreadable:", e)
            continue
        print(os.path.basename(folder.rstrip("/\\")).ljust(16), json.dumps(measure(script, plan)))


if __name__ == "__main__":
    main()
