"""S4 risks, 381 frames: one move, three stops. SHT21 (to frame 76), the empty BME280 site (108-272), the antenna hole (306-381). The right 45% stays calm for the Jira card."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json
import board_fx as X
W = X.scene_setup()
import board as B
from kit import *
B.build_board(); S = B.SITES; u7, u3, an = Vector(S["U7"]), Vector(S["U3"]), Vector(S["ANT1"])
for n in ("ANT1", "ANT1.solder"): bpy.data.objects[n].hide_render = True
import math                                                     # red light coming up through the empty plated antenna hole
g = B.MB(); B.MB.M["hole glow"] = emitter("hole glow", "#FF2A18", 7, True); g.cyl(0, 0, 0, .056, .004, "hole glow", .001); g.obj("ANT1.glow", None, (an.x, an.y, B.TOP - .10), weighted=False)
l = bpy.data.lights.new("ANT1.light", "POINT"); l.color = srgb("#FF2A18")[:3]; l.energy = .10; l.shadow_soft_size = .08; o = link(bpy.data.objects.new("ANT1.light", l)); o.location = an + Vector((0, 0, .13)); o.visible_camera = False
K = lambda p, az, el, d, u=.29, v=.54, fs=14, lens=85: dict(p=p, az=az, el=el, dist=d, lens=lens, u=u, v=v, fstop=fs)
keys = [(1, K(u7 + Vector((-.25, .1, 0)), 30, 26, 5.6, .36)), (26, K(u7, 24, 31, 4.5)), (74, K(u7, 20, 33, 4.2, .30)),
        (110, K(u3, 8, 38, 4.2)), (190, K(u3, 2, 41, 3.7)), (270, K(u3, -5, 43, 3.45, .30)), (308, K(an, -14, 30, 4.8)), (381, K(an, -19, 33, 4.3, .30))]
cam = camera((0, -5, 4), u7); bake_camera(cam, lambda f: X.frame_on(**X.path(keys, f)), 1, 381)
bpy.context.scene["track"] = json.dumps({"SHT21": list(u7 + Vector((0, 0, .1))), "BME280": list(u3), "ANT1": list(an)})
