"""Run one edit on a scene and keep it only if it passed every check.

    Nalana -b scene.blend --python tools/gate.py -- \\
        --edit EDIT.py --allow GLOB [GLOB...] --out revised.blend \\
        [--locks locks.json] [--render DIR]

Checks, in order:
  1. scene: every changed path (objects, meshes, materials, modifiers,
     animation, lights, camera, scene settings) must match an --allow glob.
  2. locks: no changed path may match a glob in locks.json (approved work),
     even if --allow lists it.
  3. picture (with --render): renders before and after and warns (does not
     block) when changed pixels land far from the allowed objects. Skipped
     for light, camera and world notes, which change the whole frame.

Pass: saves --out. Fail: saves nothing. Either way writes <out>.gate.json and
prints a GATE line.

    Nalana -b scene.blend --python tools/gate.py -- --inventory OUT.json
writes the list of objects and materials an agent may refer to.
"""
import fnmatch
import json
import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(__file__))
import scenediff  # noqa: E402

PIXEL_DIFF = 0.04     # a pixel "changed" if any channel moved more than this
OUTSIDE_LIMIT = 0.02  # share of changed pixels allowed outside the region
REGION_PAD = 0.04     # screen-space padding around allowed objects


def args():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, key = {}, None
    for a in argv:
        if a.startswith("--"):
            key = a[2:]
            out[key] = []
        elif key:
            out[key].append(a)
    return out


def inventory(path):
    import bpy

    inv = {
        "objects": [{"name": o.name, "type": o.type,
                     "materials": [s.material.name for s in o.material_slots if s.material],
                     "location": [round(v, 3) for v in o.location]}
                    for o in bpy.data.objects],
        "materials": [m.name for m in bpy.data.materials],
        "camera": bpy.context.scene.camera.name if bpy.context.scene.camera else None,
    }
    with open(path, "w") as f:
        json.dump(inv, f, indent=1)
    print("INVENTORY", path)


def render_to(path):
    import bpy

    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            continue
    sc.render.resolution_x, sc.render.resolution_y = 480, 300
    sc.render.resolution_percentage = 100
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def load_pixels(path):
    import bpy

    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = list(img.pixels)
    bpy.data.images.remove(img)
    return w, h, px


def allowed_objects(allow):
    """Objects an allow list names directly, or through a material they use."""
    import bpy

    hit = []
    for o in bpy.data.objects:
        own = any(fnmatch.fnmatch(f"objects/{o.name}/x", g) for g in allow)
        mats = any(fnmatch.fnmatch(f"materials/{s.material.name}", g)
                   for s in o.material_slots if s.material for g in allow)
        if own or mats:
            hit.append(o)
    return hit


