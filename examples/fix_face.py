"""Note: "the Hero's face is a generic ball, give her a real jaw."

A clean edit: reshape the head mesh only. Widen and drop the lower half into
a jaw and push the brow forward. Touches nothing but Hero_Head.
"""
import bpy

head = bpy.data.objects["Hero_Head"]
cz = sum(v.co.z for v in head.data.vertices) / len(head.data.vertices)
for v in head.data.vertices:
    if v.co.z < cz:  # lower half: square off the jaw
        v.co.x *= 1.15
        v.co.z *= 1.25
    elif v.co.y < 0 and v.co.z > cz + 0.05:  # brow, camera side
        v.co.y *= 1.12
head.data.update()
