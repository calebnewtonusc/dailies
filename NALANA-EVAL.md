# Adding a revision suite to Nalana-eval

[Nalanaio/Nalana-eval](https://github.com/Nalanaio/Nalana-eval) grades how
well a model builds from a prompt. This is a concrete proposal for grading
how well it takes a note on a scene that already exists. Read from its code
on 2026-12-14 (file:line refs are to that version). No code was copied: the
repo has no LICENSE file (only `license = "MIT"` in `pyproject.toml:11`).

## What's there now

- A case is a `TestCaseCard` (`nalana_eval/schema.py:500-536`). Its
  `initial_scene` is a list of primitive seeds: name, location, rotation,
  scale (`schema.py:211-243`). No materials, cameras or modifiers, and no
  way to load a `.blend`; `wm.open_mainfile` is on the op blocklist for model
  output (`contracts.py:47`).
- Edits to a seeded scene exist as a task family (`SEEDED_TRANSFORM_EDIT`,
  `schema.py:81`, e.g. "Scale the cube" in
  `fixtures/starter_v3/transformations.json`). But the model is never shown
  what's in the scene; the prompt is only the variant text plus the system
  prompt (`runners/base.py:102-108`).
- L2 constraints are real (`ConstraintEvaluator`, `evaluator.py:25-63`:
  counts, types, names, bounding boxes, material color, topology, weighted
  soft metrics).
- The check closest to this repo is a stub. `scene_mutation.preserve_seed_objects`
  is declared and set in `safety.json:180`, but its check is a literal `pass`
  (`evaluator.py:99-102`). `positions` and `relative_positions` are declared
  (`schema.py:356-357`) and never read. The `new_object_count` soft metric
  returns total meshes, not a change (`evaluator.py:250-251`).
- L1 (op-by-op comparison) is described in the README but has no code
  beyond a legacy schema (`legacy_schema.py:197-222`).
- Blender runs headless, pinned to 4.2.3 LTS in Docker
  (`Dockerfile:30-34`); Nalana itself is on Blender 5.1.

## The change, in seven pieces

1. `schema.InitialScene`: add `blend_path: Optional[str]`, so a case can
   start from an approved scene.
2. `dispatcher.reset_scene` (`dispatcher.py:40-78`): when `blend_path` is
   set, the eval itself opens that file. The blocklist only applies to model
   output, so this is fine.
3. `single_run.run_one_case` and the worker loop: capture the scene before
   the model's steps as well as after, and return both. `scenediff.py` in
   this repo is a working version of that capture (objects, meshes,
   materials, modifiers, animation, lights, camera, world, color, render
   settings, compositor), stable across sessions.
4. `HardConstraints`: add `scene_diff: {allowed: [...], locked: [...]}`.
5. `ConstraintEvaluator`: add a `_check_diff(before, after)` that fails on
   any change outside `allowed` or inside `locked`. This also gives the
   `preserve_seed_objects` stub a real implementation.
6. The runner prompt: include a summary of the starting scene (objects,
   materials, what's locked), the way `tools/dailies.py` does, so the model
   knows what it's editing.
7. A new `TaskFamily.REVISION`.

A case would look like:

```json
{
  "id": "REV-001",
  "task_family": "revision",
  "prompt_variants": ["the lamp shade should be red"],
  "initial_scene": { "blend_path": "fixtures/scenes/approved_room.blend" },
  "hard_constraints": {
    "materials": [{ "target": "LampShade", "base_color": [0.8, 0.1, 0.1] }],
    "scene_diff": {
      "allowed": ["materials/LampShade*", "objects/LampShade/*"],
      "locked": ["objects/Sofa/*", "materials/Sofa*"]
    }
  }
}
```

## Why it's worth it for Nalana

Every model Nalana compares would also get a score for taking a note
without breaking approved work, the thing users hit once a scene matters to
them. Our small baseline (README) already showed a plain prompt adding an
unasked-for object and moving a locked character on a vague note.
