# -*- coding: utf-8 -*-
import bpy, sys, time, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/home/ops/gt23844/forest_gn_v3.blend"
SRC = bpy.data.filepath
print("SRC", SRC)

# verify hash-function remnants of the original build
g = bpy.data.objects["Ground_Terrain"]

def hide_col(c, hide):
    c.hide_render = hide
    for o in c.objects:
        o.hide_render = hide
        o.hide_viewport = hide

# Hide the original far-away horizon-free ground? We keep Ground_Terrain (GN) and replace the
# GN's base geometry anyway: GN_Terrain Set Position works on any input, GN_Forest instances on its faces.
# Build a new base mesh by replacing the mesh data of Ground_Terrain (modifiers stay attached).
import random
W, D = 120.0, 96.0
NX, NY = 150, 120
verts = []; faces = []
for j in range(NY + 1):
    for i in range(NX + 1):
        verts.append((-W / 2 + W * i / NX, -18.0 - D / 2 + D * j / NY, 0.0))
for j in range(NY):
    for i in range(NX):
        a = j * (NX + 1) + i
        faces.append((a, a + 1, a + NX + 2, a + NX + 1))
me = bpy.data.meshes.new("Ground_Terrain_mesh_v3")
me.from_pydata(verts, [], faces); me.update()
# materials: copy the soil material list from the old mesh
for m in g.data.materials:
    me.materials.append(m)
if not me.materials:
    me.materials.append(bpy.data.materials["Ground_ForestFloor"])
g.data = me
# Put the old mesh out of the way
for m in list(bpy.data.meshes):
    if m.users == 0 and m.name != me.name:
        try: bpy.data.meshes.remove(m)
        except Exception: pass

# New procedural soil material (GN keeps material slots from the new mesh)
soil = bpy.data.materials["Ground_ForestFloor"]
nt = soil.node_tree
bsdf = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
# look for an existing noise feeding base color; rebuild the chain cleanly
for l in list(nt.links):
    if l.to_node == bsdf: nt.links.remove(l)
tc = nt.nodes.new("ShaderNodeTexCoord")
mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.35, 0.35, 0.35)
nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 2.6; n1.inputs["Detail"].default_value = 6.0; n1.inputs["Roughness"].default_value = 0.62
n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 26.0; n2.inputs["Detail"].default_value = 4.0; n2.inputs["Roughness"].default_value = 0.7
nt.links.new(mp.outputs[0], n1.inputs["Vector"]); nt.links.new(mp.outputs[0], n2.inputs["Vector"])
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.30; ramp.color_ramp.elements[0].color = (0.022, 0.028, 0.012, 1.0)
ramp.color_ramp.elements[1].position = 0.72; ramp.color_ramp.elements[1].color = (0.105, 0.085, 0.042, 1.0)
mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 0.75
nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], mix.inputs[1])
ramp2 = nt.nodes.new("ShaderNodeValToRGB")
ramp2.color_ramp.elements[0].position = 0.35; ramp2.color_ramp.elements[0].color = (0.35, 0.33, 0.28, 1)
ramp2.color_ramp.elements[1].position = 0.70; ramp2.color_ramp.elements[1].color = (0.95, 1.0, 0.85, 1)
nt.links.new(n2.outputs["Fac"], ramp2.inputs["Fac"]); nt.links.new(ramp2.outputs["Color"], mix.inputs[2])
nt.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.95
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55; bump.inputs["Distance"].default_value = 0.05
nt.links.new(n2.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
# reduce waxy SSS on vegetation materials a little (less toy-like translucency)
for nm, s in (("Spruce_Needles", 0.04), ("Birch_Leaf_Green", 0.16), ("Birch_Leaf_Autumn", 0.16), ("Oak_Leaf_Green", 0.10), ("Oak_Leaf_Autumn", 0.10), ("Fern_Green", 0.15), ("Shrub_Green", 0.10), ("Grass_Tuft", 0.14)):
    m = bpy.data.materials.get(nm)
    if m and m.node_tree:
        b = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
        if b: b.inputs["Subsurface Weight"].default_value = s
        # cooler / less neon greens
# sky: lower horizon contrast by extending a far ground ring? keep world; sky is already blue gradient
# Camera adjustments
def setcam(name, loc, target, lens=None):
    co = bpy.data.objects[name]; co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if lens is not None: co.data.lens = lens
setcam("Cam_01_Forest_Overview", (-1.5, -40.0, 7.2), (0.0, 2.0, 4.0), 38)
setcam("Cam_02_Inside_Forest", (8.5, -8.0, 1.65), (-3.0, 4.0, 5.0), 26)
setcam("Cam_03_Canopy_Up", (2.0, -6.0, 1.45), (-3.0, 3.5, 13.0), 18)
setcam("Cam_04_Birch_Detail", (10.5, -5.0, 1.55), (3.5, -1.0, 5.5), 42)
setcam("Cam_05_Autumn_Overview", (-1.5, -40.0, 7.2), (0.0, 2.0, 4.0), 38)

# Hide 'Cam_05' not needed. save a v3 blend (GN untouched, no bake/apply)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED3", OUT)
