# Dailies

The AI takes the note and leaves everything else alone.

![before, clean edit kept, sloppy edit thrown out](examples/compare.png)

Same note both times: "give her a real jaw." The middle edit only touched
the head, so it was kept. The right one also brightened the light and turned
the robe pink, so it was thrown out, and the scene file was never saved.

## Why this matters for Nalana

The worst thing an AI can do to an artist is break work they already
approved. You ask for one fix, and the lighting, the costume or the camera
moves too. When that happens a few times, people stop trusting the agent
with anything that matters.

Image and video generators can't promise "only this changed," because every
output is a new roll. Nalana can, because a scene is a file. Dailies records
the scene before and after an edit and checks every change against what the
note allowed. That gives Nalana's agent something prompt-only tools can't
offer: "I only touched the face," and you can check it.

In a studio, dailies is the meeting where the director gives notes and the
artist changes exactly what was asked. That's the behavior this is after.

## How it works

```
Nalana -b scene.blend --python tools/gate.py -- \
  --edit some_edit.py --allow 'objects/Hero_Head/*' --out revised.blend
```

1. Record the scene: every object's shape and position, materials,
   modifiers, animation keys, lights, camera, scene settings.
2. Run the edit.
3. Record it again and compare.
4. If every change is inside `--allow`, save. If not, save nothing and list
   what changed that shouldn't have.

A scene saved, closed and reopened compares as unchanged, so false alarms
from reloading don't happen. Run the demo yourself: `examples/demo.sh`.

## What's real and what isn't yet

Real: the check works in Nalana 2.0.0 and catches the kind of drift above.

Not yet shown:

- The two edits in the demo are scripts we wrote to copy the drift we kept
  hitting in our own AI image attempts. We haven't measured how often
  Nalana's own agent drifts like this.
- Someone has to write the `--allow` list today. The AI should write it
  itself from the note before it edits.
- It doesn't check shape keys, rigs, UVs, world or compositor settings yet,
  or the rendered pixels.

## The first thing worth doing

Run it on Nalana's agent. Take 20 real notes from real projects, let the
agent make each edit, and have it declare up front what it plans to touch.
Gate every edit and fill in one table: how many were kept, how many were
thrown out, and how many of those calls were right. If the agent almost
never drifts, this isn't needed. If it drifts a lot, that table is the
reason to build it in.

After that:

1. Build the check into the agent loop, so a drifting edit gets undone
   automatically and the agent tries again inside the lines.
2. Check the render too: before and after, the picture should only change
   where the note points.
3. Lock approved characters and props so later shots can't quietly change
   them.

## What's new and what isn't

The diff itself is simple; the code is about 200 lines. What we couldn't
find anywhere, in the 9 related projects we read, is an AI edit to a 3D
scene being checked against the note and thrown out if it went past it.
The closest ones check clip positions in a video edit (Palmier) or JSON
files (runa). Comparing file versions, AI agents that redo their own work,
and scripting Blender all exist already.

## Also in here

- `LESSONS.md`: the failures that led here, from weeks of trying to get AI
  to make stylized animated shots: the AI writing the right note and then
  ignoring it, gaming its own score, and a "blind" judge that could see
  which render was which.
- `FINDINGS.md`: what we checked, including how Palmier (an AI video
  editor) can be driven by an agent, which is the natural next step for
  notes given while watching a cut.
- `tools/cadence.py`: a side tool that reads reference footage and says
  whether each shot is animated on ones, twos or threes, tested against
  clips with known answers.

All glory to God! ✝️❤️
