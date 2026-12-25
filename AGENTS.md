# Motion Graphics Studio — Agent Playbook

This workspace unites 7 specialized motion-graphics repositories under `repos/` and exposes their bundled skills in `.agents/skills/`.

## Routing Guide (Pick the Right Engine)

1. **Product promos, UI showcases, SaaS launches, kinetic typography** → `repos/video-shotcraft` (`.agents/skills/video-shotcraft`)
   - Remotion compositions, 124 shot recipe cards, beat sync, sound design, Motion Workbench.
2. **Artistic / stylized short films made in code** → `repos/lemo-opuscar` (`.agents/skills/lemo-opuscar`)
   - 99 ready-to-use film styles (oil painting, ukiyo-e, exploded teardown, satellite briefing, documentary).
3. **Pixel-art VFX, explosions, magic, UI juice & sprite sheets** → `repos/pixelfx` (`.agents/skills/pixelfx`)
   - Pure Node.js renderer (`node tools/render.mjs <category>/<name>`); inspect `records/<cat>/<name>/contact.png` visually and iterate.
4. **Math, diagrams, architecture flows, charts & precise vector animation** → `repos/manim`
   - Render scenes with `manim -ql` (draft) and `manim -qh` (1080p60 final).
5. **3D scenes, lighting, camera sweeps & Blender automation** → `repos/mcp-for-blender`
   - Connects via MCP to a running Blender instance with `repos/mcp-for-blender/addon.py` enabled.
6. **3D physics simulations in web/Remotion scenes** → `repos/react-three-rapier`
   - Rigid bodies, collisions, joints, and ragdolls in React Three Fiber (`repos/react-three-rapier/demo`).
7. **Beat-synced cuts & audio-reactive animation** → `repos/librosa` + `scripts/beat-sync.py`
   - Run `python3 scripts/beat-sync.py <audio-file> --fps 30` to generate timestamped beats and frame numbers to drive cuts in Remotion (`video-shotcraft`), `manim`, `lemo-opuscar`, or Three.js.

## Conventions

- Put new deliverables (rendered videos, scenes, storyboards, beat JSONs) in `projects/<project-name>/` rather than modifying upstream checkouts inside `repos/`.
- Keep `repos/` clean so `./scripts/pull-all.sh` can fast-forward upstream updates cleanly.
