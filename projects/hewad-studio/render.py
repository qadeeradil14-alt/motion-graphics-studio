#!/usr/bin/env python3
"""Deterministic 1080p30 renderer + procedural stereo audio synth for Hewad Studio."""
from __future__ import annotations

import math
import struct
import subprocess
import wave
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SCENE_HTML = ROOT / "scene.html"
OUT_DIR = ROOT / "out"
VIDEO_OUT = OUT_DIR / "hewad-studio.mp4"
AUDIO_RAW = OUT_DIR / "score_raw.wav"

WIDTH = 1920
HEIGHT = 1080
FPS = 30
DURATION = 12.0
TOTAL_FRAMES = int(FPS * DURATION)
SAMPLE_RATE = 48000

PREVIEW_TIMES = [1.3, 3.9, 4.9, 7.6, 10.4]


def synthesize_audio(path: Path) -> None:
    """Generate a warm cinematic stereo synth pad + beat-synced harmonic chimes + soft swells."""
    n_samples = int(DURATION * SAMPLE_RATE)
    left = [0.0] * n_samples
    right = [0.0] * n_samples

    # Warm D-minor9 / Fmaj7 chord progression (Hz)
    # 0.0-5.5s: D2, A2, F3, A3, C4, E4
    # 5.5-9.0s: Bb1, F2, D3, A3, C4, F4
    # 9.0-12.0s: D2, A2, D3, F#3/A3 open fifth shimmer -> A3, D4, E4
    chords = [
        (0.0, 5.5, [73.42, 110.0, 174.61, 220.0, 261.63, 329.63]),
        (5.5, 9.0, [58.27, 87.31, 146.83, 220.0, 261.63, 349.23]),
        (9.0, 12.0, [73.42, 110.0, 146.83, 220.0, 293.66, 329.63]),
    ]

    # 1) Ambient stereo pad
    for start, end, freqs in chords:
        i0 = max(0, int((start - 0.15) * SAMPLE_RATE))
        i1 = min(n_samples, int((end + 0.35) * SAMPLE_RATE))
        for i in range(i0, i1):
            t = i / SAMPLE_RATE
            env_in = min(1.0, max(0.0, (t - (start - 0.15)) / 0.65))
            env_out = min(1.0, max(0.0, ((end + 0.35) - t) / 0.85))
            env = env_in * env_out
            # Gentle LFO breathing
            lfo = 0.82 + 0.18 * math.sin(2.0 * math.pi * 0.5 * t)
            sl = 0.0
            sr = 0.0
            for idx, f in enumerate(freqs):
                w = 0.055 if idx < 2 else 0.032
                detune = 1.0 + (0.0022 if idx % 2 == 0 else -0.0022)
                p1 = 2.0 * math.pi * f * t
                p2 = 2.0 * math.pi * (f * detune) * t
                sl += w * (math.sin(p1) + 0.22 * math.sin(2.0 * p1))
                sr += w * (math.sin(p2) + 0.22 * math.sin(2.0 * p2))
            left[i] += sl * env * lfo
            right[i] += sr * env * lfo

    # 2) Sub-bass impact hits on major act transitions
    for hit_t, gain in [(0.05, 0.32), (2.5, 0.28), (5.5, 0.30), (9.0, 0.36)]:
        i0 = int(hit_t * SAMPLE_RATE)
        dur = 0.75
        i1 = min(n_samples, int((hit_t + dur) * SAMPLE_RATE))
        for i in range(i0, i1):
            dt = (i - i0) / SAMPLE_RATE
            freq = 92.0 * math.exp(-dt * 5.2) + 46.0
            env = math.exp(-dt * 5.5) * min(1.0, dt / 0.008)
            val = math.sin(2.0 * math.pi * freq * dt) * env * gain
            left[i] += val
            right[i] += val

    # 3) Musical glass-pluck chimes synced to visual beats
    chimes = [
        # Act 1 ignition shimmer
        (0.30, 587.33, -0.35, 0.11),
        (0.55, 880.00, 0.35, 0.11),
        # Act 2 manifesto words ("craft", "code", "move")
        (2.75, 523.25, -0.4, 0.13),
        (3.40, 659.25, 0.1, 0.13),
        (4.10, 783.99, 0.45, 0.14),
        # Act 3 three pillar reveals (Clarity, Craft, Momentum)
        (5.68, 587.33, -0.5, 0.14),
        (6.28, 698.46, 0.0, 0.14),
        (6.88, 880.00, 0.5, 0.15),
        # Act 4 signature chord bloom
        (9.02, 587.33, -0.3, 0.14),
        (9.18, 880.00, 0.3, 0.13),
        (9.38, 1174.66, 0.0, 0.11),
    ]
    for c_t, freq, pan, amp in chimes:
        i0 = int(c_t * SAMPLE_RATE)
        dur = 1.4
        i1 = min(n_samples, int((c_t + dur) * SAMPLE_RATE))
        pan_l = math.cos((pan + 1.0) * math.pi / 4.0)
        pan_r = math.sin((pan + 1.0) * math.pi / 4.0)
        for i in range(i0, i1):
            dt = (i - i0) / SAMPLE_RATE
            attack = min(1.0, dt / 0.006)
            decay = math.exp(-dt * 3.8)
            tone = (
                math.sin(2.0 * math.pi * freq * dt)
                + 0.35 * math.sin(2.0 * math.pi * freq * 2.0 * dt) * math.exp(-dt * 6.0)
                + 0.12 * math.sin(2.0 * math.pi * freq * 3.0 * dt) * math.exp(-dt * 9.0)
            )
            s = tone * attack * decay * amp
            left[i] += s * pan_l
            right[i] += s * pan_r

    # 4) Global soft fade-in/out & gentle soft-clipping limiter
    fade_out_start = DURATION - 0.85
    frames = bytearray()
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        g = 1.0
        if t < 0.12:
            g = t / 0.12
        elif t > fade_out_start:
            g = max(0.0, (DURATION - t) / 0.85)
        l_val = math.tanh(left[i] * g * 1.15)
        r_val = math.tanh(right[i] * g * 1.15)
        frames.extend(struct.pack("<hh", int(l_val * 30000), int(r_val * 30000)))

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(frames))


