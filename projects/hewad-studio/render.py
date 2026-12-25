#!/usr/bin/env python3
"""Render Hewad Studio 1080p30 brand film: natural voiceover + tactile SFX + ducked ambient score."""
from __future__ import annotations

import json
import math
import random
import struct
import subprocess
import wave
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SCENE_HTML = ROOT / "scene.html"
OUT_DIR = ROOT / "out"
TIMELINE_PATH = OUT_DIR / "timeline.json"
VO_WAV = OUT_DIR / "voiceover_master.wav"
BED_SFX_WAV = OUT_DIR / "bed_and_sfx.wav"
AUDIO_MIX_WAV = OUT_DIR / "audio_master.wav"
AUDIO_PREVIEW_MP3 = OUT_DIR / "audio_preview.mp3"
VIDEO_OUT = OUT_DIR / "hewad-studio.mp4"

WIDTH = 1920
HEIGHT = 1080
FPS = 30
SR = 48000

PREVIEW_TIMES = [2.9, 6.6, 13.8, 18.5, 25.0, 31.2, 34.8]


def synthesize_bed_and_sfx(duration: float, out_wav: Path) -> None:
    """Create a subtle warm ambient synth bed + crisp tactile macOS SFX synced to every animation."""
    n = int(duration * SR)
    left = [0.0] * n
    right = [0.0] * n
    rng = random.Random(42)

    # 1) Subtle, modern Apple-style warm synth pad (kept tasteful so VO shines)
    chords = [
        (0.0, 11.11, [73.42, 110.0, 220.0, 261.63, 329.63]),    # Dm9
        (11.11, 20.55, [65.41, 98.0, 196.0, 246.94, 293.66]),   # Cmaj9
        (20.55, 26.86, [58.27, 87.31, 174.61, 220.0, 261.63]),  # Bbmaj7
        (26.86, 36.68, [73.42, 110.0, 220.0, 293.66, 329.63]),  # Dsus2 / open resolve
    ]
    for s, e, freqs in chords:
        i0 = max(0, int((s - 0.2) * SR))
        i1 = min(n, int((e + 0.4) * SR))
        for i in range(i0, i1):
            t = i / SR
            env_in = min(1.0, max(0.0, (t - (s - 0.2)) / 0.8))
            env_out = min(1.0, max(0.0, ((e + 0.4) - t) / 1.0))
            # Duck underneath speech, gently bloom on final outro lockup
            swell = 1.55 if t > 32.5 else 0.72
            lfo = 0.86 + 0.14 * math.sin(2.0 * math.pi * 0.4 * t)
            sl = sr_v = 0.0
            for idx, f in enumerate(freqs):
                w = 0.036 if idx < 2 else 0.022
                det = 1.002 if idx % 2 == 0 else 0.998
                sl += w * math.sin(2.0 * math.pi * f * t)
                sr_v += w * math.sin(2.0 * math.pi * (f * det) * t)
            g = env_in * env_out * lfo * swell
            left[i] += sl * g
            right[i] += sr_v * g

    # 2) Subtle deep sub-impacts on major act transitions & manifesto punches
    for hit_t, gain in [
        (0.05, 0.20), (4.14, 0.18), (11.11, 0.18), (16.91, 0.18),
        (20.55, 0.18), (26.98, 0.22), (28.01, 0.22), (29.11, 0.24),
        (30.31, 0.28), (32.38, 0.26),
    ]:
        i0 = int(hit_t * SR)
        i1 = min(n, int((hit_t + 0.55) * SR))
        for i in range(i0, i1):
            dt = (i - i0) / SR
            freq = 86.0 * math.exp(-dt * 6.0) + 42.0
            env = math.exp(-dt * 6.5) * min(1.0, dt / 0.008)
            v = math.sin(2.0 * math.pi * freq * dt) * env * gain
            left[i] += v
            right[i] += v

    # 3) EdgeDial tactile Force Touch haptic ticks (4.9s..7.2s & 7.9s..9.0s)
    tick_times = [4.9 + k * 0.24 for k in range(10)] + [7.9 + k * 0.26 for k in range(5)] + [9.6 + k * 0.28 for k in range(4)]
    for k, tt in enumerate(tick_times):
        i0 = int(tt * SR)
        i1 = min(n, int((tt + 0.035) * SR))
        pitch = 1650.0 + k * 42.0
        for i in range(i0, i1):
            dt = (i - i0) / SR
            env = math.exp(-dt * 155.0)
            sig = (math.sin(2.0 * math.pi * pitch * dt) * 0.65 + math.sin(2.0 * math.pi * 240.0 * dt) * 0.35) * env * 0.22
            left[i] += sig * 0.85
            right[i] += sig * 1.05

    # 4) CornerCraft 120 Hz silky air-whoosh (slide in 12.25s, slide out 15.42s)
    for wt, direction in [(12.25, 1), (15.42, -1)]:
        i0 = int(wt * SR)
        dur = 0.42
        i1 = min(n, int((wt + dur) * SR))
        lp = 0.0
        for i in range(i0, i1):
            dt = (i - i0) / SR
            p = dt / dur
            env = math.sin(math.pi * p) ** 1.6
            noise = rng.uniform(-1.0, 1.0)
            alpha = 0.04 + 0.14 * (p if direction > 0 else (1.0 - p))
            lp = lp + alpha * (noise - lp)
            v = lp * env * 0.28
            left[i] += v * (0.65 if direction > 0 else 1.15)
            right[i] += v * (1.15 if direction > 0 else 0.65)

    # 5) KeyTapper crisp mechanical keyboard switch thocks synced to H-E-W-A-D-SPACE
    key_hits = [
        (17.40, 1.00, -0.35),
        (17.78, 1.07, -0.15),
        (18.14, 0.96, 0.05),
        (18.50, 1.04, 0.20),
        (18.88, 1.10, 0.35),
        (19.34, 0.78, 0.00),  # Spacebar deeper thock
    ]
    for kt, pmul, pan in key_hits:
        i0 = int(kt * SR)
        i1 = min(n, int((kt + 0.085) * SR))
        pl = math.cos((pan + 1.0) * math.pi / 4.0)
        pr = math.sin((pan + 1.0) * math.pi / 4.0)
        for i in range(i0, i1):
            dt = (i - i0) / SR
            # Housing thock (190Hz) + tactile click transient (2900Hz) + tiny plastic snap noise
            thock = math.sin(2.0 * math.pi * (195.0 * pmul) * dt) * math.exp(-dt * 42.0) * 0.42
            click = math.sin(2.0 * math.pi * (2850.0 * pmul) * dt) * math.exp(-dt * 240.0) * 0.34
            snap = rng.uniform(-1.0, 1.0) * math.exp(-dt * 320.0) * 0.24
            s = (thock + click + snap) * 0.85
            left[i] += s * pl
            right[i] += s * pr

    # 6) SolvNote glass chimes (Auto Math pops & checkmarks) + Outro bloom chime
    chimes = [
        (22.40, 659.25, -0.2, 0.14),
        (23.80, 880.00, 0.25, 0.16),
        (24.40, 1046.50, 0.1, 0.11),
        (32.55, 587.33, -0.3, 0.14),
        (32.78, 880.00, 0.3, 0.14),
        (33.02, 1174.66, 0.0, 0.12),
    ]
    for ct, freq, pan, amp in chimes:
        i0 = int(ct * SR)
        i1 = min(n, int((ct + 1.2) * SR))
        pl = math.cos((pan + 1.0) * math.pi / 4.0)
        pr = math.sin((pan + 1.0) * math.pi / 4.0)
        for i in range(i0, i1):
            dt = (i - i0) / SR
            env = min(1.0, dt / 0.005) * math.exp(-dt * 4.2)
            tone = math.sin(2.0 * math.pi * freq * dt) + 0.3 * math.sin(2.0 * math.pi * freq * 2.0 * dt) * math.exp(-dt * 7.0)
            s = tone * env * amp
            left[i] += s * pl
            right[i] += s * pr

    # Write 16-bit stereo WAV
    fade_out_start = duration - 0.9
    buf = bytearray()
    for i in range(n):
        t = i / SR
        g = 1.0
        if t < 0.1:
            g = t / 0.1
        elif t > fade_out_start:
            g = max(0.0, (duration - t) / 0.9)
        lv = math.tanh(left[i] * g)
        rv = math.tanh(right[i] * g)
        buf.extend(struct.pack("<hh", int(lv * 30000), int(rv * 30000)))

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(buf))


