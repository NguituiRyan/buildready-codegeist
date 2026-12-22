"""S5 two, 96 frames: the sensor node with its red hole beside the finished LoRa gateway with a green LED."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json, math
import board_fx as X
W = X.scene_setup()
import board as B
from kit import *
n = B.build_board(); g = B.build_gateway(); n.location = (-5.1, -.4, 0); n.rotation_euler[2] = math.radians(5); g.location = (5.0, .5, 0); g.rotation_euler[2] = math.radians(-6)
bpy.context.view_layer.update(); hole, led = n.matrix_world @ Vector(B.SITES["U3"]), g.matrix_world @ Vector((4.0, -1.2, 1.06))
a = dict(p=Vector((.4, -.4, 1)), az=13, el=31, dist=44, lens=80, u=.5, v=.5, fstop=5.6); b = dict(a, az=-3, el=36, dist=40.5, p=Vector((.2, -.2, 1)))
cam = camera((0, -40, 25), (0, 0, 1)); bake_camera(cam, lambda f: X.frame_on(**{k: (a[k].lerp(b[k], t) if k == "p" else a[k] + (b[k] - a[k]) * t) for t in [seg(f, -20, 104, "smoother")] for k in a}), 1, 96)
bpy.context.scene["track"] = json.dumps({"NODE": list(hole), "GATEWAY": list(led)})
