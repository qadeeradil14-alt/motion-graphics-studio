#!/usr/bin/env python3
"""Extract BPM, beat timestamps, frame indices, and onset peaks using librosa."""
from __future__ import annotations

import argparse
import json
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", help="Path to audio file (mp3, wav, m4a, etc.)")
    parser.add_argument("--fps", type=float, default=30.0, help="Target video frame rate (default: 30)")
    args = parser.parse_args()

    try:
        import librosa
    except ImportError:
        print("Error: librosa is not installed. Run: pip install librosa soundfile", file=sys.stderr)
        return 1

    y, sr = librosa.load(args.audio, sr=None)
    duration = float(librosa.get_duration(y=y, sr=sr))
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    onset_frames = librosa.onset.onset_detect(y=y, sr=sr)
    onset_times = librosa.frames_to_time(onset_frames, sr=sr)

    bpm = float(tempo[0]) if hasattr(tempo, "__len__") else float(tempo)
    payload = {
        "audio": args.audio,
        "sample_rate": int(sr),
        "duration_sec": round(duration, 3),
        "fps": args.fps,
        "bpm": round(bpm, 2),
        "beats": [
            {"index": i, "time_sec": round(float(t), 4), "frame": int(round(float(t) * args.fps))}
            for i, t in enumerate(beat_times)
        ],
        "onsets_sec": [round(float(t), 4) for t in onset_times],
    }
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
