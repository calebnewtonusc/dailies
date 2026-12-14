"""Directed revision gate: apply one note to a scene, keep it only if nothing
outside the note changed.

    Nalana -b scene.blend --python tools/gate.py -- \\
        --edit examples/fix_face.py --allow 'objects/Hero_Head/*' --out revised.blend

Runs in one Blender/Nalana session: snapshot, run the edit script, snapshot,
diff. If every change falls inside --allow, saves --out and exits 0. If not,
saves nothing, prints what moved that shouldn't have, and exits 1. A report
JSON is written next to --out either way.

The edit script can be anything: code an agent wrote, a Nalana agent turn
driven over MCP, a human's script. The gate doesn't care who made the edit,
only what changed.
"""
import json
import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(__file__))
import scenediff  # noqa: E402


def arg(flag, many=False):
    argv = sys.argv[sys.argv.index("--") + 1:]
    if flag not in argv:
        return [] if many else None
    i = argv.index(flag) + 1
    if not many:
        return argv[i]
    out = []
    while i < len(argv) and not argv[i].startswith("--"):
        out.append(argv[i])
        i += 1
    return out


def main():
    import bpy

    edit, out = arg("--edit"), arg("--out")
    allow = arg("--allow", many=True)
    if not edit or not out or not allow:
        sys.exit("usage: --edit SCRIPT --allow GLOB [GLOB...] --out FILE.blend")

    before = scenediff.snapshot()
    runpy.run_path(edit, run_name="__main__")
    bpy.context.view_layer.update()
    after = scenediff.snapshot()
    changed, outside = scenediff.diff(before, after, allow)

    report = {
        "edit": edit,
        "allow": allow,
        "changed": changed,
        "outside_allowed": outside,
        "verdict": "rejected" if outside else ("no change" if not changed else "accepted"),
    }
    with open(os.path.splitext(out)[0] + ".gate.json", "w") as f:
        json.dump(report, f, indent=1)
    print("GATE", json.dumps(report))
    if outside:
        sys.exit(1)
    bpy.ops.wm.save_as_mainfile(filepath=out)


if __name__ == "__main__":
    main()
