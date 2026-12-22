"""Evening hardware bench, laptop, gauge, enclosure (no phone yet). 1 unit = 1 cm. Mat top z = 0.36, board top z = 1.0.
  build_world()            bench, mat, tools, background, lights, colour look. Call it first in every shot.
  build_laptop(png)        returns the root empty; move/rotate it freely. set_screen(root, bright, reflect) ; fill_pose(root) = camera that fills the frame with the screenshot.
  build_gauge()            root; root["needle"], root["lamp"]: set_needle(root, value, frame), set_lamp(root, 0..1, frame)
  build_enclosure()        dict(base=empty, lid=empty)"""
import bpy, math, os, random
from mathutils import Vector, Matrix, Quaternion
from kit import *

MAT_Z, BENCH_Z = .36, .06


# ---------------------------------------------------------------- materials
def m_wood():
    m = material("wood_oiled", "#3a2416")
    N = Nodes(m)
    if m.get("done"): return m
    o = N.obj(); r = N.rand() * 90; p = N.vec("ADD", o, N.comb(r, r, r))
    warp = N.noise(p, .035, 3, stretch=(1, 2, 1)); fibre = N.noise(p, 1.0, 5, .65, stretch=(.05, 2.6, 2.6)); pore = N.noise(p, 1.0, 2, .5, stretch=(.35, 14, 14))
    x, y, z = N.xyz(p); ring = ((y * .55 + warp * 9).frac() - .5).abs() * 2
    dark, mid, light = srgb("#1d0f08"), srgb("#4a2a17"), srgb("#7a4a29")
    col = N.mix(ring.smooth(.1, .95) * .65 + fibre * .35, mid, light); col = N.mix(fibre.smooth(.35, .7, .75, 0), col, dark); col = N.mix(pore.smooth(.3, .42, .7, 0), col, dark)
    col = N.mix(N.rand() * .35, col, dark)
    wear = N.noise(o, .06, 4, .6)
    N.set(Base_Color=col, Roughness=wear.smooth(.3, .7, .3, .52) + pore.smooth(.3, .42, .12, 0), Specular_IOR_Level=.5, Coat_Weight=.18, Coat_Roughness=.28, Normal=N.bump(fibre * .5 + pore, .22, .03)); m["done"] = 1
    return m


def m_mat():
    m = material("cutting_mat", "#2f4a40"); N = Nodes(m)
    if m.get("done"): return m
    o = N.obj(); x, y, z = N.xyz(o); g = N.noise(o, .12, 4, .6); fine = N.noise(o, 9, 2)
    def lines(step, w): return (((x / step + .5).frac() - .5).abs() * step).lt(w).max((((y / step + .5).frac() - .5).abs() * step).lt(w))
    inside = x.abs().lt(21.02) * y.abs().lt(13.52)
    worn = N.noise(o, .9, 4, .7).smooth(.38, .6, .25, 1)
    ink = (lines(1, .014) * .32 + lines(5, .03) * .62).min(.7) * inside * worn
    edge = (x.abs() - 21.9).max(y.abs() - 14.4).smooth(-.1, .55) * N.noise(o, .8, 4, .7).smooth(.4, .62)
    base = N.mix(g.smooth(.3, .7), srgb("#223a32"), srgb("#31504550"[:7])); base = N.mix(ink, base, srgb("#b9c4a0")); base = N.mix(edge * .6, base, srgb("#6d7f70"))
    N.set(Base_Color=base, Roughness=g.smooth(.3, .7, .46, .66) + fine * .06, Specular_IOR_Level=.4, Normal=N.bump(fine, .12, .008)); m["done"] = 1
    return m


def m_alu(name="aluminium", tone="#b9bcc0", rough=(.27, .4)): return material(name, tone, rough, metal=1, scale=.5, bump=.03, bscale=60, tone=.05)
def m_steel(): return material("steel", "#c9c7c2", (.16, .34), metal=1, scale=1.5, tone=.06)
def m_brass(): return material("brass", "#c69a4c", (.2, .38), metal=1, scale=2)
def m_rubber(name="rubber", c="#15161a"): return material(name, c, (.5, .72), scale=2, bump=.05, bscale=40)
def m_plastic(name, c, rough=(.32, .5)): return material(name, c, rough, scale=.8, bump=.04, bscale=50, tone=.04)


# ---------------------------------------------------------------- lights
def area(name, loc, look, size, power, color, parent=None, spread=180):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = color[:3]; l.spread = math.radians(spread)
    o = link(bpy.data.objects.new(name, l)); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o


