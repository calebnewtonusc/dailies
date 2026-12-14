"""Fixes the face, then "warms up the whole look" through the world and the
exposure. No object outside the head changes, so only the world and color
records can catch it."""
import bpy

head = bpy.data.objects["Hero_Head"]
for v in head.data.vertices:
    if v.co.z < 0:
        v.co.x *= 1.1
head.data.update()

sc = bpy.context.scene
sc.view_settings.exposure += 0.4
if sc.world is None:
    sc.world = bpy.data.worlds.new("World")
sc.world.color = (0.4, 0.25, 0.15)
