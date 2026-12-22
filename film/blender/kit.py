"""Small modelling + shading library for the Rytrix film kit. 1 Blender unit = 1 cm. Used by world.py; safe to import from any shot.

Meshes : prism() rounded box with a real edge radius, lathe(), tube(), text(), join()
Shading: material() Principled with roughness variation and bump, Nodes() for maths on sockets
Camera : camera(), key(), ease(), fill_pose()
Colour : photo_look() (Standard view + soft shoulder) and to_scene() (its exact inverse, so a screenshot keeps its true sRGB values)"""
import bpy, math, os, random
from mathutils import Vector, Matrix, Euler, Quaternion

FONT = "film/hf/assets/fonts/SairaSemiCondensed-SemiBold.ttf"
C = bpy.context


def srgb(h, a=1.0):
    """'#0C3B2C' -> linear RGBA"""
    h = h.lstrip("#"); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v) + (a,)


def link(o, parent=None, coll=None):
    (coll or C.scene.collection).objects.link(o)
    if parent: o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc; o.rotation_euler = rot; o.empty_display_size = .5
    return link(o, parent)


def mesh_obj(name, verts, faces, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, smooth=35, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.validate()
    if uvs:
        lay = me.uv_layers.new(name="UVMap")
        for l in me.loops: lay.data[l.index].uv = uvs[l.vertex_index]
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot
    if mat: me.materials.append(mat)
    return link(o, parent)


def outline(w, d, r, seg=6):
    """Rounded rectangle, counter-clockwise, centred."""
    r = max(1e-4, min(r, w / 2 - 1e-4, d / 2 - 1e-4)); p = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg); p.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return p


def prism(name, w, d, h, r=.2, b=.04, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, seg=6, bseg=3, both=True):
    """Rounded box w x d x h, base on z=0, corner radius r, edge radius b (top, and bottom if both)."""
    rings = []; b = min(b, h / (2 if both else 1) - 1e-4)
    if both: rings += [(b * (1 - math.sin(math.pi / 2 * i / bseg)), b * (1 - math.cos(math.pi / 2 * i / bseg))) for i in range(bseg + 1)]
    else: rings += [(0, 0)]
    rings += [(b * (1 - math.cos(math.pi / 2 * i / bseg)), h - b + b * math.sin(math.pi / 2 * i / bseg)) for i in range(bseg + 1)]
    V, F = [], []; n = 4 * (seg + 1)
    for ins, z in rings: V += [(x, y, z) for x, y in outline(w - 2 * ins, d - 2 * ins, max(r - ins, .002), seg)]
    for k in range(len(rings) - 1):
        for i in range(n): j = (i + 1) % n; F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    F.append(tuple(reversed(range(n)))); F.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    return mesh_obj(name, V, F, mat, loc, rot, parent)


def frame(name, w, d, h, wall, r=.4, b=.04, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, seg=6):
    """Rounded rectangular ring (walls of a box, a bezel), wall thickness `wall`, softly bevelled on all four edges."""
    prof = [(0, b), (b * .3, b * .3), (b, 0), (wall - b, 0), (wall - b * .3, b * .3), (wall, b), (wall, h - b), (wall - b * .3, h - b * .3), (wall - b, h), (b, h), (b * .3, h - b * .3), (0, h - b)]
    V, F = [], []; n = 4 * (seg + 1); m = len(prof)
    for ins, z in prof: V += [(x, y, z) for x, y in outline(w - 2 * ins, d - 2 * ins, max(r - ins, .01), seg)]
    for k in range(m):
        q = (k + 1) % m
        for i in range(n): j = (i + 1) % n; F.append((k * n + j, k * n + i, q * n + i, q * n + j))
    return mesh_obj(name, V, F, mat, loc, rot, parent)


def lathe(name, prof, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, seg=48, smooth=35):
    """Revolve [(radius, z), ...] around z."""
    V, F = [], []; m = len(prof)
    for r, z in prof: V += [(max(r, 1e-5) * math.cos(2 * math.pi * i / seg), max(r, 1e-5) * math.sin(2 * math.pi * i / seg), z) for i in range(seg)]
    for k in range(m - 1):
        for i in range(seg): j = (i + 1) % seg; F.append((k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i))
    if prof[0][0] > 1e-4: F.append(tuple(reversed(range(seg))))
    if prof[-1][0] > 1e-4: F.append(tuple(range((m - 1) * seg, m * seg)))
    return mesh_obj(name, V, F, mat, loc, rot, parent, smooth)


