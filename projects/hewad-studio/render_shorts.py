#!/usr/bin/env python3
"""Render native 9:16 (1080x1920 @ 30fps) YouTube Shorts version using 4 parallel Chrome workers."""
from __future__ import annotations

import json
import multiprocessing as mp
import shutil
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SCENE_HTML = ROOT / "scene_shorts.html"
OUT_DIR = ROOT / "out"
TIMELINE_PATH = OUT_DIR / "timeline.json"
AUDIO_MIX_WAV = OUT_DIR / "audio_master.wav"
VIDEO_OUT = OUT_DIR / "hewad-studio-shorts.mp4"

WIDTH = 1080
HEIGHT = 1920
FPS = 30
PREVIEW_TIMES = [2.9, 6.6, 13.8, 18.5, 25.0, 31.2, 34.8]


def _render_chunk(args: tuple[int, int, str, str, list[int]]) -> None:
    start_idx, end_idx, scene_uri, frames_dir, preview_indices = args
    frames_path = Path(frames_dir)
    preview_set = set(preview_indices)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-gpu-sandbox"],
        )
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
        page.goto(scene_uri, wait_until="load")
        for idx in range(start_idx, end_idx):
            t = idx / FPS
            page.evaluate("t => window.renderAt(t)", t)
            jpg = page.screenshot(type="jpeg", quality=95)
            (frames_path / f"frame_{idx:05d}.jpg").write_bytes(jpg)
            if idx in preview_set:
                (OUT_DIR / f"shorts_preview_{t:.1f}s.jpg").write_bytes(jpg)
        browser.close()


def main() -> None:
    tl = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    duration = float(tl["total_duration"])
    total_frames = int(round(duration * FPS))
    preview_indices = [int(round(pt * FPS)) for pt in PREVIEW_TIMES]

    frames_dir = Path(tempfile.mkdtemp(prefix="hewad-shorts-"))
    workers = 4
    chunk = (total_frames + workers - 1) // workers
    tasks = []
    for w in range(workers):
        s = w * chunk
        e = min(total_frames, s + chunk)
        if s < e:
            tasks.append((s, e, SCENE_HTML.as_uri(), str(frames_dir), preview_indices))

    print(f"[shorts] Rendering {total_frames} vertical 1080x1920 frames across {len(tasks)} workers…", flush=True)
    try:
        with mp.Pool(len(tasks)) as pool:
            pool.map(_render_chunk, tasks)

        print("[shorts] Encoding H.264 + AAC stereo MP4…", flush=True)
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", str(FPS),
            "-i", str(frames_dir / "frame_%05d.jpg"),
            "-i", str(AUDIO_MIX_WAV),
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            "-shortest",
            str(VIDEO_OUT),
        ], check=True)
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)

    print(f"[shorts] Done -> {VIDEO_OUT} ({VIDEO_OUT.stat().st_size / (1024*1024):.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
