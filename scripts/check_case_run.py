"""Gate for a finished case run (used by the daily explainer workflow): exit 1 unless the run is safe to keep.

    python scripts/check_case_run.py RUN_FOLDER [--min-seconds 20]

Fails when script.json is missing or not verified, when any sentence was dropped as "not in the sources", or when no finished video is longer than --min-seconds."""
import argparse
import glob
import json
import os
import subprocess
import sys


def video_seconds(path):
    import imageio_ffmpeg
    out = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", path], capture_output=True, text=True).stderr
    for line in out.splitlines():
        if "Duration:" in line:
            h, m, s = line.split("Duration:")[1].split(",")[0].strip().split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def problems(folder, min_seconds=20.0, seconds_of=video_seconds):
    """What is wrong with this run folder, as a list of plain sentences (empty when the run is fine)."""
    try:
        with open(os.path.join(folder, "script.json"), encoding="utf-8") as f:
            script = json.load(f)
    except (OSError, ValueError):
        return ["script.json is missing or unreadable"]
    out = []
    if not script.get("verified"):
        out.append("the script was not verified against its sources")
    if script.get("dropped"):
        out.append(f"{len(script['dropped'])} sentence(s) were dropped as not in the sources")
    videos = [p for p in glob.glob(os.path.join(folder, "case_*.mp4"))]
    if not videos:
        out.append("no finished video")
    elif max(seconds_of(p) for p in videos) < min_seconds:
        out.append(f"the video is shorter than {min_seconds:g} seconds")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--min-seconds", type=float, default=20.0)
    a = ap.parse_args(argv)
    found = problems(a.folder, a.min_seconds)
    for p in found:
        print("[check] " + p)
    if not found:
        print("[check] the run looks fine")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
