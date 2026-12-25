#!/usr/bin/env python3
"""Generate crisp, scene-aligned natural neural voiceover clips and exact timeline.json."""
from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path
import edge_tts

OUT_DIR = Path(__file__).resolve().parent / "out"
CLIPS_DIR = OUT_DIR / "vo_clips"
VOICE = "en-US-AndrewNeural"

SCENES = [
    ("hook", "Small Mac apps that feel like Apple built them in. Meet Hewad Studio.", 0.35, 0.28),
    ("edgedial", "EdgeDial turns your MacBook trackpad edges into tactile dials — glide for volume, brightness, and tabs, with crisp haptic ticks.", 0.12, 0.26),
    ("cornercraft", "CornerCraft slides your apps in from any screen corner at 120 hertz — no desktop switching.", 0.12, 0.24),
    ("keytapper", "KeyTapper gives any laptop rich, mechanical keyboard clicks.", 0.12, 0.24),
    ("solvnote", "And SolvNote is your private, local scratchpad — with instant inline math, checklists, and sketching.", 0.12, 0.30),
    ("manifesto", "Native. Local-first. Zero subscriptions. Pay once, own forever.", 0.12, 0.28),
    ("outro", "Try every app live in your browser, at Hewad Studio.", 0.14, 1.35),
]


def probe_duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ], text=True).strip()
    return float(out)


async def synth_clip(text: str, out_mp3: Path) -> None:
    voices_to_try = [VOICE, "en-US-GuyNeural", "en-US-ChristopherNeural"]
    last_err = None
    for attempt in range(4):
        v = voices_to_try[min(attempt, len(voices_to_try) - 1)]
        try:
            comm = edge_tts.Communicate(text, v, rate="+5%")
            await comm.save(str(out_mp3))
            if out_mp3.exists() and out_mp3.stat().st_size > 1000:
                return
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(1.0 + attempt * 0.8)
    raise RuntimeError(f"Failed TTS for {out_mp3.name}: {last_err}")


async def synth_all() -> None:
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    timeline = {}
    cursor = 0.0
    filter_parts = []
    inputs = []

    for idx, (key, text, lead_pad, trail_pad) in enumerate(SCENES):
        raw_mp3 = CLIPS_DIR / f"{idx:02d}_{key}_raw.mp3"
        clean_wav = CLIPS_DIR / f"{idx:02d}_{key}.wav"

        await synth_clip(text, raw_mp3)
        await asyncio.sleep(0.45)

        pad_ms = int(lead_pad * 1000)
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(raw_mp3),
            "-af", (
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04,"
                "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse,"
                f"adelay={pad_ms}|{pad_ms},apad=pad_dur={trail_pad}"
            ),
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
            str(clean_wav),
        ], check=True)

        dur = probe_duration(clean_wav)
        timeline[key] = {
            "start": round(cursor, 3),
            "speech_start": round(cursor + lead_pad, 3),
            "speech_end": round(cursor + dur - trail_pad, 3),
            "end": round(cursor + dur, 3),
            "duration": round(dur, 3),
            "text": text,
        }
        cursor += dur
        inputs.extend(["-i", str(clean_wav)])
        filter_parts.append(f"[{idx}:a]")

    master_vo = OUT_DIR / "voiceover_master.wav"
    concat_filter = "".join(filter_parts) + f"concat=n={len(SCENES)}:v=0:a=1[aout]"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", concat_filter,
        "-map", "[aout]",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(master_vo),
    ], check=True)

    total_dur = probe_duration(master_vo)
    payload = {"voice": VOICE, "total_duration": round(total_dur, 3), "scenes": timeline}
    (OUT_DIR / "timeline.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Master VO ready: {total_dur:.2f}s ({master_vo})")
    for k, info in timeline.items():
        print(f"  {k:12s}  {info['start']:5.2f}s -> {info['end']:5.2f}s  (speech {info['speech_start']:5.2f}s..{info['speech_end']:5.2f}s)")


if __name__ == "__main__":
    asyncio.run(synth_all())
