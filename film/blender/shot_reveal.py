"""S2 reveal, 144 frames: the glowing empty BME280 site -> board and laptop on the bench -> square into the display, exact full frame 138-144."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json, os
from kit import *
bpy.ops.wm.read_factory_settings(use_empty=True)
import world as W

SCREEN = next(p for p in ("film/hf/assets/shots4x/f01-issue.png", "film/shots/f01-issue.png") if os.path.exists(p))
FILL = 138                                                # from here the screenshot fills the frame exactly
W.build_world()
try:
    import board as B
    B.build_board(node=True); U3 = Vector(B.SITES["U3"])
except ImportError:                                       # stand-in until board.py exists
    U3 = Vector((3.2, .3, 1.0)); prism("slab", 9, 6, .16, .3, .01, material("mask", "#0C3B2C", .35, coat=.3), (0, 0, .84))
    prism("u3_glow", .25, .25, .002, .02, .0005, emitter("fault", "#FF3B2A", 4), U3)
    for x in (-4, 4):
        for y in (-2.5, 2.5): lathe("standoff", [(0, 0), (.25, 0), (.25, .48), (0, .48)], W.m_brass(), (x, y, .36), seg=6)
if "U3" in bpy.data.objects:
    for o in [bpy.data.objects["U3"], *bpy.data.objects["U3"].children_recursive]: o.hide_render = True
laptop = W.build_laptop(SCREEN, (7.5, 11.5, W.BENCH_Z), -7); end = W.fill_pose(laptop)

# camera path: Bezier from the macro, up and back, then along the display normal
LENS0, LENS1 = 80, 50
A = U3 + Vector((-1.5, -4.6, 3.0)); WIDE = Vector((-6.5, -29.5, 17.5)); LOOKW = Vector((3.6, 11.5, 6.2)); Z = end["loc"]
q0 = (U3 - A).to_track_quat("-Z", "Y"); qw = (LOOKW - WIDE).to_track_quat("-Z", "Y"); APP = Z + end["normal"] * 9 + Vector((0, 0, 1.5))
def bez(t, *p):
    while len(p) > 1: p = [a.lerp(b, t) for a, b in zip(p, p[1:])]
    return p[0]
def pose(f):
    if f <= 62:
        u = seg(f, 1, 62, "smoother"); loc = bez(u, A, A + Vector((-1.6, -5, 5.5)), WIDE + Vector((1.5, 6, 3.5)), WIDE); q = q0.slerp(qw, seg(f, 1, 58, "smoother")); lens = LENS0 + (35 - LENS0) * seg(f, 1, 60)
        foc = (U3 - loc).length + ((Vector((4, 14, 3)) - loc).length - (U3 - loc).length) * seg(f, 24, 62); fs = 5.6 + 1.0 * u
    else:
        u = seg(f, 84, FILL, "smoother"); d = seg(f, 62, 90, "lin"); drift = Vector((.7, 1.1, -.35)) * d; loc = bez(u, WIDE + drift, WIDE + drift + Vector((3, 8, 4)), APP, Z); q = qw.slerp(end["quat"], seg(f, 82, FILL - 6, "smoother")); lens = 35 + (LENS1 - 35) * seg(f, 84, FILL)
        g = (Vector((4, 14, 3)) - loc).length; foc = g + ((end["centre"] - loc).length - g) * seg(f, 80, 112); fs = 6.6 + 30 * seg(f, 100, FILL)
    if f >= FILL: loc, q, lens, foc = Z, end["quat"], LENS1, end["dist"]
    return dict(loc=loc, quat=q, lens=lens, fstop=fs, focus=foc)
cam = camera(A, U3); bake_camera(cam, pose, 1, 144)
for f in range(1, 145): W.set_screen(laptop, bright=.80 + .20 * seg(f, 84, FILL - 4), reflect=1 - seg(f, 90, FILL - 8), frame=f)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 144; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
sc["track"] = json.dumps({"U3": list(U3)})
