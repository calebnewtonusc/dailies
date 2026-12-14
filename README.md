# Dailies

The AI takes the note and leaves everything else alone.

In a studio, dailies is the meeting where the director looks at the day's
shots and gives notes. Then the artist changes what the note asked for and
nothing else.

AI can't do that second part yet. It can write a good note about its own
work, then ignore the note on the next try, or fix the thing and change
three other things too. I looked for a tool that makes the AI stick to the
note and couldn't find one, so this is a first version. It works on scenes
in [Nalana](https://nalana.io) (a Blender-based 3D app with an AI agent
built in).

It isn't tied to one look. We tested on Spider-Verse-style shots because
they're hard, but the problem shows up in any animated project.

## What's new here and what isn't

New, as far as we could find:

- Checking an AI's edit to a 3D scene against what the note allowed, and
  throwing the edit out if it touched anything else. We read 9 related
  projects' code. The closest ones only check clip positions in a video
  timeline (Palmier) or JSON files (runa). None look inside a 3D scene.
- Measuring how many frames each pose is held in reference footage (on ones,
  twos or threes), with tests against clips where the answer is known. We
  didn't find a paper or tool that does this to help an AI copy a style.

Not new:

- Comparing two versions of a file. Version control does that.
- AI agents that write, critique and redo their work. Lots of projects do.
- Driving Blender from code. Nalana and Blender already allow it.

The new part is putting those together so the AI's edit gets checked
against the director's note before it's kept.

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

## How it works

A note says what may change. If anything else changes, the edit is thrown
out.

```
Nalana -b scene.blend --python tools/gate.py -- \
  --edit some_edit.py --allow 'objects/Hero_Head/*' --out revised.blend
```

It records the scene, runs the edit (code an AI wrote, a person's script,
anything), records the scene again and compares the two: every object's
shape and position, materials, modifiers, animation keys, lights, camera and
scene settings. If only allowed things changed, it saves. If not, it saves
nothing and lists what changed that shouldn't have.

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

- `tools/gate.py`: runs an edit and keeps it only if it stayed inside the
  note.
- `tools/scenediff.py`: records a scene and compares two recordings. A scene
  saved, closed and reopened compares as unchanged.
- `tools/cadence.py`: reads reference footage and says, per shot, whether the
  animation is on ones, twos or threes and what the camera is doing. On the
  106-shot Spider-Verse reel: 48 shots on twos, 44 on ones. Checked by eye
  on four shots, and against 8 synthetic clips with known answers
  (`tools/test_cadence.py`). Code measures this better than an AI looking
  at frames.
- `examples/`: a two-character test scene, a clean edit, a sloppy edit, and
  the demo script.
- `FINDINGS.md`: what we checked: other projects' code, how Palmier (an AI
  video editor) can be controlled by an agent, and what research papers
  found.
- `LESSONS.md`: what went wrong in our attempts and what each failure
  taught us.

## Run it

```bash
examples/demo.sh /tmp/svlab              # needs Nalana in /Applications
uv run --with numpy python tools/test_cadence.py
```

## What to build next, in order

1. **Put the check inside Nalana's own AI.** Before each change, the AI says
   what it's going to touch. If it touches more, the change is undone. Then
   "I only fixed the face" is something you can verify.
2. **Check the picture too.** Render before and after and make sure the
   picture only changed where the note was (the face). That catches things
   the scene check can't see.
3. **Find out if any of this beats a good prompt.** One shot, one note, three
   ways: a plain prompt, a detailed written brief, and the brief plus the
   check. Run each 5 times and have someone judge without knowing which is
   which. If the brief does as well, use the brief and skip the code.
4. **Keep characters the same across shots.** Once a character is approved,
   lock it and check every shot it's in.
5. **Connect to Palmier for editing.** Palmier can swap a new render into the
   edit and keep its timing, so a note given while watching the cut can go
   back to Nalana and the fix comes back into the cut.

## What not to build

No giant org chart of AI agents, no big framework, no dashboard. Each piece
here exists because of a failure we actually hit. Add the next piece when
the next failure shows up.

All glory to God! ✝️❤️
