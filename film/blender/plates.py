"""Background plate for the 2D shots, frame 1: the board as a dark, defocused macro, deep green mask, round gold bokeh from its own pads, darkest in the middle (white Jira sheets sit there).
Final: one still, 1920x1080 (scale 100), 64 samples. The bokeh discs are drawn, not sampled, so they are clean at any sample count."""
import sys; sys.path.insert(0, "film/blender")
import bpy, math, random
from kit import *
bpy.ops.wm.read_factory_settings(use_empty=True)
import world as W
W.build_world(key=.13, rim=.04, fill=.35, tools=False, background=False)
import board as B
import board_layout as L
B.build_board(node=True); B.set_fault(1, 0)

MID = Vector((1.1, 0, 1)); LOC = MID + Vector((-.8, -3.2, 8.5)); LENS, FOCUS = 52, 5.5
cam = camera(LOC, MID, lens=LENS, fstop=12, focus=None); cam.data.dof.focus_distance = FOCUS
# two low pools of light in opposite corners; the middle stays dark
for n, p, e, c in (("pool_warm", (-1.4, 1.8, 3.4), 62, "#ffc78f"), ("pool_cool", (4.2, -1.3, 3.2), 30, "#bcd2ff")):
    W.area(n, p, (p[0], p[1], 1), (1.6, 1.6), e, srgb(c)).visible_camera = False

# bokeh: every disc sits on the line from the camera to a real pad, at the focus distance, so its rim is crisp
m = bpy.data.materials.new("bokeh"); N = Nodes(m); r = N.vec("LENGTH", N.obj(), out="Value"); ob = N.node("ShaderNodeObjectInfo", out="Random")
e = N.node("ShaderNodeEmission", Color=srgb("#E0AE4F"), Strength=(1 - r.smooth(.9, 1.0)) * (r.pow(5) * .45 + .55) * (ob * .17 + .05))
N.t.links.new(N.node("ShaderNodeAddShader", i0=e, i1=N.node("ShaderNodeBsdfTransparent", Color=(1, 1, 1, 1))).k, N.out.inputs[0]); m.cycles.emission_sampling = "NONE"
R = cam.rotation_quaternion.to_matrix(); fw = -(R @ Vector((0, 0, 1))); half = FOCUS * 18 / LENS; rnd = random.Random(11); seen = []
for k, q in L.pads(L.NODE).items():
    d = Vector((q[0], q[1], 1.0)) - LOC; c = d * (FOCUS / d.dot(fw)); v = R.transposed() @ c; x, y = v.x / half, v.y / (half * 9 / 16)          # -1..1 across the frame
    if abs(x) > 1.05 or abs(y) > 1.1 or (x / .58) ** 2 + (y / .55) ** 2 < 1 or any((x - a) ** 2 + ((y - b) * .5625) ** 2 < .07 ** 2 for a, b in seen): continue
    seen.append((x, y)); s = .092 * rnd.uniform(.75, 1.3); o = mesh_obj("bokeh", [(math.cos(i * math.pi / 32), math.sin(i * math.pi / 32), 0) for i in range(64)], [tuple(range(64))], m, LOC + c, smooth=0); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = cam.rotation_quaternion; o.scale = (s, s, s)
print("bokeh discs", len(seen))
sc = bpy.context.scene; sc.frame_start = sc.frame_end = 1; sc.render.use_motion_blur = False
