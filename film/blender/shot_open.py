"""S1 open, 150 frames: parts rain onto gold pads, all but one; the camera arrives on the empty BME280 site and it lights up red (frame 93)."""
import sys; sys.path.insert(0, "film/blender")
import bpy, json
import board_fx as X
W = X.scene_setup()
import board as B
from kit import *
B.build_board(); S = B.SITES
land = {"C4": 2, "R4": 3, "C3": 5, "R2": 4, "C6": 7, "R1": 8, "C5": 9, "C7": 11, "C2": 12, "R3": 13, "C1": 15, "Y1": 18, "R5": 20, "R6": 23, "U2": 27, "C9": 29, "C10": 32, "R7": 31, "U6": 36, "C8": 39, "U5": 41, "U7": 46, "U4": 50, "R8": 53, "LED1": 57, "U1": 60, "J1": 66, "U8": 74, "ANT1": 82}
big = {"U1", "U8", "J1", "ANT1"}
for k, f in land.items(): X.drop(k, f, h=4.2 if k in big else 3.0 if k[0] == "U" else 2.4, dur=10 if k in big else 8, hop=.035 if k in big else .055 if k[0] in "UY" else .075, tilt=.22 if k in big else .4 if k[0] in "UY" else .9)
B.set_fault(1, 0); B.set_fault(90, 0)
for f, p in ((92, .35), (93, 1.35), (95, .55), (97, 1.15), (101, 1.0), (150, 1.0)): B.set_fault(f, p)
u2, u7, u3 = Vector(S["U2"]), Vector(S["U7"]), Vector(S["U3"])
END = dict(loc=u3 + Vector((-1.5, -4.6, 3.0)), quat=Vector((1.5, 4.6, -3.0)).to_track_quat("-Z", "Y"), lens=80, fstop=14, focus=5.69)        # = first frame of shot_reveal
keys = [(1, dict(p=u2 + Vector((-.10, -.12, .04)), az=30, el=24, dist=5.2, lens=80, u=.56, v=.56, fstop=14)), (40, dict(p=u2 + Vector((0, -.3, .02)), az=24, el=27, dist=5.0, lens=80, u=.55, v=.52, fstop=14)),
        (78, dict(p=u7 + Vector((.9, .25, 0)), az=8, el=31, dist=5.4, lens=80, u=.5, v=.52, fstop=14))]
def pose(f):
    a = X.frame_on(**X.path(keys, f)); a["loc"] += Vector((.004, .010, 0)) * min(f, 40) * 0; return X.mix_pose(a, END, seg(f, 44, 118, "smoother"))
cam = camera(END["loc"], u3); bake_camera(cam, pose, 1, 150)
bpy.context.scene["track"] = json.dumps({"BME280": list(u3)})
