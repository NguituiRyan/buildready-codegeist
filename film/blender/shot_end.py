"""S7 end. Render frames 1-70: the BME280 comes down into its hole (lands on 32), the red goes out, the status LED turns green (50), the camera drifts back and settles; frame 70 is the hold, left half calm."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json
import board_fx as X
W = X.scene_setup()
import board as B
from kit import *
B.build_board(); S = B.SITES; u3 = Vector(S["U3"]); led = Vector((4.0, -1.2, 1.05))
X.drop("U3", 32, h=1.15, dur=38, hop=.010, tilt=.10, soft=True)
B.set_fault(1, 1); B.set_fault(31, 1)
for f, p in ((33, .75), (35, .25), (36, .4), (39, .05), (42, 0)): B.set_fault(f, p)
B.set_led(1, 0); B.set_led(48, 0)
for f, p in ((50, 1.25), (52, .45), (54, 1.1), (57, 1.0), (70, 1.0)): B.set_led(f, p)
K = lambda p, az, el, d, u, v=.54, fs=14, lens=85: dict(p=p, az=az, el=el, dist=d, lens=lens, u=u, v=v, fstop=fs)
A, Z = K(u3 + Vector((0, 0, .08)), -34, 26, 5.4, .60, .66, 16), K(u3 + Vector((.2, -.4, 0)), -62, 27, 18, .87, .56, 9)
def pose(f): t = seg(f, 18, 70, "smoother"); k = X.path([(0, A), (1, Z)], 0) if t <= 0 else {q: (A[q].lerp(Z[q], t) if q == "p" else A[q] + (Z[q] - A[q]) * t) for q in A}; k["dist"] = A["dist"] * (Z["dist"] / A["dist"]) ** t - .25 * seg(f, 1, 24) * (1 - t); return X.frame_on(**k)
cam = camera((0, -5, 4), u3); bake_camera(cam, pose, 1, 71)
bpy.context.scene["track"] = json.dumps({"BME280": "U3", "LED1": list(led)})
