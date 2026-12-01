"""CASE mode: a topic (and, ideally, source links) in, a finished sectioned explainer video out.

    python main.py --mode CASE --prompt "The topic" --sources https://example.com/article
    python main.py --mode CASE --case resume=sessions/case_123 --case theme=neon      # same script and voice, new look: minutes, no new voice
    python main.py --mode CASE --case resume=sessions/case_123 --case draft           # a small, fast render to judge the pictures and pacing
    python main.py --mode CASE --case help                                            # every option (they live in engine/case_options.py)

Works for any subject that fits sections (an event, a failure, a product, a scam, a historic moment). The script is written from the
sources only (engine/case_study.py); the voice, the drawn scenes, optional Manim animation and stock footage, captions, music and
sound effects are made by engine/case_render.py and the Remotion "CaseVideo" composition. One video per format (16:9 and 9:16 by default).
A finished session keeps its script, narration and animations, so only the render is redone when the look, background or shape changes.
"""
import json
import os
import sys
import time

MODE = "CASE"       # the --mode value that reaches run() (see shortsflow/_main.py)
DRAFT_SCALE = 0.5   # a draft is rendered at half size: about a quarter of the pixels


def _options(args):
    """The validated CASE options (engine/case_options.py). Exits with the reason on a bad key or value; `--case help` lists them all."""
    from engine import case_options
    try:
        return case_options.from_args(args)
    except case_options.OptionError as e:
        print(("[Log] " if "CASE options" in str(e) else "[Error] ") + str(e))
        sys.exit(0 if "CASE options" in str(e) else 2)


NEWS_LOOK = {"template": "news", "theme": "newsroom", "transition": "wipe", "avatar": "maya"}     # what --case news=... uses unless the user chose it


def _given(args):
    """The option keys the user set on the command line (--case KEY=VALUE) or in a --case_file."""
    keys = {str(x).split("=")[0].strip() for x in (getattr(args, "case", None) or [])}
    path = getattr(args, "case_file", None)
    if path:
        try:
            with open(path, encoding="utf-8") as f:
                keys |= set(json.load(f))
        except (OSError, ValueError, TypeError):
            pass
    return keys


def _make_script(args, session_dir, opts):
    """Write the script from the topic and sources. Exits with a clear message when it cannot."""
    from engine import case_study as cs
    topic =(getattr(args, "prompt", None) or getattr(args, "category", None) or "").strip()
    if not topic:
        print("[Error] --mode CASE needs the topic: --prompt \"...\" (and, for facts you can trust, --sources LINK_OR_FILE, up to 3), "
              "or --case resume=FOLDER to redo a finished run.")
        sys.exit(2)
    try:
        template = cs.load_template(opts["template"])
    except ValueError as e:
        print(f"[Error] {e}")
        sys.exit(2)
    story = any(s.get("scene") == "story" for s in template)           # a story video reads a page's plot first
    sources, skipped = cs.gather_sources(getattr(args, "sources", None) or [], **({"focus": "story"} if story else {}))
    for item, why in skipped:
        print(f"[Warning] Source skipped ({why}): {item}")
    if not sources:
        print("[Warning] No usable source: the video will be marked UNVERIFIED. Give --sources to ground it.")

    from engine.case_llm import make_ask
    ask = make_ask("You write explainer video scripts. Return raw JSON only.", opts["llm"], json_mode=True)
    script, error = None, None
    for attempt in (1, 2):                  # a model that is busy sometimes answers with something that is not the script: one more try
        try:
            script = cs.write_script(topic, template, sources, ask, opts["layouts"], length=opts["length"])
            break
        except ValueError as e:
            error = e
            if attempt == 1:
                print(f"[Warning] The model's answer was not a usable script ({e}); asking once more.")
        except RuntimeError as e:                # no text model answered at all (the cloud one is busy or out of quota, and the one on this PC is not running)
            print(f"[Error] No text model answered, so there is no script: {' '.join(str(e).split())[:200]}. Try again in a few minutes, or start the model on this PC (Ollama).")
            sys.exit(1)
    if script is None:
        print(f"[Error] The script could not be written: {error}")
        sys.exit(1)
    if getattr(args, "_news", None):
        script["news"] = args._news                       # {"outlet", "date"}: shown on the news video's cover and lower bar
    for d in script["dropped"]:
        print(f"[Log] Dropped (not in the sources: {', '.join(d['unsupported'])}): {d['sentence'][:100]}")
    with open(os.path.join(session_dir, "script.json"), "w", encoding="utf-8") as f:
        json.dump(script, f, indent=1, ensure_ascii=False)
    print(f"[Log] Script: '{script['title']}', {len(script['sections'])} sections, "
          + (f"verified against {len(sources)} source(s)." if script["verified"] else "UNVERIFIED."))
    return script


