"""S1 open. Render frames 1-95 (everything has landed and the camera is still from 90), then stills 96 (glow off) and 120 (glow on): HyperFrames cross-fades them at 3.1 s."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json
import board_fx as X
W = X.scene_setup()
import board as B
from kit import *
B.build_board(); S = B.SITES
land = {"C4": 3, "R4": 5, "C3": 7, "U2": 10, "R3": 8, "C7": 12, "C5": 6, "C6": 9, "R5": 13, "Y1": 17, "R6": 20, "R2": 11, "C2": 15, "R1": 14, "C1": 19, "U7": 26, "C9": 28, "C10": 31, "R7": 30, "U6": 34, "C8": 37, "U5": 39, "U4": 45, "R8": 48, "LED1": 53, "U1": 55, "J1": 60, "U8": 66, "ANT1": 78}
big = {"U1", "U8", "J1", "ANT1"}
for k, f in land.items(): X.drop(k, f, h=3.0 if k in big else 1.9 if k[0] in "UY" else 1.7, dur=13 if k in big else 15, hop=.03 if k in big else .045 if k[0] in "UY" else .06, tilt=.25 if k in big else .55 if k[0] in "UY" else 1.2)
B.set_fault(1, 0); B.set_fault(110, 0); B.set_fault(111, 1)
u2, u7, u3 = Vector(S["U2"]), Vector(S["U7"]), Vector(S["U3"])
END = dict(loc=u3 + Vector((-1.5, -4.6, 3.0)), quat=Vector((1.5, 4.6, -3.0)).to_track_quat("-Z", "Y"), lens=80, fstop=14, focus=5.69)        # = first frame of shot_reveal
keys = [(-8, dict(p=u2 + Vector((-.2, -.2, 0)), az=34, el=19, dist=7.0, lens=80, u=.52, v=.72, fstop=16)), (34, dict(p=u2 + Vector((.02, -.12, .05)), az=22, el=27, dist=5.4, lens=80, u=.55, v=.56, fstop=15)),
        (74, dict(p=u7 + Vector((.7, .2, 0)), az=12, el=31, dist=5.4, lens=80, u=.5, v=.52, fstop=14))]
cam = camera(END["loc"], u3); bake_camera(cam, lambda f: X.mix_pose(X.frame_on(**X.path(keys, f)), END, seg(f, 30, 90, "smoother")), 1, 121)
bpy.context.scene["track"] = json.dumps({"BME280": list(u3)})
