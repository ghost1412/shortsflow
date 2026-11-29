"""Offline active-speaker benchmark: how much of the talking time does the camera show the person who talks?

    python scripts/speaker_bench.py record VIDEO START END OUT.json --truth "0-8.4:R,8.9-21.2:L"
        samples the clip once (faces, mouth motion, loudness, pitch: CPU only, about a minute) and saves NUMBERS ONLY (no footage) with the people's turns
    python scripts/speaker_bench.py replay tests/data/speaker_*.json
        replays the decision and shot rules on the saved numbers in seconds and prints, per clip: time on the person who talks, on the wrong person,
        on the split view, and in no talker's turn. Change a rule, run it again, compare.

The truth is "from-to:SLOT" in seconds from the clip's start, L or R, for the stretches where one person talks (leave out the pauses and the overlaps).
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def parse_truth(text, length):
    """[(start, end, slot)] from "0-8.4:R,8.9-end:L" (the word end means the clip's length)."""
    out = []
    for part in str(text).split(","):
        span, slot = part.strip().rsplit(":", 1)
        a, b = span.split("-", 1)
        out.append((float(a), length if b.strip() == "end" else float(b), slot.strip().upper()))
    return out


def record(video, start, end, out_path, truth):
    import imageio_ffmpeg
    from engine import speaker_focus as sf
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    samples, cx = sf._sample_faces(video, start, end, sf.SAMPLE_FPS)
    env = sf._audio_envelope(video, start, end, sf.SAMPLE_FPS, ffmpeg)
    f0 = sf._pitch_track(video, start, end, sf.SAMPLE_FPS, ffmpeg)
    data = {"length": end - start, "fps": sf.SAMPLE_FPS, "cx": cx, "truth": truth,
            "samples": [{"t": round(float(s["t"]), 3), "faces": {k: round(float(v), 5) for k, v in s["faces"].items()}} for s in samples],
            "env": None if env is None else [round(float(x), 4) for x in env],
            "f0": None if f0 is None else [None if x != x else round(float(x), 1) for x in f0]}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    print(f"saved {len(samples)} samples to {out_path}")


def shots_of(data, turns=True):
    """The shots the current rules make from the saved numbers of one clip (`turns` False leaves the who-asked-who-answers rule out, to compare)."""
    import numpy as np
    from engine import speaker_focus as sf
    samples = data["samples"]
    env = None if data.get("env") is None else np.array(data["env"], dtype=float)
    f0 = None if data.get("f0") is None else np.array([np.nan if x is None else x for x in data["f0"]], dtype=float)
    decisions = sf.decide_speakers(samples, env, f0)
    if turns and data.get("words"):
        decisions = sf.apply_turns([s["t"] for s in samples], decisions, sf.turn_windows(data["words"]))
    return sf.shots_from_decisions([s["t"] for s in samples], decisions, data["length"])


def score(shots, truth, length, step=0.1):
    """Seconds of talking time with the camera on the person who talks, on the other person, on the split view, and the seconds outside every turn."""
    totals = {"right": 0.0, "wrong": 0.0, "split": 0.0}
    t = 0.0
    while t < length:
        who = next((slot for a, b, slot in truth if a <= t < b), None)
        shot = next((s for s in shots if s["start"] <= t < s["end"]), None)
        if who and shot:
            key = "split" if shot["target"] == "split" else ("right" if shot["target"] == who else "wrong")
            totals[key] += step
        t += step
    talk = sum(totals.values()) or 1.0
    return {k: round(v, 1) for k, v in totals.items()} | {"talk": round(talk, 1), "right_pct": round(100 * totals["right"] / talk), "wrong_pct": round(100 * totals["wrong"] / talk)}


def replay(paths):
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        import contextlib
        import io
        for turns in (False, True):
            with contextlib.redirect_stdout(io.StringIO()):
                shots = shots_of(data, turns=turns)
            result = score(shots, [tuple(x) for x in data["truth"]], data["length"])
            label = ("with turns" if turns else "no turns").ljust(10)
            print(os.path.basename(path)[:22].ljust(23), label, json.dumps(result), "shots:", " ".join(f"{s['target']}@{s['start']:.1f}" for s in shots))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("video")
    r.add_argument("start", type=float)
    r.add_argument("end", type=float)
    r.add_argument("out")
    r.add_argument("--truth", required=True)
    p = sub.add_parser("replay")
    p.add_argument("files", nargs="+")
    a = ap.parse_args()
    if a.cmd == "record":
        record(a.video, a.start, a.end, a.out, parse_truth(a.truth, a.end - a.start))
    else:
        replay(a.files)


if __name__ == "__main__":
    main()
