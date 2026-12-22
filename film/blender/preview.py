"""Tiny local look: blender -b --factory-startup -P film/blender/shot_x.py -P film/blender/preview.py -- 60   (480x270, 8 samples, one frame)"""
import bpy, os, sys
sc = bpy.context.scene; r = sc.render; f = int(sys.argv[-1]); r.resolution_x, r.resolution_y, r.resolution_percentage = 480, 270, 100; r.threads_mode = "FIXED"; r.threads = 4
c = sc.cycles; c.device = "CPU"; c.samples = 8; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; r.use_motion_blur = False; r.image_settings.file_format = "PNG"
r.use_simplify = True; c.texture_limit_render = '1024'; sc.frame_set(f); os.makedirs("dl/pre", exist_ok=True); r.filepath = os.path.abspath(f"dl/pre/{os.environ.get('SHOT', 'x')}-{f:03d}.png"); bpy.ops.render.render(write_still=True)
