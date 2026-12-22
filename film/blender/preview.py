"""Tiny local look: blender -b --factory-startup -P film/blender/shot_x.py -P film/blender/preview.py -- 60   (480x270, 8 samples, one frame)"""
import bpy, os, sys, time, subprocess, ctypes
def check():                                              # one Blender on this laptop, enough free memory, nothing after 14:00
    n = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe", "/NH"], capture_output=True, text=True).stdout.lower().count("blender.exe")
    class M(ctypes.Structure): _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in "total avail a b c d e".split()]
    m = M(); m.n = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); g = m.avail / 2 ** 30
    if n > 1 or g < 1.0 or time.localtime().tm_hour >= 14: print(f"PREVIEW REFUSED: {n} blender, {g:.2f} GB free, {time.strftime('%H:%M')}"); sys.stdout.flush(); os._exit(3)
check()
sc = bpy.context.scene; r = sc.render; f = int(sys.argv[-1]); r.resolution_x, r.resolution_y, r.resolution_percentage = 480, 270, 100; r.threads_mode = "FIXED"; r.threads = 4
c = sc.cycles; c.device = "CPU"; c.samples = 8; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; r.use_motion_blur = False; r.image_settings.file_format = "PNG"
r.use_simplify = True; c.texture_limit_render = '1024'; sc.frame_set(f); os.makedirs("dl/pre", exist_ok=True); r.filepath = os.path.abspath(f"dl/pre/{os.environ.get('SHOT', 'x')}-{f:03d}.png"); bpy.ops.render.render(write_still=True)
