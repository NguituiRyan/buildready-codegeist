"""S7 end, 150 frames: the BME280 comes down into its hole (lands on 40), the red goes out, the status LED turns green (60), the camera drifts back and leaves the left half calm."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json
import board_fx as X
W = X.scene_setup()
import board as B
from kit import *
B.build_board(); S = B.SITES; u3 = Vector(S["U3"]); led = Vector((4.0, -1.2, 1.05))
X.drop("U3", 40, h=1.9, dur=34, hop=.012, tilt=.10, soft=True)
B.set_fault(1, 1); B.set_fault(38, 1)
for f, p in ((41, .8), (43, .25), (44, .45), (47, .06), (50, 0)): B.set_fault(f, p)
B.set_led(1, 0); B.set_led(58, 0)
for f, p in ((60, 1.3), (62, .4), (64, 1.1), (68, 1.0), (150, 1.0)): B.set_led(f, p)
K = lambda p, az, el, d, u, v=.54, fs=14, lens=85: dict(p=p, az=az, el=el, dist=d, lens=lens, u=u, v=v, fstop=fs)
keys = [(1, K(u3 + Vector((0, 0, .1)), -34, 27, 5.0, .60, .60)), (44, K(u3 + Vector((0, 0, .05)), -40, 29, 4.7, .60, .56)), (146, K(u3 + Vector((.35, -.7, 0)), -62, 27, 15.5, .74, .56, 9))]
cam = camera((0, -5, 4), u3); bake_camera(cam, lambda f: X.frame_on(**X.path(keys, f)), 1, 150)
bpy.context.scene["track"] = json.dumps({"BME280": "U3", "LED1": list(led)})
