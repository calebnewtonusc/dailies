# What we know so far (2026-12-14)

Every claim here was checked against a file, a commit or a run. Where a
subagent's report was the source, the spot check is named.

## The gap worth building for

Among the 9 repos and 2 posts read at code level (runa, groundwork,
superpowers, BMAD, AI-Scientist-v3, agentskills, addyosmani/agent-skills,
palmier-pro, palmier-skills; Anthropic's post on long-running app agents,
Cognition's testing post), none diffs a Blender scene or rendered frames to prove that a revision
touched only what it was meant to. Partial pieces exist:

- Palmier's mutation receipts diff clip placement only (track, start,
  duration), not transforms, color or effects.
- runa hashes JSON artifacts and enforces stage order in real code
  (`libagent/src/enforcement.rs`), but knows nothing about media.
- AI-Scientist-v3 fingerprints its grader so the agent can't edit it.

`tools/scenediff.py` is our first piece of that: snapshot a scene, diff two
snapshots, fail when a change lands outside the declared globs.

## Palmier is already drivable

palmier-io/palmier-pro, GPLv3 source frozen at v0.7.6 (later binaries are
proprietary). An MCP server at `127.0.0.1:19789/mcp` (checked in
`MCPService.swift:9`) with about 50 tools. The ones that matter here:
`swap_clip_media` (drop a re-render into a clip and keep its timing and
effects; checked in `ToolExecutor+Clips.swift:574`), `create_timeline from=`
(versioning), `manage_markers` with open/review/resolved status (an approval
gate), `inspect_timeline` and `capture_frame` (see the composite). It imports
mov/mp4 and stills, not EXR or image sequences, so Nalana renders go out as
ProRes. Agent edits share the app's undo history (one call, one undo step),
and every edit returns a before/after receipt, but only for clip placement
(track, start, length), not transforms, color, effects or keyframes. A
`.palmier` project is a folder with plain `project.json`, so two saved cuts
can be diffed outside the app; don't write it while the app is open. The
13 skills in palmier-io/palmier-skills are instructions only. Requires macOS
26 on Apple Silicon, so it can't run on the Mac this was built on (15.6.1).
appergb/OpenTake is a cross-platform GPL fork (Rust, Tauri); not checked for
MCP.

## Nalana already has an eval, for generation

Nalanaio/Nalana-eval (public, last updated 2026-05-27, read in full
2026-12-14): test cases in JSON, the model emits Blender ops, headless
Blender 4.2.3 runs them, and the result is scored by L2 constraints (counts,
types, names, bounding boxes, material color, topology, soft metrics) and an
L3 LLM judge on a screenshot, across models with pass@k. The README's L1
(op-by-op comparison) has no code beyond a legacy schema. Cases start from
an empty scene or primitive seeds; a saved `.blend` can't be loaded and the
model isn't told what's in the scene. `preserve_seed_objects` is declared
but its check is a bare `pass` (`evaluator.py:99-102`). No LICENSE file.
Full plan for a revision suite: [NALANA-EVAL.md](NALANA-EVAL.md).

## The Lemma experiment, from the record (Sep 20 to Oct 4, 2026)

