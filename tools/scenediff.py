"""Snapshot a Blender scene and diff two snapshots against a declared change.

Inside Blender (Nalana is Blender 5.1, so this runs there too):
    Nalana -b scene.blend --python tools/scenediff.py -- snap OUT.json
Anywhere:
    python3 tools/scenediff.py diff BEFORE.json AFTER.json --allow 'objects/Hero_Head*' 'materials/HeroSkin*'

The diff lists every changed path and fails (exit 1) if any change falls
outside the --allow globs. That is the check a "fix the face only" note
needs: the edit may touch the face, and nothing else may move.
"""
import fnmatch
import hashlib
import json
import sys


def _r(v, nd=5):
    try:
        return [round(float(x), nd) for x in v]
    except TypeError:
        return round(float(v), nd)


def _h(data):
    return hashlib.sha1(json.dumps(data, sort_keys=True).encode()).hexdigest()[:12]


def _props(struct):
    """Stable values of an RNA struct's properties. Pointers become names, so
    a snapshot doesn't carry memory addresses that change between sessions."""
    out = []
    for p in struct.bl_rna.properties:
        if p.identifier in ("rna_type", "name") or p.type == "COLLECTION":
            continue
        v = getattr(struct, p.identifier, None)
        if p.type == "POINTER":
            out.append(getattr(v, "name", None) if v is not None else None)
        elif p.type in ("FLOAT", "INT"):
            out.append(_r(v))
        else:
            out.append(str(v))
    return out


def snapshot():
    import bpy  # only inside Blender

    snap = {}
    for o in bpy.data.objects:
        base = f"objects/{o.name}"
        snap[f"{base}/transform"] = _h([_r(o.location), _r(o.rotation_euler), _r(o.scale)])
        snap[f"{base}/parent"] = o.parent.name if o.parent else None
        snap[f"{base}/data"] = o.data.name if o.data else None
        snap[f"{base}/materials"] = [s.material.name if s.material else None for s in o.material_slots]
        snap[f"{base}/modifiers"] = _h([[m.name, m.type] + _props(m) for m in o.modifiers])
        snap[f"{base}/visible"] = [o.hide_render, o.hide_viewport]
        if o.type == "MESH":
            me = o.data
            co = [0.0] * (len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            snap[f"{base}/mesh"] = _h([len(me.vertices), len(me.polygons), _r(co, 4)])
        if o.animation_data and o.animation_data.action:
            act = o.animation_data.action
            keys = []
            for fc in getattr(act, "fcurves", []):
                keys.append([fc.data_path, fc.array_index,
                             [_r(k.co) for k in fc.keyframe_points],
                             [k.interpolation for k in fc.keyframe_points]])
            snap[f"{base}/animation"] = _h(keys)
        if o.type == "CAMERA":
            c = o.data
            snap[f"{base}/camera"] = _h([_r(c.lens), _r(c.sensor_width), _r(c.shift_x), _r(c.shift_y)])
        if o.type == "LIGHT":
            li = o.data
            snap[f"{base}/light"] = _h([li.type, _r(li.energy), _r(li.color)])
    for m in bpy.data.materials:
        if not m.use_nodes:
            snap[f"materials/{m.name}"] = _h(_r(m.diffuse_color))
            continue
        nodes = []
        for n in m.node_tree.nodes:
            ins = []
            for i in n.inputs:
                dv = getattr(i, "default_value", None)
                try:
                    ins.append([i.identifier, _r(dv)])
                except (TypeError, ValueError):
                    ins.append([i.identifier, getattr(dv, "name", str(dv))])
            # image textures and other node settings live outside inputs
            img = getattr(n, "image", None)
            if img is not None:
                ins.append(["image", img.name, img.filepath])
            nodes.append([n.name, n.bl_idname, ins])
        links = sorted([l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier]
                       for l in m.node_tree.links)
        snap[f"materials/{m.name}"] = _h([sorted(nodes), links])
    sc = bpy.context.scene
    snap["scene/frames"] = [sc.frame_start, sc.frame_end, sc.render.fps]
    snap["scene/camera"] = sc.camera.name if sc.camera else None
    snap["scene/world"] = sc.world.name if sc.world else None
    # Things that change every pixel without touching any object.
    vs = sc.view_settings
    snap["scene/color"] = [vs.view_transform, vs.look, _r(vs.exposure), _r(vs.gamma)]
    snap["scene/render"] = _h([sc.render.engine, sc.render.resolution_x,
                               sc.render.resolution_y, sc.render.film_transparent])
    if sc.world:
        w = sc.world
        if w.use_nodes and w.node_tree:
            vals = []
            for n in w.node_tree.nodes:
                for i in n.inputs:
                    dv = getattr(i, "default_value", None)
                    try:
                        vals.append([n.name, i.identifier, _r(dv)])
                    except (TypeError, ValueError):
                        vals.append([n.name, i.identifier, str(getattr(dv, "name", dv))])
            snap[f"worlds/{w.name}"] = _h(sorted(vals))
        else:
            snap[f"worlds/{w.name}"] = _h(_r(w.color))
    comp = getattr(sc, "compositing_node_group", None) or getattr(sc, "node_tree", None)
    if comp is not None:
        snap["scene/compositor"] = _h(sorted(
            [n.name, n.bl_idname, n.mute] for n in comp.nodes))
    return snap


def diff(before, after, allow):
    keys = sorted(set(before) | set(after))
    changed = [k for k in keys if before.get(k, "<absent>") != after.get(k, "<absent>")]
    outside = [k for k in changed if not any(fnmatch.fnmatch(k, g) for g in allow)]
    return changed, outside


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if argv[0] == "snap":
        json.dump(snapshot(), open(argv[1], "w"), indent=1, sort_keys=True)
        print("snapshot", argv[1])
        return
    if argv[0] == "diff":
        before, after = json.load(open(argv[1])), json.load(open(argv[2]))
        allow = argv[argv.index("--allow") + 1:] if "--allow" in argv else []
        changed, outside = diff(before, after, allow)
        print(json.dumps({"changed": changed, "outside_allowed": outside}, indent=1))
        sys.exit(1 if outside else 0)


if __name__ == "__main__":
    main()
