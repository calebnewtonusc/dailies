"""Build a small two-character blockout and save it.

    Nalana -b --factory-startup --python examples/make_scene.py -- scene.blend

Two figures on a road at dusk: Hero and Elder, a camera, a warm key and a
cool rim. Crude on purpose; it's a test bed for the gate, not art.
"""
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    return m


def figure(prefix, x, height, skin, cloth):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.28, depth=height * 0.8,
                                        location=(x, 0, height * 0.4))
    body = bpy.context.object
    body.name = f"{prefix}_Robe"
    body.data.materials.append(cloth)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(x, 0, height * 0.88))
    head = bpy.context.object
    head.name = f"{prefix}_Head"
    head.data.materials.append(skin)


figure("Hero", -0.5, 1.65, mat("HeroSkin", (0.55, 0.36, 0.25)),
       mat("HeroCloth", (0.22, 0.24, 0.42)))
figure("Elder", 0.5, 1.6, mat("ElderSkin", (0.62, 0.45, 0.33)),
       mat("ElderShawl", (0.35, 0.33, 0.3)))

bpy.ops.mesh.primitive_plane_add(size=30)
bpy.context.object.name = "Road"
bpy.context.object.data.materials.append(mat("Dust", (0.5, 0.42, 0.3)))

bpy.ops.object.light_add(type="SUN", rotation=(1.2, 0, 0.6))
key = bpy.context.object
key.name = "Key"
key.data.energy = 3.0
key.data.color = (1.0, 0.8, 0.6)
bpy.ops.object.light_add(type="AREA", location=(0, 3, 2.5))
rim = bpy.context.object
rim.name = "Rim"
rim.data.energy = 200
rim.data.color = (0.6, 0.7, 1.0)

bpy.ops.object.camera_add(location=(0, -5, 1.5), rotation=(1.45, 0, 0))
bpy.context.scene.camera = bpy.context.object
bpy.context.object.name = "Cam"
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out)
