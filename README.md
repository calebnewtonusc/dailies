# Dailies

Checks whether an AI is actually following a creative process, by looking
at the 3D scene it produced instead of taking its word for it. Built on
[Nalana](https://nalana.io).

```
note: "give her a real jaw"

edit A   changed: objects/Hero_Head/mesh                         -> kept
edit B   changed: objects/Hero_Head/mesh
                  + objects/Key/light, materials/HeroCloth        -> thrown out, not saved
```

Edit B is the failure we kept hitting: it fixed the face, then brightened
the key light "so the face reads" and recolored the costume "so she pops."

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

- `tools/dailies.py` (the loop): a note goes in and Claude edits the scene.
  Before editing it must declare which parts it will touch. A second model
  call, which never sees the editor's reasoning, checks that the declared
  scope is the smallest that answers the note. The gate then runs the edit,
  and a rejection goes back to the editor with the exact reason, up to 3
  tries. If the agent declines because the note needs locked work, the loop
  stops and hands it to the director instead of retrying. Every attempt's
  plan, script, report and renders are saved, one ledger line per try.
- `tools/gate.py` (gap 1 and 3): runs one edit and keeps it only if every
  change is inside the declared parts and nothing locked moved. It records
  every object's shape and position, materials (node values and links),
  modifiers, animation keys, lights, camera, world, color management,
  render settings and compositor. A scene saved, closed and reopened
  compares as unchanged. Before running a model-written script it reads it
  and refuses imports beyond bpy, bmesh, math and mathutils, file and
  process access, aliasing and private attributes. That check is a speed
  bump. The real boundary is the macOS sandbox (`tools/sandbox.sb`) every
  model-written edit runs in: no network, and writes only to its own attempt
  folder and temp space (tested: a write to the home folder and a web
  request both fail). With no sandbox available the loop refuses to run.
  Hand-made tests in Nalana 2.0.0:

  ```
  clean edit   changed: objects/Hero_Head/mesh                    -> kept
  sloppy edit  changed: + objects/Key/light, materials/HeroCloth  -> thrown out
  world drift  changed: + scene/color, worlds/World               -> thrown out
  ```

- `tools/cadence.py` (gap 2): measures a reference style with code instead
  of a vision model. Reads footage and finds, per shot, how many frames
  each pose is held (on ones, twos, threes) after cancelling camera motion
  to a fraction of a pixel. Passes 8 test clips with known answers; on the
  106-shot reel it found 48 shots on twos and 44 on ones, and matched the 4
  shots we checked by eye. Its first version failed on slow pans, which the
  test clips caught.

## First real run

Five notes, Claude (Sonnet 5.5) writing every edit, same test scene, the
Elder locked as approved. The test scene is plain blockout geometry on
purpose; the edits were judged on what changed, not how it looks.

- "give the hero a real jaw": declared `Hero_Head` only, changed only its
  mesh, kept. It passed every check and the jaw is a lumpy blob, which is
  the point of the "taste" tier: staying in bounds doesn't make it good.
- "make the hero's face read better": added one new fill light aimed at her
  face, declared as such, kept. Barely visible in the render.
- "stand a step closer to the elder": moved head and robe together, kept.
- "late dusk, warmer and dimmer": changed only the two lights, kept.
- "the elder looks too pale": the agent declined because her skin is locked
  and said the director has to unlock it. Correct.

What the run taught us:

- With the scope declared up front, the agent didn't drift on any of these
  five. So far the value came from making it declare, not from catching it.
  Five easy notes on a toy scene prove little; the real test is many notes on
  real scenes, with and without the declare step ([EXPERIMENTS.md](EXPERIMENTS.md)).
- Our first picture check was wrong. It required changed pixels to stay on
  the allowed objects, and it threw out 3 correct edits: a moved character
  leaves a gap and moves its shadow, a lighting note changes every pixel, and
  a material edit had no screen area. It's now a warning only. The things it
  was meant to catch (world, exposure, compositor) are in the scene record,
  where they're exact.

## Where this plugs in

Everything we found that this can use or should feed into, with where it
fits. Details in [FINDINGS.md](FINDINGS.md).

- **Nalana's own eval** ([Nalanaio/Nalana-eval](https://github.com/Nalanaio/Nalana-eval)):
  scores how well a model builds from a prompt ("make a red apple") with
  constraint checks (counts, names, sizes, material color, topology) and an
  LLM judge, across models with pass@k. Cases start from an empty scene or a
  few primitives; it can't load a saved scene, and the model isn't shown
  what's already there. Its "preserve the starting objects" check is
  declared but its code is a bare `pass`. That's the exact check this repo
  does for real, so the natural home for it is a revision suite there:
  [NALANA-EVAL.md](NALANA-EVAL.md) lays it out in seven pieces with their
  file names.
- **Palmier Pro** (palmier-io/palmier-pro, open source AI video editor, GPL
  source up to v0.7.6): the editing side. Its MCP server (port 19789, about 50
  tools) can swap a re-rendered shot into a clip and keep its timing and
  effects (`swap_clip_media`), copy a whole timeline as a version, and mark
  clips open, in review, or resolved. It needs macOS 26 on Apple Silicon. A
  cross-platform fork, appergb/OpenTake, exists; we haven't checked whether
  it kept the MCP server. Its `.palmier` project is plain JSON, so cuts can
  be diffed the same way scenes are.
- **palmier-skills**: `character-pipeline` (one face across shots) and
  `create-skill-from-timeline` (turn a finished edit into a replayable
  recipe) are close to steps 3 and 7 below.
- **tesserine/runa**: real stage enforcement for JSON artifacts, with
  content hashes that re-run later steps when an earlier one changes. It
  could sequence a whole shot (note, edit, gate report, render, cut) if each
  step writes a small JSON record, which the gate already does.
- **BMAD's creative record**: a `canon.md` that holds what's been decided
  about characters and world. Locks here are the enforced version of that.
- **AI-Scientist-v3**: a final judge the agent can't see or edit, with
  hashes of the grading files. The same rule applies to `gate.py` when an
  agent works in this repo.
- **addyosmani/agent-skills**: a hook that hides marked code so the agent
  can't edit it. The only "don't touch" mechanism we found elsewhere, text
  only.
- **ux-engine** (our earlier web-design version): `ux-morph` (point matching
  plus Procrustes for shape transitions) and `ux-modes` (motion analysis that
  finds how many independent movements a sequence really has) carry over to
  animation, and its taste rules stay behind because no test showed they
  helped.
- **spiderverse-replica** (our 106-shot film rebuild): camera solving from a
  measured horizon, placing figures by screen position, the structure guard
  that a texture can't fake, and the cut detector carry over. Its pairwise
  judge needs fixing first (both orders were judged in one context).

## Baseline: same notes, no process

`tools/baseline.py` gives Claude a plain prompt (the scene and the note, "write
a bpy script") with no instruction about scope, no declared parts, no
review and no retry. The edit runs sandboxed, the scene record lists what
changed, and a separate reviewer marks which changes the note needed. 8
notes:

- 4 never produced an edit. Without a strict answer format, headless Claude
  went off trying to run Blender itself. The loop's format is doing real
  work here too.
- "give the hero a real jaw" added a new neck object besides reshaping the
  head; the reviewer marked the neck as not needed. The loop version touched
  the head only.
- "make this feel more like a lonely moment" changed 12 parts: camera,
  lights, world, and moved both characters, including the Elder, who was
  approved and locked in the loop runs. The reviewer called all of it
  needed, because the note is vague. A lock catches what a reviewer waves
  through.
- "late dusk" (lights and a new world) and "pop against the background" (a
  rim light and a costume color) stayed reasonable.

Small and uneven: 4 usable runs, one model, a toy scene. It shows the
failure is real (a plain prompt does add unasked-for parts and moves approved
work) and that a reviewer alone misses it on vague notes. It doesn't yet
show how often.

## Not shown yet

- How often Nalana's own agent drifts, on real notes and real scenes.
- Whether declaring scope plus the checks beats a strong prompt alone.
- Not checked yet: shape keys, rigs, UVs, image textures on disk.
- Whether "explore options first" can be checked from meshes (silhouette and
  proportion spread), planned under step 4 below.

## Next, by process step

Each step gets one check on the artifact, and each check gets tested on
cases with a known answer before its results are trusted.

1. **Revise to the note** (built). Next: the agent writes its own allowed
   list, and an edit that goes outside it is undone and retried.
2. **Measure the drift.** Real notes through Nalana's agent, with and
   without the check, and against a detailed written brief. Count edits
   kept, thrown out, and how many of those calls a person agrees with. If
   the brief does as well, the check isn't needed for this step.
3. **Keep approved work the same.** Today a lock means nothing moves. A real
   character sheet is finer than that, as our film rebuild's sheet showed:
   the costume colors are fixed (pinned as hex values per part), a shot may
   still relight the character (a red rim, a cyan wash), and there's a list
   of things the character must never have (no mask, no emblem). So a lock
   should check costume base colors and shape against the sheet, allow the
   light to change, and scan for the never-list.
4. **Explore before choosing.** Check that early options actually differ in
   silhouette and proportion (measurable from the meshes), not five copies
   of the same idea, and that the chosen design differs from characters
   already in the project.
5. **Match the reference.** Cadence is done; next are line weight and
   per-shot color, each with known-answer tests. Say what gets matched and
   what doesn't: the rebuild matched framing, scale, gesture and light, and
   kept its own costume.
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