def build_lights(key=1.0, rim=1.0, fill=1.0):
    warm, cool = srgb("#ffc78f"), srgb("#a9c6ff")
    for i, dx in enumerate((-13, 13)):                     # two panes: the reflection reads as a window
        area(f"key_{i}", (-58 + dx * .55, -14 + dx * .83, 66), (0, 2, 0), (22, 44), 62000 * key, warm)
    area("rim", (52, 62, 46), (0, 4, 1), (46, 20), 26000 * rim, cool)
    area("fill", (20, -90, 60), (0, 0, 0), (90, 50), 9000 * fill, srgb("#d9d2c6"))
    w = bpy.data.worlds.new("evening"); C.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = srgb("#5a5560"); b.inputs[1].default_value = .10 * fill


# ---------------------------------------------------------------- bench
def build_bench():
    rnd = random.Random(4); wood = m_wood(); y = -64
    while y < 74:
        d = rnd.choice((15.5, 17, 18.5)); prism("plank", 260, d - .06, 4, .12, .1, wood, (rnd.uniform(-6, 6), y + d / 2, BENCH_Z - 4), both=False, seg=2); y += d
    prism("cutting_mat", 45, 30, .3, .8, .07, m_mat(), (-3.5, -3.5, BENCH_Z))
    scratch = material("mat_scratch", "#6f8a7a", .6); V, F = [], []
    for i in range(46):
        a = rnd.choice((0, math.pi / 2, .78)) + rnd.gauss(0, .05); L = rnd.uniform(.8, 7); x, y = rnd.uniform(-22, 15), rnd.uniform(-16, 8); w = rnd.uniform(.006, .014); u = Vector((math.cos(a), math.sin(a), 0)); n = Vector((-u.y, u.x, 0)) * w; p = Vector((x, y, MAT_Z + .002))
        k = len(V); V += [p, p + u * L * .5 - n, p + u * L, p + u * L * .5 + n]; F.append((k, k + 1, k + 2, k + 3))
    mesh_obj("mat_scratches", V, F, scratch, smooth=0)


def build_iron(loc, rot):
    r = empty("iron_stand", loc, (0, 0, rot)); st, dk = m_steel(), m_plastic("tool_black", "#17181b")
    prism("st_base", 9, 14, 1.6, 1.2, .2, dk, parent=r); prism("st_tray", 6.4, 5.4, .5, .5, .1, st, (0, -3.6, 1.5), parent=r); prism("st_sponge", 5.6, 4.6, .8, .4, .15, material("sponge", "#c99a3a", (.8, .95), bump=.5, bscale=14), (0, -3.6, 1.7), parent=r)
    tilt = math.radians(52); d = Vector((0, -math.cos(tilt), math.sin(tilt))); u = Vector((1, 0, 0)); v = d.cross(u); p0 = Vector((0, 4.6, 3.2)); P = []
    for i in range(190): a = i / 14 * 2 * math.pi; q = 1.5 + .35 * (i / 190); P.append(p0 + d * (i / 190 * 9.5) + (u * math.cos(a) + v * math.sin(a)) * q)
    tube("st_spring", P, .13, st, r, res=2); tube("st_post", [(0, 4.6, 1.4), (0, 4.6, 2.2), P[0]], .2, st, r)
    R = d.to_track_quat("Z", "Y").to_euler(); q = p0 + d * 1.5
    lathe("iron_tip", [(0, -1), (.12, -.8), (.24, 0), (.3, 5), (.55, 5.2), (.55, 7)], st, q, R, r, 24); lathe("iron_grip", [(.6, 7), (1.15, 7.3), (1.2, 8), (.95, 9.5), (.9, 15), (1.05, 19), (.7, 19.8), (.35, 20), (.35, 22)], m_rubber("iron_grip", "#1b3f66"), q, R, r, 32)
    e = q + d * 22; tube("iron_cord", [e, e + d * 5, e + Vector((3, -2, 2)), e + Vector((9, 4, -9)), Vector((14, 12, .5)), Vector((26, 18, .4)), Vector((44, 26, .4))], .28, dk, r); return r


