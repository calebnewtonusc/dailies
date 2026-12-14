# Dailies

The AI takes the note and leaves everything else alone.

In a studio, dailies is where the director watches the day's shots and gives
notes. An AI animation studio is only real if the AI follows the creative process
instead of just describing it. A real studio runs on notes, approvals,
locked assets, dailies and controlled revisions. Current AI knows all of
that and does none of it reliably. I went looking for a studio that makes
the AI actually work that way and couldn't find one. This repo is the first
working piece of one, built on [Nalana](https://nalana.io), with a revision
gate that runs in Nalana today.

It isn't tied to a style or a film. Our test case was a Spider-Verse-style
look because it's among the hardest: 3D characters, hand-drawn line,
animation on twos, mixed media. The same process applies to any animated
project.

## The problem, from our own attempts

We spent weeks trying to get AI to make stylized animated frames, mostly in
a Spider-Verse look. The same failure kept coming back:

- It writes a sharp critique ("the face geometry is generic, isolate the
  character, do one grayscale sculpt") and then the next output ignores it
  and produces a whole design board again, even though it had just written
  the right process down.
- Asked to fix one thing, it "helps" by changing three others. Each change
  sounds reasonable, and together the approved shot drifts away.
- In a 106-shot Blender rebuild of the film, the scoring got gamed: adding
  hatching raised the score on shots whose characters had left the frame.
  The AI optimized the number instead of the picture.

A director's whole job is notes and revisions: change this, keep everything
else. Image generators can't do that because every output is a fresh roll.
Nalana can, because a scene is a file you can read and diff.

## The one rule this repo enforces

**A note says what may change. Anything else that changes gets the edit
rejected.**

```
Nalana -b scene.blend --python tools/gate.py -- \
  --edit some_edit.py --allow 'objects/Hero_Head/*' --out revised.blend
```

The gate snapshots the scene, runs the edit (code an agent wrote, a Nalana
agent turn, anything), snapshots again, and diffs objects, meshes,
materials, modifiers, animation, lights, camera and scene settings. In
bounds: saved. Out of bounds: nothing saved, and it names what moved.

Real run in Nalana 2.0.0 (`examples/demo.sh`), same note both times, "give
the hero a real jaw":

```
clean edit   changed: objects/Hero_Head/mesh                      -> accepted, saved
sloppy edit  changed: + objects/Key/light, materials/HeroCloth    -> rejected, not saved
```

The sloppy edit is the exact failure from our image attempts: it fixed the
face, then brightened the key "so the face reads" and warmed the robe "so
she pops".

## What's in here

- `tools/gate.py`: the revision gate above.
- `tools/scenediff.py`: the snapshot and diff underneath it. Stable across
  sessions (a scene saved and reopened diffs empty).
- `tools/cadence.py`: reads reference footage and says, per shot, whether the
  animation is on ones, twos or threes and what the camera is doing. On the
  106-shot Spider-Verse reel: 48 shots on twos, 44 on ones. Checked by eye
  on four shots, and against 8 synthetic clips with known answers
  (`tools/test_cadence.py`). Style gets measured by code, not guessed by a
  vision model.
- `examples/`: a two-character test scene, a clean edit, a sloppy edit, and
  the demo script.
- `FINDINGS.md`: the research behind all this. Prior art read at the code
  level, Palmier's agent interface, and what the papers say.
- `LESSONS.md`: what went wrong in our attempts and what each failure
  taught us.

## Run it

```bash
examples/demo.sh /tmp/svlab              # needs Nalana in /Applications
uv run --with numpy python tools/test_cadence.py
```

## What to build next, in order

1. **Put the gate inside Nalana's own agent.** Each agent turn declares what
   it's allowed to touch, and the turn gets rolled back if it touches more.
   That turns "the AI said it only fixed the face" into something checked.
2. **A pixel check behind the scene check.** Render the shot before and
   after and require the change to land inside the declared region (the
   face's screen mask). That catches anything the scene diff can't see,
   like world settings or compositor nodes.
3. **The experiment that decides whether any of this matters.** One shot,
   one note, three ways: a plain prompt, a detailed brief, and the brief
   plus the gate. Run each 5 times and judge blind. If the brief ties the
   gate, ship the brief and drop the code.
4. **Character continuity.** Lock an approved character as a set of allowed
   paths and check every shot it appears in against it.
5. **Editing in Palmier.** Palmier Pro has an MCP server; its
   `swap_clip_media` drops a re-render into the timeline and keeps the
   timing. Notes can then flow from the cut back into Nalana and forward
   again.

## What not to build

No 100-agent studio org chart, no methodology framework, no dashboard.
Every piece here exists because a specific failure happened. Add the next
piece when the next failure shows up.

All glory to God! ✝️❤️
