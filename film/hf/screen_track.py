"""Where the laptop's display is in every frame of the push (S2), from the same numbers as film/blender/shot_reveal.py, without Blender.
Writes assets/3d/screen-track.json: {render frame: [x,y of top left, top right, bottom right, bottom left at 1920x1080, brightness]}.  py -3.12 film/hf/screen_track.py"""
import json, math, os, sys, numpy as np
V = lambda *a: np.array(a, float); H = os.path.dirname(os.path.abspath(__file__)); TOP = float(sys.argv[1]) if len(sys.argv) > 1 else None
def ease(t, k="inout"): t = min(1, max(0, t)); return t * t * (3 - 2 * t) if k == "inout" else t * t * t * (t * (6 * t - 15) + 10)
def seg(f, a, b, k="inout"): return ease((f - a) / (b - a), k)
def look(a, b):                                       # to_track_quat("-Z", "Y"): columns are camera x, y, z
    z = a - b; z = z / np.linalg.norm(z); x = np.cross(V(0, 0, 1), z); x /= np.linalg.norm(x); return np.stack([x, np.cross(z, x), z], 1)
def slerp(A, B, t):                                   # rotation matrices, shortest way
    R = A.T @ B; w = math.acos(min(1, max(-1, (np.trace(R) - 1) / 2)))
    if w < 1e-9: return A
    k = V(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]) / (2 * math.sin(w)); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); a = w * t
    return A @ (np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K)
def T(x, y, z): M = np.eye(4); M[:3, 3] = x, y, z; return M
def Rz(a): M = np.eye(4); c, s = math.cos(a), math.sin(a); M[:2, :2] = [[c, -s], [s, c]]; return M
def Rx(a): M = np.eye(4); c, s = math.cos(a), math.sin(a); M[1:3, 1:3] = [[c, -s], [s, c]]; return M
LD, LH, DW = 21.6, 1.05, 29.6; top = .14 + LH; dh = DW * 9 / 16; chin = 20.9 - dh - .85
M = T(7.5, 11.5, .06) @ Rz(math.radians(-7)) @ T(0, LD - .35, top + .06) @ Rx(math.radians(72)) @ T(0, .1 + chin + dh / 2, .036)
E = M[:3, :3]; centre = M[:3, 3]; n = E[:, 2]; dist = DW * 50 / 36; Z = centre + n * dist
corners = [(M @ V(x * DW / 2, y * dh / 2, 0, 1))[:3] for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
WIDE, FAR = V(-5, -38, 17), V(-3, 33, 3.6); NEAR = WIDE + (FAR - WIDE) * 38 / 71; APP = Z + n * 14 + V(-1.5, 0, 1); QW = look(WIDE, NEAR)
def bez(t, *p):
    while len(p) > 1: p = [a + (b - a) * t for a, b in zip(p, p[1:])]
    return p[0]
def cam(f):
    if f >= 138: return Z, E, 50
    return bez(seg(f, 84, 138, "smoother"), WIDE, WIDE + (APP - WIDE) * .55, APP, Z), slerp(QW, E, seg(f, 84, 132, "smoother")), 35 + 15 * seg(f, 90, 138)
def px(p, f): l, R, k = cam(f); q = R.T @ (p - l); s = k / 36 * 1920 / -q[2]; return [round(960 + q[0] * s, 2), round(540 - q[1] * s, 2)]
if TOP:                                               # check against the U3 track that Blender wrote
    t = json.load(open("dl/world/revB-track.json"))
    for f in (85, 95, 105, 115, 125, 135): print(f, px(V(3.2, .3, TOP), f), t[str(f)]["U3"][:2])
o = {f: sum((px(c, f) for c in corners), []) + [round(.8 + .2 * seg(f, 85, 134), 3)] for f in range(96, 139)}
json.dump(o, open(H + "/assets/3d/screen-track.json", "w")); print(o[96], o[110], o[138], sep="\n")
