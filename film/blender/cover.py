"""No render: prints how much of the frame each falling part covers and whether it passes over U3.  blender -b --factory-startup -P shot_open.py -P cover.py"""
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as w2c
s = bpy.context.scene; big = {}
for f in range(1, 96):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); u = w2c(s, s.camera, Vector((3.2, .3, 1)))
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render or not o.parent or "." in o.name or o.name in ("PCB", "EDGE", "PADS"): continue
        m = o.evaluated_get(dg).matrix_world; p = [w2c(s, s.camera, m @ Vector(c)) for c in o.bound_box]
        if min(q.z for q in p) < .05: continue
        x0, x1, y0, y1 = min(q.x for q in p), max(q.x for q in p), min(q.y for q in p), max(q.y for q in p); a = max(0, min(1, x1) - max(0, x0)) * max(0, min(1, y1) - max(0, y0))
        hit = x0 < u.x < x1 and y0 < u.y < y1 and min(q.z for q in p) < u.z
        if a > .08 or (hit and 0 < u.x < 1): big.setdefault(o.name, []).append((f, round(a, 2), "OVER U3" if hit else ""))
for k, v in big.items(): print("COVER", k, v[0], max(v, key=lambda t: t[1]), v[-1], "over U3:", [t[0] for t in v if t[2]])
print("COVER done")