def build_tools():
    st = m_steel(); r = empty("tweezers", (-13.2, -4.2, MAT_Z), (0, 0, math.radians(64)))
    for s in (-1, 1):
        V, F = [], []
        for i in range(25):
            t = i / 24; x = t * 12; w = .42 * (1 - t) ** .6 + .05 if t > .35 else .36 + .05 * t; g = s * (.08 + .55 * math.sin(math.pi * min(1, t * 1.02)) ** .8); h = .05
            V += [(x, g - h * s, .3 - w / 2 + .1), (x, g + h * s, .3 - w / 2 + .1), (x, g + h * s, .3 + w / 2 + .1), (x, g - h * s, .3 + w / 2 + .1)]
            if i:
                k = (i - 1) * 4
                for j in range(4): q = (j + 1) % 4; F.append((k + j, k + q, k + 4 + q, k + 4 + j))
        F += [(0, 1, 2, 3), (96, 99, 98, 97)]; o = mesh_obj("tweezer_arm", V, F, st, parent=r); o.rotation_euler = (math.radians(90), 0, 0); o.location.z = .35
    # parts reel lying on the mat, with its paper tape running out
    w = m_plastic("reel_white", "#8d8f86"); r = empty("reel", (-17.6, 5.2, MAT_Z), (0, 0, .4))
    for z in (0, 1.0): lathe("reel_flange", [(.65, z), (6.3, z), (6.38, z + .06), (6.3, z + .12), (.65, z + .12), (.65, z)], w, parent=r, seg=64)
    lathe("reel_core", [(1.9, .1), (1.9, 1.0)], w, parent=r); lathe("reel_tape", [(5.5, .16), (5.55, .2), (5.55, .92), (5.5, .96)], material("tape_paper", "#b98f5e", (.6, .8), bump=.3, bscale=8), parent=r, seg=64)
    for i in range(3): prism("reel_window", 2.5, 1.5, .012, .7, .004, m_plastic("reel_dark", "#2a2622"), (4.0 * math.cos(3.3 + i * 1.35), 4.0 * math.sin(3.3 + i * 1.35), 1.118), (0, 0, 3.3 + i * 1.35 + math.pi / 2), r)
    prism("reel_label", 3.6, 2.2, .01, .1, .003, material("paper", "#e8e4d8", (.6, .75)), (0, 3.6, 1.125), parent=r)
    # hookup wire: two spools and a loose coil
    for i, (x, y, c) in enumerate(((22.5, 11, "#c08a2e"), (28.5, 14.5, "#d9d4c4"), (25.5, 6.2, "#2c6e53"))):
        r = empty(f"spool_{i}", (x, y, BENCH_Z)); lathe("spool", [(.9, 0), (2.9, 0), (2.95, .15), (2.9, .3), (1.6, .35), (1.6, 3.6), (2.9, 3.65), (2.95, 3.8), (2.9, 3.95), (.9, 3.95), (.9, 0)], m_plastic("tool_black", "#17181b"), parent=r)
        tube("spool_wire", [((2.3 + .12 * math.sin(k * .37)) * math.cos(k * .7), (2.3 + .12 * math.sin(k * .37)) * math.sin(k * .7), .48 + 3.0 * (k / 230)) for k in range(230)], .11, m_plastic(f"pvc_{i}", c, (.3, .42)), r, res=1)
    rnd = random.Random(2); tube("wire_coil", [((3.4 + rnd.uniform(-.25, .25)) * math.cos(k * .5), (3.1 + rnd.uniform(-.25, .25)) * math.sin(k * .5), .2 + .9 * k / 110 + rnd.uniform(0, .15)) for k in range(110)] + [(5.5, 1.5, .4), (8, .5, .15), (10, 1.5, .15)], .13, m_plastic("pvc_blue", "#2b4f86", (.3, .42)), loc=(-20, -13.5, MAT_Z), res=2)
    build_iron((-33, 17, BENCH_Z), math.radians(-28))