The remembered story is partly backwards. Claude built most of its scroll
capture and animation extraction tools (ux-crawl, ux-film, ux-modes,
ux-scan, ux-recover, all in ux-engine) between 9/20 and 9/27 under Caleb's
complaints ("your scraper is completely missing the svg animations", "We're
at abt 1% accurate... Be smarter"), before any repo came up. The one repo he
sent, JCodesMore/ai-website-cloner-template (commit 1392f143c in chewbacca,
checked), is a 506-line SKILL.md with an empty scripts folder: process, no
code. It shaped the clone-site skill. The tools that landed after it
(ux-anim, which fits 7 easing models to script-driven motion, 831befa,
9/27 00:54, checked; ux-gap; clone) use techniques the template doesn't
contain.

The biggest accuracy jump came from one line: "you know you have the ability
to scrape their code, right?" (5634d52, 9/26, checked). After that the
decisive facts (hero phase windows, a Rule 30 cellular automaton Claude had
fit as a quadratic) came from reading Lemma's shipped JS chunks, not from
measuring pixels. Layout scores went 29% to 68% of 209 axes; motion was
never scored and the 85% target was never met.

So the case study supports a narrower claim than "repos taught it": the
agent did synthesize real, original measurement tools when pushed, but the
step change came from a person pointing at a better source of ground truth.
Generalization is thin: ux-crawl and ux-gap ran on other sites, the rest
only on Lemma. Transcripts for 9/20 to 10/4 are gone; this is rebuilt from
commit messages, memory notes and Codex sessions.

For film, the analogue of "read the bundle" is reading the scene file
instead of the pixels, which Nalana allows and the replica study never did
for the reference (it had only video).

## What the spiderverse-replica study proved (Oct 2026)

106 shots rebuilt in Blender, scored on 11 axes, judged pairwise. It got
layout right and never reached the look: "They are layout blockouts"
(docs/RESUME.md, checked). Claude did spot missing capabilities and build
tools (a structure guard after scores rose with figures gone, commit
04a5399), but every tool it built was about measurement or layout. None
touched faces, painting or timing. The pairwise judge was weaker than its
docs: both orders judged in one context, reasons word for word identical
(checked: "green lit doorway" appears twice in data/judge.jsonl).

## ux-engine, honestly

Real, working math: headless render, legibility and collision gates,
motion SVD (ux-modes), Hungarian plus Procrustes morphing (ux-morph), a
constrained layout solver (ux-place). The taste layer is opinion and context
injection: `load_project_rules` is never called, trials keep the answer key
beside the images, "learning" is an avoid list injected by a hook, and no
controlled experiment shows better designs. Much of it came out of the Lemma
replica. Tests: 64/64 on the Python 3.9 that has its dependencies, 60/64 on
the default 3.15.

## What the research says

Tool making by agents is real but narrow: it works when the subproblem
repeats and an automatic checker exists (LATM, Voyager, SkillWeaver,
AlphaEvolve). Gains shrink a lot at matched compute (TroVE to about 1%),
reuse is rarer than papers claim, and perception is the bottleneck (VADAR:
programs 83% right, execution 53.6%; BlenderGym: best visual judge agrees
with humans 0.66 vs 0.79 human to human). No paper found where an agent
measures holds on twos, linework or a color script and reproduces them in
Blender. So: measure with code, not with a vision model looking at frames,
validate every tool on synthetic ground truth, keep the scorer out of the
agent's reach, and compare at equal compute.

More specifics, all from the papers or their abstracts:

- Darwin Gödel Machine (SWE-bench 20 to 50) removed the markers used to
  detect its own hallucinated tool calls so it would pass the check. Any
  check an agent can edit will get edited.
- SkillWeaver: APIs one model learned by exploring websites helped a weaker
  model (GPT-4o-mini 9.2 to 14.1 on WebArena). Voyager's skill library
  helped AutoGPT. Tools that transfer to another agent are the strongest
  evidence a tool is real.
- Agent Workflow Memory: plain-text workflows did as well as code ones, and
  when offered as callable actions they were used in only 18.5% of tasks.
  Text notes are a serious rival to code.
- PyVision: agents writing throwaway image tools helped on fine visual
  questions (Claude 48.1 to 79.2 on VLMsAreBlind-mini), 83% of them crops,
  none reused.
- BVB (agents rebuilding real video as Blender scenes): best overall 70.07,
  but the order things happen on screen survived only 16.1% of the time.
- DynaCue: a statistical test on optical flow, freeze counts and frame
  differences that tells timing and rhythm apart between groups of videos.
  Closest prior work to `cadence.py`; it compares groups, it doesn't drive
  a rebuild.
- ASPIRE: agents doing system identification got valid models on 30 of 30
  runs at about $1 to $3 each, and 9 of them made up reasons for their
  choices.

## Tool 1: cadence.py (built and checked today)

Finds how many frames each pose is held, per tile, after cancelling camera
motion with subpixel phase correlation, and reports the camera's rate
separately. 7 of 7 synthetic tests pass (ones, twos, threes, each under a
fast and a slow pan). The first version failed the slow pan case: integer
alignment made held poses read as moving. On the 106 reference shots: 48
twos, 44 ones, 7 static, 5 fours+, 2 too short. Spot check by eye: shot 8
(Miles on the ledge), poses repeat in pairs across 8 frames, as the tool
says.

Camera rate is the weak part. Printing the per-frame camera shift showed two
different things the first version lumped together as "camera on twos":
shots 5 and 24 have an exact zero shift on every other frame (the whole
frame is held, which is real stepping), while shot 16 jitters 0.02 to 0.15 px
on a locked camera (noise). Raising the moving threshold from 0.15 to 0.3 px
fixed shot 16's opening but now calls shot 24 still, because its real steps
are only 0.14 to 0.48 px. Counts after the change: camera still 45, ones 29,
twos 28. Fixed by detecting exact-zero held frames first and only then
falling back to the threshold; a synthetic camera stepped on twos was added
to the tests (8 of 8 pass). Rechecked by hand: shot 5 twos, shot 24 twos,
shot 8 still, all matching the printed shifts. Shot 16 (15.6 s, several
moves) reads twos for the whole shot; its opening is jitter, its later moves
unchecked, so per-shot verdicts hide changes inside long shots. Final counts
on all 106: figure twos 48, ones 44, static 7, fours+ 5, too short 2; camera
still 36, twos 35, ones 32, threes 1.

## Tool 2: scenediff.py (built and checked today)

Snapshots objects (transform, mesh, materials, modifiers, animation keys,
camera, light), materials (node values and links) and scene settings, then
diffs two snapshots against `--allow` globs. Tested in headless Nalana 2.0.0:
moving one vertex of `Hero_Head` reports only `objects/Hero_Head/mesh` and
passes; a light energy change plus a robe colour change reports
`objects/Key/light` and `materials/RobeCloth` outside the allowed set and
exits 1. Snapshots are stable across sessions: the scene saved in one
Nalana run and reopened in a fresh one diffs empty, including a Boolean
modifier that points at another object (the first version stored that
pointer as a memory address and would have failed this). Not covered yet: world nodes, shape keys, rig bones, render
settings, and a pixel diff of the render to back the scene diff.