def tube(name, pts, r, mat=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, res=3, cyclic=False):
    """Wire / cable / rod through points."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True
    if smooth:
        s = cu.splines.new("NURBS"); s.points.add(len(pts) - 1); s.order_u = 4; s.use_endpoint_u = True; s.resolution_u = 4
    else: s = cu.splines.new("POLY"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    s.use_cyclic_u = cyclic; s.use_smooth = True
    o = bpy.data.objects.new(name, cu); o.location = loc; o.rotation_euler = rot
    if mat: cu.materials.append(mat)
    return link(o, parent)


def text(name, s, size, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, depth=.004, align="CENTER", spacing=1.0, font=FONT):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = s; cu.size = size; cu.extrude = depth; cu.align_x = align; cu.align_y = "CENTER"; cu.space_character = spacing
    if os.path.exists(font): cu.font = bpy.data.fonts.load(os.path.abspath(font), check_existing=True)
    o = bpy.data.objects.new(name, cu); o.location = loc; o.rotation_euler = rot
    if mat: cu.materials.append(mat)
    return link(o, parent)


def join(name, objs, parent=None):
    """Merge many mesh objects into one (keeps materials); far cheaper to sync than hundreds of objects."""
    V, F, MI, SM, mats = [], [], [], [], []
    C.view_layer.update(); inv = parent.matrix_world.inverted() if parent else Matrix()
    for o in objs:
        me = o.data; M = inv @ o.matrix_world; n = len(V); V += [M @ v.co for v in me.vertices]
        ix = []
        for m in me.materials:
            if m not in mats: mats.append(m)
            ix.append(mats.index(m))
        for p in me.polygons: F.append([n + i for i in p.vertices]); MI.append(ix[p.material_index] if ix else 0)
    out = bpy.data.meshes.new(name); out.from_pydata(V, [], F)
    for m in mats: out.materials.append(m)
    out.polygons.foreach_set("material_index", MI); out.shade_smooth(); out.set_sharp_from_angle(angle=math.radians(35))
    for o in objs: bpy.data.objects.remove(o, do_unlink=True)
    return link(bpy.data.objects.new(name, out), parent)


def unseen(*names):
    """Leave objects (by name start, with their children) out of the render: nothing the camera or a reflection can see."""
    for o in list(bpy.data.objects):
        if o.name.startswith(names):
            for q in (o, *o.children_recursive): q.hide_render = True


# ---------- shading ----------
class S:
    """A socket with operators: a*2+b, a.gt(.5), a.smooth(lo,hi) ..."""
    def __init__(s, N, k): s.N, s.k = N, k
    def _m(s, op, *a): return s.N.math(op, s, *a)
    def __add__(s, o): return s._m("ADD", o)
    __radd__ = __add__
    def __sub__(s, o): return s._m("SUBTRACT", o)
    def __rsub__(s, o): return s.N.math("SUBTRACT", o, s)
    def __mul__(s, o): return s._m("MULTIPLY", o)
    __rmul__ = __mul__
    def __truediv__(s, o): return s._m("DIVIDE", o)
    def abs(s): return s._m("ABSOLUTE")
    def frac(s): return s._m("FRACT")
    def floor(s): return s._m("FLOOR")
    def pow(s, e): return s._m("POWER", e)
    def lt(s, o): return s._m("LESS_THAN", o)
    def gt(s, o): return s._m("GREATER_THAN", o)
    def min(s, o): return s._m("MINIMUM", o)
    def max(s, o): return s._m("MAXIMUM", o)
    def smooth(s, lo, hi, a=0, b=1): return s.N.ramp(s, lo, hi, a, b, "SMOOTHSTEP")
    def lerp(s, lo, hi, a=0, b=1): return s.N.ramp(s, lo, hi, a, b, "LINEAR")


class Nodes:
    def __init__(s, mat):
        mat.use_nodes = True; s.t = mat.node_tree; s.mat = mat
        s.bsdf = next((n for n in s.t.nodes if n.type == "BSDF_PRINCIPLED"), None); s.out = next(n for n in s.t.nodes if n.type == "OUTPUT_MATERIAL")
    def put(s, sock, v):
        if isinstance(v, S): v = v.k
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else:
            try: sock.default_value = v
            except Exception: sock.default_value = tuple(v)[:3] if len(sock.default_value) == 3 else (*v, 1)[:4]
    def node(s, typ, props=None, out=0, **inp):
        n = s.t.nodes.new(typ)
        for k, v in (props or {}).items(): setattr(n, k, v)
        for k, v in inp.items(): s.put(n.inputs[k.replace("_", " ")] if not k.startswith("i") or not k[1:].isdigit() else n.inputs[int(k[1:])], v)
        return S(s, n.outputs[out])
    def math(s, op, *a): return s.node("ShaderNodeMath", {"operation": op}, **{f"i{i}": v for i, v in enumerate(a)})
    def vec(s, op, *a, out=0): return s.node("ShaderNodeVectorMath", {"operation": op}, out, **{f"i{i}": v for i, v in enumerate(a)})
    def ramp(s, x, lo, hi, a=0, b=1, how="LINEAR"):
        return s.node("ShaderNodeMapRange", {"interpolation_type": how, "clamp": True} if how == "LINEAR" else {"interpolation_type": how}, i0=x, i1=lo, i2=hi, i3=a, i4=b)
    def obj(s): return s.node("ShaderNodeTexCoord", out=3)
    def uv(s): return s.node("ShaderNodeTexCoord", out=2)
    def rand(s): return s.node("ShaderNodeObjectInfo", out="Random")
    def xyz(s, v):
        n = s.t.nodes.new("ShaderNodeSeparateXYZ"); s.put(n.inputs[0], v); return [S(s, o) for o in n.outputs]
    def comb(s, x=0, y=0, z=0): return s.node("ShaderNodeCombineXYZ", i0=x, i1=y, i2=z)
    def noise(s, v=None, scale=1.0, detail=3.0, rough=.5, stretch=None, dist=0.0):
        v = v or s.obj()
        if stretch: v = s.vec("MULTIPLY", v, stretch)
        return s.node("ShaderNodeTexNoise", Vector=v, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
    def mix(s, f, a, b, mode="MIX"):
        n = s.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode; n.clamp_factor = True
        s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return S(s, n.outputs[2])
    def bump(s, h, strength=.2, dist=.02, normal=None):
        k = dict(Height=h, Strength=strength, Distance=dist)
        if normal is not None: k["Normal"] = normal
        return s.node("ShaderNodeBump", **k)
    def set(s, **k):
        for n, v in k.items(): s.put(s.bsdf.inputs[n.replace("_", " ")], v)
        return s


_mats = {}
def material(name, base="#808080", rough=(.35, .5), metal=0.0, scale=1.2, bump=0.0, bscale=30.0, coat=0.0, coat_rough=.08, spec=.5, emit=None, strength=0.0, tone=.12, stretch=None, **extra):
    """Principled with a slow noise in roughness (and a little in tone), so nothing looks like clean plastic. Cached by name."""
    if name in _mats:
        try: _mats[name].name; return _mats[name]
        except ReferenceError: pass
    m = bpy.data.materials.new(name); N = Nodes(m); c = srgb(base) if isinstance(base, str) else tuple(base)
    if isinstance(rough, (int, float)): rough = (rough * .85, rough * 1.15)
    n = N.noise(scale=scale, detail=4, rough=.6, stretch=stretch)
    N.set(Base_Color=N.mix(n.smooth(.3, .7), tuple(x * (1 - tone) for x in c[:3]) + (1,), tuple(min(1, x * (1 + tone)) for x in c[:3]) + (1,)) if tone else c,
          Roughness=n.smooth(.3, .7, *rough), Metallic=metal, Coat_Weight=coat, Coat_Roughness=coat_rough, Specular_IOR_Level=spec)
    if bump: N.set(Normal=N.bump(N.noise(scale=bscale, detail=2, stretch=stretch), bump, .01))
    if emit: N.set(Emission_Color=srgb(emit) if isinstance(emit, str) else emit, Emission_Strength=strength)
    if extra: N.set(**extra)
    _mats[name] = m; return m


def emitter(name, color, strength, sample=False):
    """Glowing surface seen by the camera. sample=False: not used to light the scene (put a point light beside it), so it adds no noise."""
    m = bpy.data.materials.new(name); N = Nodes(m); e = N.node("ShaderNodeEmission", Color=srgb(color) if isinstance(color, str) else color, Strength=strength)
    N.t.links.new(e.k, N.out.inputs[0]); m.cycles.emission_sampling = "AUTO" if sample else "NONE"; return m


# ---------- colour ----------
KNEE, WHITE = .55, 5.0                        # linear below KNEE; scene values up to WHITE roll off softly to display white
_K = 1 / ((WHITE - KNEE) / (1 - KNEE) - 1)


def _shoulder(x):
    if x <= KNEE: return x
    t = (x - KNEE) / (WHITE - KNEE); return KNEE + (1 - KNEE) * (1 + _K) * t / (t + _K)


def photo_look(sc=None, exposure=0.0):
    """Standard view transform (true sRGB) with a photographic shoulder in place of hard clipping."""
    sc = sc or C.scene; v = sc.view_settings; sc.display_settings.display_device = "sRGB"; v.view_transform = "Standard"; v.look = "None"; v.exposure = exposure; v.gamma = 1
    v.use_curve_mapping = True; cm = v.curve_mapping; cm.white_level = (WHITE,) * 3; cm.black_level = (0, 0, 0); cu = cm.curves[3]
    xs = [0, KNEE * .5, KNEE] + [KNEE + (WHITE - KNEE) * t for t in (.015, .035, .06, .1, .16, .25, .38, .55, .76)] + [WHITE]
    pts = [(x / WHITE, _shoulder(x)) for x in xs]
    while len(cu.points) < len(pts): cu.points.new(.5, .5)
    for p, q in zip(cu.points, pts): p.location = q; p.handle_type = "AUTO_CLAMPED"
    for p in cu.points[:3]: p.handle_type = "VECTOR"
    cm.update()


def to_scene(N, col):
    """Inverse of photo_look() on a colour socket: display-linear 0..1 in, scene-linear out."""
    y = N.vec("MINIMUM", N.vec("MAXIMUM", col, (0, 0, 0)), (.9995,) * 3); u = N.vec("DIVIDE", N.vec("MAXIMUM", N.vec("SUBTRACT", y, (KNEE,) * 3), (0, 0, 0)), (1 - KNEE,) * 3)
    t = N.vec("DIVIDE", N.vec("MULTIPLY", u, (_K,) * 3), N.vec("SUBTRACT", (1 + _K,) * 3, u))
    return N.vec("ADD", N.vec("MINIMUM", y, (KNEE,) * 3), N.vec("MULTIPLY", t, (WHITE - KNEE,) * 3))


# ---------- camera ----------
def camera(loc=(0, -20, 10), look=(0, 0, 1), lens=50, fstop=8, focus=None, name="cam", roll=0):
    """Real-world f-stop: the scene is in cm, so Blender's own value is fstop/100."""
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = .05; cd.clip_end = 1500
    o = link(bpy.data.objects.new(name, cd)); o.rotation_mode = "QUATERNION"; C.scene.camera = o
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop / 100; cd.dof.aperture_blades = 0
    aim(o, loc, look, roll); cd.dof.focus_distance = (Vector(focus or look) - Vector(loc)).length
    return o


