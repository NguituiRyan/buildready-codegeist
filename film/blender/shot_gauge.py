"""S3 gauge, 138 frames: needle 0 -> overshoot about 60 -> exactly 53 by frame 34; the lamp comes on red at frame 12. Right third calm."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json, math
from kit import *
bpy.ops.wm.read_factory_settings(use_empty=True)
import world as W
W.build_world(key=.9)
for n in ("reel", "tweezers", "wire_coil"):
    for o in [bpy.data.objects[n]] + list(bpy.data.objects[n].children_recursive): o.hide_render = True
g = W.build_gauge((0, -2, W.MAT_Z), turn=-9)

def needle(f):
    """Damped spring: peak about 60, settled on 53 at frame 34."""
    if f <= 4: return 0.0
    if f >= 34: return 53.0
    t = (f - 4) / 30; w = 53 * (1 - math.exp(-4.4 * t) * (math.cos(6.6 * t) + .42 * math.sin(6.6 * t))); return w + (53 - w) * ease((t - .72) / .28)
def lamp(f):                                              # filament: quick rise, tiny overshoot, steady
    return 0 if f < 12 else 1.12 * ease((f - 11) / 4, "out") - .12 * seg(f, 15, 24)
for f in range(1, 139): W.set_needle(g, needle(f), f); W.set_lamp(g, lamp(f), f)
for d in (bpy.data.objects[g["needle"]], bpy.data.objects["jewel_light"].data, bpy.data.materials["jewel"].node_tree): linear(d)

bpy.context.view_layer.update(); face = bpy.data.objects[g["face"]].matrix_world; P = lambda x, y, z=.8: face @ Vector((x, y, z))
def pose(f):
    u = seg(f, 1, 138, "lin"); u = u * .8 + .2 * ease(u); a = math.radians(-20 + 17 * u); r = 34 - 3.5 * u; c = P(4.1, 6.9)
    loc = c + face.to_3x3() @ Vector((math.sin(a) * r, 1.6 + 1.2 * u, math.cos(a) * r)); return dict(loc=loc, look=c, focus=P(0, 9.2 - 2.2 * seg(f, 40, 110)), roll=0)
cam = camera((0, -30, 9), (0, 0, 9), lens=52, fstop=3.2); bake_camera(cam, pose, 1, 138)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 138; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
sc["track"] = json.dumps({"needle tip": g["tip"], "lamp": g["lamp"]})