def screen_box(objs):
    """Screen-space box (0..1) around the objects, as currently placed."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    sc = bpy.context.scene
    pts = [world_to_camera_view(sc, sc.camera, o.matrix_world @ Vector(c))
           for o in objs if o.type == "MESH" for c in o.bound_box]
    if not pts:
        return None
    return (min(p.x for p in pts), min(p.y for p in pts),
            max(p.x for p in pts), max(p.y for p in pts))


def union(a, b):
    if a is None or b is None:
        return a or b
    return (min(a[0], b[0]) - REGION_PAD, min(a[1], b[1]) - REGION_PAD,
            max(a[2], b[2]) + REGION_PAD, max(a[3], b[3]) + REGION_PAD)


def picture_check(before, after, region):
    w, h, a = load_pixels(before)
    _, _, b = load_pixels(after)
    changed = outside = 0
    for i in range(0, len(a), 4):
        if max(abs(a[i] - b[i]), abs(a[i + 1] - b[i + 1]), abs(a[i + 2] - b[i + 2])) <= PIXEL_DIFF:
            continue
        changed += 1
        k = i // 4
        x, y = (k % w + 0.5) / w, (k // w + 0.5) / h  # Blender pixels start bottom-left
        if region is None or not (region[0] <= x <= region[2] and region[1] <= y <= region[3]):
            outside += 1
    share = outside / changed if changed else 0.0
    return {"changed_pixels": changed, "outside_region": outside,
            "outside_share": round(share, 4), "region": region,
            "pass": share <= OUTSIDE_LIMIT}


SAFE_IMPORTS = {"bpy", "bmesh", "math", "mathutils", "random"}
BANNED_NAMES = {"open", "exec", "eval", "compile", "__import__", "globals", "locals",
                "getattr", "setattr", "delattr", "vars", "input", "breakpoint"}


BLOCKED_PATHS = ("bpy.ops.wm", "bpy.ops.script", "bpy.ops.text", "bpy.ops.preferences",
                 "bpy.ops.render", "bpy.ops.image", "bpy.utils", "bpy.app",
                 "bpy.data.texts", "bpy.data.libraries", "bpy.context.preferences")


def _dotted(node):
    parts = []
    while isinstance(node, ast_mod().Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast_mod().Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def ast_mod():
    import ast
    return ast


def script_problems(path):
    """Read an edit script before running it. Model-written code only gets
    scene APIs: no file, process, network or import tricks. Not a sandbox;
    run Nalana inside one for anything untrusted."""
    import ast

    try:
        tree = ast.parse(open(path).read())
    except SyntaxError as e:
        return [f"syntax error: {e}"]
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [n.name for n in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            bad += [f"import {m}" for m in mods if m.split(".")[0] not in SAFE_IMPORTS]
            if any(n.asname for n in node.names):
                bad.append("import ... as (aliasing)")
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("bpy"):
                bad.append("from bpy import (aliasing)")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            bad.append(f"touches {node.attr}")
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)):
            v = node.value
            d = _dotted(v) if isinstance(v, (ast.Attribute, ast.Name)) else None
            if d and (d in SAFE_IMPORTS or d in ("bpy.ops", "bpy.data", "bpy.context",
                                                  "bpy.types", "bpy.props")):
                bad.append(f"assigns {d} to a name (aliasing)")
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            bad.append(f"uses {node.id}")
        elif isinstance(node, ast.Name) and node.id.startswith("__") and node.id != "__name__":
            bad.append(f"uses {node.id}")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            bad.append(f"touches {node.attr}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and "__" in node.value and node.value != "__main__":
            bad.append("string with a dunder name")
        elif isinstance(node, ast.Attribute):
            dotted = _dotted(node)
            if dotted and dotted.startswith(BLOCKED_PATHS):
                bad.append(f"uses {dotted}")
            if node.attr in ("as_module", "filepath", "save_as_mainfile", "save_mainfile"):
                bad.append(f"uses .{node.attr}")
    return sorted(set(bad))


def main():
    import bpy

    a = args()
    if "inventory" in a:
        return inventory(a["inventory"][0])
    edit, out = a.get("edit", [None])[0], a.get("out", [None])[0]
    allow = a.get("allow", [])
    if not edit or not out or not allow:
        sys.exit("usage: --edit SCRIPT --allow GLOB [GLOB...] --out FILE.blend")
    locks = []
    if a.get("locks"):
        with open(a["locks"][0]) as f:
            locks = json.load(f).get("locked", [])
    render_dir = a.get("render", [None])[0]

    if render_dir:
        os.makedirs(render_dir, exist_ok=True)
        render_to(os.path.join(render_dir, "before.png"))
    before = scenediff.snapshot()
    box_before = screen_box(allowed_objects(allow))

    error = None
    unsafe = script_problems(edit)
    if unsafe:
        error = "script refused before running: " + "; ".join(unsafe)
    else:
        try:
            runpy.run_path(edit, run_name="__main__")
        except Exception as e:  # the edit itself crashed
            error = f"{type(e).__name__}: {e}"
    bpy.context.view_layer.update()
    after = scenediff.snapshot()
    changed, outside = scenediff.diff(before, after, allow)
    locked = [k for k in changed if any(fnmatch.fnmatch(k, g) for g in locks)]

    # The picture check is a warning, not a block. Real runs showed why: a
    # moved character leaves a gap and moves its shadow, and a lighting note
    # changes every pixel on purpose. Changes it was meant to catch (world,
    # color management, compositor) are now in the scene record instead.
    picture = None
    if render_dir and not error and changed:
        render_to(os.path.join(render_dir, "after.png"))
        objs = allowed_objects(allow)
        if any(o.type in ("LIGHT", "CAMERA") for o in objs) or \
                any(g.startswith(("worlds/", "scene/")) for g in allow):
            picture = {"skipped": "note is about light, camera or world; "
                                  "the whole frame is expected to change"}
        else:
            picture = picture_check(os.path.join(render_dir, "before.png"),
                                    os.path.join(render_dir, "after.png"),
                                    union(box_before, screen_box(objs)))

    reasons = []
    if error:
        reasons.append(f"edit crashed: {error}")
    if outside:
        reasons.append("changed outside the note: " + ", ".join(outside))
    if locked:
        reasons.append("changed locked (approved) work: " + ", ".join(locked))
    warnings = []
    if picture and picture.get("pass") is False:
        warnings.append(f"{picture['outside_share']:.0%} of changed pixels fall outside "
                        "the allowed objects on screen (shadows, gaps, bounce light?)")
    if not changed and not error:
        reasons.append("edit changed nothing")

    report = {"edit": edit, "allow": allow, "locks": locks, "changed": changed,
              "outside_allowed": outside, "locked_hit": locked, "picture": picture,
              "error": error, "verdict": "rejected" if reasons else "accepted",
              "reasons": reasons, "warnings": warnings,
              "nonce": a.get("nonce", [None])[0]}
    with open(os.path.splitext(out)[0] + ".gate.json", "w") as f:
        json.dump(report, f, indent=1)
    print("GATE", json.dumps(report))
    if reasons:
        sys.exit(1)
    bpy.ops.wm.save_as_mainfile(filepath=out)


if __name__ == "__main__":
    main()
