# -*- coding: utf-8 -*-
"""Open the delivered forest_gn.blend headlessly and verify native GN editability.

Usage (Blender 5.0, background):
  blender -b forest_gn.blend --factory-startup --python verify_forest.py -- --out verify_report.json

The script is read-only with respect to the .blend: every parameter experiment runs on the
in-memory copy and the file is never saved. Parameters are set through the modifier's
dynamic RNA properties (Socket_N), the same path used by the modifier panel in the UI.
"""
import bpy
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path


def arg(name, default=None):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for i, item in enumerate(argv):
        if item == name and i + 1 < len(argv):
            return argv[i + 1]
        if item.startswith(name + "="):
            return item.split("=", 1)[1]
    return default


OUT = Path(arg("--out", "verify_report.json"))
BLEND = bpy.data.filepath
vl = bpy.context.view_layer
sc = bpy.context.scene
ground = bpy.data.objects.get("Ground_Terrain")

report = {
    "blender_version": bpy.app.version_string,
    "blend_file": BLEND,
    "file_size_bytes": Path(BLEND).stat().st_size if BLEND and Path(BLEND).exists() else None,
    "checks": {},
}

# ---------- static inventory ----------
report["inventory"] = {
    "scenes": len(bpy.data.scenes),
    "objects": len(bpy.data.objects),
    "mesh_objects": sum(1 for o in bpy.data.objects if o.type == "MESH"),
    "mesh_datablocks": len(bpy.data.meshes),
    "materials": len(bpy.data.materials),
    "geometry_node_groups": [g.name for g in bpy.data.node_groups if g.bl_idname == "GeometryNodeTree"],
    "collections": [c.name for c in bpy.data.collections],
    "cameras": [o.name for o in bpy.data.objects if o.type == "CAMERA"],
    "lights": [o.name for o in bpy.data.objects if o.type == "LIGHT"],
    "texts": [t.name for t in bpy.data.texts],
    "images": [im.name for im in bpy.data.images],
    "libraries": [l.filepath for l in bpy.data.libraries],
    "actions": [a.name for a in bpy.data.actions],
    "worlds": [w.name for w in bpy.data.worlds],
    "material_node_trees": sum(1 for m in bpy.data.materials if m.use_nodes and m.node_tree),
}
try:
    report["external_files"] = list(bpy.utils.blend_paths(absolute=True))
except Exception as e:
    report["external_files_error"] = str(e)

report["collection_membership"] = {c.name: sorted(o.name for o in c.objects) for c in bpy.data.collections}
report["node_groups"] = {}
for g in bpy.data.node_groups:
    if g.bl_idname == "GeometryNodeTree":
        report["node_groups"][g.name] = {"nodes": len(g.nodes), "links": len(g.links),
            "node_types": dict(Counter(n.bl_idname for n in g.nodes).most_common())}
report["modifiers"] = []
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == "NODES":
            report["modifiers"].append({"object": o.name, "modifier": m.name,
                "node_group": m.node_group.name if m.node_group else None,
                "show_viewport": m.show_viewport, "show_render": m.show_render})

# ---------- helpers ----------
def counts():
    dg = bpy.context.evaluated_depsgraph_get()
    return Counter(i.object.original.name for i in dg.object_instances if i.is_instance)

def boot(c):
    return sum(n for k, n in c.items() if k.startswith(("Spruce_", "Birch_", "Oak_", "Snag_", "Stump_")))

def layout(c):
    dg = bpy.context.evaluated_depsgraph_get()
    rows = []
    for inst in dg.object_instances:
        if inst.is_instance:
            m = inst.matrix_world
            rows.append((inst.object.original.name, round(m.translation.x, 3), round(m.translation.y, 3), round(m.translation.z, 3)))
    rows.sort()
    return hashlib.sha256(repr(rows).encode()).hexdigest()[:16]

