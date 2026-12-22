"""S2 reveal, 144 frames. Render only [1,58] (pull back) and [85,138] (push into the screen): 112 frames.
Hold frame 58 for 59-84 and frame 138 (the exact screenshot) for 139-144. Frame 1 = last frame of shot_open."""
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

# camera path: from the macro up and back to the wide, then along the display normal
LENS0, LENS1 = 80, 50
A = U3 + Vector((-1.5, -4.6, 3.0)); LOOK0 = U3.copy(); WIDE = Vector((-5, -38, 17)); FAR = Vector((-3, 33, 4.7)); NEAR = WIDE.lerp(FAR, 38 / 71)       # NEAR: where the wide's centre line passes the board
Z = end["loc"]; APP = Z + end["normal"] * 14 + Vector((-1.5, 0, 1.0))
def bez(t, *p):
    while len(p) > 1: p = [a.lerp(b, t) for a, b in zip(p, p[1:])]
    return p[0]
def quat(a, b): return (b - a).to_track_quat("-Z", "Y")
def wide(f):                                              # the wide is a held pose: 58 = 84
    return WIDE
def pose(f):
    u = seg(f, 1, 58, "smoother"); loc = bez(u, A, A + Vector((-1.2, -4, 5)), WIDE + Vector((2, 9, 6)), wide(f)); look = LOOK0.lerp(NEAR, seg(f, 6, 58, "smoother")); q = quat(loc, look); lens = LENS0 + (35 - LENS0) * seg(f, 1, 56)
    dU, dM = (U3 - loc).length, (Vector((4, 16, 4)) - loc).length; foc = dU + (dM - dU) * seg(f, 34, 58); fs = 14 - 10.6 * seg(f, 4, 44)
    if f > 84:
        w = seg(f, 84, FILL, "smoother"); qw = quat(wide(f), NEAR); loc = bez(w, wide(f), wide(f).lerp(APP, .55), APP, Z); q = qw.slerp(end["quat"], seg(f, 84, FILL - 6, "smoother")); lens = 35 + (LENS1 - 35) * seg(f, 90, FILL)
        dM = (Vector((4, 16, 4)) - loc).length; foc = dM + ((end["centre"] - loc).length - dM) * seg(f, 84, 106); fs = 3.4 + 30 * seg(f, 104, FILL)
    if f >= FILL: loc, q, lens, foc = Z, end["quat"], LENS1, end["dist"]
    return dict(loc=loc, quat=q, lens=lens, fstop=fs, focus=foc)
cam = camera(A, U3); bake_camera(cam, pose, 1, 144)
for f in range(1, 145): W.set_screen(laptop, bright=.80 + .20 * seg(f, 85, FILL - 4), reflect=1 - seg(f, 90, FILL - 8), frame=f)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 144; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
sc["track"] = json.dumps({"U3": list(U3)})