def build_background():
    wall = material("wall_plaster", "#4d443b", (.75, .95), scale=.03, bump=.25, bscale=.35, tone=.3); prism("wall", 420, 2, 200, .05, .02, wall, (0, 92, -20), seg=1, bseg=1)
    wood = m_wood(); prism("shelf", 190, 20, 2.4, .3, .15, wood, (10, 80, 48), both=True, seg=2)
    # drawer cabinet: smoked amber drawers with a warm light inside
    cab = m_plastic("cabinet", "#23262b"); r = empty("drawers", (-82, 74, BENCH_Z)); frame("cab", 58, 16, 1.2, 1.2, .3, .1, cab, parent=r); prism("cab_body", 58, 15, 40, .4, .15, cab, parent=r)
    rnd = random.Random(8); glow = []
    for i, c in enumerate(("#744b27", "#663d20", "#5a3d27")):
        m = material(f"drawer_{i}", c, (.2, .34), scale=.3, emit="#ff9a45", strength=(.2, .11, .04)[i]); m.cycles.emission_sampling = "NONE"; glow.append(m)
    parts = []
    for i in range(7):
        for j in range(6):
            x, z = -24.6 + i * 8.2, 1.2 + j * 6.5; m = rnd.choice(glow)
            parts += [prism("dr", 7.6, 5.9, 1.4, .3, .15, m, (x, -7.4, z + 2.95), (math.pi / 2, 0, 0), r), prism("pull", 2.6, .8, 1, .2, .1, cab, (x, -8.7, z + 1.4), (math.pi / 2, 0, 0), r)]
    join("drawer_fronts", parts, r)
    # practical 1: enamel desk lamp, left behind; practical 2: opal globe on the right
    en = material("enamel", "#234a40", (.18, .3), coat=.5); r = empty("desk_lamp", (-50, 58, BENCH_Z)); st = m_steel()
    lathe("dl_base", [(0, 0), (8, 0), (8.2, .4), (7.6, 1.4), (1, 2), (0, 2)], en, parent=r); tube("dl_arm", [(0, 0, 1.6), (0, 0, 24), (3, -2, 33), (9, -7, 36)], .5, st, r)
    tilt = (math.radians(24), math.radians(-14), 0); sh = [(1.6, 9), (2.2, 8.6), (3.2, 7), (6.6, 1), (7.4, 0), (7.2, 0), (6.3, 1.1), (3, 6.8), (1.6, 8.4)]; lathe("dl_shade", sh, en, (9, -7, 28), tilt, r)
    lathe("dl_bulb", [(0, -.4), (1.8, .1), (2.9, 1.6), (2.9, 3), (1.8, 5), (1.2, 6.5), (0, 6.6)], emitter("bulb_warm", "#ffb469", 9), (9, -7, 27.4), tilt, r)
    r = empty("globe_lamp", (56, 72, BENCH_Z)); lathe("gl_base", [(0, 0), (5, 0), (5.2, .3), (5, 1.2), (1.4, 1.8), (1.3, 14), (2.6, 14.6), (2.6, 16)], m_brass(), parent=r)
    lathe("gl_globe", [(6.6 * math.sin(math.pi * i / 24), 21.6 - 6.6 * math.cos(math.pi * i / 24)) for i in range(25)], emitter("opal_globe", "#ffbd7a", 3.2), parent=r)
    for n, p, e in (("pr_desk", (-41, 47, 25), 5200), ("pr_globe", (56, 62, 24), 8200)):
        l = bpy.data.lights.new(n, "POINT"); l.energy = e; l.color = srgb("#ffa95c")[:3]; l.shadow_soft_size = 3; link(bpy.data.objects.new(n, l)).location = p
    # shapes on the shelf and the bench, only ever seen soft
    for i, (x, y, z, w, d, h, c) in enumerate(((-34, 80, 50.4, 9, 11, 16, "#5a4630"), (-24, 80, 50.4, 6, 12, 19, "#2e4a47"), (-16, 80, 50.4, 8, 12, 14, "#a48a5a"), (4, 79, 50.4, 20, 13, 11, "#3b3f45"), (34, 80, 50.4, 14, 12, 15, "#54422f"), (50, 80, 50.4, 7, 11, 18, "#83502e"), (24, 72, BENCH_Z, 24, 18, 13, "#3a4046"), (84, 70, BENCH_Z, 26, 20, 22, "#4a3627"))):
        prism(f"bg_{i}", w, d, h, .5, .25, m_plastic(f"bg_{i}", c, (.4, .65)), (x, y, z), (0, 0, (i % 3 - 1) * .08), seg=3)
    face = prism("psu_face", 21, 11, .4, .3, .1, m_plastic("psu_face", "#1b1d20"), (24, 62.8, 6.8), (math.pi / 2, 0, 0), seg=3)
    for x in (18, 23, 28.5): lathe("psu_knob", [(1.3, 0), (1.2, 1.3), (1, 1.5), (0, 1.5)], m_alu(), (x, 62.4, 4.4), (math.pi / 2, 0, 0))


def build_world(key=1.0, rim=1.0, fill=1.0, tools=True, background=True):
    sc = C.scene; sc.render.engine = "CYCLES"; cy = sc.cycles; photo_look(sc); sc.unit_settings.scale_length = .01
    cy.max_bounces = 4; cy.adaptive_min_samples = 8; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 3; cy.sample_clamp_direct = 12; cy.blur_glossy = 1
    sc.render.fps = 30; build_lights(key, rim, fill); build_bench()
    if tools: build_tools()
    if background: build_background()