def render_video() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("[render] Synthesizing beat-synced stereo audio…", flush=True)
    synthesize_audio(AUDIO_RAW)

    preview_frames = {int(round(t * FPS)): t for t in PREVIEW_TIMES}

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "png", "-framerate", str(FPS), "-i", "-",
        "-i", str(AUDIO_RAW),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-af", "aecho=0.8:0.88:42:0.22,alimiter=limit=0.95",
        "-movflags", "+faststart",
        "-shortest",
        str(VIDEO_OUT),
    ]
    print(f"[render] Rendering {TOTAL_FRAMES} deterministic frames ({WIDTH}x{HEIGHT} @ {FPS}fps)…", flush=True)
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-gpu-sandbox"],
        )
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
        page.goto(SCENE_HTML.as_uri(), wait_until="load")

        for frame_idx in range(TOTAL_FRAMES):
            t = frame_idx / FPS
            page.evaluate("t => window.renderAt(t)", t)
            png_bytes = page.screenshot(type="png")
            proc.stdin.write(png_bytes)
            if frame_idx in preview_frames:
                preview_path = OUT_DIR / f"preview_{preview_frames[frame_idx]:.1f}s.png"
                preview_path.write_bytes(png_bytes)
            if (frame_idx + 1) % 90 == 0:
                print(f"[render] {frame_idx + 1}/{TOTAL_FRAMES} frames complete", flush=True)

        browser.close()

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg exited with code {rc}")
    AUDIO_RAW.unlink(missing_ok=True)
    print(f"[render] Done -> {VIDEO_OUT} ({VIDEO_OUT.stat().st_size / 1024:.1f} KB)", flush=True)


if __name__ == "__main__":
    render_video()