def mix_audio(duration: float) -> None:
    """Mix natural neural voiceover with subtle studio EQ + ducked ambient bed & tactile SFX."""
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(VO_WAV),
        "-i", str(BED_SFX_WAV),
        "-filter_complex", (
            "[0:a]highpass=f=85,equalizer=f=3200:t=q:w=1.2:g=2.2,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120,volume=1.18[vo];"
            "[1:a]aecho=0.85:0.82:38:0.18,volume=0.68[bed];"
            "[vo][bed]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[mix]"
        ),
        "-map", "[mix]",
        "-t", f"{duration:.3f}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(AUDIO_MIX_WAV),
    ], check=True)

    # Also emit compact 96k MP3 for the live interactive HTML preview artifact
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(AUDIO_MIX_WAV),
        "-c:a", "libmp3lame", "-b:a", "96k",
        str(AUDIO_PREVIEW_MP3),
    ], check=True)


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
                (OUT_DIR / f"v2_preview_{t:.1f}s.jpg").write_bytes(jpg)
        browser.close()


def render_video() -> None:
    import multiprocessing as mp
    import shutil
    import tempfile

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tl = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    duration = float(tl["total_duration"])
    total_frames = int(round(duration * FPS))

    if not (AUDIO_MIX_WAV.exists() and AUDIO_PREVIEW_MP3.exists()):
        print(f"[render] Synthesizing ambient score + tactile SFX ({duration:.2f}s)…", flush=True)
        synthesize_bed_and_sfx(duration, BED_SFX_WAV)
        print("[render] Mixing natural voiceover + SFX + score…", flush=True)
        mix_audio(duration)
    else:
        print("[render] Reusing existing mastered voiceover + SFX audio…", flush=True)

    preview_indices = [int(round(pt * FPS)) for pt in PREVIEW_TIMES]
    frames_dir = Path(tempfile.mkdtemp(prefix="hewad-frames-"))
    workers = 4
    chunk = (total_frames + workers - 1) // workers
    tasks = []
    for w in range(workers):
        s = w * chunk
        e = min(total_frames, s + chunk)
        if s < e:
            tasks.append((s, e, SCENE_HTML.as_uri(), str(frames_dir), preview_indices))

    print(f"[render] Rendering {total_frames} 1080p frames across {len(tasks)} parallel Chrome workers…", flush=True)
    try:
        with mp.Pool(len(tasks)) as pool:
            pool.map(_render_chunk, tasks)

        print("[render] Encoding H.264 + AAC stereo MP4…", flush=True)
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

    print(f"[render] Done -> {VIDEO_OUT} ({VIDEO_OUT.stat().st_size / (1024*1024):.2f} MB)", flush=True)


if __name__ == "__main__":
    render_video()