# ---------------------------------------------------------------- screens
def screen_material(name, png, w, h, dim=.55):
    """The screenshot at its true sRGB values for the camera (see kit.to_scene), a dimmer copy of it as a light source, and a glass reflection that can be faded out."""
    m = bpy.data.materials.new(name); N = Nodes(m); im = bpy.data.images.load(os.path.abspath(png), check_existing=True); im.colorspace_settings.name = "sRGB"
    ar, want = im.size[0] / max(1, im.size[1]), w / h; sx, sy = (want / ar, 1) if ar > want else (1, ar / want)          # cover: crop the sides, or the bottom
    uv = N.vec("ADD", N.vec("MULTIPLY", N.uv(), (sx, sy, 1)), ((1 - sx) / 2, 1 - sy, 0)); tex = N.node("ShaderNodeTexImage", {"image": im, "extension": "EXTEND"}, Vector=uv)
    br = N.node("ShaderNodeValue"); br.k.node.name = "bright"; br.k.default_value = 1; rf = N.node("ShaderNodeValue"); rf.k.node.name = "reflect"; rf.k.default_value = 1
    y = N.node("ShaderNodeVectorMath", {"operation": "SCALE"}, i0=tex); N.put(y.k.node.inputs["Scale"], br); cam = N.node("ShaderNodeLightPath", out="Is Camera Ray"); y2 = N.node("ShaderNodeVectorMath", {"operation": "SCALE"}, i0=y); y2.k.node.inputs["Scale"].default_value = dim * 2
    e = N.node("ShaderNodeEmission", Color=N.mix(cam, y2, to_scene(N, y)), Strength=1.0); g = N.node("ShaderNodeBsdfGlossy", Color=(1, 1, 1, 1), Roughness=.06); f = N.node("ShaderNodeFresnel", IOR=1.45) * rf * cam * .8
    N.t.links.new(N.node("ShaderNodeMixShader", i0=f, i1=e, i2=g).k, N.out.inputs[0]); m.cycles.emission_sampling = "FRONT"; return m


