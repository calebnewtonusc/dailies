"""Run in Blender: build a tiny scene, snapshot, make one allowed edit and
one forbidden edit, snapshot each. Paths come after '--'."""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(__file__))
import scenediff  # noqa: E402

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_uv_sphere_add(location=(0, 0, 1.6))
head = bpy.context.object
head.name = "Naomi_Head"
bpy.ops.mesh.primitive_cylinder_add(location=(0, 0, 0.8))
bpy.context.object.name = "Naomi_Robe"
robe_mat = bpy.data.materials.new("RobeCloth")
robe_mat.use_nodes = True
bpy.context.object.data.materials.append(robe_mat)
bpy.ops.object.light_add(type="SUN")
bpy.context.object.name = "Key"

import json  # noqa: E402

# a modifier that points at another object, to check pointers snapshot stably
mod = head.modifiers.new("Cut", "BOOLEAN")
mod.object = bpy.data.objects["Naomi_Robe"]
json.dump(scenediff.snapshot(), open(f"{out}/a.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/a.blend")
# allowed: reshape the face (move a vertex)
head.data.vertices[0].co.z += 0.05
json.dump(scenediff.snapshot(), open(f"{out}/b.json", "w"))
# forbidden side effect: the key light drifts and the robe colour changes
bpy.data.objects["Key"].data.energy *= 1.3
bsdf = next(n for n in robe_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.8, 0.1, 0.1, 1)
json.dump(scenediff.snapshot(), open(f"{out}/c.json", "w"))
print("ok")
