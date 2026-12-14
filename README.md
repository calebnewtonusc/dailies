# spiderverse-lab

Groundwork for an animated film made in Nalana and Palmier, with
Spider-Verse-style mixed 2D/3D animation. Small tools and an honest research
note, built 2026-12-14.

The bet: AI can criticize a frame but can't change one thing and leave the
rest alone. Editable scenes (Nalana) and timelines (Palmier) make that
checkable in code, which a flat image generator can't.

## What's here

- `tools/cadence.py` reads a video shot by shot and says whether the
  animation is on ones, twos or threes, and separately what the camera is
  doing. It cancels camera motion at subpixel precision first, so a pan on
  ones doesn't hide a character on twos. `tools/test_cadence.py` checks it
  against 8 synthetic clips with known answers.
- `tools/scenediff.py` snapshots a Blender or Nalana scene (objects, meshes,
  materials, modifiers, animation, lights, camera) and diffs two snapshots
  against what a note was allowed to touch. "Fix the hero's face only" passes
  when only the face changed and fails if the light or the robe moved too.
  `tools/test_scenediff_scene.py` builds a test scene for it.
- `FINDINGS.md` covers what we checked: prior art read at code level,
  Palmier's MCP interface, what an earlier 106-shot Spider-Verse rebuild
  proved and where it broke, and what the tool-making research says.

## Run

```bash
uv run --with numpy python tools/test_cadence.py
Nalana -b --factory-startup --python tools/test_scenediff_scene.py -- OUT_DIR
python3 tools/scenediff.py diff OUT_DIR/a.json OUT_DIR/b.json --allow 'objects/Hero_Head/*'
```

## Next

1. Build one two-character still as a Nalana scene.
2. Give it one note ("fix the hero's face only") and run it three ways: a plain
   prompt, a detailed brief, and the brief plus scenediff rejecting edits
   outside the face. Judge blind. If the brief ties the gate, ship the brief.
3. Install Palmier Pro and drop the renders in with `swap_clip_media`.

All glory to God! ✝️❤️
