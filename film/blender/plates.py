"""Defocused background stills for the 2D shots; the frame number picks the plate. 1 = board surface macro (the one to render), 2 = mat and bench. Dark enough for white UI on top."""
import sys; sys.path.insert(0, "film/blender")
import bpy
from kit import *
bpy.ops.wm.read_factory_settings(use_empty=True)
import world as W
W.build_world(key=.42, rim=.55, fill=.5)
import board as B
B.build_board(node=True); B.set_fault(1, 0)
VIEW = {1: dict(loc=(-7.5, -8.5, 6.2), look=(-.4, .2, 1), lens=60, fstop=1.6, focus=4.6), 2: dict(loc=(-26, -30, 13), look=(-8, 4, 0), lens=50, fstop=1.2, focus=14.0)}
cam = camera((0, -9, 6), (0, 0, 1)); bake_camera(cam, lambda f: VIEW[f], 1, 2)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 2; sc.render.use_motion_blur = False
