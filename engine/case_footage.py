"""Stock footage for the sections of a case explainer: one short Pexels clip per section, shown dimmed behind the drawn scene.

Only the search words leave the PC (the section's `footage` phrase). Clips are cached by phrase, so a re-run downloads nothing.
Needs PEXELS_API_KEY; without it, or when nothing is found, the section keeps its plain background.
"""
import hashlib
import os
import re

API = "https://api.pexels.com/videos/search"


def pick_link(files, want_width=1280):
    """The download link of the clip file closest to `want_width` wide (4K is slow to fetch and gains nothing behind a dimmed scene),
    None when the list holds no usable file."""
    sized = [f for f in files or [] if f.get("link") and f.get("width") and str(f.get("file_type", "video/mp4")).endswith("mp4")]
    if not sized:
        return None
    return min(sized, key=lambda f: (abs(int(f["width"]) - want_width), int(f["width"]) < want_width))["link"]


_SMALL = {"a", "an", "the", "of", "in", "on", "at", "to", "and", "with", "over", "for", "by", "from", "view", "close", "up", "shot", "slow", "motion", "video", "stock"}


def _stem(word):
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def relevance(query, page_url):
    """How many of the query's content words appear in a Pexels page address ("blue-sky-over-a-field-3195394"): 0 means the clip is
    probably about something else (a portrait found for "history", an ocean for "air")."""
    want = {_stem(w) for w in re.findall(r"[a-z]+", str(query).lower()) if w not in _SMALL}
    slug = str(page_url).rstrip("/").rsplit("/", 1)[-1]
    have = {_stem(w) for w in re.findall(r"[a-z]+", slug.lower())}
    return len(want & have)


def cache_path(cache_dir, query, orientation):
    key = hashlib.sha1(f"{query.lower().strip()}|{orientation}".encode("utf-8")).hexdigest()[:10]
    slug = re.sub(r"[^a-z0-9]+", "_", query.lower()).strip("_")[:30]
    return os.path.join(cache_dir, f"{slug}_{orientation}_{key}.mp4")


def fetch(query, cache_dir, orientation="landscape", api_key=None, get=None, max_seconds=30):
    """(path, seconds) of a clip for `query`, None when there is no key, no result or the download fails. `get` replaces requests.get."""
    query = " ".join(str(query or "").split())
    api_key = api_key or os.getenv("PEXELS_API_KEY", "")
    if not query or not api_key:
        return None
    if get is None:
        import requests
        get = requests.get
    path = cache_path(cache_dir, query, orientation)
    meta = path + ".len"
    if os.path.exists(path) and os.path.exists(meta):
        try:
            return path, float(open(meta, encoding="utf-8").read())
        except (OSError, ValueError):
            pass
    try:
        r = get(API, params={"query": query, "per_page": 8, "orientation": orientation, "size": "medium"},
                headers={"Authorization": api_key}, timeout=20)
        r.raise_for_status()
        videos = [v for v in r.json().get("videos", []) if 4 <= float(v.get("duration") or 0) <= max_seconds]
        # the best match first; a clip whose page address shares no word with the search is left out (a plain background beats an unrelated picture)
        videos = [v for score, _, v in sorted(((relevance(query, v.get("url", "")), i, v) for i, v in enumerate(videos)), key=lambda x: (-x[0], x[1])) if score > 0]
        if not videos:
            print(f"[Log] Stock footage: no clip fits '{query}'; the section keeps its plain background.")
        for v in videos:
            link = pick_link(v.get("video_files"), 1280 if orientation == "landscape" else 720)
            if not link:
                continue
            data = get(link, timeout=60)
            data.raise_for_status()
            os.makedirs(cache_dir, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data.content)
            with open(meta, "w", encoding="utf-8") as f:
                f.write(str(float(v["duration"])))
            return path, float(v["duration"])
    except Exception as e:
        print(f"[Warning] Stock footage for '{query}' failed ({str(e)[:100]}).")
    return None


PHOTO_API = "https://api.pexels.com/v1/search"


def fetch_image(query, cache_dir, orientation="landscape", api_key=None, get=None):
    """Path of a stock photo for `query` (Pexels), None when there is no key, no result or the download fails. `get` replaces requests.get.
    Landscape asks for the 1880-pixel-wide size, portrait for the 800 x 1200 one."""
    query = " ".join(str(query or "").split())
    api_key = api_key or os.getenv("PEXELS_API_KEY", "")
    if not query or not api_key:
        return None
    if get is None:
        import requests
        get = requests.get
    path = cache_path(cache_dir, query, orientation + "_photo").replace(".mp4", ".jpg")
    if os.path.exists(path):
        return path
    try:
        r = get(PHOTO_API, params={"query": query, "per_page": 6, "orientation": orientation}, headers={"Authorization": api_key}, timeout=20)
        r.raise_for_status()
        for photo in r.json().get("photos", []):
            src = photo.get("src") or {}
            link = src.get("large2x" if orientation == "landscape" else "portrait") or src.get("large")
            if not link:
                continue
            data = get(link, timeout=60)
            data.raise_for_status()
            os.makedirs(cache_dir, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data.content)
            return path
    except Exception as e:
        print(f"[Warning] Stock photo for '{query}' failed ({str(e)[:100]}).")
    return None