def _narrator_tag(narrator, voice_sample, avatar, voice=None, language="en"):
    """What the narration is spoken with, as kept in voice_cache.json, so a redo with another narrator, another recording or another presenter
    voice speaks it again: "standard", "voice_server:own_<hash>.wav" (a person's recording) or "voice_server:voice_<edge voice>.wav"."""
    if narrator == "gemini":
        return f"gemini:{voice or 'Algieba'}"
    if narrator != "voice_server":
        return "standard"
    if voice_sample and os.path.isfile(voice_sample):
        import hashlib
        with open(voice_sample, "rb") as f:
            return "voice_server:own_" + hashlib.sha1(f.read()).hexdigest()[:12] + ".wav"
    if language != "en":
        return f"voice_server:sample_{language}.wav"
    from engine import avatars
    from engine.case_render import NARRATOR_VOICE
    copy = voice if voice in avatars.VOICES else (avatars.voice_for(avatar)[0] if avatar else NARRATOR_VOICE)
    return f"voice_server:voice_{copy}.wav"


def _narration(args, script, session_dir, resumed, avatar=None, narrator="standard", voice_sample=""):
    """([audio], [words]): the saved narration of a resumed session, else newly spoken (ElevenLabs when its key is set)."""
    from engine import case_render as cr
    if resumed:
        cached = cr.cached_voice(script, session_dir, _narrator_tag(narrator, voice_sample, avatar, _spoken_by(args, narrator), _language(script)))
        if cached:
            print("[Log] Reusing the saved narration (no new voice is made).")
            if narrator in ("gemini", "voice_server"):          # their word times were worked out here: work them out again from the same audio
                return cached[0], _retimed(script, session_dir, cached[0])
            return cached
        print("[Warning] The saved narration is missing, incomplete or was spoken another way; making it again.")
    if narrator != "voice_server":
        return _speak(args, script, session_dir, avatar, narrator, voice_sample)
    from engine import expressive_voice as ev, voice_server
    with voice_server.while_needed(ev.server_url()):              # started here when it must be, and stopped again before the render
        return _speak(args, script, session_dir, avatar, narrator, voice_sample)


def _retimed(script, session_dir, audios):
    """The saved narration's captions timed again (no new voice, no quota): a better timing step then reaches a run that is rendered again."""
    from engine import case_render as cr, expressive_voice as ev
    print("[Log] Timing the captions again from the saved audio.")
    words = []
    for i, (sec, audio) in enumerate(zip(script["sections"], audios), 1):
        subs = os.path.join(session_dir, f"subs_{i:02d}.json")
        timed = ev.timed(sec["narration"], audio, ev.hear)
        if timed:
            with open(subs, "w", encoding="utf-8") as f:
                json.dump(timed, f)
        words.append(cr.read_words(subs))
    return words


def _spoken_by(args, narrator):
    return (getattr(args, "gemini_voice", None) or "Algieba") if narrator == "gemini" else getattr(args, "voice", None)


