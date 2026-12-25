# Motion Graphics Studio

A unified code-driven motion graphics, 3D animation, VFX, and video production workspace combining all 7 open-source GitHub repositories featured in *EverydayAI School*'s **"I Gave FREE Antigravity 7 GitHub Repos. It Became a Motion Graphics Studio"** (`https://youtu.be/1Qt4T7rUGLY`).

## Included Repositories (`repos/`)

| # | Repo | Role in the Studio | Stack |
|---|---|---|---|
| 1 | [`patch-gg/pixelfx`](https://github.com/patch-gg/pixelfx) | 244 procedural pixel-art VFX & sprite animations (color + additive light buffers) + skill | Node.js (zero deps) |
| 2 | [`Vincentwei1021/video-shotcraft`](https://github.com/Vincentwei1021/video-shotcraft) | Cinematic Remotion product promo skill: 124 shot recipes, 150 motion previews, beat sync, SFX & Motion Workbench | TypeScript / Remotion |
| 3 | [`ManimCommunity/manim`](https://github.com/ManimCommunity/manim) | Mathematical, vector, diagram, and technical explainer animations | Python / Cairo / FFmpeg |
| 4 | [`ahujasid/mcp-for-blender`](https://github.com/ahujasid/mcp-for-blender) | MCP server + Blender addon to build, light, and animate 3D scenes directly from Antigravity | Python / MCP / Blender |
| 5 | [`librosa/librosa`](https://github.com/librosa/librosa) | Audio & music analysis (BPM, beat frames, onset strength, spectral envelopes) for audio-reactive animation | Python |
| 6 | [`pmndrs/react-three-rapier`](https://github.com/pmndrs/react-three-rapier) | Real-time 3D rigid-body physics for React Three Fiber scenes | TypeScript / React / WASM |
| 7 | [`lemomo-ai/lemo-opuscar`](https://github.com/lemomo-ai/lemo-opuscar) | 99 code-generated film styles (Impasto Oil, Ukiyo-e, Exploded Teardown, Satellite Briefing, etc.) | JavaScript / Three.js / FFmpeg |

## Workspace Layout

```text
motion-graphics-studio/
├── AGENTS.md                 # Studio playbook for Antigravity
├── README.md                 # Project overview & setup guide
├── .agents/skills/           # Auto-discovered workspace skills (symlinks into repos/)
│   ├── pixelfx -> ../../repos/pixelfx/skills/pixelfx
│   ├── video-shotcraft -> ../../repos/video-shotcraft
│   └── lemo-opuscar -> ../../repos/lemo-opuscar/plugin/skills/lemo-opuscar
├── scripts/
│   ├── pull-all.sh           # Clone or update all 7 repos one by one (macOS & Linux)
│   └── beat-sync.py          # Extract BPM & beat/onset timestamps to JSON via librosa
├── projects/                 # Your own generated films, promos, scenes & exports
└── repos/                    # All 7 upstream repositories
```

## Quick Start

### 1. Pull / update all 7 repos (works on macOS or Linux)
```bash
./scripts/pull-all.sh
```

### 2. Try each tool right away
- **Pixelfx (works immediately with Node, no install):**
  ```bash
  cd repos/pixelfx
  node tools/list.mjs fire
  node tools/render.mjs fire/torch
  ```
- **Audio beat extraction (`librosa`):**
  ```bash
  python3 -m venv .venv && source .venv/bin/activate
  pip install librosa soundfile
  python3 scripts/beat-sync.py path/to/track.mp3 --fps 30 > beats.json
  ```
- **Manim (math & technical motion graphics):**
  ```bash
  # Requires system deps (cairo, pango, ffmpeg)
  pip install manim
  manim -pql repos/manim/example_scenes/basic.py OpeningManim
  ```
- **Blender MCP (`mcp-for-blender`):**
  1. Install `repos/mcp-for-blender/addon.py` in Blender (Edit → Preferences → Add-ons → Install from Disk).
  2. Run the MCP server via `uvx blender-mcp` (or `uv run --directory repos/mcp-for-blender mcp-for-blender`).
- **Video Shotcraft & Lemo-Opuscar:**
  Automatically exposed as workspace skills under `.agents/skills/`—just ask Antigravity to direct a product promo (`video-shotcraft`) or a stylized short film (`lemo-opuscar`).
- **React Three Rapier:**
  Use `@react-three/rapier` inside React Three Fiber / Remotion 3D projects, referencing `repos/react-three-rapier/demo` for physics patterns.
