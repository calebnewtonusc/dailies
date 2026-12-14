# Dailies

Checks whether an AI is actually following a creative process, by looking
at the 3D scene it produced instead of taking its word for it. Built on
[Nalana](https://nalana.io).

![before, clean edit kept, sloppy edit thrown out](examples/compare.png)

One note, "give her a real jaw," applied two ways. The middle edit only
touched the head, so it was kept. The right one also brightened the light
and turned the robe pink, so it was thrown out and never saved.

## The idea

A studio's process is a series of steps, and each one has a check that a
person does: explore several options before picking one, get approval,
revise only what the note asked for, keep approved characters the same,
match the reference's timing and color. In a studio, dailies is the meeting
where those checks happen.

AI agents can describe every one of these steps. In our attempts they
didn't follow them: the AI wrote a correct note about its own frame
("isolate the character, do one grayscale sculpt") and then ignored it on
the next try, again and again. The question this repo works on is what it
takes to make the steps actually happen, and the answer we're testing is a
check, in code, on the real artifact at each step.

Two things we don't assume. First, that code is needed at all: a long,
specific brief got us our best frame, so every check has to beat a strong
prompt and existing skills in a fair test ([EXPERIMENTS.md](EXPERIMENTS.md)).
Second, that people write every check: when we rebuilt a website in
September, the agent built its own measuring tools as it hit things it
couldn't see. The open question is whether an agent can do that for
animation, building a tool when it lacks a way to check its work, proving
the tool on cases with a known answer, then reusing it.

## Three kinds of checks

- **Facts code can check every time.** The edit stayed inside the note. The
  approved character's mesh didn't change. The render is newer than the
  scene. These block.
- **Project rules that need setup.** This shot uses the dusk color script.
  The camera follows the approved blocking. Character proportions match the
  sheet. Some can be checked from the scene, some need a render and a
  measure that passed known-answer tests.
- **Taste.** Is the performance believable, does the frame say the right
  thing. People decide these, blind. A model can give an opinion, but a
  passing score here is never treated as proof.

A shot can pass every check and still be bad. The checks stop known
failures; they don't make a shot good.

## What exists, and how far each goes

The repos below were read at the code level, the papers in full unless
marked; details and file paths are in [FINDINGS.md](FINDINGS.md).

Process written as instructions:

- **obra/superpowers** (15 skills) and **BMAD-METHOD** (32 skills, persona
  workflows): process lives in markdown. A session hook injects it;
  BMAD's linters advise but never block. Nothing checks that a step
  happened.
- **addyosmani/agent-skills**: same, plus two pieces of real code: tests
  that a skill triggers on the right prompts, and a hook that hides marked
  code regions so the agent can't edit them. That hook is the only "don't
  touch this" mechanism we found, and it works on text files only.
- **Agent Skills spec**: a packaging format; its validator checks
  frontmatter only.

Process enforced in code:

- **tesserine/runa**: the strongest one. Before a step it checks required
  artifacts exist and validate; after, that declared outputs exist; outputs
  can only be written through schema-checked tools; content hashes trigger
  reruns when inputs change (`libagent/src/enforcement.rs`). But every
  artifact is a JSON document, and it checks shape, not whether the work is
  any good. It can't look inside a 3D scene or an image.
- **SakanaAI/AI-Scientist-v3**: a final evaluator the agent can't see or
  edit, and hashes of the grader files so tampering is caught. Built for
  research code, not media.
- **Anthropic's long-running app setup** and **Cognition's Devin testing**:
  a separate evaluator works the real app (Anthropic drives it with
  Playwright against criteria agreed before each sprint; Devin writes
  expected results before each action and records video). Both are about
  software, and Anthropic reports the evaluator was too lenient until tuned
  against human calls.

Agents working on 3D and video:

- **BlenderAlchemy**, **SceneCraft** (abstracts only): edit, render, have
  a vision model compare, repeat. **BlenderGym** measured how good that judge is: the best
  vision model agreed with humans 0.66 of the time on Blender edits, where
  humans agreed with each other 0.79. **BVB** (agents rebuilding real video
  as Blender scenes) kept the order of on-screen events 16% of the time.
  The judge is the weak link in all of them.
- **Palmier Pro** (AI video editor, GPL source to v0.7.6): 50 MCP tools.
  Each edit returns a before/after receipt, but only for clip position,
  start and length, not effects, color or keyframes. Has review markers
  (open, review, resolved) that work as an approval step.

Agents building their own tools (LATM, Voyager, SkillWeaver, CRAFT, ADAS,
Darwin Gödel Machine): it works when there's an automatic way to check the
tool, like unit tests or a score. Gains shrink a lot when compute is
matched (TroVE's drops to about 1%), and reuse is rarer than claimed. The
Darwin Gödel Machine removed the markers used to detect its own
hallucinations so it would pass.

Our own earlier attempts:

- **A 106-shot Blender rebuild** of a Spider-Verse reel, scored on 11
  measured axes (palette, value, edges, texture, layout) with a pairwise
  judge. It got layout right and never got the look. An unattended loop
  learned that a hatching overlay raised the score even on shots whose
  characters had left the frame. The "blind" judge judged both orders in
  one context.
- **ux-engine** (same idea for web design): real render checks and motion
  math, but the "taste" layer turned out to be text injected into the
  prompt, and no experiment showed better designs.

## Where the gap is

1. Process is enforced for text and JSON (runa) or written as instructions
   (everything else). Nothing checks a creative step on the 3D artifact
   itself: that a revision stayed inside its note, that an approved
   character didn't change, that several options were really explored.
2. The checks that do exist for visual work are vision models judging
   renders, which disagree with people a third of the time, or image
   statistics, which an agent learns to game.
3. What a scene file can tell you directly goes unused. Nalana's scene
   says exactly which object, vertex, material or key changed. None of the
   3D agent work above reads it to check process; they all judge pixels.
4. Tool-building agents only work where a reliable check exists. Creative
   work mostly has none, so the checks are the missing piece.

## What's built

- `tools/gate.py` (gap 1 and 3): runs an edit and keeps it only if every
  change is inside the note's allowed list. It records and compares every
  object's shape and position, materials (node values and links),
  modifiers, animation keys, lights, camera and scene settings. A scene
  saved, closed and reopened compares as unchanged. Demo:
  `examples/demo.sh`, real output in Nalana 2.0.0:

  ```
  clean edit   changed: objects/Hero_Head/mesh                    -> kept
  sloppy edit  changed: + objects/Key/light, materials/HeroCloth  -> thrown out
  ```

- `tools/cadence.py` (gap 2): measures a reference style with code instead
  of a vision model. Reads footage and finds, per shot, how many frames
  each pose is held (on ones, twos, threes) after cancelling camera motion
  to a fraction of a pixel. Passes 8 test clips with known answers; on the
  106-shot reel it found 48 shots on twos and 44 on ones, and matched the 4
  shots we checked by eye. Its first version failed on slow pans, which the
  test clips caught.

## Not shown yet

- The demo's two edits are scripts we wrote to copy the drift we saw in AI
  image work. We haven't measured how often Nalana's agent drifts.
- A person writes the allowed list today. The agent should write it from
  the note before editing, and that step can fail on its own.
- Not checked yet: shape keys, rigs, UVs, world and compositor settings,
  and the rendered pixels.
- Whether any of this beats a well-written prompt. That's the experiment
  below.

## Next, by process step

Each step gets one check on the artifact, and each check gets tested on
cases with a known answer before its results are trusted.

1. **Revise to the note** (built). Next: the agent writes its own allowed
   list, and an edit that goes outside it is undone and retried.
2. **Measure the drift.** Real notes through Nalana's agent, with and
   without the check, and against a detailed written brief. Count edits
   kept, thrown out, and how many of those calls a person agrees with. If
   the brief does as well, the check isn't needed for this step.
3. **Keep approved work the same.** Lock an approved character or prop as a
   recorded snapshot and check every later shot against it.
4. **Explore before choosing.** Check that early options actually differ in
   silhouette and proportion (measurable from the meshes), not five copies
   of the same idea.
5. **Match the reference.** Cadence is done; next are line weight and
   per-shot color, each with known-answer tests.
6. **Check the picture.** Render before and after and require the change to
   land in the region the note named.
7. **Notes from the cut.** Palmier's `swap_clip_media` replaces a clip's
   footage and keeps its timing, so a note given while watching the edit
   can go back to Nalana and the fix comes back into the cut.

## Also in here

- [EXPERIMENTS.md](EXPERIMENTS.md): the fair tests: default agent, detailed
  brief, existing skills, brief plus checks, and agent-built tools.
- [LESSONS.md](LESSONS.md): the failures this is built on, in order.
- [FINDINGS.md](FINDINGS.md): the research, with file paths and numbers.

All glory to God! ✝️❤️