def _language(script):
    from engine.expressive_voice import language_of
    return language_of(" ".join(str(s.get("narration") or "") for s in script["sections"]))


def _speak(args, script, session_dir, avatar, narrator, voice_sample):
    """The narration, newly spoken."""
    from engine import case_render as cr
    provider = getattr(args, "tts_provider", None)
    if provider in (None, "auto") and os.getenv("ELEVENLABS_API_KEY"):
        provider = "elevenlabs"
    elif provider == "auto":
        provider = None
    voice, edge_voice = getattr(args, "voice", None), None
    if avatar and not voice:                       # the presenter's own voice, so a man is not voiced by a woman (or the other way round)
        from engine import avatars
        edge_voice, eleven = avatars.voice_for(avatar)
        voice = eleven if provider == "elevenlabs" else edge_voice
        print(f"[Log] Voice: {avatars.VOICES[edge_voice][0]} (the presenter's voice).")
    expressive = None
    if narrator == "gemini":
        from engine import gemini_voice
        if gemini_voice.available():
            chosen = _spoken_by(args, narrator)

            def tell(text, audio, subs, sample=None, mood=None, first=False):
                return gemini_voice.speak(text, audio, subs, mood=mood, first=first, voice=chosen)
            expressive = {"speak": tell, "sample": None, "tag": f"gemini:{chosen}"}
            print(f"[Log] Narration: the Gemini storyteller ({chosen}); the narration text is sent to Google.")
            spoken = cr.speak_sections(script, session_dir, provider=provider, voice=voice, edge_voice=edge_voice, expressive=expressive,
                                       clone_voice=os.getenv("VOICE_CLONE_SAMPLE") or None)
            if cr.narrator_of(session_dir) != expressive["tag"]:
                print("[Warning] The storyteller voice could not finish, so the whole narration is made again with the standard voice (one voice per video).")
                return cr.speak_sections(script, session_dir, provider=provider, voice=voice, edge_voice=edge_voice, expressive=None,
                                         clone_voice=os.getenv("VOICE_CLONE_SAMPLE") or None)
            return spoken
        print("[Warning] narrator=gemini needs GEMINI_API_KEY; the standard voice is used.")
    if narrator == "voice_server":
        from engine import expressive_voice as ev
        if ev.available():
            from engine import avatars
            from engine.case_render import NARRATOR_VOICE
            language = _language(script)
            sample, tag = None, _narrator_tag(narrator, voice_sample, avatar, getattr(args, "voice", None), language)
            if voice_sample:
                try:
                    sample, copy = ev.own_sample(voice_sample, os.path.join(session_dir, "voice_samples")), "your recording"
                except RuntimeError as e:
                    print(f"[Warning] Your voice recording is not used ({e}); the presenter's voice is copied instead.")
            if not sample and language != "en":
                sample = ev.language_sample(language, os.path.join(session_dir, "voice_samples"))
                copy = f"a {language} sample"
                tag = f"voice_server:sample_{language}.wav"
            if not sample and language == "en":
                copy = edge_voice or (avatars.voice_for(avatar)[0] if avatar else NARRATOR_VOICE)
                sample = ev.sample_for(copy, os.path.join(session_dir, "voice_samples"))
                tag = f"voice_server:voice_{copy}.wav"
            expressive = {"speak": ev.speak, "sample": sample, "tag": tag}
            print(f"[Log] Narration: the local voice server, each section in its mood (voice copied from {copy}).")
        else:
            print(f"[Warning] narrator=voice_server, but no voice server answers at {ev.server_url()} (install it on the Voice-over card or with "
                  "`python -m engine.voice_server install`; a server at another address must already be running). The standard voice is used.")
    return cr.speak_sections(script, session_dir, provider=provider, voice=voice, edge_voice=edge_voice, expressive=expressive,
                             clone_voice=os.getenv("VOICE_CLONE_SAMPLE") or None)