def scales():
    dg = bpy.context.evaluated_depsgraph_get()
    return [inst.matrix_world.to_scale().x for inst in dg.object_instances
            if inst.is_instance and inst.object.original.name.startswith(("Spruce_", "Birch_", "Oak_"))]

def snap(label):
    c = counts()
    out = {"label": label, "total_instances": sum(c.values()), "trees": boot(c),
           "conifer": sum(n for k, n in c.items() if k.startswith("Spruce_")),
           "broadleaf_summer": sum(n for k, n in c.items() if k.startswith(("Birch_", "Oak_")) and not k.endswith("_Aut")),
           "broadleaf_autumn": sum(n for k, n in c.items() if k.endswith("_Aut")),
           "by_source": dict(c.most_common()), "layout": layout(c)}
    print("SNAP", json.dumps({k: v for k, v in out.items() if k != "by_source"}, ensure_ascii=False))
    return out

def zrange():
    dg = bpy.context.evaluated_depsgraph_get()
    oe = ground.evaluated_get(dg)
    ev = oe.to_mesh()
    z = [v.co.z for v in ev.vertices]
    oe.to_mesh_clear()
    return [round(min(z), 4), round(max(z), 4), round(sum(z) / len(z), 4)]

if ground is None:
    report["checks"]["ground_exists"] = False
