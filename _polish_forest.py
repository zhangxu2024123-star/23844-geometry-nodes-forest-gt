# -*- coding: utf-8 -*-
import bpy, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/home/ops/gt23844/forest_gn_v4.blend"
sc = bpy.context.scene

# ---- cameras (restored to the cinematic layout verified in v2 previews) ----
def setcam(name, loc, target, lens):
    co = bpy.data.objects[name]; co.location = Vector(loc); co.data.lens = lens
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
setcam("Cam_01_Forest_Overview", (0, -45, 14.0), (0, 1, 5.2), 32)
setcam("Cam_02_Inside_Forest", (5.0, -19.3, 1.9), (-2.0, 2.0, 6.0), 24)
setcam("Cam_03_Canopy_Up", (5.0, -19.0, 1.2), (8.5, 1.0, 15.0), 20)
setcam("Cam_04_Birch_Detail", (8.2, -18.0, 1.7), (1.5, -8.0, 6.0), 50)
setcam("Cam_05_Autumn_Overview", (0, -45, 14.0), (0, 1, 5.2), 32)
sc.camera = bpy.data.objects["Cam_01_Forest_Overview"]

# ---- world: keep sky for lighting, but blend below-horizon background into a pale haze ----
world = sc.world; wn = world.node_tree; bg = wn.nodes["Background"]
sky_out = bg.inputs["Color"].links[0].from_socket if bg.inputs["Color"].links else None
if sky_out is not None:
    tc = wn.nodes.new("ShaderNodeTexCoord")
    sep = wn.nodes.new("ShaderNodeSeparateXYZ"); wn.links.new(tc.outputs["Generated"], sep.inputs[0])
    mr = wn.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs["From Min"].default_value = -0.05; mr.inputs["From Max"].default_value = 0.08
    mr.inputs["To Min"].default_value = 0.0; mr.inputs["To Max"].default_value = 1.0
    wn.links.new(sep.outputs["Z"], mr.inputs["Value"])
    haze = wn.nodes.new("ShaderNodeRGB"); haze.outputs[0].default_value = (4.6, 5.3, 6.4, 1.0)  # HDR haze multiplied by Background strength
    mix = wn.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MIX'
    wn.links.new(mr.outputs[0], mix.inputs[0]); wn.links.new(haze.outputs[0], mix.inputs[1]); wn.links.new(sky_out, mix.inputs[2])
    wn.links.new(mix.outputs[0], bg.inputs["Color"])
    print("WORLD haze inserted")

# ---- ground material polish: add large-scale mottling + gentle moss tint ----
soil = bpy.data.materials.get("Ground_ForestFloor")
if soil and soil.node_tree:
    nt = soil.node_tree
    bsdf = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if bsdf and bsdf.inputs["Base Color"].links:
        col_out = bsdf.inputs["Base Color"].links[0].from_socket
        tc2 = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.19; nz.inputs["Detail"].default_value = 5.0; nz.inputs["Roughness"].default_value = 0.6
        nt.links.new(tc2.outputs["Object"], nz.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position = 0.34; cr.color_ramp.elements[0].color = (0.52, 0.62, 0.44, 1.0)   # mossier/darker patches
        cr.color_ramp.elements[1].position = 0.68; cr.color_ramp.elements[1].color = (1.18, 1.05, 0.86, 1.0)  # dry lighter earth
        nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
        mm = nt.nodes.new("ShaderNodeMixRGB"); mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1.0
        nt.links.new(col_out, mm.inputs[1]); nt.links.new(cr.outputs["Color"], mm.inputs[2])
        nt.links.new(mm.outputs[0], bsdf.inputs["Base Color"])
        print("SOIL large-scale tint added")

# update embedded README text for the v2 fixes
doc = bpy.data.texts.get("README_PARAMETERS.md")
txt = doc.as_string() if doc else ""
txt += "\n\n## v2 corrections\n- Broadleaf assets now live in INST_Birch_Summer / INST_Birch_Autumn / INST_Oak_Summer / INST_Oak_Autumn; INST_Spruce holds only the 4 spruces.\n- Species classes are mutually exclusive: Conifer_Ratio=1.0 yields conifers only; Broadleaf_Ratio=0 with Conifer_Ratio=0 yields only deadwood.\n- Understory kinds use disjoint [lo, hi) intervals of the random field, so each instance belongs to exactly one kind.\n- AUTUMN examples above are now active: flipping Autumn swaps Birch/Oak variants for the autumn collections.\n- Coin-noise offsets are derived from sha256(label), so layouts are reproducible across runs.\n"
if doc is None: doc = bpy.data.texts.new("README_PARAMETERS.md")
doc.clear(); doc.write(txt)

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED4", OUT)
