"""S5 two: one still (frame 1). The sensor node with its red hole beside the finished LoRa gateway with a green LED."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json, math
import board_fx as X
W = X.scene_setup()
import board as B
from kit import *
n = B.build_board(); g = B.build_gateway(); n.location = (-5.0, -.4, 0); n.rotation_euler[2] = math.radians(5); g.location = (5.0, .5, 0); g.rotation_euler[2] = math.radians(-6)
bpy.context.view_layer.update(); hole, led = n.matrix_world @ Vector(B.SITES["U3"]), g.matrix_world @ Vector((4.0, -1.2, 1.06))
cam = camera((0, -40, 25), (0, 0, 1)); bake_camera(cam, lambda f: X.frame_on(Vector((.1, -.3, 1)), 9, 36, 49, 80, .5, .52, 6.3), 1, 2)
bpy.context.scene["track"] = json.dumps({"NODE": list(hole), "GATEWAY": list(led)})
