"""Upload a finished case run to YouTube (the daily explainer workflow, after scripts/check_case_run.py passed).

    python scripts/post_case_run.py sessions/weekly_case [--privacy public]
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def details(script):
    """(title, description, tags) of a finished script.json: the sources are linked and the video says it was made by AI."""
    from engine.platform_limits import LIMITS, truncate_words
    title = truncate_words(str(script.get("title") or "Explained").strip(), LIMITS["youtube"]["title"])
    links = [s.get("ref", "") for s in script.get("sources", []) if str(s.get("ref", "")).startswith("http")]
    parts = [str(script.get("hook") or "").strip(), "Sources:\n" + "\n".join(links)]
    if any("wikipedia.org" in link for link in links):
        parts.append("Wikipedia text is available under CC BY-SA 4.0.")
    parts.append("The script was written by AI from these sources and is read by a computer voice. Made with ShortsFlow.\n\n#Shorts")
    return title, "\n\n".join(p for p in parts if p), ["explainer", "science", "learning"]


def main(argv=None, uploader=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    ns = ap.parse_args(argv)
    videos = sorted(glob.glob(os.path.join(ns.folder, "case_9x16.mp4"))) or sorted(glob.glob(os.path.join(ns.folder, "case_*.mp4")))
    if not videos:
        print("[post] No finished video.")
        return 1
    with open(os.path.join(ns.folder, "script.json"), encoding="utf-8") as f:
        title, description, tags = details(json.load(f))
    if uploader is None:
        from engine.social_gen import YouTubeUploader
        uploader = YouTubeUploader()
    if not uploader.authenticate():
        print("[post] YouTube sign-in failed.")
        return 1
    video_id = uploader.upload_video(videos[0], title, description, tags, privacy=ns.privacy)
    if not video_id:
        return 1
    print(f"[post] https://youtu.be/{video_id} ({ns.privacy}): {title}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
