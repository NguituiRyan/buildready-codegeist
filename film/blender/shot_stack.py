"""S6 stack, 399 frames, static camera. Render only the moves (101 frames): [19,31] [75,86] [150,161] [200,211] [265,276] [315,354].
Every range ends on a held pose; HyperFrames holds it until the next range. Right 40% calm."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json, math, os
from kit import *
bpy.ops.wm.read_factory_settings(use_empty=True)
import world as W
W.build_world(rim=.7, fill=.6)
unseen("reel", "tweezers", "wire_coil", "iron_stand", "spool", "drawers", "psu_", "bg_", "shelf", "desk_lamp", "globe_lamp")
import board as B
import board_layout as L
node = B.build_board(node=True); D = bpy.data.objects          # U3 stays empty and red: it is only fitted in shot_end
OPEN = (20, 75, 150, 200, 265); DUR = 11; LIFT, GAP = 1.5, 1.95; T = (.04, .03, .04, .025, .025); FAT = 2.6      # FAT: sheets grow a little thicker while apart, so their edges catch light

# --- the real board becomes the component layer: thin edge, no standoffs or screws
import bmesh
me = D["EDGE"].data; bm = bmesh.new(); bm.from_mesh(me); br = [i for i, m in enumerate(me.materials) if "brass" in m.name.lower()]
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in br], context="FACES")
for v in bm.verts: v.co.z = min(v.co.z, L.TOP - (L.TOP - v.co.z) * T[0] / L.T)
bm.to_mesh(me); bm.free()

# --- four more layers. The patterns are drawn large and as real raised metal, so they read at film size
def clean(name, col, rough, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); N = Nodes(m)
    N.set(Base_Color=srgb(col), Metallic=metal, Roughness=rough, Coat_Weight=coat, Coat_Roughness=.12); return m
COPPER, GOLD, RESIN, GREEN = clean("clean copper", "#d9824a", .34, 1), clean("clean gold", "#e9b85c", .32, 1), clean("dark resin", "#10201a", .45, coat=.2), clean("clean mask", "#0C3B2C", .3, coat=.35)
def m_core():
    m = bpy.data.materials.new("clean core"); N = Nodes(m); x, y, z = N.xyz(N.obj()); f = 5.0; par = (((x * f).floor() + (y * f).floor()) * .5).frac().gt(.25)
    N.set(Base_Color=N.mix(par, srgb("#d9d0a0"), srgb("#cbc089")), Roughness=par * .1 + .36, Coat_Weight=.3, Coat_Roughness=.2); return m
def m_hatch():
    m = bpy.data.materials.new("clean hatch"); N = Nodes(m); x, y, z = N.xyz(N.obj()); f = 1.35; ln = lambda v: ((v * f).frac() - .5).abs().gt(.335)
    g = ln(x + y).max(ln(x - y)).max((x.abs() - 4.12).max(y.abs() - 2.62).gt(0)); N.set(Base_Color=N.mix(g, srgb("#0a2a20"), srgb("#e9b85c")), Metallic=g, Roughness=(1 - g) * .08 + .32, Normal=N.bump(g, .7, .012)); return m

def ribbon(name, paths, w, z, mat, parent, h=.008):
    """Flat raised traces along polylines, mitred at the bends."""
    V, F = [], []
    for p in paths:
        p = [Vector(q) for q in p]; k0 = len(V)
        for i, q in enumerate(p):
            d0 = (q - p[i - 1]).normalized() if i else (p[1] - q).normalized(); d1 = (p[i + 1] - q).normalized() if i < len(p) - 1 else d0; t = (d0 + d1).normalized(); n = Vector((-t.y, t.x)) * (w / 2 / max(.5, t.dot(d0)))
            V += [(*(q - n), z), (*(q - n), z + h), (*(q + n), z + h), (*(q + n), z)]
        for i in range(len(p) - 1):
            a, b = k0 + 4 * i, k0 + 4 * i + 4; F += [(a + 1, b + 1, b + 2, a + 2), (a, b, b + 1, a + 1), (a + 2, b + 2, b + 3, a + 3)]
    return mesh_obj(name, V, F, mat, parent=parent, smooth=0)
def discs(name, pts, r, z, mat, parent, h=.008):
    objs = [lathe("disc", [(r, z), (r, z + h), (0, z + h)], mat, (x, y, 0), parent=parent, seg=28) for x, y in pts]; return join(name, objs, parent)
def bus(n, pitch, x0, y0, x1, y1, bend):                  # n parallel traces with one 45 degree jog
    s = 1 if y1 > y0 else -1; out = []
    for i in range(n): o = i * pitch; a = bend - s * o * .414; out.append([(x0, y0 + o), (a, y0 + o), (a + abs(y1 - y0), y1 + o), (x1, y1 + o)])
    return out
RUNS = bus(5, .34, -4.0, -2.2, 1.0, -.2, -2.9) + bus(4, .34, 1.7, .5, 4.0, 1.2, 2.3) + bus(3, .34, -3.7, 1.2, .8, 1.75, -2.0) + bus(3, .34, 1.7, -2.2, 4.0, -1.1, 2.0)
ENDS = [p for r in RUNS for p in (r[0], r[-1])]; DRILL = [(x * .9, y * .85) for x in range(-4, 5) for y in range(-2, 3) if (x + y) % 2 == 0]
SIG = bus(6, .3, -3.9, -2.2, 3.9, 0, -1.6) + bus(3, .3, -3.9, 1.2, 3.9, 1.8, -.6); SENDS = [p for r in SIG for p in (r[0], r[-1])]
roots = [node]; sheets = []; z = 0
for i, (mt, edge) in enumerate(((COPPER, COPPER), (m_core(), clean("core edge", "#e6dcae", .4)), (GREEN, clean("mask edge", "#1d6b50", .35, coat=.3)), (m_hatch(), GOLD)), 1):
    z -= T[i - 1]; r = empty(f"layer_{i + 1}"); me = D["PCB"].data.copy(); o = bpy.data.objects.new(f"sheet_{i + 1}", me); link(o, r); o.location.z = L.TOP + z - .0008
    for v in me.vertices: v.co.z = 0
    me.materials.clear(); me.materials.append(mt); me.materials.append(edge); md = o.modifiers.new("thick", "SOLIDIFY"); md.thickness = T[i] - .001; md.offset = -1; md.material_offset_rim = 1; roots.append(r); sheets.append(o)
    if i == 1: ribbon("gaps", RUNS, .2, 0, RESIN, o, .002); discs("gap_rings", ENDS, .2, 0, RESIN, o, .003); ribbon("tracks", RUNS, .1, .001, COPPER, o, .006); discs("vias", ENDS, .12, .001, COPPER, o, .006); discs("via_holes", ENDS, .05, .001, RESIN, o, .0075)
    if i == 2: discs("rings", DRILL, .13, 0, COPPER, o, .004); discs("drills", DRILL, .07, 0, RESIN, o, .005)
    if i == 3: ribbon("signals", SIG, .1, 0, GOLD, o, .006); discs("sig_pads", SENDS, .12, 0, GOLD, o, .007); discs("sig_holes", SENDS, .05, 0, RESIN, o, .008)

# --- enclosure and standoffs
enc = W.build_enclosure()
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
for i, o in enumerate(sheets, 1): bake(o, "scale", lambda f, i=i: 1 + (FAT - 1) * pop(f, OPEN[i]) * (1 - ease((f - 314) / 12)), 1, 399, 2)

# --- light: the key narrows to a pool on the stack, so the right side falls away dark; a card behind is mirrored by the metal; a low strip draws the edges
for n in ("key_0", "key_1"): k = D[n]; k.rotation_euler = (Vector((-1, 0, 5)) - k.location).to_track_quat("-Z", "Y").to_euler(); k.data.spread = math.radians(34); k.data.energy = 2300
AZ, EL, DIST = math.radians(-20), math.radians(17.5), 50
def around(az, el, d, c=(0, 0, 5.5)): return Vector(c) + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * d
card = W.area("sheet_card", around(math.pi + AZ, EL + .06, 70), (0, 0, 5.5), (46, 24), 600, srgb("#ffe2bd"), spread=60); strip = W.area("edge_strip", around(AZ - .75, .02, 42), (0, 0, 5.5), (5, 26), 260, srgb("#ffd9ae"), spread=36)
for o in (card, strip): o.visible_camera = False
D["pr_globe"].data.energy = 2500

# --- static camera: stack on the left, right 45% free
right = Vector((math.cos(AZ), math.sin(AZ), 0)); look = Vector((0, 0, 4.95)) + right * 5.2; cam = camera(look + (around(AZ, EL, DIST) - Vector((0, 0, 5.5))), look, lens=71, fstop=5, focus=Vector((-1, -2, 5.5)))
tr = {}
for i, r in enumerate(roots):
    e = empty(f"edge_{i + 1}", (4.5, -1.6, L.TOP - sum(T[:i]) - T[i] / 2), parent=r); tr[f"layer {i + 1}"] = e.name
e = empty("edge_lid", (5.4, -1.6, 2.7), parent=enc["lid"]); tr["lid"] = e.name
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 399; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4; sc["track"] = json.dumps(tr)
