"""Where a game recording is not play: pause menu, map / settings screens, loading and black screens.

A vision model (Gemini with a key, else local Ollama) looks at numbered sheets of frames taken every few seconds; a menu keeps its
side panel pixel for pixel, so the flagged frames that share one give the exact start and end. Black screens need no model.
"""
import json
import os
import re
import subprocess
import tempfile
import time

STEP = 5.0             # seconds between the frames the model looks at
PER_SHEET = 36
FPS = 2                # samples a second for the exact edges
PANEL = 24             # columns (of 96) at the left edge where a menu keeps its panel
SAME_PANEL = 6.0       # mean grey difference under which two panels are the same one

# asked for the frames that are "not play", the model listed all 36; asked what a menu looks like, with "most are gameplay", it is exact
PROMPT = ("This image is a grid of small screenshots from a video-game recording, 6 per row, each numbered in its top left corner. "
          "Look for screenshots of a PAUSE MENU (a side panel with a list such as Map, Settings), a full-screen map, a loading screen "
          "or a plain black screen. Most screenshots are normal gameplay (cutscenes, dialogue and a phone or shop screen inside the game "
          "too): do not list those. Reply with only the numbers of the menu / map / loading / black screenshots, comma separated, or NONE.")


def parse_numbers(answer, count):
    """Frame numbers (1..count) named in the model's answer."""
    return sorted({n for n in map(int, re.findall(r"\d+", str(answer or ""))) if 1 <= n <= count})


def merge(spans, gap=1.0):
    out = []
    for a, b in sorted(spans):
        if out and a - out[-1][1] <= gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def kept(duration, dead, shortest=3.0):
    """The pieces of [0, duration] that are left once the dead spans are taken out (pieces under `shortest` seconds go too)."""
    out, t = [], 0.0
    for a, b in merge(dead) + [(duration, duration)]:
        if min(a, duration) - t >= shortest:
            out.append((round(t, 2), round(min(a, duration), 2)))
        t = max(t, b)
    return out


def spans_from_frames(frames, flagged, step=STEP, fps=FPS):
    """Dead spans from grey frames (n, 54, 96) at `fps` and the frame indexes the model flagged."""
    import numpy as np
    dead = (frames.mean(axis=(1, 2)) < 22) & (frames.std(axis=(1, 2)) < 8)        # black
    panels = frames[:, :, :PANEL]
    loose = []
    for i in flagged:
        same = [j for j in flagged if np.abs(panels[i] - panels[j]).mean() < SAME_PANEL]
        if len(same) >= 3 and panels[i].std() > 3:        # a panel seen again and again: every frame that shows it is the menu
            dead |= np.abs(panels - panels[i]).mean(axis=(1, 2)) < SAME_PANEL
        else:
            loose.append((max(0.0, i / fps - step / 2), i / fps + step / 2))
    edges = np.flatnonzero(np.diff(np.concatenate([[0], dead.astype(np.int8), [0]])))
    exact = [(max(0.0, a / fps - 0.5), b / fps + 0.5) for a, b in zip(edges[::2], edges[1::2])]        # 0.5 s: the fade in and out
    return merge(exact + loose)


def _grey_frames(video, ffmpeg):
    import numpy as np
    r = subprocess.run([ffmpeg, "-v", "error", "-i", video, "-vf", f"fps={FPS},scale=96:54,format=gray",
                        "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    n = len(r.stdout) // (96 * 54)
    return np.frombuffer(r.stdout[: n * 96 * 54], dtype=np.uint8).reshape(n, 54, 96).astype(np.float32)


def _sheets(video, ffmpeg):
    """[(jpeg bytes, how many frames)]: 6x6 grids of the frames taken every STEP seconds, numbered from 1 on each sheet."""
    from io import BytesIO
    from PIL import Image, ImageDraw
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([ffmpeg, "-v", "error", "-i", video, "-vf", f"fps=1/{STEP:g}:round=down:start_time=0,scale=384:216",
                        "-q:v", "4", os.path.join(folder, "%05d.jpg")], capture_output=True)
        names = sorted(os.listdir(folder))
        for k in range(0, len(names), PER_SHEET):
            group = names[k:k + PER_SHEET]
            sheet = Image.new("RGB", (384 * 6, 216 * 6))
            draw = ImageDraw.Draw(sheet)
            for i, name in enumerate(group):
                x, y = (i % 6) * 384, (i // 6) * 216
                with Image.open(os.path.join(folder, name)) as im:
                    sheet.paste(im, (x, y))
                draw.rectangle([x, y, x + 44, y + 22], fill="black")
                draw.text((x + 8, y + 5), str(i + 1), fill="yellow")
            buf = BytesIO()
            sheet.save(buf, "JPEG", quality=80)
            yield buf.getvalue(), len(group)


def find(video, output_dir, ask=None, model=None):
    """[(start, end)] seconds of `video` that are not play, cached in output_dir/dead_screens.json."""
    cache = os.path.join(output_dir, "dead_screens.json")
    ident = [os.path.basename(video), os.path.getsize(video)]
    try:
        with open(cache, "r", encoding="utf-8") as f:
            saved = json.load(f)
        if saved["video"] == ident:
            return [tuple(s) for s in saved["dead"]]
    except (OSError, ValueError, KeyError):
        pass
    from engine.broll import _ffmpeg
    ffmpeg = _ffmpeg()
    if ask is None:
        from engine.visual_context import choose_backend
        model, ask, label = choose_backend()
        if model:
            print(f"[Log] Looking for menus and loading screens with {label}.")
    flagged, missed = [], 0
    if model and ask:
        for k, (jpeg, count) in enumerate(_sheets(video, ffmpeg)):
            answer = ""
            for wait in (0, 20, 60):
                time.sleep(wait)
                answer = ask([jpeg], model, "", prompt=PROMPT)
                if answer:
                    break
            missed += not answer
            flagged += [int((k * PER_SHEET + n - 1) * STEP * FPS) for n in parse_numbers(answer, count)]
    else:
        print("[Warning] No vision model: only black screens can be found, menus will stay in.")
    frames = _grey_frames(video, ffmpeg)
    dead = spans_from_frames(frames, [i for i in flagged if i < len(frames)])
    if missed:
        print(f"[Warning] The vision model did not answer for {missed} stretch(es); a menu there will stay in.")
    elif model:
        with open(cache, "w", encoding="utf-8") as f:
            json.dump({"video": ident, "dead": dead}, f)
    print(f"[Log] Not play: {len(dead)} stretch(es), {sum(b - a for a, b in dead):.0f}s (menus, loading, black).")
    return dead