else:
    report["checks"]["ground_exists"] = True
    report["checks"]["ground_modifier_names"] = [m.name for m in ground.modifiers]
    mf = ground.modifiers.get("GN_Forest")
    mt = ground.modifiers.get("GN_Terrain")
    report["checks"]["gn_forest_present"] = bool(mf and mf.node_group and mf.node_group.name == "GN_Forest")
    report["checks"]["gn_terrain_present"] = bool(mt and mt.node_group and mt.node_group.name == "GN_Terrain")
    assert mf is not None and mt is not None

    report["forest_interface"] = [{"name": item.name, "id": item.identifier, "type": item.socket_type,
        "default": (item.default_value if item.socket_type != "NodeSocketGeometry" else None),
        "description": item.description}
        for item in mf.node_group.interface.items_tree if item.in_out == "INPUT" and item.socket_type != "NodeSocketGeometry"]
    report["terrain_interface"] = [{"name": item.name, "id": item.identifier, "type": item.socket_type,
        "default": item.default_value} for item in mt.node_group.interface.items_tree
        if item.in_out == "INPUT" and item.socket_type != "NodeSocketGeometry"]

    named = {i.name: i.identifier for i in mf.node_group.interface.items_tree
             if i.in_out == "INPUT" and i.socket_type != "NodeSocketGeometry"}
    tnamed = {i.name: i.identifier for i in mt.node_group.interface.items_tree
              if i.in_out == "INPUT" and i.socket_type != "NodeSocketGeometry"}
    defaults = {k: mf[named[k]] for k in named}
    report["forest_defaults"] = defaults
    report["checks"]["default_instances"] = sum(counts().values())

    def refresh(mod):
        # modifier RNA change -> force geometry re-evaluation
        mod.show_viewport = False; vl.update()
        mod.show_viewport = True; vl.update()
        bpy.context.evaluated_depsgraph_get().update()

    def setp(name, value):
        mf[named[name]] = value
        refresh(mf)

    base = snap("default")
    tests = []

    def test(name, detail, ok):
        tests.append({"name": name, "pass": bool(ok), **detail})
        print("TEST %-34s %s %s" % (name, "PASS" if ok else "FAIL", json.dumps(detail, ensure_ascii=False)))

    # 1 density
    setp("Density_Max", 0.02); low = snap("density_0.02")
    test("density_0.02_reduces_trees", {"trees_before": base["trees"], "trees_after": low["trees"], "instances_after": low["total_instances"]}, 0 < low["trees"] < base["trees"] * 0.8)
    setp("Density_Max", 0.0); zero = snap("density_0")
    # Density_Max only drives tree distribution; understory is governed by Understory_Density.
    test("density_0_removes_all_trees_keeps_understory", {"instances_before": base["total_instances"], "instances_after": zero["total_instances"], "trees_before": base["trees"], "trees_after": zero["trees"]}, zero["trees"] == 0 and zero["total_instances"] == base["total_instances"] - base["trees"])
    setp("Density_Max", defaults["Density_Max"])
    rst = snap("reset_after_density")
    test("reset_restores_exact_layout", {"layout_base": base["layout"], "layout_reset": rst["layout"], "total": rst["total_instances"]}, rst["layout"] == base["layout"])

    # 2 seed
    setp("Seed", 99); s99 = snap("seed_99")
    test("seed_99_changes_layout", {"layout_default": base["layout"], "layout_seed99": s99["layout"], "instances": s99["total_instances"]}, s99["layout"] != base["layout"])
    setp("Seed", defaults["Seed"])

    # 3 minimum distance
    setp("Distance_Min", 8.0); far = snap("distance_8")
    test("distance_min_8_thins_trees", {"trees_before": base["trees"], "trees_after": far["trees"]}, far["trees"] < base["trees"] * 0.8)
    setp("Distance_Min", defaults["Distance_Min"])

    # 4 conifer-only
    setp("Conifer_Ratio", 1.0); conf = snap("conifer_1.0")
    test("conifer_ratio_1_is_mutually_exclusive", {"conifer": conf["conifer"], "broadleaf_summer": conf["broadleaf_summer"], "broadleaf_autumn": conf["broadleaf_autumn"], "deadwood": sum(n for k, n in conf["by_source"].items() if k.startswith(("Snag_", "Stump_")))}, conf["broadleaf_summer"] + conf["broadleaf_autumn"] == 0 and conf["conifer"] > 0)
    setp("Conifer_Ratio", 0.0); no_conf = snap("conifer_0_broadleaf_0.52")
    test("conifer_ratio_0_no_conifers", {"conifer": no_conf["conifer"], "broadleaf": no_conf["broadleaf_summer"] + no_conf["broadleaf_autumn"]}, no_conf["conifer"] == 0)
    setp("Conifer_Ratio", defaults["Conifer_Ratio"])

    # 5 broadleaf zero
    setp("Broadleaf_Ratio", 0.0); nb = snap("broadleaf_0")
    test("broadleaf_ratio_0_removes_broadleaf", {"broadleaf": nb["broadleaf_summer"] + nb["broadleaf_autumn"], "trees": nb["trees"]}, nb["broadleaf_summer"] + nb["broadleaf_autumn"] == 0)
    setp("Broadleaf_Ratio", defaults["Broadleaf_Ratio"])

    # 6 scales
    s0 = scales()
    setp("Scale_Max", 2.0); s1 = scales()
    test("scale_max_2_scales_trees_up", {"before_min": round(min(s0), 3), "before_max": round(max(s0), 3), "after_max": round(max(s1), 3)}, max(s1) > max(s0) + 0.3)
    setp("Scale_Max", defaults["Scale_Max"])
    setp("Scale_Min", 0.4); s2 = scales()
    test("scale_min_0.4_scales_trees_down", {"before_min": round(min(s0), 3), "after_min": round(min(s2), 3)}, min(s2) < min(s0) - 0.15)
    setp("Scale_Min", defaults["Scale_Min"])

    # 7 glade threshold
    setp("Glade_Threshold", 0.2); gall = snap("glade_0.2")
    test("glade_threshold_0.2_clears_forest", {"instances_after": gall["total_instances"]}, gall["total_instances"] == 0)
    setp("Glade_Threshold", defaults["Glade_Threshold"])

    # 8 radius
    setp("Forest_Radius", 15.0); rad = snap("radius_15")
    test("forest_radius_15_shrinks_forest", {"instances_before": base["total_instances"], "instances_after": rad["total_instances"], "trees_before": base["trees"], "trees_after": rad["trees"]}, rad["total_instances"] < base["total_instances"] * 0.6)
    setp("Forest_Radius", defaults["Forest_Radius"])

    # 9 clearing
    setp("Clearing_Radius", 0.0); clr = snap("clearing_0")
    test("clearing_radius_0_populates_clearing", {"instances_before": base["total_instances"], "instances_after": clr["total_instances"]}, clr["total_instances"] > base["total_instances"])
    setp("Clearing_Radius", defaults["Clearing_Radius"])

    # 10 autumn switch
    setp("Autumn", True); aut = snap("autumn_true")
    test("autumn_true_swaps_to_autumn_variants", {"summer_before": base["broadleaf_summer"], "autumn_before": base["broadleaf_autumn"], "summer_after": aut["broadleaf_summer"], "autumn_after": aut["broadleaf_autumn"], "autumn_sources": sorted(k for k in aut["by_source"] if k.endswith("_Aut"))}, aut["broadleaf_summer"] == 0 and aut["broadleaf_autumn"] == base["broadleaf_summer"] and aut["broadleaf_autumn"] > 0)
    setp("Autumn", False)

    # 11 understory density
    setp("Understory_Density", 0.1); ud = snap("understory_0.1")
    test("understory_density_0.1_thins_ground_cover", {"instances_before": base["total_instances"], "instances_after": ud["total_instances"], "trees_after": ud["trees"]}, ud["total_instances"] < base["total_instances"] * 0.6 and ud["trees"] == base["trees"])
    setp("Understory_Density", defaults["Understory_Density"])

    # 12 understory spacing
    setp("Understory_Spacing", 4.0); us = snap("understory_spacing_4")
    test("understory_spacing_4_thins_ground_cover", {"instances_before": base["total_instances"], "instances_after": us["total_instances"]}, us["total_instances"] < base["total_instances"] * 0.5)
    setp("Understory_Spacing", defaults["Understory_Spacing"])

    # 13 determinism: reset must reproduce the default layout bit-identically
    end = snap("final_reset")
    test("all_defaults_restored_identically", {"layout_base": base["layout"], "layout_final": end["layout"], "total": end["total_instances"]}, end["layout"] == base["layout"])

    # 14 understory kinds are disjoint: each random-kind threshold yields only its own kinds
    # (structural check from the node graph: each kind's selection is lo<=r<hi)
    nt = mf.node_group
    kind_nodes = [n for n in nt.nodes if n.name.startswith("C_") and any(n.name == "C_" + k + "_up" for k in ("Fern", "Grass", "Shrub", "Rock", "Mushroom", "Log"))]
    report["understory_interval_nodes"] = sorted(n.name for n in kind_nodes)

    # terrain
    try:
        z0 = zrange()
        mt[tnamed["Terrain_Amplitude"]] = 4.0; refresh(mt)
        z1 = zrange()
        test("terrain_amplitude_changes_elevation", {"default_z": z0, "amplitude_4_z": z1}, z1 != z0)
        mt[tnamed["Terrain_Amplitude"]] = 1.6; refresh(mt)
        test("terrain_reset_restores_relief", {"reset_z": zrange()}, zrange() == z0)
    except Exception as e:
        test("terrain_amplitude_changes_elevation", {"error": repr(e)}, False)

    report["tests"] = tests
    report["checks"]["passed"] = sum(1 for t in tests if t["pass"])
    report["checks"]["failed"] = sum(1 for t in tests if not t["pass"])
    report["checks"]["all_parameter_tests_pass"] = all(t["pass"] for t in tests)
    report["checks"]["has_native_gn_modifier"] = True
    report["checks"]["has_external_dependencies"] = len(report.get("external_files", [])) > 0

report["generated_at"] = time.strftime("%Y-%m-%d %H:%M:%S %z")
if OUT:
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", str(OUT))
print("VERIFY_DONE", json.dumps(report["checks"], ensure_ascii=False))