def missing_animations(script, clips):
    """Titles of the sections that are one animation (scene "animation") but have no clip: without it such a section would be a bare title card."""
    if not clips:
        return []
    return [str(s.get("title", "")) for s, c in zip(script["sections"], clips) if s.get("scene") == "animation" and not c]


def _photo_presenter(avatar, audios, timing, session_dir, draft):
    """{image} or {video} for a realistic presenter: the still photo in a draft, the photo talking with the narration in a full render (made once
    per run with the optional talking-head add-on; without it, or if it fails, the still photo is shown and the run goes on)."""
    from engine import avatars, talking_head
    from engine import case_render as cr
    photo = avatars.photo_path(avatar, os.getcwd())
    if not photo:
        print(f"[Warning] The presenter's photo is missing (presenters/{avatar.get('photo')}); no presenter is shown.")
        return {}
    if draft:
        return {"image": photo}
    if not talking_head.installed():
        print("[Warning] The realistic presenter needs the talking-head add-on (python -m engine.talking_head install); the photo is shown still.")
        return {"image": photo}
    out = os.path.join(session_dir, "presenter_talking.mp4")
    if not os.path.isfile(out):
        voice = cr.join_audio(audios, timing, os.path.join(session_dir, "presenter_voice.mp3"))     # the narration alone, on the video's clock
        try:
            talking_head.make(photo, voice, out)
        except Exception as e:                       # the video still renders, with the still photo
            print(f"[Warning] The talking face could not be made ({str(e)[:200]}); the photo is shown still.")
            return {"image": photo}
    return {"video": out}