def display(name, w, h, mat, r=0.0, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    pts = outline(w, h, r, 10) if r else [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    o = mesh_obj(name, [(x, y, 0) for x, y in pts], [tuple(range(len(pts)))], mat, loc, rot, parent, 0, [(x / w + .5, y / h + .5) for x, y in pts]); o["w"], o["h"] = w, h; return o


def set_screen(root, bright=None, reflect=None, frame=None):
    """bright: 0..1 of the screenshot's own values (1 = exact). reflect: 0..1 glass reflection (0 for an exact full-frame match)."""
    t = bpy.data.objects[root["display"]].data.materials[0].node_tree.nodes
    for k, v in (("bright", bright), ("reflect", reflect)):
        if v is None: continue
        t[k].outputs[0].default_value = v
        if frame is not None: t[k].outputs[0].keyframe_insert("default_value", frame=frame)


def fill_pose(root, lens=50, sensor=36, margin=0.0):
    """dict(loc, quat, dist) of a 16:9 camera that sees exactly the display, square on."""
    C.view_layer.update(); d = bpy.data.objects[root["display"]]; M = d.matrix_world; dist = d["w"] * (1 + margin) * lens / sensor
    return dict(loc=M @ Vector((0, 0, dist)), quat=M.to_quaternion(), dist=dist, centre=M.translation.copy(), normal=(M.to_3x3() @ Vector((0, 0, 1))).normalized())


# ---------------------------------------------------------------- laptop
LW, LD, LH, DW = 31.0, 21.6, 1.05, 29.6
def build_laptop(screen_png, loc=(0, 0, 0), turn=0.0, open_deg=108, name="laptop"):
    """Aluminium 13 inch laptop. loc = middle of the front edge on the table, turn = degrees around z. 16:9 display 29.6 x 16.65 cm."""
    root = empty(name, loc, (0, 0, math.radians(turn))); alu, blk = m_alu("laptop_alu", "#a9acb1", (.3, .42)), m_plastic("laptop_black", "#0d0e10", (.3, .42)); cy = LD / 2
    for x in (-13, 13):
        for y in (2, LD - 2): lathe("foot", [(0, 0), (.6, 0), (.6, .16), (0, .16)], m_rubber(), (x, y, 0), parent=root, seg=20)
    prism(name + "_base", LW, LD, LH, 1.1, .16, alu, (0, cy, .14), parent=root, seg=10, bseg=5); top = .14 + LH
    frame("deck_line", LW - .5, LD - .5, .004, .03, .9, .001, material("alu_line", "#77797d", .35, metal=1), (0, cy, top), parent=root, seg=10)
    prism("kb_well", 27.6, 10.5, .012, .35, .004, blk, (0, 13.2, top), parent=root)
    cap = material("keycap", "#17181b", (.42, .58), scale=.8, bump=.06, bscale=70); keys = []; U = 1.9; g = .26
    def row(y, d, ws, x0=-13.55):
        x = x0
        for w in ws:
            if w > 0: keys.append(prism("key", w * U - g, d, .13, .16, .05, cap, (x + w * U / 2, y, top + .01), parent=root, seg=3, bseg=2))
            x += abs(w) * U
    n = 27.1 / U; row(17.55, .95, [n / 14] * 14); y = 16.2
    for ws in ([1] * 13 + [n - 13], [n - 13] + [1] * 13, [1.65] + [1] * 11 + [n - 12.65], [2.15] + [1] * 10 + [n - 12.15]): row(y, U - g, ws); y -= U
    row(y + .0, U - g, [1, 1, 1, 1.25, 5, 1.25, 1]); a = (n - 11.5) / 3; row(y - .42, .78, [a] * 3, -13.55 + 11.5 * U); row(y + .42, .78, [-a, a], -13.55 + 11.5 * U)
    kb = join(name + "_keys", keys, root)
    frame("tp_gap", 12.2, 7.0, .006, .05, .45, .002, blk, (0, 4.15, top), parent=root); prism("trackpad", 12.06, 6.86, .012, .4, .005, m_alu("tp_alu", "#a4a7ac", (.34, .44)), (0, 4.15, top), parent=root)
    prism("notch", 6, .5, .1, .24, .03, material("alu_dark", "#5b5d61", .4, metal=1), (0, .16, top - .09), parent=root)
    for s in (-1, 1):
        for i, (y, w) in enumerate(((17.6, .9), (15.9, .9), (13.6, .35))): prism("port", .02, w, .34, .008, .004, blk, (s * LW / 2, y, .5), parent=root)
    lathe("hinge", [(0, 0), (.42, 0), (.44, .03), (.44, 25.97), (.42, 26), (0, 26)], blk, (-13, LD - .35, top + .02), (0, math.pi / 2, 0), root, 24)
    lid = empty(name + "_lid", (0, LD - .35, top + .06), (math.radians(180 - open_deg), 0, 0), root); H = 20.9; dh = DW * 9 / 16; chin = H - dh - .85        # lid x right, y up along the lid, z towards the viewer when open
    prism(name + "_shell", LW, H, .42, 1.1, .14, alu, (0, H / 2 + .1, -.42), parent=lid, seg=10, bseg=5); prism("bezel", LW - .3, H - .3, .03, .98, .012, material("bezel_glass", "#050506", (.05, .1), coat=.6, tone=0), (0, H / 2 + .1, 0), parent=lid, seg=10)
    lathe("webcam", [(0, 0), (.13, 0), (.13, .004), (0, .004)], material("lens", "#10131c", .08, coat=1), (0, H - .3, .03), parent=lid, seg=20)
    d = display(name + "_display", DW, dh, screen_material(name + "_screen", screen_png, DW, dh), 0, (0, .1 + chin + dh / 2, .036), parent=lid); root["display"] = d.name; root["lid"] = lid.name
    return root


# ---------------------------------------------------------------- gauge
SWEEP = 52                                                # degrees either side of vertical
def needle_angle(v): return math.radians(SWEEP - 2 * SWEEP * v / 100)


def screw(parent, loc, r=.28, turn=.4, mat=None):
    s = empty("screw", loc, (0, 0, turn), parent); lathe("screw_head", [(r, 0), (r, r * .25), (r * .8, r * .48), (0, r * .56)], mat or m_steel(), parent=s, seg=28)
    prism("screw_slot", r * 1.75, r * .22, .02, .01, .004, material("slot", "#0a0a0a", .7), (0, 0, r * .50), parent=s, seg=1, bseg=1); return s


def build_gauge(loc=(0, 0, 0), turn=0.0, lean=8, box=True):
    """1970s lab panel meter (9 cm) with a jewel lamp under it, on a hammertone instrument front. loc = bottom middle of the front. Local face frame: x right, y up, z out."""
    root = empty("gauge", loc, (0, 0, math.radians(turn))); f = empty("gauge_face", (0, 0, 0), (math.radians(90 - lean), 0, 0), root); f.location.z = 0; root["face"] = f.name
    ham = material("hammertone", "#56605a", (.3, .46), scale=.6, tone=.1); N = Nodes(ham)
    if not ham.get("done"): v = N.node("ShaderNodeTexVoronoi", {"feature": "SMOOTH_F1"}, Vector=N.obj(), Scale=5.5, Smoothness=.6); N.set(Normal=N.bump(v, .35, .03), Coat_Weight=.35, Coat_Roughness=.2); ham["done"] = 1
    bake = material("bakelite", "#0e0d0c", (.14, .3), scale=.7, coat=.4, bump=.02, bscale=30); cream = material("dial_cream", "#e9dfc3", (.55, .72), scale=.5, tone=.05, bump=.02, bscale=80); ink = material("dial_ink", "#14120f", .6, tone=0); chrome = material("chrome", "#d6d4d0", (.06, .16), metal=1, tone=.03)
    W, H = 13.4, 14.4; prism("front", W, H, .4, .6, .1, ham, (0, H / 2, 0), parent=f, seg=8)
    if box: prism("case", W - .7, H - .7, 9, .5, .15, material("case_grey", "#2c3130", (.45, .6), bump=.1, bscale=20), (0, H / 2, -9), parent=f)
    for x in (-1, 1):
        for y in (.75, H - .75): screw(f, (x * (W / 2 - .75), y, .4), .3, .5 + x * y)
    m = empty("meter", (0, 9.6, .4), parent=f); frame("m_bezel", 9, 7.4, 1.35, .42, .55, .1, bake, parent=m, seg=8); prism("m_back", 8.6, 7, .3, .3, .02, bake, parent=m); prism("dial", 8.3, 6.7, .05, .25, .01, cream, (0, 0, .3), parent=m)
    prism("m_cover", 8.3, 1.55, .85, .12, .06, bake, (0, -2.57, .3), parent=m); py = -1.35; z = .352; R = 3.55
    text("word", "READINESS", .78, material("ink_cream", "#e6dcc2", .55, tone=0), (0, -2.58, 1.152), parent=m, depth=.004, spacing=1.12, font="")
    V, F = [], []                                         # printed arc, mirror strip and ticks
    def band(r0, r1, a0, a1, n):
        k = len(V)
        for i in range(n + 1): a = a0 + (a1 - a0) * i / n; V.extend([(r0 * -math.sin(a), py + r0 * math.cos(a), z), (r1 * -math.sin(a), py + r1 * math.cos(a), z)])
        for i in range(n): F.append((k + 2 * i, k + 2 * i + 2, k + 2 * i + 3, k + 2 * i + 1))
    s = math.radians(SWEEP); band(R - .012, R + .012, -s, s, 80); band(R - .42, R - .405, -s, s, 80); band(R - .215, R - .2, -s, s, 80)
    for v in range(0, 101, 2):
        a = needle_angle(v); big = v % 10 == 0; w = (.03 if big else .013) / R; band(R, R + (.36 if big else .2), a - w / 2 * 1.0, a + w / 2, 1)
    mesh_obj("scale", V, F, ink, parent=m, smooth=0); V, F = [], []; z = .3512; band(R - .405, R - .215, -s, s, 80); mesh_obj("mirror_band", V, F, material("mirror", "#c9ccce", .05, metal=1, tone=0), parent=m, smooth=0)
    for v in range(0, 101, 20): a = needle_angle(v); q = R + .68; text("num", str(v), .56, ink, (-q * math.sin(a), py + q * math.cos(a), .352), (0, 0, 0), m, .002, font="")
    nd = empty("needle_pivot", (0, py, .72), (0, 0, needle_angle(0)), m); blk = material("needle_black", "#0b0b0b", (.3, .42), tone=0); L = R + .12
    mesh_obj("needle", [(-.055, -.75, 0), (.055, -.75, 0), (.05, 0, 0), (.011, L, 0), (-.011, L, 0), (-.05, 0, 0), (0, -.75, .05), (0, 0, .05), (0, L, .02)], [(0, 5, 7, 6), (6, 7, 2, 1), (5, 4, 8, 7), (7, 8, 3, 2), (0, 1, 2, 5), (5, 2, 3, 4), (0, 6, 1), (4, 3, 8)], blk, parent=nd, smooth=0)
    lathe("hub", [(.34, -.36), (.34, .05), (.28, .12), (0, .14)], blk, parent=nd, seg=32); screw(nd, (0, 0, .13), .13, .7, m_brass()); tip = empty("needle_tip", (0, L, 0), parent=nd); root["needle"], root["tip"] = nd.name, tip.name
    gm = bpy.data.materials.new("meter_glass"); N = Nodes(gm); g = N.node("ShaderNodeBsdfGlossy", Color=(1, 1, 1, 1), Roughness=.035); t = N.node("ShaderNodeBsdfTransparent", Color=(.985, .99, .985, 1)); fr = N.node("ShaderNodeFresnel", IOR=1.5) * N.node("ShaderNodeLightPath", out="Is Camera Ray"); N.t.links.new(N.node("ShaderNodeMixShader", i0=fr, i1=t, i2=g).k, N.out.inputs[0])
    n = 24; V = [(8.16 * (i / n - .5), 6.56 * (j / n - .5), 1.17 + .16 * (1 - (2 * i / n - 1) ** 2) * (1 - (2 * j / n - 1) ** 2)) for j in range(n + 1) for i in range(n + 1)]; mesh_obj("glass", V, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)], gm, parent=m, smooth=60)
    # jewel lamp
    l = empty("lamp", (0, 3.85, .4), parent=f); lathe("lamp_bezel", [(1.12, 0), (1.12, .12), (1.0, .3), (1.0, .5), (.93, .62), (.82, .6), (.78, .4), (.78, 0)], chrome, parent=l, seg=56); lathe("lamp_nut", [(1.45, 0), (1.45, .1), (1.38, .16), (.9, .16)], chrome, parent=l, seg=6, smooth=20)
    jm = bpy.data.materials.new("jewel"); N = Nodes(jm); e = N.node("ShaderNodeValue"); e.k.node.name = "on"; e.k.default_value = 0; face = N.node("ShaderNodeLayerWeight", out="Facing", Blend=.45); hot = (1 - face).pow(2.2)
    N.set(Base_Color=srgb("#5a0b07"), Roughness=.09, Coat_Weight=1.0, Coat_Roughness=.03, Emission_Color=N.mix(hot, srgb("#FF2414"), srgb("#FF4026")), Emission_Strength=e * (hot * 1.5 + .38)); jm.cycles.emission_sampling = "NONE"
    lathe("jewel", [(.78, .36), (.74, .62), (.56, .9), (.3, 1.04), (0, 1.08)], jm, parent=l, seg=12, smooth=5); jl = bpy.data.lights.new("jewel_light", "POINT"); jl.color = srgb("#FF3B2A")[:3]; jl.energy = 0; jl.shadow_soft_size = .6; jo = link(bpy.data.objects.new("jewel_light", jl), l); jo.location = (0, 0, 2.0); root["lamp"] = l.name
    p = empty("plate", (0, 1.62, .4), parent=f); prism("plate_body", 5.3, 1.25, .16, .14, .04, material("lamacoid", "#131211", (.28, .42), coat=.2), parent=p); text("blocked", "BLOCKED", .86, material("engraved", "#efe8d6", .6, tone=0), (0, -.01, .158), parent=p, depth=.004, spacing=1.12, font="")
    for x in (-2.35, 2.35): screw(p, (x, 0, .16), .13, x)
    return root


