"""Motion helpers for the board shots: falling parts, macro camera framing."""
import bpy, math, random
from mathutils import Vector
from kit import camera, bake_camera, seg, ease
O = lambda n: bpy.data.objects[n]

def scene_setup(world=True, **kw):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import world as W
    W.build_world(**kw); r = bpy.context.scene.render; r.use_motion_blur = True; r.motion_blur_shutter = .3; return W

def show(o, f):
    o.hide_render = True; o.keyframe_insert("hide_render", frame=min(-5, f - 1)); o.hide_render = False; o.keyframe_insert("hide_render", frame=f)

def drop(ref, land, h=1.6, dur=14, hop=.05, tilt=.35, seed=0, solder=True, soft=False):
    """The part comes from h above and touches down on frame `land`, then two or three small bounces. soft = placed by hand-like ease instead of a fall."""
    o = O(ref); base = o.location.copy(); rz = o.rotation_euler[2]; rn = random.Random(ref + str(seed)); ax, ay, az = (rn.uniform(-1, 1) * tilt for _ in range(3)); sx, sy = rn.uniform(-.12, .12), rn.uniform(-.12, .12)
    B = [0, .75, 1, .6, 0, .28, .22, 0]; wob = [0, .5, .35, -.15, 0, .06, 0, 0]
    for f in range(land - dur, land + len(B)):
        if f < land:
            u = (f - land + dur) / dur; k = 1 - (ease(u, "smoother") if soft else u ** 1.9); z = h * k; t = k ** .8
        else: z = hop * B[f - land]; t = wob[f - land] * .12 if not soft else 0; k = 0
        o.location = base + Vector((sx * k, sy * k, z)); o.rotation_euler = (ax * t, ay * t, rz + az * t * .6)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    show(o, land - dur)
    if solder and ref + ".solder" in bpy.data.objects:
        s = O(ref + ".solder"); show(s, land + 1)
        for f, z in ((land + 1, .05), (land + 3, .7), (land + 5, 1.0)): s.scale = (1, 1, z); s.keyframe_insert("scale", frame=f)

def frame_on(p, az, el, dist, lens, u=.5, v=.5, fstop=14, focus=0.0):
    """Camera pose that shows point p at (u, v) of the frame (v from the top). az: 0 = looking along +y, positive = camera stands to the left. el: degrees above the board."""
    a, e = math.radians(az), math.radians(el); fw = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e))); rt = Vector((math.cos(a), -math.sin(a), 0)); up = rt.cross(fw)
    w = 36 / lens * dist; loc = Vector(p) - fw * dist + rt * ((.5 - u) * w) + up * ((v - .5) * w * 9 / 16)
    return dict(loc=loc, quat=fw.to_track_quat("-Z", "Y"), lens=lens, fstop=fstop, focus=dist + focus)

def mix_pose(a, b, t):
    return dict(loc=a["loc"].lerp(b["loc"], t), quat=a["quat"].slerp(b["quat"], t), **{k: a[k] + (b[k] - a[k]) * t for k in ("lens", "fstop", "focus")})

def path(keys, f):
    """keys = [(frame, params for frame_on)]: smooth between stops; parameters are blended, so arcs stay arcs"""
    if f <= keys[0][0]: return dict(keys[0][1])
    for (fa, a), (fb, b) in zip(keys, keys[1:]):
        if f <= fb:
            t = ease((f - fa) / (fb - fa), "smoother"); return {k: (Vector(a[k]).lerp(Vector(b[k]), t) if k == "p" else a[k] + (b[k] - a[k]) * t) for k in a}
    return dict(keys[-1][1])