def run(args, target_bitrate=None, target_preset=None):
    from engine import case_render as cr

    opts = _options(args)
    if opts["news"]:
        given = _given(args)
        opts.update({k: v for k, v in NEWS_LOOK.items() if k not in given})
    os.environ["SHORTSFLOW_STORY_REVIEW"] = opts["story_review"]            # read by engine.case_story.reviewed
    formats = opts["formats"].split(",")
    draft = bool(opts["draft"])
    resume = opts["resume"]
    if resume:
        session_dir = resume
        try:
            with open(os.path.join(session_dir, "script.json"), encoding="utf-8") as f:
                script = json.load(f)
        except (OSError, ValueError):
            print(f"[Error] --case resume: no script.json in '{session_dir}'. Give the folder of an earlier CASE run.")
            sys.exit(2)
        print(f"--- CASE explainer, redoing the render of '{script.get('title', '')}' ({', '.join(formats)}{', draft' if draft else ''}) ---")
    else:
        session_dir = args.session_dir if getattr(args, "session_dir", None) else os.path.join("sessions", f"case_{int(time.time())}")
        os.makedirs(session_dir, exist_ok=True)
        if opts["news"] and not getattr(args, "prompt", None):
            from engine import news_feed
            found = news_feed.fetch_story(opts["news"])
            if not found:
                print(f"[Error] --case news={opts['news']}: no fresh, suitable story in the feeds right now (or none that was not used recently). Try again later or give --prompt and --sources.")
                sys.exit(2)
            args.prompt, args.sources = found[0], found[1]
            args._news = {"outlet": news_feed.outlet_name(found[1][0]), "date": news_feed.show_date(found[2])}
            news_feed.remember(found[0])
            print(f"[Log] NEWS: '{found[0]}' from {', '.join(found[1])}")
        topic = (getattr(args, "prompt", None) or getattr(args, "category", None) or "").strip()
        print(f"--- CASE explainer: '{topic}' ({opts['template']} template, {', '.join(formats)}{', draft' if draft else ''}) ---")
        script = _make_script(args, session_dir, opts)
        if opts["plan_only"]:
            print(f"[Log] Script written to {os.path.join(session_dir, 'script.json')}. Nothing was spoken or rendered (plan_only). "
                  f"Edit it if you like, then: --mode CASE --case resume={session_dir}")
            sys.exit(0)

    from engine import avatars
    avatar = avatars.load(opts["avatar"], os.getcwd())
    if opts["voice_sample"] and opts["narrator"] != "voice_server":
        print("[Warning] voice_sample is used only with narrator=voice_server (the local voice server copies it); it is ignored.")
    args.gemini_voice = opts["gemini_voice"]
    audios, words = _narration(args, script, session_dir, bool(resume), avatar, opts["narrator"], opts["voice_sample"])
    timing = cr.plan_timing([cr._duration(a) for a in audios])
    narration_warnings = cr.timing_warnings(words, [cr._duration(a) for a in audios], [x.get("title") for x in script["sections"]])
    for problem in narration_warnings:
        print(f"[Warning] Narration timing: {problem}")

    music = getattr(args, "music", None)
    if not music or not os.path.exists(music):
        from engine.light_music import ensure_track
        music = ensure_track()
    want_manim = bool(opts["manim"])
    choice = opts["background"]
    theme = opts["theme"]

    from engine.case_llm import make_ask
    ask_code = make_ask("You write Manim Community Edition code.", opts["llm"])
    ask_art = make_ask("You are an art director who picks icons for flat cartoon pictures.", opts["llm"])

    results, arts = [], {}
    for aspect in formats:
        tag = aspect.replace(":", "x")
        portrait = aspect == "9:16"
        # a draft never spends model calls on animations: it shows the ones a full run already made, and the plain scene otherwise
        clips = (cr.attach_clips(script, timing, session_dir, ask_code, portrait=portrait, scenes=("flow", "animation"), tag=tag, reuse=bool(resume) or draft,
                                 generate=not draft) if want_manim else None)
        lost = [] if draft else missing_animations(script, clips)
        if lost or (not clips and not draft and any(s.get("scene") == "animation" for s in script["sections"])):
            print(f"[Error] The animation could not be made for: {', '.join(lost) or 'this video'} (the model was busy or its scenes kept failing the checks; "
                  f"see the lines above). The script and the narration are saved: run again with --case resume={session_dir}")
            sys.exit(1)
        footage = cr.backgrounds_for(script, session_dir, aspect, choice, has_pexels=bool(os.getenv("PEXELS_API_KEY")),
                                     cartoon=opts["cartoon"], ask=ask_art)
        art = cr.attach_art(script, session_dir, aspect, opts["cartoon"], ask_art, words=words, timing=timing)
        arts[aspect] = art
        props = cr.build_props(script, timing, words, theme=theme, music_volume=0.2, clips=clips, footage=footage, portrait=portrait, avatar=avatar, transition=opts["transition"], art=art)
        voice_track = cr.join_audio(audios, timing, os.path.join(session_dir, f"voice_all_{tag}.mp3"),
                                    sfx=cr.sfx_for(props, os.path.join(session_dir, f"sfx_{tag}.wav")))
        if avatar and avatar["kind"] == "photo":
            props["avatar"] = dict(props["avatar"], **_photo_presenter(avatar, audios, timing, session_dir, draft))
        name = f"case_draft_{tag}.mp4" if draft else f"case_{tag}.mp4"
        out = cr.render_case(props, voice_track, os.path.join(session_dir, name), music_path=music, aspect=aspect,
                             scale=DRAFT_SCALE if draft else 1.0)
        results.append({"aspect": aspect, "file": out, "draft": draft})
        print(f"[Log] SUCCESS! {aspect} {'draft ' if draft else ''}video: {out}")

    from engine import case_report
    for path in case_report.write(session_dir, script, opts, arts, results, avatar, narration_warnings):      # what was decided, and a picture sheet of each video
        print(f"[Log] Review file: {path}")
    if not draft:
        with open(os.path.join(session_dir, "case.json"), "w", encoding="utf-8") as f:
            json.dump({"title": script["title"], "verified": script["verified"], "sources": script["sources"], "videos": results}, f, indent=1)
    sys.exit(0)
