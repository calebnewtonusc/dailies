"""Render a scene before and after an edit, for the README picture.

    Nalana -b scene.blend --python examples/render_compare.py -- EDIT.py OUT_PREFIX

Writes OUT_PREFIX_before.png and OUT_PREFIX_after.png. The edit is applied
without the gate, so you can see what a sloppy edit actually does.
"""
import runpy
import sys

import bpy

edit, prefix = sys.argv[sys.argv.index("--") + 1:][:2]
sc = bpy.context.scene
try:
    sc.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError:
    sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 640, 400
sc.render.filepath = f"{prefix}_before.png"
bpy.ops.render.render(write_still=True)
runpy.run_path(edit, run_name="__main__")
sc.render.filepath = f"{prefix}_after.png"
bpy.ops.render.render(write_still=True)