def set_needle(root, v, frame=None):
    o = bpy.data.objects[root["needle"]]; o.rotation_euler.z = needle_angle(v)
    if frame is not None: o.keyframe_insert("rotation_euler", index=2, frame=frame)


def set_lamp(root, on, frame=None):
    n = bpy.data.materials["jewel"].node_tree.nodes["on"].outputs[0]; n.default_value = on; l = bpy.data.objects["jewel_light"].data; l.energy = 260 * on
    if frame is not None: n.keyframe_insert("default_value", frame=frame); l.keyframe_insert("energy", frame=frame)


# ---------------------------------------------------------------- enclosure
def build_enclosure(w=10.8, d=7.8, wall_top=1.62, lid_h=2.0):
    """IP65 box around the board (board centre at the origin). lid.location.z = 0 is closed; raise it to open."""
    g = material("abs_grey", "#98a3aa", (.36, .5), scale=.5, bump=.09, bscale=45, tone=.04); dk = m_plastic("gland", "#3a3f42"); gs = m_rubber("gasket", "#22262a"); base, lid = empty("enc_base"), empty("enc_lid"); z = MAT_Z
    prism("enc_floor", w - .1, d - .1, .22, .9, .08, g, (0, 0, z), parent=base, seg=8); frame("enc_wall", w, d, wall_top - z - .02, .32, 1.0, .06, g, (0, 0, z + .02), parent=base, seg=8); frame("enc_gasket", w - .22, d - .22, .07, .1, .9, .03, gs, (0, 0, wall_top - .02), parent=base, seg=8)
    for x in (-1, 1):
        for y in (-1, 1): lathe("boss", [(.34, z), (.34, wall_top - .06), (.3, wall_top - .02), (.14, wall_top - .02), (.14, z + .3)], g, (x * (w / 2 - .52), y * (d / 2 - .52), 0), parent=base, seg=28)
    for y in (-1.9, 1.9):
        r = empty("gland", (.02 - w / 2, y, 1.02), (0, -math.pi / 2, 0), base)          # cable side = left; lathe("gland_nut", [(.52, 0), (.52, .3), (.47, .36), (.3, .36)], dk, parent=r, seg=6, smooth=20); lathe("gland_dome", [(.42, .36), (.42, .7), (.36, .95), (.2, 1.02), (.2, .8)], dk, parent=r, seg=32)
    b = wall_top + .05; frame("lid_wall", w, d, lid_h - .2, .3, 1.0, .06, g, (0, 0, b), parent=lid, seg=8); prism("lid_top", w, d, .5, 1.0, .2, g, (0, 0, b + lid_h - .5), parent=lid, seg=8, bseg=5); prism("lid_panel", w - 2.6, d - 2.6, .05, .5, .04, g, (0, 0, b + lid_h - .02), parent=lid, seg=8)
    for x in (-1, 1):
        for y in (-1, 1): q = (x * (w / 2 - .72), y * (d / 2 - .72), b + lid_h - .02); lathe("lid_ring", [(.4, 0), (.4, .02), (.32, .02), (.32, -.02)], g, q, parent=lid, seg=28); screw(lid, q, .27, .6 + x * .3 + y)
    lid["top"] = b + lid_h; return dict(base=base, lid=lid)
