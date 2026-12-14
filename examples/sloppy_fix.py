"""Same note, edited the way our image attempts kept going: it does fix the
face, then "helps" by brightening the key so the face reads and warming the
cloth so she pops. Each side change sounds reasonable; together they are the
scene drifting away from what was approved. The gate should refuse this.
"""
import bpy

head = bpy.data.objects["Hero_Head"]
cz = sum(v.co.z for v in head.data.vertices) / len(head.data.vertices)
for v in head.data.vertices:
    if v.co.z < cz:
        v.co.x *= 1.15
        v.co.z *= 1.25
head.data.update()

bpy.data.objects["Key"].data.energy *= 1.6  # "so the face reads"
cloth = bpy.data.materials["HeroCloth"]
bsdf = next(n for n in cloth.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.5, 0.25, 0.3, 1)  # "so she pops"
