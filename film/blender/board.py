"""The boards, built from real geometry.  1 unit = 1 cm, top face at z = 1.0, x right, y away from the camera.
build_board(node=True) -> root empty "NODE"; parts are named U1, U3, ANT1 ...  build_gateway() -> root empty "GATEWAY"; parts are named GW.U1 ...
Children keep board coordinates, so move the root to move a board.  set_fault(frame, 0..1), set_led(frame, 0..1) key the red hole and the green LED."""
import bpy, math, os, random, sys
from mathutils import Vector, Matrix, geometry
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_layout as L
HERE = os.path.dirname(os.path.abspath(__file__)); TOP = L.TOP
SITES = {k: (v[1], v[2], TOP) for k, v in L.NODE.items()}
pi, sin, cos = math.pi, math.sin, math.cos

def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)

# ---------------------------------------------------------------- materials
def mat(name, color, rough=.5, metal=0, coat=0, bump=None, rvar=0, aniso=0, **kw):
    """bump = (noise scale, distance, stretch xyz)"""
    name = "pcb " + name; m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color) if isinstance(color, str) else tuple(color) + (1,)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .12; b.inputs["Anisotropic"].default_value = aniso
    for k, v in kw.items(): b.inputs[k.replace("_", " ")].default_value = v
    if bump or rvar:
        tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (bump[2] if bump and len(bump) > 2 else (1, 1, 1)); l.new(tc.outputs["Object"], mp.inputs[0])
        if bump:
            t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = bump[0]; t.inputs["Detail"].default_value = 3; l.new(mp.outputs[0], t.inputs["Vector"])
            u = n.new("ShaderNodeBump"); u.inputs["Distance"].default_value = bump[1]; u.inputs["Strength"].default_value = 1; l.new(t.outputs[0], u.inputs["Height"]); l.new(u.outputs[0], b.inputs["Normal"])
        if rvar:
            t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 7; t.inputs["Detail"].default_value = 4; l.new(tc.outputs["Object"], t.inputs["Vector"])
            r = n.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .3; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = max(.03, rough - rvar); r.inputs["To Max"].default_value = rough + rvar
            l.new(t.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs["Roughness"])
    return m

def mats():
    return dict(
        gold=mat("ENIG gold", "#E0AE4F", .24, 1, bump=(60, .0006), rvar=.07), tin=mat("tin", "#C9CACB", .27, 1, bump=(45, .0012), rvar=.08),
        solder=mat("solder", "#BFC2C4", .2, 1, bump=(30, .0015), rvar=.08), can=mat("brushed can", "#B9BBBC", .33, 1, bump=(26, .0009, (1, 40, 1)), rvar=.06, aniso=.5),
        epoxy=mat("epoxy", (.016, .016, .017), .55, bump=(150, .0011), rvar=.07), dimple=mat("epoxy dimple", (.012, .012, .013), .28), laser=mat("laser mark", (.42, .42, .40), .75), etch=mat("can etch", (.10, .10, .105), .6, .4),
        ceramic=mat("mlcc", "#9C7A55", .42, bump=(80, .0008)), alumina=mat("alumina", "#E6E3DA", .5), rtop=mat("resistor glass", (.012, .013, .016), .22), modpcb=mat("module mask", (.013, .015, .017), .32, coat=.25, bump=(90, .0006)),
        modtrace=mat("module trace", (.10, .075, .035), .35, .5), steel=mat("steel", "#C4C2BE", .24, 1, bump=(18, .0008, (1, 1, 20)), rvar=.06), lcp=mat("black plastic", (.018, .018, .019), .42, bump=(70, .0008)),
        nylon=mat("nylon", "#E9E2CF", .42, bump=(40, .0008), Subsurface_Weight=.12, Subsurface_Radius=(.05, .04, .03)), brass=mat("brass", "#C79A4B", .28, 1, bump=(12, .0008, (1, 1, 14)), rvar=.06), spring=mat("spring wire", "#D9A35A", .2, 1, rvar=.05),
        lens=mat("led lens", "#E9ECE4", .12, Subsurface_Weight=.3), fr4=fr4(), hole=mat("hole dark", (.01, .01, .01), .8), ferrite=mat("ferrite", (.05, .05, .055), .5, bump=(60, .002)))

