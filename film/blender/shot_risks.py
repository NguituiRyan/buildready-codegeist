"""S4 risks. Held poses: frame 1 = SHT21, 27 = the empty BME280 site, 53 = the antenna hole (stills, high quality). Travels: 1-27 and 27-53. The right 45% stays calm for the Jira card."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json
import board_fx as X
W = X.scene_setup(rim=.55)
import board as B
from kit import *
B.build_board(); S = B.SITES; u7, u3, an = Vector(S["U7"]), Vector(S["U3"]), Vector(S["ANT1"])
for n in ("ANT1", "ANT1.solder"): bpy.data.objects[n].hide_render = True
import math                                                     # red light coming up through the empty plated antenna hole
g = B.MB(); B.MB.M["hole glow"] = emitter("hole glow", "#FF2A18", 2.2, True); g.cyl(0, 0, 0, .056, .004, "hole glow", .001); g.obj("ANT1.glow", None, (an.x, an.y, B.TOP - .15), weighted=False)
l = bpy.data.lights.new("ANT1.light", "POINT"); l.color = srgb("#FF2A18")[:3]; l.energy = .16; l.shadow_soft_size = .08; o = link(bpy.data.objects.new("ANT1.light", l)); o.location = an + Vector((0, 0, .13)); o.visible_camera = False
K = lambda p, az, el, d, u=.29, v=.54, fs=18, lens=85: dict(p=p, az=az, el=el, dist=d, lens=lens, u=u, v=v, fstop=fs)
keys = [(1, K(u7 + Vector((0, 0, .1)), 22, 33, 3.9)), (27, K(u3, 2, 41, 3.7)), (53, K(an + Vector((-.12, 0, 0)), -16, 34, 4.8, .29, .52))]
def pose(f):                                                    # the middle of each travel lifts away from the board a little
    k = X.path(keys, f); h = 0 if f <= 1 or f >= 53 else math.sin(math.pi * ease(((f - 1) % 26) / 26, "smoother")); k["dist"] += .9 * h; return X.frame_on(**k)
cam = camera((0, -5, 4), u7); bake_camera(cam, pose, 1, 54)
bpy.context.scene["track"] = json.dumps({"SHT21": list(u7 + Vector((0, 0, .1))), "BME280": list(u3), "ANT1": list(an)})
