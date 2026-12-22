"""Runs inside Blender after the scene script: applies the job's settings and renders its frames."""
import bpy, json, os, time
s = json.loads(os.environ["PART"])["s"]; sc = bpy.context.scene; r = sc.render
r.engine = s["engine"]; r.resolution_x = s["width"]; r.resolution_y = s["height"]; r.resolution_percentage = s["scale"]; r.fps = s["fps"]
if s["engine"] == "CYCLES":
    c = sc.cycles; c.device = "CPU"; c.samples = s["samples"]; c.use_adaptive_sampling = True; c.adaptive_threshold = s.get("noise", 0.03)
    c.use_denoising = s["denoise"]
    if s["denoise"]: c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
r.use_persistent_data = True                     # keeps geometry between frames: a big saving when only the camera moves
r.threads_mode = "AUTO"; r.film_transparent = s["alpha"] or r.film_transparent
im = r.image_settings; im.file_format = s["format"]; im.color_mode = "RGBA" if s["alpha"] else "RGB"
if s["format"] == "PNG": im.color_depth = "8"; im.compression = 20
os.makedirs("frames", exist_ok=True)
for f in s["list"]:
    t = time.time(); sc.frame_set(f); r.filepath = os.path.abspath(f"frames/{f:05d}"); bpy.ops.render.render(write_still=True)
    print(f"FRAME {f} {time.time() - t:.1f}s", flush=True)