def fr4():
    m = mat("fr4 core", "#8E8A55", .6)
    if "layers" in m: return m
    m["layers"] = 1; n = m.node_tree.nodes; l = m.node_tree.links; b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord"); s = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], s.inputs[0]); mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = TOP - L.T; mr.inputs["From Max"].default_value = TOP; l.new(s.outputs[2], mr.inputs[0])
    r = n.new("ShaderNodeValToRGB"); l.new(mr.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position = 0; e[0].color = lin("#0C3B2C"); e[1].position = 1; e[1].color = lin("#0C3B2C"); r.color_ramp.interpolation = "CONSTANT"
    for p, c in ((.05, "#A9A06A"), (.3, "#8F8450"), (.33, "#B0A772"), (.64, "#8A8050"), (.67, "#A9A06A"), (.955, "#0C3B2C")): x = e.new(p); x.color = lin(c)
    t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 40; mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = .5
    l.new(tc.outputs["Object"], t.inputs["Vector"]); l.new(r.outputs[0], mx.inputs[6]); l.new(t.outputs["Fac"], mx.inputs[7]); l.new(mx.outputs[2], b.inputs["Base Color"]); return m

def mask_mat(name):
    m = bpy.data.materials.get("mask " + name)
    if m: return m
    m = bpy.data.materials.new("mask " + name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; b = n["Principled BSDF"]
    def N(t, **k):
        x = n.new("ShaderNode" + t)
        for a, v in k.items(): setattr(x, a, v)
        return x
    def mix(f, a, c):
        x = N("Mix", data_type="RGBA"); l.new(f, x.inputs[0]) if not isinstance(f, float) else setattr(x.inputs[0], "default_value", f)
        for i, v in ((6, a), (7, c)): l.new(v, x.inputs[i]) if hasattr(v, "is_linked") else setattr(x.inputs[i], "default_value", v)
        return x.outputs[2]
    def math_(op, a, c):
        x = N("Math", operation=op)
        for i, v in enumerate((a, c)): l.new(v, x.inputs[i]) if hasattr(v, "is_linked") else setattr(x.inputs[i], "default_value", v)
        return x.outputs[0]
    tc = N("TexCoord"); mp = N("Mapping"); mp.inputs["Location"].default_value = (.5, .5, 0); mp.inputs["Scale"].default_value = (1 / L.W, 1 / L.H, 1); l.new(tc.outputs["Object"], mp.inputs[0])
    im = N("TexImage", interpolation="Linear"); im.image = bpy.data.images.load(os.path.join(HERE, "tex", name + ".png"), check_existing=True); im.image.colorspace_settings.name = "Non-Color"; l.new(mp.outputs[0], im.inputs[0])
    s = N("SeparateColor"); l.new(im.outputs[0], s.inputs[0]); cu, silk, op = s.outputs[0], s.outputs[1], s.outputs[2]
    cloud = N("TexNoise"); cloud.inputs["Scale"].default_value = 1.6; cloud.inputs["Detail"].default_value = 5; l.new(tc.outputs["Object"], cloud.inputs["Vector"])
    fine = N("TexNoise"); fine.inputs["Scale"].default_value = 55; fine.inputs["Detail"].default_value = 2; l.new(tc.outputs["Object"], fine.inputs["Vector"])
    wv = [N("TexWave", bands_direction=d) for d in "XY"]                   # glass weave under the mask and in the bare laminate
    for w in wv: w.inputs["Scale"].default_value = 5.2; w.inputs["Distortion"].default_value = .6; l.new(tc.outputs["Object"], w.inputs["Vector"])
    weave = math_("MULTIPLY", wv[0].outputs["Fac"], wv[1].outputs["Fac"])
    c = mix(cu, lin("#061E17"), lin("#0C3B2C")); c = mix(math_("MULTIPLY", weave, .16), c, lin("#145541")); c = mix(silk, c, lin("#F2EFE4")); c = mix(op, c, mix(weave, lin("#5E5A35"), lin("#9A9160")))
    l.new(c, b.inputs["Base Color"])
    r = N("MapRange"); r.inputs["From Min"].default_value = .3; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = .31; r.inputs["To Max"].default_value = .46; l.new(cloud.outputs[0], r.inputs[0])
    x = N("Mix", data_type="FLOAT"); l.new(math_("MAXIMUM", silk, op), x.inputs[0]); l.new(r.outputs[0], x.inputs[2]); x.inputs[3].default_value = .62; l.new(x.outputs[0], b.inputs["Roughness"])
    b.inputs["Coat Weight"].default_value = .03; b.inputs["Coat Roughness"].default_value = .15; b.inputs["Specular IOR Level"].default_value = .15
    # light that travels inside the laminate and leaks out where there is no copper: around the empty site (red) and the LED (green)
    glow = []
    for key, (x, y), R, amp, col in ([("fault", L.NODE["U3"][1:3], .62, 1.9, "#FF2A18"), ("ant", L.NODE["ANT1"][1:3], .55, 1.7, "#FF2A18")] if name == "node" else []) + [("led", L.NODE["LED1"][1:3], .42, 1.1, "#17D65C")]:
        v = N("Value"); v.name = key; v.outputs[0].default_value = 0; d = N("VectorMath", operation="DISTANCE"); l.new(tc.outputs["Object"], d.inputs[0]); d.inputs[1].default_value = (x, y, TOP)
        f = math_("POWER", math_("MAXIMUM", math_("SUBTRACT", 1.0, math_("DIVIDE", d.outputs["Value"], R)), 0.0), 3.0); f = math_("MULTIPLY", math_("MULTIPLY", f, amp), v.outputs[0]); f = math_("MULTIPLY", f, math_("MAXIMUM", math_("SUBTRACT", 1.0, math_("MULTIPLY", cu, .86)), math_("MULTIPLY", silk, .6)))
        c_ = N("Mix", data_type="RGBA"); l.new(f, c_.inputs[0]); c_.clamp_factor = False; c_.inputs[6].default_value = (0, 0, 0, 1); c_.inputs[7].default_value = lin(col); glow.append(c_.outputs[2])
    while len(glow) > 1: a = N("VectorMath", operation="ADD"); l.new(glow.pop(), a.inputs[0]); l.new(glow.pop(), a.inputs[1]); glow.append(a.outputs[0])
    l.new(glow[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1
    h = math_("ADD", math_("MULTIPLY", cu, 1.0), math_("MULTIPLY", silk, .45)); h = math_("SUBTRACT", h, math_("MULTIPLY", op, .9)); h = math_("ADD", h, math_("MULTIPLY", fine.outputs[0], .14)); h = math_("ADD", h, math_("MULTIPLY", weave, .10))
    u = N("Bump"); u.inputs["Distance"].default_value = .0034; u.inputs["Strength"].default_value = 1; l.new(h, u.inputs["Height"]); l.new(u.outputs[0], b.inputs["Normal"]); return m

def glow_mat(name, color, tex=False):
    """emission driven by the node value 'power'"""
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links; b = n["Principled BSDF"]
    v = n.new("ShaderNodeValue"); v.name = "power"; v.outputs[0].default_value = 0; b.inputs["Base Color"].default_value = lin("#0F4032") if tex else lin("#E9ECE4"); b.inputs["Roughness"].default_value = .45; b.inputs["Emission Color"].default_value = lin(color)
    if tex:                                                     # light coming up through the laminate: hot in the middle, woven, falling off to the edge
        tc = n.new("ShaderNodeTexCoord"); g = n.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"; mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (4.6, 4.6, 4.6); l.new(tc.outputs["Object"], mp.inputs[0]); l.new(mp.outputs[0], g.inputs[0])
        w = n.new("ShaderNodeTexNoise"); w.inputs["Scale"].default_value = 60; l.new(tc.outputs["Object"], w.inputs["Vector"]); a = n.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; e = n.new("ShaderNodeMath"); e.operation = "POWER"; e.inputs[1].default_value = 2; l.new(g.outputs[1], e.inputs[0]); l.new(e.outputs[0], a.inputs[0]); a.inputs[1].default_value = 2.6; a.inputs[2].default_value = .36
        k = n.new("ShaderNodeMath"); k.operation = "MULTIPLY"; l.new(a.outputs[0], k.inputs[0]); l.new(w.outputs[0], k.inputs[1]); q = n.new("ShaderNodeMath"); q.operation = "MULTIPLY"; l.new(k.outputs[0], q.inputs[0]); l.new(v.outputs[0], q.inputs[1]); l.new(q.outputs[0], b.inputs["Emission Strength"])
    else: l.new(v.outputs[0], b.inputs["Emission Strength"])
    return m

# ---------------------------------------------------------------- mesh builder
def rr(w, d, r, n=4, x=0, y=0):
    r = max(1e-4, min(r, w / 2 - 1e-4, d / 2 - 1e-4)); o = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, .5), (-w / 2 + r, -d / 2 + r, 1), (w / 2 - r, -d / 2 + r, 1.5)):
        for i in range(n + 1): a = pi * (a0 + .5 * i / n); o.append((x + cx + r * cos(a), y + cy + r * sin(a)))
    return o

class MB:
    M = None; TXT = {}
    def __init__(s): s.v = []; s.f = []; s.m = []; s.ms = []
    def mi(s, k):
        if k not in s.ms: s.ms.append(k)
        return s.ms.index(k)
    def loft(s, rings, m, cap0=True, cap1=True, closed=True):
        i = s.mi(m); b = len(s.v); n = len(rings[0])
        for r in rings: s.v += r
        for a in range(len(rings) - 1):
            for k in range(n if closed else n - 1): q = (k + 1) % n; s.f.append((b + a * n + k, b + a * n + q, b + (a + 1) * n + q, b + (a + 1) * n + k)); s.m.append(i)
        if cap0: s.f.append(tuple(range(b + n - 1, b - 1, -1))); s.m.append(i)
        if cap1: e = b + (len(rings) - 1) * n; s.f.append(tuple(range(e, e + n))); s.m.append(i)
    def box(s, x, y, z, w, d, h, m, r=.004, b=.004, draft=0, n=3):
        R = [(w - draft * 2, d - draft * 2, z)] + ([(w, d, z + h * .45), (w, d, z + h * .55)] if draft else []); wt, dt = w - draft * 2, d - draft * 2
        for t in (0, .3, .6, .9): a = t * pi / 2 / .9; R.append((wt - 2 * b * (1 - cos(a)), dt - 2 * b * (1 - cos(a)), z + h - b + b * sin(a)))
        s.loft([[(p[0], p[1], q[2]) for p in rr(q[0], q[1], r, n, x, y)] for q in R], m)
    def cyl(s, x, y, z, r, h, m, b=.002, n=24, r2=None, cap=True):
        r2 = r if r2 is None else r2; s.loft([[(x + q * cos(2 * pi * k / n), y + q * sin(2 * pi * k / n), zz) for k in range(n)] for q, zz in ((r, z), (r2, z + h - b), (r2 - b, z + h))], m, cap, cap)
    def ring(s, x, y, z, r0, r1, h, m, n=32):                     # flat annulus with its barrel
        c = lambda r, zz: [(x + r * cos(2 * pi * k / n), y + r * sin(2 * pi * k / n), zz) for k in range(n)]
        s.loft([c(r1, z), c(r1 - .002, z + h), c(r0 + .002, z + h), c(r0, z - .002), c(r0, z - L.T)], m, False, False)
    def prism(s, prof, axis, o, w, m):                            # profile [(u, z)] pushed out along the width; axis = direction of u in the plane
        ax = Vector((axis[0], axis[1], 0)); sd = Vector((-axis[1], axis[0], 0)); f = lambda k: [tuple(Vector(o) + ax * u + sd * (w / 2 * k) + Vector((0, 0, z))) for u, z in prof]
        s.loft([f(-1), f(1)], m)
    def lead(s, o, axis, w, m, h=.07, l0=0, l1=.05, l2=.11, t=.02): # gull wing: leaves the body at height h, lands on z = 0
        top = [(l0, h + t), (l1 - .012, h + t), (l1 + .004, h + t - .01), (l1 + .02, t + .012), (l1 + .032, t), (l2 - .004, t), (l2, t - .005)]
        bot = [(l2, 0), (l1 + .02, 0), (l1 + .005, .008), (l1 - .012, h - .012), (l1 - .022, h), (l0, h)]; s.prism(top + bot, axis, o, w, m)
    def fillet(s, o, axis, w, le, h, m="solder"):                 # concave solder: from height h at the part to nothing at the pad's edge
        ax = Vector((axis[0], axis[1], 0)); sd = Vector((-axis[1], axis[0], 0)); R = []
        for k in range(8):
            t = k / 7; zz = h * (1 - t) ** 2.1 + .0035 * (1 - t ** 6); ww = w * (1 - .10 * t - (.25 * max(0, t - .75) / .25)); R.append([tuple(Vector(o) + ax * (le * t) + sd * (ww / 2 * cos(pi * a / 10)) + Vector((0, 0, zz * sin(pi * a / 10) ** .55))) for a in range(11)])
        s.loft(R, m, True, True, closed=False)
    def tube(s, pts, r, m, n=10):
        R = []; up = Vector((0, 0, 1)); P = [Vector(p) for p in pts]
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); a = t.cross(up)
            if a.length < .05: a = t.cross(Vector((0, 1, 0)))
            a.normalize(); c = a.cross(t); R.append([tuple(p + a * (r * cos(2 * pi * k / n)) + c * (r * sin(2 * pi * k / n))) for k in range(n)])
        s.loft(R, m)
    def text(s, t, x, y, z, size, m="laser", rot=0, sx=.86, font="DejaVuSansMono.woff2"):
        k = (t, font)
        if k not in MB.TXT:
            c = bpy.data.curves.new("t", "FONT"); c.body = t; c.align_x = "CENTER"; c.align_y = "CENTER"; c.resolution_u = 2; c.offset = .012
            try: c.font = bpy.data.fonts.load(os.path.join(bpy.utils.system_resource("DATAFILES"), "fonts", font), check_existing=True)
            except Exception as e: print("font", e)
            o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            MB.TXT[k] = ([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
        V, F = MB.TXT[k]; b = len(s.v); i = s.mi(m); q = size / .72; c, n = cos(rot), sin(rot)
        s.v += [(x + (a[0] * sx * c - a[1] * n) * q, y + (a[0] * sx * n + a[1] * c) * q, z) for a in V]
        for f in F: s.f.append(tuple(b + a for a in f)); s.m.append(i)
    def obj(s, name, parent, loc=(0, 0, TOP), rot=0, weighted=True, angle=42):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); lib = MB.M
        for k in s.ms: me.materials.append(lib[k])
        me.polygons.foreach_set("material_index", s.m); me.update(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        o.parent = parent; o.location = loc; o.rotation_euler[2] = math.radians(rot)
        if weighted: w = o.modifiers.new("wn", "WEIGHTED_NORMAL"); w.keep_sharp = True
        return o

# ---------------------------------------------------------------- parts: each fills b (the part) and s (the solder that stays on the board)
def p_esp32(b, s, marks):
    o = []; w, d = .9, 1.275; r = .032                            # outline with castellated half holes, going round counter-clockwise
    ys = [.525 - i * .127 for i in range(14)]; xs = [-.6985 + i * .127 for i in range(12)]
    arc = lambda cx, cy, a0: [(cx + r * cos(a0 + pi * k / 6), cy + r * sin(a0 + pi * k / 6)) for k in range(7)]
    o += [(w, d), (-w, d)]
    for y in ys: o += arc(-w, y, pi / 2)[::-1] if False else [(-w + r * sin(pi * k / 6), y + r * cos(pi * k / 6)) for k in range(7)]
    o += [(-w, -d)]
    for x in xs: o += [(x - r * cos(pi * k / 6), -d + r * sin(pi * k / 6)) for k in range(7)]
    o += [(w, -d)]
    for y in ys[::-1]: o += [(w - r * sin(pi * k / 6), y - r * cos(pi * k / 6)) for k in range(7)]
    b.loft([[(x, y, .004) for x, y in o], [(x, y, .084) for x, y in o]], "modpcb")
    def cast(x, y, ax):
        A = Vector((ax[0], ax[1], 0)); S = Vector((-ax[1], ax[0], 0)); c = Vector((x, y, 0)); q = r - .0012
        b.loft([[tuple(c - A * (q * sin(pi * k / 8)) + S * (q * cos(pi * k / 8)) + Vector((0, 0, z))) for k in range(9)] for z in (.004, .0865)], "gold", False, False, closed=False)
        pad = [c - A * (q * sin(pi * k / 8)) + S * (q * cos(pi * k / 8)) for k in range(9)] + [c - S * .043, c - S * .043 - A * .085, c + S * .043 - A * .085, c + S * .043]
        b.loft([[tuple(p + Vector((0, 0, z))) for p in pad] for z in (.0842, .0865)], "gold", False, True)
        s.fillet(tuple(c - A * .012), ax, .072, .085, .062)
    for y in ys: cast(-w, y, (-1, 0)); cast(w, y, (1, 0))
    for x in xs: cast(x, -d, (0, -1))
    cy = -.205; cw, cd = 1.58, 1.74                              # shield can with a pressed step and rounded corners
    prof = [(0, .086), (0, .25), (.004, .268), (.014, .282), (.03, .29), (.05, .2915), (.075, .2915), (.082, .2895), (.092, .2895), (.1, .2915)]
    b.loft([[(x, y + cy, z) for x, y in rr(cw - 2 * i, cd - 2 * i, .07 - min(i, .05), 6)] for i, z in prof], "can", False, True)
    z = .2922; b.text("ESPRESSIF", -.12, cy + .52, z, .125, "etch", font="Inter.woff2", sx=1); b.text("ESP32-S3-WROOM-1", 0, cy + .27, z, .092, "etch"); b.text(marks, -.36, cy + .06, z, .092, "etch")
    rnd = random.Random(7)                                       # data matrix
    for i in range(14):
        for j in range(14):
            if i == 0 or j == 0 or (i == 13 and j % 2 == 0) or (j == 13 and i % 2 == 0) or rnd.random() < .45: b.loft([[(.2 + i * .026 + u, cy - .55 + j * .026 + v, z) for u, v in ((0, 0), (.026, 0), (.026, .026), (0, .026))]], "etch", False, True)
    b.cyl(-.62, cy + .7, .2905, .035, .0016, "etch", .0005)
    z = .0846; x0 = -.78; P = [(x0, .72), (x0, 1.2)]                # printed antenna: feed, then the meander
    for i in range(6): a = x0 + .13 + i * .235; P += [(a, 1.2), (a, .84), (a + .118, .84), (a + .118, 1.2)]
    for (xa, ya), (xb, yb) in zip(P, P[1:]): b.box((xa + xb) / 2, (ya + yb) / 2, z - .001, abs(xa - xb) + .05, abs(ya - yb) + .05, .0025, "modtrace", .002, .001, n=1)

def p_leadless(b, s, body, h, pads, marks, size, m="epoxy"):
    b.box(0, 0, .006, body, body, h, m, .006, .006); hb = body / 2; z = h + .0062
    for x, y, w, l in pads:
        if abs(x) > hb * .6 and abs(x) >= abs(y) - 1e-6: k = math.copysign(1, x); b.box(k * (hb - .016), y, .003, .036, l * .8, .024, "tin", .002, .001, n=1); s.fillet((k * (hb - .002), y, 0), (k, 0), l * .85, .045, .026)
        else: k = math.copysign(1, y); b.box(x, k * (hb - .016), .003, w * .8, .036, .024, "tin", .002, .001, n=1); s.fillet((x, k * (hb - .002), 0), (0, k), w * .85, .045, .026)
    b.cyl(-hb * .72, hb * .72, z - .0012, hb * .1, .0016, "dimple", .0004)
    for i, t in enumerate(marks): b.text(t, 0, (len(marks) - 1) / 2 * size * 1.45 - i * size * 1.45, z, size)

def p_bme280(b, s):
    b.box(0, 0, .004, .25, .25, .022, "modpcb", .004, .001)        # laminate base, then the metal lid with its vent hole
    prof = [(0, .026), (0, .078), (.004, .088), (.012, .093)]; b.loft([[(x, y, z) for x, y in rr(.236 - 2 * i, .236 - 2 * i, .022 - min(i, .012), 5)] for i, z in prof], "can", False, True)
    b.cyl(.06, .068, .0915, .0125, .0018, "hole", .0003, 20); b.text("BME280", 0, .008, .0934, .036, "etch", sx=.9); b.text("U3", -.05, -.055, .0934, .03, "etch") if False else None; b.cyl(-.085, -.085, .0925, .008, .001, "etch", .0002, 12)
    for i in range(4):
        y = (i - 1.5) * .065
        for k in (-1, 1): s.fillet((k * .121, y, 0), (k, 0), .034, .03, .014)

def p_sht21(b, s, pads):
    p_leadless(b, s, .3, .105, pads, [], .03); b.text("SHT21", 0, -.082, .1115, .06, sx=.8); b.ring(.0, .042, .108, .045, .062, .0045, "epoxy", 28); b.cyl(0, .042, .107, .045, .0052, "dimple", .0004)

def p_sot223(b, s):
    b.box(0, 0, .012, .65, .35, .16, "epoxy", .008, .012, draft=.012)
    for i in (-1, 0, 1): b.lead((i * .23, -.165, 0), (0, -1), .07, "tin", .07, 0, .06, .19, .026); s.fillet((i * .23, -.35, 0), (0, -1), .085, .055, .022)
    b.lead((0, .165, 0), (0, 1), .3, "tin", .07, 0, .06, .19, .026); s.fillet((0, .35, 0), (0, 1), .32, .055, .022); b.text("AMS1117", 0, .055, .1725, .075); b.text("3.3", 0, -.06, .1725, .075)

def p_sop8(b, s):
    b.box(0, 0, .015, .39, .49, .145, "epoxy", .008, .012, draft=.011)
    for i in range(4):
        y = (i - 1.5) * .127
        for k in (-1, 1): b.lead((k * .184, y, 0), (k, 0), .042, "tin", .075, 0, .035, .115, .02); s.fillet((k * .295, y, 0), (k, 0), .055, .05, .018)
    b.text("TP4056", 0, 0, .1608, .062, rot=pi / 2); b.cyl(-.125, .175, .1595, .02, .0014, "dimple", .0004)

def p_usbc(b, s):
    def st(w, h, y, z0=.165, n=8): return [(x, y, z0 + z) for x, z in rr(w, h, h / 2 - .002 if h < .3 else .125, n)]
    W_, H_, y0, y1 = .894, .316, -.3675, .3675; t = .03
    b.loft([st(W_, H_, y1), st(W_, H_, y0 + .012), st(W_ - .006, H_ - .006, y0 + .003), st(W_ - .02, H_ - .02, y0), st(W_ - 2 * t + .012, H_ - 2 * t + .012, y0 + .001), st(W_ - 2 * t, H_ - 2 * t, y0 + .01), st(W_ - 2 * t, H_ - 2 * t, y1 - .12)], "steel", True, False)
    b.loft([st(W_ - 2 * t, H_ - 2 * t, y1 - .13), st(W_ - 2 * t, H_ - 2 * t, y1 - .12)], "lcp"); b.box(0, 0, .13, .67, .5, .07, "lcp", .03, .012)
    for i in range(12):
        for z in (.1285, .2): b.box((i - 5.5) * .05, -.12, z, .024, .2, .0018, "gold", .002, .0005, n=1)
    for x in (-.25, .25): b.box(x, .02, .3222, .1, .16, .0022, "dimple", .01, .0004); b.box(x, .01, .3225, .075, .13, .004, "steel", .008, .002)
    for x in (-.45, .45):
        for y in (.22, -.12): b.box(x, y, -.05, .03, .075, .2, "steel", .006, .003); s.fillet((x, y, 0), (math.copysign(1, x), 0), .08, .055, .05)
    for i in range(12): b.box((i - 5.5) * .05, .395, .004, .022, .07, .014, "tin", .002, .002, n=1); s.fillet(((i - 5.5) * .05, .425, 0), (0, 1), .026, .035, .012)
def p_xh4(b, s):
    w, d, h, t = 1.24, .575, .7, .07; q = lambda i, z: [(x, y, z) for x, y in rr(w - 2 * i, d - 2 * i, max(.012, .02 - i), 3)]
    b.loft([q(0, .006), q(0, h - .008), q(.003, h - .002), q(.01, h), q(t - .008, h), q(t - .002, h - .004), q(t, h - .012), q(t, .13)], "nylon")
    for i in range(4): x = (i - 1.5) * .25; b.box(x, .01, -.18, .064, .064, .74, "tin", .003, .014, n=1)
    for x in (-.32, .32): b.box(x, -d / 2 - .006, .02, .1, .03, .62, "nylon", .006, .006)
def p_y3215(b, s):
    b.box(0, 0, .006, .32, .15, .05, "epoxy", .01, .003); b.box(0, 0, .055, .3, .13, .032, "can", .022, .009, n=5); b.text("A32K", 0, .0, .0876, .05, "etch")
    for k in (-1, 1): b.box(k * .135, 0, .003, .06, .13, .02, "gold", .003, .001, n=1); s.fillet((k * .16, 0, 0), (k, 0), .12, .022, .035)
def p_spring(b, s):
    R, r, n, ln = .23, .034, 11, 1.62; P = [(0, 0, -.2), (0, 0, .05), (0, 0, .17), (-.01, 0, .24)]; z0 = R + r + .012
    for i in range(n * 26 + 1): a = 2 * pi * i / 26; P.append((-.07 - ln * i / (n * 26), R * sin(a), z0 + R * cos(a) * -1 if False else z0 - R * cos(a + pi)))
    P = P[:3] + P[4:]; b.tube(P, r, "spring", 12); s.cyl(0, 0, .002, .085, .045, "solder", .01, 24, .045)
def p_0402(b, s, kind):
    e = "tin"
    if kind == "C": b.box(0, 0, .004, .1, .05, .05, "ceramic", .006, .006)
    else: b.box(0, 0, .004, .1, .05, .03, "alumina", .003, .002); b.box(0, 0, .033, .066, .049, .0035, "rtop", .003, .0015)
    h = .052 if kind == "C" else .033
    for k in (-1, 1): b.box(k * .04, 0, .003, .0245, .0525, h, e, .006 if kind == "C" else .003, .005); s.fillet((k * .051, 0, 0), (k, 0), .056, .026, h * .8)
def p_0603(b, s):
    b.box(0, 0, .004, .16, .08, .022, "alumina", .002, .002); b.box(0, 0, .026, .11, .078, .036, "LED", .006, .008)
    for k in (-1, 1): b.box(k * .068, 0, .003, .026, .082, .026, "gold", .002, .001); s.fillet((k * .08, 0, 0), (k, 0), .07, .034, .022)
def p_ind4(b, s):
    b.box(0, 0, .012, .4, .4, .2, "ferrite", .05, .014); b.text("222", 0, 0, .2126, .1)
    for k in (-1, 1): b.box(k * .15, 0, .003, .1, .34, .014, "tin", .004, .001); s.fillet((k * .2, 0, 0), (k, 0), .32, .03, .015)

def make_part(ref, kind, prefix, root, gate=False):
    b, s = MB(), MB(); pads = [(p[1], p[2], p[3], p[4]) for p in L._pads(kind) if len(p) == 5]
    if kind == "esp32": p_esp32(b, s, "N16R8" if gate else "N8R8")
    elif kind.startswith("qfn"): n = float(kind.split(":")[3]); mk = {"U2": ["SX1302", "IMLTRT"] if gate else ["SX1262", "IMLTRT"], "U3": ["PTAI", "TPS62130"]}[ref]; p_leadless(b, s, n, .085, pads, mk if ref == "U2" else ["62130"], n * (.16 if ref == "U2" else .2))
    elif kind == "bme280": p_bme280(b, s)
    elif ref == "U7": p_sht21(b, s, pads)
    elif ref == "U6": p_leadless(b, s, .2, .07, pads, ["17048"], .036)
    elif kind == "0402": p_0402(b, s, ref[0])
    else: {"sot223": p_sot223, "sop8": p_sop8, "usbc": p_usbc, "xh4": p_xh4, "y3215": p_y3215, "spring": p_spring, "0603": p_0603, "ind4": p_ind4}[kind](b, s)
    return b, s

def board_mesh(name, root, tex, parts, prefix):
    pads = L.pads(parts); out = [Vector(p) for p in rr(L.W - .012, L.H - .012, L.CORNER, 8)]; holes = [(x, y, L.MOUNT_R) for x, y in L.MOUNT] + [(p[0], p[1], p[3]) for p in pads.values() if p[4] == "th"]
    V = list(out); E = [(i, (i + 1) % len(out)) for i in range(len(out))]
    for x, y, r in holes: b = len(V); V += [Vector((x + r * cos(2 * pi * k / 24), y + r * sin(2 * pi * k / 24))) for k in range(24)]; E += [(b + k, b + (k + 1) % 24) for k in range(24)]
    co, _, fa, *_r = geometry.delaunay_2d_cdt(V, E, [], 0, 1e-6); F = []
    for f in fa:
        c = sum((co[i] for i in f), Vector((0, 0))) / 3
        if not any((c.x - x) ** 2 + (c.y - y) ** 2 < (r * .985) ** 2 for x, y, r in holes): F.append(tuple(f))
    me = bpy.data.meshes.new(name); me.from_pydata([(v.x, v.y, TOP) for v in co], [], F); me.materials.append(mask_mat(tex)); me.update()
    if me.polygons[0].normal.z < 0: me.flip_normals()
    o = bpy.data.objects.new(prefix + "PCB", me); bpy.context.scene.collection.objects.link(o); o.parent = root
    b = MB(); q = lambda i, z: [(x, y, z) for x, y in rr(L.W - 2 * i, L.H - 2 * i, L.CORNER, 8)]; b.loft([q(.006, TOP - L.T), q(0, TOP - L.T + .006), q(0, TOP - .006), q(.002, TOP - .002), q(.006, TOP)], "fr4", False, False)
    b.loft([q(.006, TOP - L.T)[::-1], q(.007, TOP - L.T - .0001)[::-1]], "fr4", True, False)
    for x, y in L.MOUNT:                                          # standoffs and pan-head screws
        b.ring(x, y, TOP, L.MOUNT_R, L.MOUNT_PAD, .003, "gold"); b.loft([[(x + .25 * cos(k * pi / 3), y + .25 * sin(k * pi / 3), z) for k in range(6)] for z in (.36, TOP - L.T - .001)], "brass")
        b.loft([[(x + r * cos(2 * pi * k / 28), y + r * sin(2 * pi * k / 28), TOP + z) for k in range(28)] for r, z in ((.215, .003), (.22, .02), (.21, .055), (.17, .085), (.1, .1), (.075, .101), (.07, .06))], "brass", False, True)
    b.obj(prefix + "EDGE", root, (0, 0, 0)); b = MB()
    for k, p in pads.items():
        if p[4] == "r":
            if not (prefix == "" and k.startswith("U3.")): b.box(p[0], p[1], TOP - .001, p[2], p[3], .0042, "gold", .008, .0016, n=2)
        elif p[4] == "th": b.ring(p[0], p[1], TOP, p[3], p[2], .0032, "gold")
        else: b.cyl(p[0], p[1], TOP - .001, p[2], .004, "gold", .0015)
    b.obj(prefix + "PADS", root, (0, 0, 0)); return o

def _build(root_name, parts, tex, prefix, led="#17D65C"):
    MB.M = mats(); MB.M["LED"] = glow_mat(prefix + "LED glow", led); root = bpy.data.objects.new(root_name, None); bpy.context.scene.collection.objects.link(root); board_mesh(tex, root, tex, parts, prefix)
    for ref, (kind, x, y, a, *_r) in parts.items():
        if kind == "hdr4": continue
        b, s = make_part(ref, kind, prefix, root, bool(prefix)); b.obj(prefix + ref, root, (x, y, TOP), a)
        if s.v: s.obj(prefix + ref + ".solder", root, (x, y, TOP + .002), a, weighted=False, angle=60)
    l = bpy.data.lights.new(prefix + "LED light", "POINT"); l.color = lin(led)[:3]; l.energy = 0; l.shadow_soft_size = .05; lo = bpy.data.objects.new(prefix + "LED light", l); bpy.context.scene.collection.objects.link(lo); lo.parent = root; lo.location = (4.0, -1.2, TOP + .16); lo.visible_camera = False
    return root

def build_board(node=True):
    """The flood sensor node. U3 (BME280) is built but parked: hidden, with its hole ready to glow. set_fault(frame, power) lights it."""
    if not node: return build_gateway()
    root = _build("NODE", L.NODE, "node", ""); x, y, z = SITES["U3"]; b = MB(); MB.M["fault"] = glow_mat("fault glow", "#FF3426", True)
    b.box(0, 0, 0, .27, .26, .0012, "fault", .018, .0004); b.obj("U3.glow", root, (x, y, TOP + .0002), weighted=False); b = MB(); MB.M["pad3"] = mat("ENIG gold U3", "#E0AE4F", .3, 1)
    for p in L._pads("bme280"): b.box(p[1], p[2], 0, p[3], p[4], .007, "pad3", .006, .002, n=3)
    b.obj("U3.pads", root, (x, y, TOP + .0012), weighted=False)
    l = bpy.data.lights.new("U3.light", "POINT"); l.color = lin("#FF2A18")[:3]; l.energy = 0; l.shadow_soft_size = .1; o = bpy.data.objects.new("U3.light", l); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = (x, y, TOP + .13); o.visible_camera = False
    for n in ("U3", "U3.solder"): bpy.data.objects[n].hide_render = True
    soften_rim([bpy.data.objects[k] for k in ("PCB", "PADS", "U3.pads")]); c = bpy.data.lights.new("pad card", "AREA"); c.shape = "RECTANGLE"; c.size, c.size_y = 80, 55; c.energy = 11000; c.color = (1, .9, .76); q = bpy.data.objects.new("pad card", c); bpy.context.scene.collection.objects.link(q)      # a white card behind the set: only metal sees it
    q.location = (4, 52, 58); q.rotation_euler = (Vector((2, 0, 1)) - q.location).to_track_quat("-Z", "Y").to_euler(); q.visible_diffuse = False; q.visible_camera = False
    set_fault(1, 1); set_led(1, 0); return root

def build_gateway():
    r = _build("GATEWAY", L.GATE, "gateway", "GW."); set_led(1, 1, "GW."); soften_rim([bpy.data.objects[k] for k in ("GW.PCB", "GW.PADS")]); return r

def soften_rim(masks, k=.12):
    """The rim light makes a milky sheen on the solder mask: the mask gets a weaker copy of it, everything else keeps the full one (light linking)."""
    rim = bpy.data.objects.get("rim")
    if not rim: return print("board: build_world() first, for the rim light")
    ex = bpy.data.collections.get("rim off") or bpy.data.collections.new("rim off"); on = bpy.data.collections.get("rim mask") or bpy.data.collections.new("rim mask")
    for m in masks:
        ex.objects.link(m); on.objects.link(m)
        for i, o in enumerate(ex.objects):
            if o == m: ex.collection_objects[i].light_linking.link_state = "EXCLUDE"
    rim.light_linking.receiver_collection = ex
    if "rim mask" not in bpy.data.objects:
        d = rim.data.copy(); d.energy *= k; o = bpy.data.objects.new("rim mask", d); bpy.context.scene.collection.objects.link(o); o.matrix_world = rim.matrix_world.copy(); o.location, o.rotation_euler = rim.location, rim.rotation_euler; o.light_linking.receiver_collection = on

def set_ant(frame, p): _key("mask node", "ant", p, frame)
def _key(mat_, node, v, frame): s = bpy.data.materials[mat_].node_tree.nodes[node].outputs[0]; s.default_value = v; s.keyframe_insert("default_value", frame=frame)
def set_fault(frame, p):
    _key("fault glow", "power", p * 2.3, frame); _key("mask node", "fault", p, frame); l = bpy.data.lights["U3.light"]; l.energy = p * .32; l.keyframe_insert("energy", frame=frame)
def set_led(frame, p, prefix=""):
    _key(prefix + "LED glow", "power", p * 2.4, frame); _key("mask gateway" if prefix else "mask node", "led", p, frame); l = bpy.data.lights[prefix + "LED light"]; l.energy = p * .12; l.keyframe_insert("energy", frame=frame)
