"""S6 stack, 399 frames, static camera. Render only the moves (101 frames): [19,31] [75,86] [150,161] [200,211] [265,276] [315,354].
Every range ends on a held pose; HyperFrames holds it until the next range. Right 40% calm."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json, math, os
from kit import *
bpy.ops.wm.read_factory_settings(use_empty=True)
import world as W
W.build_world(key=1.05)
for n in ("reel", "tweezers", "wire_coil", "iron_stand", "spool_0", "spool_1", "spool_2"):
    for o in [bpy.data.objects[n]] + list(bpy.data.objects[n].children_recursive): o.hide_render = True
import board as B
import board_layout as L
node = B.build_board(node=True); D = bpy.data.objects          # U3 stays empty and red: it is only fitted in shot_end
OPEN = (20, 75, 150, 200, 265); DUR = 11; LIFT, GAP = 1.25, 1.62; T = (.04, .03, .04, .025, .025)

# --- the real board becomes the component layer: thin edge, no standoffs or screws
import bmesh
me = D["EDGE"].data; bm = bmesh.new(); bm.from_mesh(me); br = [i for i, m in enumerate(me.materials) if "brass" in m.name.lower()]
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in br], context="FACES")
for v in bm.verts: v.co.z = min(v.co.z, L.TOP - (L.TOP - v.co.z) * T[0] / L.T)
bm.to_mesh(me); bm.free()

# --- four more layers, each with its own face
TEX = lambda N, f: N.node("ShaderNodeTexImage", {"image": img(f)}, Vector=N.vec("ADD", N.vec("MULTIPLY", N.obj(), (1 / L.W, 1 / L.H, 0)), (.5, .5, 0)))
def img(f): i = bpy.data.images.load(os.path.abspath(f), check_existing=True); i.colorspace_settings.name = "Non-Color"; return i
def rgb(N, k):
    n = N.t.nodes.new("ShaderNodeSeparateColor"); N.put(n.inputs[0], k); return [S(N, o) for o in n.outputs]
def weave(N, f=9.0):
    x, y, z = N.xyz(N.obj()); a = (x * f).frac(); b = (y * f).frac(); u = ((a - .5).abs() * -4 + 1).max(-1); v = ((b - .5).abs() * -4 + 1).max(-1); par = (((x * f).floor() + (y * f).floor()) * .5).frac().gt(.25); return par * (u * .5 + .5) + (1 - par) * (v * .5 + .5), par
NODE, GATE = "film/blender/tex/node.png", "film/blender/tex/gateway.png"
def m_copper():
    m = bpy.data.materials.new("layer copper"); N = Nodes(m); cu, _, op = rgb(N, TEX(N, NODE)); n = N.noise(scale=.9, detail=5); s = N.noise(scale=1, detail=3, stretch=(1.2, 40, 1))
    N.set(Base_Color=N.mix(cu, srgb("#14130c"), N.mix(n.smooth(.3, .7), srgb("#c9763f"), srgb("#e59a5e"))), Metallic=cu * .9, Roughness=n.smooth(.3, .7, .3, .44) + s * .06, Normal=N.bump(cu + s * .05, .8, .006)); return m
def m_core():
    m = bpy.data.materials.new("layer core"); N = Nodes(m); w, par = weave(N); _, _, op = rgb(N, TEX(N, NODE)); n = N.noise(scale=.7, detail=4)
    c = N.mix(w, srgb("#6f6a35"), N.mix(par, srgb("#c8bd7c"), srgb("#b3a964"))); c = N.mix(n.smooth(.35, .7) * .3, c, srgb("#8c8a48")); c = N.mix(op, c, srgb("#d98d54"))
    N.set(Base_Color=c, Metallic=op, Roughness=n.smooth(.3, .7, .3, .46), Coat_Weight=.35, Coat_Roughness=.18, Normal=N.bump(w, .7, .008)); return m
def m_signal():
    m = bpy.data.materials.new("layer signal"); N = Nodes(m); cu, _, op = rgb(N, TEX(N, GATE)); ln = (1 - cu).smooth(.35, .65); n = N.noise(scale=1.1, detail=4)
    N.set(Base_Color=N.mix(ln, N.mix(n.smooth(.3, .7), srgb("#0b3526"), srgb("#14523c")), srgb("#e6b65a")), Metallic=ln, Roughness=N.math("ADD", (1 - ln) * n.smooth(.3, .7, .26, .4), ln * .26), Coat_Weight=(1 - ln) * .3, Coat_Roughness=.12, Normal=N.bump(ln, .8, .006)); return m
def m_ground():
    m = bpy.data.materials.new("layer ground"); N = Nodes(m); x, y, z = N.xyz(N.obj()); _, _, op = rgb(N, TEX(N, NODE)); f = 3.4
    h = (((x + y) * f).frac() - .5).abs().gt(.36).max((((x - y) * f).frac() - .5).abs().gt(.36)); rim = (x.abs() - 4.28).max(y.abs() - 2.78).gt(0); island = N.noise(scale=.42, detail=0).gt(.56); g = h.max(rim).max(island).max(op); n = N.noise(scale=1.2, detail=4)
    N.set(Base_Color=N.mix(g, srgb("#0a1f1a"), N.mix(n.smooth(.3, .7), srgb("#d9a648"), srgb("#eec473"))), Metallic=g * .9, Roughness=n.smooth(.3, .7, .3, .42) * g + (1 - g) * .4, Normal=N.bump(g, .8, .006)); return m
rim = {1: material("rim copper", "#a8683c", .35, metal=1), 2: material("rim core", "#a59a5c", .5), 3: material("rim mask", "#0e4532", .35, coat=.3), 4: material("rim ground", "#b98a3c", .35, metal=1)}
roots = [node]; z = 0
for i, mk in enumerate((m_copper, m_core, m_signal, m_ground), 1):
    z -= T[i - 1]; r = empty(f"layer_{i + 1}"); o = bpy.data.objects.new(f"sheet_{i + 1}", D["PCB"].data.copy()); link(o, r); o.location.z = z - .0008; o.data.materials.clear(); o.data.materials.append(mk()); o.data.materials.append(rim[i])
    md = o.modifiers.new("thick", "SOLIDIFY"); md.thickness = T[i] - .001; md.offset = -1; md.material_offset_rim = 1; roots.append(r)

# --- enclosure and standoffs
enc = W.build_enclosure(lid_h=2.0)
for x, y in L.MOUNT: lathe("standoff", [(.25, .5), (.25, L.TOP - L.T), (.11, L.TOP - L.T), (.11, .6)], W.m_brass(), (x, y, 0), parent=enc["base"], seg=6, smooth=20)

def pop(f, a):                                            # quick start, soft landing, exact at a+DUR
    return 0 if f < a else ease((f - a + 1) / (DUR + 1), "out")
def height(i, f):
    """Rise of layer i (0 = top). Opening 0 lifts the whole board; opening k parts layer k from the ones above it."""
    h = LIFT * pop(f, OPEN[0]) + sum(GAP * pop(f, OPEN[k]) for k in range(1, 5) if i < k)
    return h * (1 - ease((f - 314) / (333 - i * .6 - 314), "smoother"))
def lid(f):                                               # out of frame until 326, lands at 350, small settle, still at 354
    if f <= 350: return 15 * (1 - ease((f - 324) / 26, "smoother") ** .9)
    return .07 * math.sin(math.pi * min(1, (f - 350) / 4)) * (1 - (f - 350) / 8) if f < 354 else 0.0
for i, r in enumerate(roots): bake(r, "location", lambda f, i=i: height(i, f), 1, 399, 2)
bake(enc["lid"], "location", lid, 1, 399, 2)

# --- a soft card where the copper mirrors it back to the camera, so the metal sheets glow instead of reflecting a dark room
card = W.area("sheet_card", (32, 66, 38), (0, 0, 5), (80, 34), 15000, srgb("#ffe2bd")); card.visible_camera = False

# --- static camera: stack on the left, right 40% free
az, el, dist = math.radians(-24), math.radians(23), 50; d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); right = Vector((math.cos(az), math.sin(az), 0))
look = Vector((0, 0, 4.7)) + right * 5.6; cam = camera(look + d * dist, look, lens=60, fstop=4.5, focus=Vector((0, -1.5, 5)))
tr = {}
for i, r in enumerate(roots):
    e = empty(f"edge_{i + 1}", (4.5, -1.6, L.TOP - sum(T[:i]) - T[i] / 2), parent=r); tr[f"layer {i + 1}"] = e.name
e = empty("edge_lid", (5.9, -1.6, 2.9), parent=enc["lid"]); tr["lid"] = e.name
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 399; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4; sc["track"] = json.dumps(tr)
