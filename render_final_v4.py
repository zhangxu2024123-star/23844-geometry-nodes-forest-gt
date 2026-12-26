# -*- coding: utf-8 -*-
"""Render the five key frames of the delivered parametric forest (v4).

Run on the VM:
  blender -b forest_gn_v4.blend --factory-startup --python render_final_v4.py -- --outdir /home/ops/gt23844/final_v4
Writes final_v4/rerender.log progressively; never saves the .blend.
"""
import bpy, sys, time, json
from pathlib import Path

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTDIR = Path(argv[argv.index("--outdir") + 1]) if "--outdir" in argv else Path("/home/ops/gt23844/final_v4")
OUTDIR.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'

JOBS = [
    ("Cam_01_Forest_Overview", "forest_overview.png", False),
    ("Cam_02_Inside_Forest", "forest_inside.png", False),
    ("Cam_03_Canopy_Up", "forest_canopy.png", False),
    ("Cam_04_Birch_Detail", "forest_birch_detail.png", False),
    ("Cam_05_Autumn_Overview", "forest_autumn_overview.png", True),
]
mf = bpy.data.objects["Ground_Terrain"].modifiers["GN_Forest"]
vl = bpy.context.view_layer
log = []
total_t0 = time.time()
for cam, out, autumn in JOBS:
    sc.camera = bpy.data.objects[cam]
    if bool(mf["Socket_11"]) != autumn:
        mf["Socket_11"] = autumn
        mf.show_viewport = False; vl.update(); mf.show_viewport = True; vl.update()
    sc.render.filepath = str(OUTDIR / out)
    t = time.time(); bpy.ops.render.render(write_still=True); dt = round(time.time() - t, 1)
    head = {"file": out, "camera": cam, "autumn": autumn, "seconds": dt}
    print("RENDER_DONE", json.dumps(head), flush=True)
    log.append(head)
    (OUTDIR / "rerender.log").write_text(json.dumps({"blender": bpy.app.version_string, "samples": 64, "resolution": [1920, 1080], "frames": log, "elapsed_total": round(time.time() - total_t0, 1)}, indent=2), encoding="utf-8")
print("ALL_DONE", round(time.time() - total_t0, 1), flush=True)