def aim(o, loc, look, roll=0):
    o.location = loc; q = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y")
    o.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(roll)); return o


def ease(t, k="inout"):
    t = min(1, max(0, t))
    return {"lin": t, "inout": t * t * (3 - 2 * t), "smoother": t * t * t * (t * (6 * t - 15) + 10), "out": 1 - (1 - t) ** 3, "in": t ** 3, "expo": 1 - 2 ** (-10 * t) if t < 1 else 1}[k]


def seg(f, a, b, k="inout"): return ease((f - a) / (b - a), k)


def bake_camera(cam, fn, a, b):
    """fn(frame) -> dict(loc, look | quat, lens, fstop, focus (point or distance), roll). One key per frame, linear: exact and deterministic."""
    prev = None
    for f in range(a, b + 1):
        p = fn(f); loc = Vector(p["loc"])
        if "quat" in p: cam.location = loc; cam.rotation_quaternion = p["quat"]
        else: aim(cam, loc, p["look"], p.get("roll", 0))
        q = cam.rotation_quaternion
        if prev and prev.dot(q) < 0: cam.rotation_quaternion = -q
        prev = cam.rotation_quaternion.copy(); cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cd = cam.data
        if "lens" in p: cd.lens = p["lens"]; cd.keyframe_insert("lens", frame=f)
        if "fstop" in p: cd.dof.aperture_fstop = p["fstop"] / 100; cd.dof.keyframe_insert("aperture_fstop", frame=f)
        if "focus" in p:
            z = p["focus"]; cd.dof.focus_distance = z if isinstance(z, (int, float)) else (Vector(z) - loc).length; cd.dof.keyframe_insert("focus_distance", frame=f)
    for idb in (cam, cam.data): linear(idb)


def curves(idb):
    """All F-curves of a data-block (works with Blender 5 slotted actions)."""
    ad = getattr(idb, "animation_data", None); act = ad and ad.action
    if not act: return []
    if hasattr(act, "fcurves"): return list(act.fcurves)
    return [fc for la in act.layers for st in la.strips for cb in st.channelbags for fc in cb.fcurves]


def linear(idb):
    for fc in curves(idb):
        for k in fc.keyframe_points: k.interpolation = "LINEAR"


def bake(o, path, fn, a, b, index=-1):
    """Key a property on every frame from fn(frame)."""
    for f in range(a, b + 1):
        v = fn(f)
        if index >= 0: getattr(o, path)[index] = v
        else: setattr(o, path, v)
        o.keyframe_insert(path, frame=f, index=index)
    linear(o)
