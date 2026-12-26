# -*- coding: utf-8 -*-
"""23844 GT: 参数化 Geometry Nodes 森林 (v4 — 修正随机/种类/季节/林下分层 + 视觉打磨)。

在 VM 上运行：
  /opt/blender-5.0.0-linux-x64/blender -b --factory-startup --python build_forest.py -- --out=/home/ops/gt23844/forest_gn_v2.blend
随后用同目录 scripts/_collapse_edges.py（v3：扩大地面网格、程序化土壤着色、降低叶片蜡感）
与 scripts/_polish_forest.py（v4：世界着色器地平线雾化、土壤大尺度斑驳、恢复镜头、更新 README）
依次生成交付用的 forest_gn.blend。两步都只改场景数据/节点参数，不 Apply、不烘焙任何 Geometry Nodes 修改器。
"""
import bpy, bmesh, math, random, sys, time, hashlib
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = next((a.split("=", 1)[1] for a in argv if a.startswith("--out=")), "/home/ops/gt23844/forest_gn.blend")
T0 = time.time(); print("BUILD START", OUT)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.name = "Forest_Scene"
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0

# ================================================================ materials
def proc_mat(name, c1, c2, rough=0.6, scale=8.0, bump=0.0, sss=0.0, detail=5.0, ramp_pos=(0.34, 0.68)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if sss: bsdf.inputs["Subsurface Weight"].default_value = sss
    tex = nt.nodes.new("ShaderNodeTexNoise"); tex.location = (-620, 200)
    tex.inputs["Scale"].default_value = scale; tex.inputs["Detail"].default_value = detail; tex.inputs["Roughness"].default_value = 0.62
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-380, 220)
    ramp.color_ramp.elements[0].position = ramp_pos[0]; ramp.color_ramp.elements[0].color = (*c1, 1.0)
    ramp.color_ramp.elements[1].position = ramp_pos[1]; ramp.color_ramp.elements[1].color = (*c2, 1.0)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if bump:
        bn = nt.nodes.new("ShaderNodeBump"); bn.location = (-200, -160)
        bn.inputs["Strength"].default_value = bump; bn.inputs["Distance"].default_value = 0.08
        nt.links.new(tex.outputs["Fac"], bn.inputs["Height"]); nt.links.new(bn.outputs["Normal"], bsdf.inputs["Normal"])
    return m

M = {}
M["soil"] = proc_mat("Ground_ForestFloor", (0.075,0.055,0.03), (0.19,0.155,0.07), rough=0.93, scale=0.35, bump=0.35)
M["spruce_bark"] = proc_mat("Spruce_Bark", (0.07,0.045,0.028), (0.21,0.14,0.085), rough=0.9, scale=22.0, bump=0.45)
M["birch_bark"] = proc_mat("Birch_Bark", (0.42,0.39,0.34), (0.82,0.79,0.71), rough=0.72, scale=14.0, bump=0.2)
M["oak_bark"] = proc_mat("Oak_Bark", (0.07,0.05,0.03), (0.24,0.17,0.105), rough=0.88, scale=18.0, bump=0.45)
M["needles_g"] = proc_mat("Spruce_Needles", (0.012,0.07,0.03), (0.11,0.26,0.095), rough=0.62, scale=10.0, bump=0.1, sss=0.08)
M["birch_leaf"] = proc_mat("Birch_Leaf_Green", (0.08,0.25,0.035), (0.33,0.52,0.12), rough=0.5, sss=0.32, scale=3.0)
M["birch_aut"] = proc_mat("Birch_Leaf_Autumn", (0.62,0.36,0.02), (0.94,0.72,0.09), rough=0.55, sss=0.3, scale=3.0)
M["oak_leaf"] = proc_mat("Oak_Leaf_Green", (0.03,0.14,0.025), (0.17,0.34,0.075), rough=0.52, sss=0.2, scale=3.5)
M["oak_aut"] = proc_mat("Oak_Leaf_Autumn", (0.40,0.14,0.02), (0.84,0.40,0.06), rough=0.55, sss=0.25, scale=3.5)
M["dead_bark"] = proc_mat("DeadWood_Snag", (0.17,0.15,0.125), (0.48,0.42,0.34), rough=0.9, scale=16.0, bump=0.4)
M["fern"] = proc_mat("Fern_Green", (0.035,0.16,0.03), (0.24,0.46,0.10), rough=0.6, sss=0.35, scale=5.0)
M["bush"] = proc_mat("Shrub_Green", (0.035,0.115,0.025), (0.20,0.33,0.085), rough=0.6, sss=0.2, scale=2.0)
M["grass"] = proc_mat("Grass_Tuft", (0.10,0.22,0.04), (0.44,0.55,0.15), rough=0.7, sss=0.25, scale=4.0)
M["rock"] = proc_mat("Mossy_Rock", (0.14,0.145,0.14), (0.50,0.49,0.44), rough=0.82, scale=5.0, bump=0.4)
M["mush_cap"] = proc_mat("Mushroom_Cap", (0.45,0.07,0.02), (0.86,0.32,0.10), rough=0.45, sss=0.2, scale=8.0)
M["mush_stem"] = proc_mat("Mushroom_Stem", (0.62,0.55,0.42), (0.93,0.90,0.80), rough=0.65, scale=8.0)
M["mush_spot"] = proc_mat("FlyAgaric_Spot", (0.9,0.88,0.8), (1.0,0.97,0.9), rough=0.5, scale=30.0)
M["log"] = proc_mat("Fallen_Log_Bark", (0.09,0.06,0.035), (0.28,0.20,0.12), rough=0.9, scale=12.0, bump=0.5)
M["log_end"] = proc_mat("Fallen_Log_Rings", (0.38,0.26,0.15), (0.68,0.52,0.33), rough=0.8, scale=9.0)

# ================================================================ mesh helpers
def obj_from_mesh(name, verts, faces, fmats, mats):
    me = bpy.data.meshes.new(name + "_mesh"); me.from_pydata(verts, [], faces); me.update()
    for m in mats: me.materials.append(m)
    if fmats:
        for p, mi in zip(me.polygons, fmats): p.material_index = mi
    ob = bpy.data.objects.new(name, me); return ob

def add_cone(verts, faces, fmats, p0, direction, length, radius, sides, mi):
    d = Vector(direction).normalized()
    up = Vector((0,0,1)) if abs(d.z) < 0.95 else Vector((1,0,0))
    u = d.cross(up).normalized(); v = d.cross(u).normalized()
    base = len(verts); p0 = Vector(p0); tip = p0 + d * length
    for i in range(sides):
        a = 2*math.pi*i/sides
        verts.append(tuple(p0 + u*(radius*math.cos(a)) + v*(radius*math.sin(a))))
    verts.append(tuple(tip))
    for i in range(sides): faces.append((base+i, base+(i+1)%sides, base+sides)); fmats.append(mi)

def add_tube(verts, faces, fmats, pts, sides, mi):
    base = len(verts)
    for j, (c, r) in enumerate(pts):
        c = Vector(c)
        d = (Vector(pts[min(j+1,len(pts)-1)][0]) - c) if j < len(pts)-1 else (c - Vector(pts[j-1][0]))
        d = d.normalized() if d.length > 1e-8 else Vector((0,0,1))
        up = Vector((0,0,1)) if abs(d.z)<0.95 else Vector((1,0,0))
        u = d.cross(up).normalized(); v = d.cross(u).normalized()
        for i in range(sides):
            a = 2*math.pi*i/sides
            verts.append(tuple(c + u*(r*math.cos(a)) + v*(r*math.sin(a))))
    for j in range(len(pts)-1):
        for i in range(sides):
            a=base+j*sides+i; b=base+j*sides+(i+1)%sides; c2=base+(j+1)*sides+(i+1)%sides; d2=base+(j+1)*sides+i
            faces.append((a,b,c2,d2)); fmats.append(mi)

def add_quad(verts, faces, fmats, pts, mi):
    base = len(verts); verts.extend(tuple(p) for p in pts); faces.append((base,base+1,base+2,base+3)); fmats.append(mi)

def add_leaf(verts, faces, fmats, center, normal_hint, size, mi, rnd, width_ratio=0.55, droop=0.25):
    c = Vector(center); n = Vector(normal_hint).normalized()
    u = n.cross(Vector((0,0,1)))
    if u.length < 0.2: u = Vector((1,0,0))
    u.normalize(); v = n.cross(u).normalized()
    ang = rnd.uniform(0, math.tau); u2 = (u*math.cos(ang)+v*math.sin(ang)).normalized(); v2 = n.cross(u2).normalized()
    L = size; W = size*width_ratio
    a = c+u2*(L*0.5); b = c+v2*(W*0.5)-n*(L*droop*0.35); d = c-v2*(W*0.5)-n*(L*droop*0.35); e = c-u2*(L*0.5)
    add_quad(verts,faces,fmats,[a,b,e,d],mi)

# ================================================================ tree generators
def make_spruce(name, H, tiers, seed):
    rnd = random.Random(seed); verts=[]; faces=[]; fmats=[]
    lean = rnd.uniform(-0.04,0.04)
    pts = [(Vector((lean*H*t, -lean*0.4*H*t, H*t)), 0.03+0.16*(1-t)**0.9) for t in [i/12 for i in range(13)]]
    add_tube(verts,faces,fmats,pts,8,0)
    for k in range(tiers):
        t = k/max(1,tiers-1); z0 = H*(0.10+0.86*t)+rnd.uniform(-0.08,0.08)
        taper = (1-t)**0.85; L = H*0.30*taper+0.30; nb = 6 if k%2==0 else 5; a0 = rnd.random()*math.tau
        for b in range(nb):
            ang = a0+b*math.tau/nb+rnd.uniform(-0.22,0.22); dx,dy = math.cos(ang),math.sin(ang)
            droop = -L*rnd.uniform(0.28,0.45)
            bp = [(Vector((dx*L*(0.08+0.92*s)+lean*z0, dy*L*(0.08+0.92*s), z0+droop*(s**1.35)+0.12*L*s**3+rnd.uniform(-0.03,0.03))), 0.045*(1-s)+0.012) for s in [q/4 for q in range(5)]]
            add_tube(verts,faces,fmats,bp,4,0)
            for n in range(int(10+L*5)):
                s = rnd.uniform(0.18,1.03); rad = L*(0.08+0.92*s)
                px = dx*rad+rnd.uniform(-0.22,0.22); py = dy*rad+rnd.uniform(-0.22,0.22)
                pz = z0+droop*(s**1.35)+rnd.uniform(-0.18,0.10)
                sa = rnd.uniform(0,math.tau); outv = Vector((math.cos(sa)*0.8+dx*0.4, math.sin(sa)*0.8+dy*0.4, rnd.uniform(-0.55,0.1))).normalized()
                add_cone(verts,faces,fmats,(px,py,pz),outv,rnd.uniform(0.28,0.62)*(0.7+0.4*taper),rnd.uniform(0.05,0.095),4,1)
            add_cone(verts,faces,fmats,bp[-1][0],(dx,dy,0.15),L*0.22,0.05,4,1)
    add_cone(verts,faces,fmats,pts[-1][0],(0,0,1),H*0.07,0.05,5,1)
    return obj_from_mesh(name,verts,faces,fmats,[M["spruce_bark"],M["needles_g"]])

def make_broadleaf(name, H, seed, leaf_mat, bark_mat, oak=False):
    rnd = random.Random(seed); verts=[]; faces=[]; fmats=[]
    r_trunk = 0.22 if oak else 0.12; lx,ly = rnd.uniform(-0.5,0.5),rnd.uniform(-0.5,0.5); nT=10
    pts = [(Vector((lx*t*t, ly*t*t, H*t*(0.72 if oak else 0.80))), r_trunk*(1-0.72*t)+0.02) for t in [i/(nT-1) for i in range(nT)]]
    add_tube(verts,faces,fmats,pts,9 if oak else 8,0)
    nb = rnd.randint(6,8) if oak else rnd.randint(6,9); a0 = rnd.random()*math.tau; lc=0
    for b in range(nb):
        t0 = rnd.uniform(0.38 if oak else 0.42, 0.93); idx = min(nT-2,int(t0*(nT-1)))
        origin = pts[idx][0]+(pts[idx+1][0]-pts[idx][0])*(t0*(nT-1)-idx)
        ang = a0+b*2.4+rnd.uniform(-0.3,0.3); spread = rnd.uniform(0.55,0.9) if oak else rnd.uniform(0.28,0.5)
        L = H*spread*(1.0-0.35*t0); dirv = Vector((math.cos(ang),math.sin(ang),rnd.uniform(0.22,0.55))).normalized()
        bp = [(origin+dirv*(L*s)+Vector((0,0,rnd.uniform(-0.12,0.12)*(1-s)))+Vector((rnd.uniform(-0.08,0.08),rnd.uniform(-0.08,0.08),0))*s, (0.075 if oak else 0.045)*(1-0.8*s)+0.012) for s in [q/5 for q in range(6)]]
        add_tube(verts,faces,fmats,bp,6,0)
        for q in range(2,6):
            c = bp[q][0]
            for sb in range(rnd.randint(1,2)):
                sa = rnd.uniform(0,math.tau); sd = Vector((math.cos(sa),math.sin(sa),rnd.uniform(-0.15,0.55))).normalized()
                sl = rnd.uniform(0.5,1.1)*(0.6+0.5*(q/5))
                sp = [(c+sd*(sl*s/4)+Vector((0,0,rnd.uniform(-0.06,0.06))), 0.022*(1-0.75*s/4)+0.007) for s in range(5)]
                add_tube(verts,faces,fmats,sp,4,0)
                for li in range(rnd.randint(60,95) if not oak else rnd.randint(70,110)):
                    s = rnd.uniform(0.15,1.05); base_p = c+sd*(sl*s)
                    off = Vector((rnd.gauss(0,0.26),rnd.gauss(0,0.26),rnd.gauss(0,0.18)))
                    hint = Vector((rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-0.6,0.9))).normalized()
                    add_leaf(verts,faces,fmats,base_p+off,hint,rnd.uniform(0.22,0.40) if oak else rnd.uniform(0.15,0.28),1,rnd,droop=0.3); lc+=1
        for li in range(rnd.randint(22,36)):
            s = rnd.uniform(0.4,1.05); base_p = origin+dirv*(L*s)
            off = Vector((rnd.gauss(0,0.3),rnd.gauss(0,0.3),rnd.gauss(0,0.2)))
            hint = Vector((rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-0.5,0.6))).normalized()
            add_leaf(verts,faces,fmats,base_p+off,hint,rnd.uniform(0.2,0.36) if oak else rnd.uniform(0.15,0.28),1,rnd,droop=0.3); lc+=1
    for li in range(150 if not oak else 200):
        off = Vector((rnd.gauss(0,0.8),rnd.gauss(0,0.8),rnd.gauss(0,0.45)))
        add_leaf(verts,faces,fmats,Vector((lx,ly,H*(0.74 if oak else 0.80)))+off,Vector((rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(-0.5,1))).normalized(),rnd.uniform(0.2,0.36) if oak else rnd.uniform(0.15,0.28),1,rnd,droop=0.3); lc+=1
    print("  tree",name,"H",H,"verts",len(verts),"faces",len(faces),"leaves",lc)
    return obj_from_mesh(name,verts,faces,fmats,[bark_mat,leaf_mat])

def make_snag(name, H, seed):
    rnd = random.Random(seed); verts=[]; faces=[]; fmats=[]
    pts = [(Vector((rnd.uniform(-0.1,0.1)*t, rnd.uniform(-0.1,0.1)*t, H*t)), (0.18 if t<0.75 else 0.18*(1-(t-0.75)/0.25*0.92))+0.012) for t in [i/10 for i in range(11)]]
    add_tube(verts,faces,fmats,pts,8,0)
    for i in range(5):
        a = rnd.uniform(0,math.tau); add_cone(verts,faces,fmats,pts[-1][0],(math.cos(a)*0.4,math.sin(a)*0.4,1),rnd.uniform(0.35,0.9),0.06,4,0)
    for b in range(rnd.randint(4,6)):
        zi = rnd.choice([4,5,6,7,8]); origin = pts[zi][0]; ang = rnd.uniform(0,math.tau); L = rnd.uniform(1.0,2.6)*(1.1-zi/11)
        d = Vector((math.cos(ang),math.sin(ang),rnd.uniform(0.15,0.6))).normalized()
        bp = [(origin+d*(L*s)+Vector((0,0,rnd.uniform(-0.05,0.1)*s)), 0.07*(1-s)+0.011) for s in [q/4 for q in range(5)]]
        add_tube(verts,faces,fmats,bp,5,0)
    return obj_from_mesh(name,verts,faces,fmats,[M["dead_bark"]])

def make_stump(name, height, radius, seed):
    rnd = random.Random(seed); verts=[]; faces=[]; fmats=[]
    pts = [(Vector((rnd.uniform(-0.04,0.04)*t, rnd.uniform(-0.04,0.04)*t, height*t)), radius*(1-0.12*t)+0.02) for t in [i/5 for i in range(6)]]
    add_tube(verts,faces,fmats,pts,10,0)
    for i in range(6):
        a = i/6*math.tau+rnd.uniform(-0.2,0.2)
        add_cone(verts,faces,fmats,Vector((math.cos(a)*radius*0.7, math.sin(a)*radius*0.7, 0.16)),(math.cos(a),math.sin(a),-0.08),rnd.uniform(0.45,0.8),radius*0.3,5,0)
    return obj_from_mesh(name,verts,faces,fmats,[M["log"]])

def make_fern(name, seed):
    rnd = random.Random(seed); verts=[]; faces=[]; fmats=[]
    for f in range(rnd.randint(7,9)):
        ang = f/9*math.tau+rnd.uniform(-0.25,0.25); L = rnd.uniform(0.7,1.1); rise = rnd.uniform(0.35,0.7); droop = rnd.uniform(0.15,0.32)
        prev = None; segs = 8
        for s in range(segs+1):
            t = s/segs; r = L*t; x = math.cos(ang)*r; y = math.sin(ang)*r; z = 0.06+rise*math.sin(t*math.pi*0.62)-droop*t*t*1.5+0.05
            w = 0.075*math.sin(min(1.0,t*1.15)*math.pi)+0.012; px,py = -math.sin(ang),math.cos(ang)
            a = (x-px*w, y-py*w, z); b = (x+px*w, y+py*w, z)
            if prev is not None: add_quad(verts,faces,fmats,[prev[0],prev[1],b,a],0)
            prev = (a,b)
    return obj_from_mesh(name,verts,faces,fmats,[M["fern"]])

def ico_vf(subdiv, radius, rnd, noise=0.0, squash=(1,1,1)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    verts=[]; faces=[]
    for v in bm.verts:
        k = 1.0+(rnd.uniform(-noise,noise) if noise else 0.0)
        verts.append((v.co.x*k*squash[0], v.co.y*k*squash[1], v.co.z*k*squash[2]))
    for f in bm.faces: faces.append(tuple(v.index for v in f.verts))
    bm.free(); return verts, faces

def make_bush(name, seed):
    rnd = random.Random(seed); verts=[]; faces=[]; fmats=[]
    for i in range(rnd.randint(5,8)):
        ang = rnd.uniform(0,math.tau); rr = rnd.uniform(0.12,0.48)
        c = Vector((math.cos(ang)*rr, math.sin(ang)*rr, rnd.uniform(0.22,0.55)))
        v,f = ico_vf(2, rnd.uniform(0.25,0.42), rnd, noise=0.22, squash=(1,1,rnd.uniform(0.75,1.05)))
        base = len(verts); verts.extend([(x+c.x,y+c.y,z+c.z) for x,y,z in v]); faces.extend(tuple(base+j for j in ff) for ff in f); fmats.extend([0]*len(f))
    return obj_from_mesh(name,verts,faces,fmats,[M["bush"]])

def make_rock(name, seed):
    rnd = random.Random(seed); verts,faces = ico_vf(2, 0.5, rnd, noise=0.24, squash=(1.2,0.9,0.62))
    return obj_from_mesh(name,verts,faces,[0]*len(faces),[M["rock"]])

def make_mushroom(name, seed):
    rnd = random.Random(seed); verts=[]; faces=[]; fmats=[]
    pts = [(Vector((0,0,0.01*i)), 0.035+0.015*(i/4)) for i in range(5)]
    add_tube(verts,faces,fmats,pts,8,0)
    v,f = ico_vf(2, 0.13, rnd, noise=0.05, squash=(1.15,1.15,0.55))
    base = len(verts); verts.extend([(x,y,z+0.22) for x,y,z in v]); faces.extend(tuple(base+j for j in ff) for ff in f); fmats.extend([1]*len(f))
    for i in range(14):
        ang = rnd.uniform(0,math.tau); rr = rnd.uniform(0.03,0.12); z = 0.22+math.sqrt(max(0.0,0.13**2-rr**2))*0.55+0.003
        add_cone(verts,faces,fmats,(math.cos(ang)*rr,math.sin(ang)*rr,z-0.004),(0,0,1),0.006,0.018,5,2)
    return obj_from_mesh(name,verts,faces,fmats,[M["mush_stem"],M["mush_cap"],M["mush_spot"]])

def make_log(name, length, radius, seed):
    rnd = random.Random(seed); verts=[]; faces=[]; fmats=[]; n=9
    pts = [(Vector((length*(t-0.5), rnd.uniform(-0.05,0.05)*math.sin(t*3), radius+0.03+0.02*math.sin(t*5))), radius*(0.75+0.3*math.sin(t*math.pi)**0.5)) for t in [i/(n-1) for i in range(n)]]
    add_tube(verts,faces,fmats,pts,12,0)
    for j,sgn in ((0,-1),(n-1,1)):
        c,r = pts[j]; base = len(verts)
        for i in range(12):
            a = 2*math.pi*i/12; verts.append((c.x+r*math.cos(a), c.y+r*math.sin(a), c.z))
        faces.append(tuple(base+i for i in (range(12) if sgn>0 else reversed(range(12))))); fmats.append(1)
    for i in range(4):
        t = rnd.uniform(0.15,0.85); c = pts[int(round(t*(n-1)))][0]; a = rnd.uniform(0,math.tau)
        d = Vector((rnd.uniform(-0.3,0.3), math.cos(a), math.sin(a)*0.7+0.4)).normalized()
        add_cone(verts,faces,fmats,c+Vector((0,d.y*0.15,d.z*0.15)),d,rnd.uniform(0.25,0.6),rnd.uniform(0.04,0.075),5,0)
    return obj_from_mesh(name,verts,faces,fmats,[M["log"],M["log_end"]])

def make_grass(name, seed):
    rnd = random.Random(seed); verts=[]; faces=[]; fmats=[]
    for i in range(rnd.randint(10,16)):
        ang = rnd.uniform(0,math.tau); rr = rnd.uniform(0.0,0.26); bx,by = math.cos(ang)*rr,math.sin(ang)*rr
        h = rnd.uniform(0.22,0.52); bend = rnd.uniform(-0.25,0.25); w = rnd.uniform(0.016,0.03); pa = rnd.uniform(0,math.pi)
        px,py = math.cos(pa)*w,math.sin(pa)*w; prev = None
        for s in range(4):
            t = s/3; x = bx+bend*t*t*0.5; y = by+bend*0.3*t*t; z = h*t; ww = 1-0.82*t
            a = (x-px*ww, y-py*ww, z); b = (x+px*ww, y+py*ww, z)
            if prev is not None: add_quad(verts,faces,fmats,[prev[0],prev[1],b,a],0)
            prev = (a,b)
    return obj_from_mesh(name,verts,faces,fmats,[M["grass"]])

# ================================================================ build assets
print("assets: trees ...", flush=True)
# source collection (not linked to scene — only referenced by GN)
ASSETS = bpy.data.collections.new("FOREST_ASSETS_SourceMeshes")

def mk_col(name):
    c = bpy.data.collections.new(name); ASSETS.children.link(c); return c

C_spruce = mk_col("INST_Spruce"); C_birch = mk_col("INST_Birch_Summer"); C_birchA = mk_col("INST_Birch_Autumn")
C_oak = mk_col("INST_Oak_Summer"); C_oakA = mk_col("INST_Oak_Autumn"); C_dead = mk_col("INST_DeadSnags")
C_fern = mk_col("INST_Fern"); C_bush = mk_col("INST_Shrub"); C_rock = mk_col("INST_Rock")
C_mush = mk_col("INST_Mushroom"); C_log = mk_col("INST_Log"); C_grass = mk_col("INST_Grass")

for nm, fn, args, col in [
    ("Spruce_A", make_spruce, (10.5,12,101), C_spruce), ("Spruce_B", make_spruce, (8.2,10,102), C_spruce),
    ("Spruce_C", make_spruce, (12.6,14,103), C_spruce), ("Spruce_D", make_spruce, (6.4,8,104), C_spruce),
    # (v2 fix) explicit collection routing — the v1 one-liner routed every broadleaf into INST_Spruce.
    ("Birch_A", lambda n,s: make_broadleaf(n,11.0,s,M["birch_leaf"],M["birch_bark"]), (201,), C_birch),
    ("Birch_B", lambda n,s: make_broadleaf(n,12.8,s,M["birch_leaf"],M["birch_bark"]), (202,), C_birch),
    ("Birch_A_Aut", lambda n,s: make_broadleaf(n,11.0,s,M["birch_aut"],M["birch_bark"]), (201,), C_birchA),
    ("Birch_B_Aut", lambda n,s: make_broadleaf(n,12.8,s,M["birch_aut"],M["birch_bark"]), (202,), C_birchA),
    ("Oak_A", lambda n,s: make_broadleaf(n,10.0,s,M["oak_leaf"],M["oak_bark"],oak=True), (301,), C_oak),
    ("Oak_B", lambda n,s: make_broadleaf(n,11.5,s,M["oak_leaf"],M["oak_bark"],oak=True), (302,), C_oak),
    ("Oak_A_Aut", lambda n,s: make_broadleaf(n,10.0,s,M["oak_aut"],M["oak_bark"],oak=True), (301,), C_oakA),
    ("Oak_B_Aut", lambda n,s: make_broadleaf(n,11.5,s,M["oak_aut"],M["oak_bark"],oak=True), (302,), C_oakA),
]:
    ob = fn(nm, *args); col.objects.link(ob)

for nm, fn, args, col in [
    ("Snag_A", make_snag, (6.5,401), C_dead), ("Snag_B", make_snag, (4.2,402), C_dead),
    ("Stump_A", make_stump, (0.55,0.42,403), C_dead), ("Stump_B", make_stump, (0.85,0.30,404), C_dead),
    ("Fern_A", make_fern, (501,), C_fern), ("Fern_B", make_fern, (502,), C_fern),
    ("Shrub_A", make_bush, (601,), C_bush), ("Shrub_B", make_bush, (602,), C_bush), ("Shrub_C", make_bush, (603,), C_bush),
    ("Rock_A", make_rock, (701,), C_rock), ("Rock_B", make_rock, (702,), C_rock), ("Rock_C", make_rock, (703,), C_rock),
    ("Mushroom_A", make_mushroom, (801,), C_mush), ("Mushroom_B", make_mushroom, (802,), C_mush),
    ("Log_A", make_log, (3.2,0.26,901), C_log), ("Log_B", make_log, (2.1,0.19,902), C_log),
    ("Grass_A", make_grass, (951,), C_grass), ("Grass_B", make_grass, (952,), C_grass), ("Grass_C", make_grass, (953,), C_grass),
]:
    print("  asset", nm, flush=True); col.objects.link(fn(nm, *args))

# ================================================================ ground
me = bpy.data.meshes.new("Ground_Terrain_mesh")
N = 110; size = 44.0; verts=[]; faces=[]
for j in range(N+1):
    for i in range(N+1): verts.append((-size+2*size*i/N, -size+2*size*j/N, 0.0))
for j in range(N):
    for i in range(N):
        a = j*(N+1)+i; faces.append((a,a+1,a+N+2,a+N+1))
me.from_pydata(verts,[],faces); me.update(); me.materials.append(M["soil"])
ground = bpy.data.objects.new("Ground_Terrain", me); sc.collection.objects.link(ground)

# ================================================================ GN helpers
def new_gn(name): return bpy.data.node_groups.new(name, "GeometryNodeTree")
def in_sock(g, name, typ, default=None, mn=None, mx=None, desc=""):
    s = g.interface.new_socket(name=name, in_out="INPUT", socket_type=typ)
    if default is not None: s.default_value = default
    if mn is not None: s.min_value = mn
    if mx is not None: s.max_value = mx
    if desc: s.description = desc
def out_sock(g, name, typ):
    g.interface.new_socket(name=name, in_out="OUTPUT", socket_type=typ)
def NN(nt, bl_idname, x, y, label=None, **attrs):
    n = nt.nodes.new(bl_idname); n.location = (x, y)
    if label: n.label = label; n.name = label
    for k, v in attrs.items(): setattr(n, k, v)
    return n
def LL(nt, a, b):
    if hasattr(a, "is_output") or hasattr(a, "node"): nt.links.new(a, b)
    else: raise TypeError("LL: 'a' must be a socket, got %r" % (a,))

# ================================================================ GN_Terrain
gT = new_gn("GN_Terrain")
in_sock(gT, "Geometry", "NodeSocketGeometry")
in_sock(gT, "Terrain_Amplitude", "NodeSocketFloat", 1.6, 0.0, 8.0)
in_sock(gT, "Terrain_Scale", "NodeSocketFloat", 0.055, 0.005, 0.5)
out_sock(gT, "Geometry", "NodeSocketGeometry")
nt = gT
gi = NN(nt, "NodeGroupInput", -900, 0); go = NN(nt, "NodeGroupOutput", 500, 0)
pos = NN(nt, "GeometryNodeInputPosition", -900, -200)
sep = NN(nt, "ShaderNodeSeparateXYZ", -700, -200); LL(nt, pos.outputs[0], sep.inputs[0])
noi = NN(nt, "ShaderNodeTexNoise", -500, -400, "Terrain_Noise"); noi.inputs["Detail"].default_value = 3.0
LL(nt, pos.outputs[0], noi.inputs["Vector"]); LL(nt, gi.outputs[2], noi.inputs["Scale"])
sub = NN(nt, "ShaderNodeMath", -300, -400, None, **{"operation":"SUBTRACT"}); LL(nt, noi.outputs["Fac"], sub.inputs[0]); sub.inputs[1].default_value = 0.5
mul = NN(nt, "ShaderNodeMath", -140, -400, None, **{"operation":"MULTIPLY"}); LL(nt, sub.outputs[0], mul.inputs[0]); LL(nt, gi.outputs[1], mul.inputs[1])
add = NN(nt, "ShaderNodeMath", 20, -300, None, **{"operation":"ADD"}); LL(nt, sep.outputs[2], add.inputs[0]); LL(nt, mul.outputs[0], add.inputs[1])
comb = NN(nt, "ShaderNodeCombineXYZ", 180, -200); LL(nt, sep.outputs[0], comb.inputs[0]); LL(nt, sep.outputs[1], comb.inputs[1]); LL(nt, add.outputs[0], comb.inputs[2])
setp = NN(nt, "GeometryNodeSetPosition", 330, 0); LL(nt, gi.outputs[0], setp.inputs["Geometry"]); LL(nt, comb.outputs[0], setp.inputs["Position"]); LL(nt, setp.outputs[0], go.inputs[0])
ground.modifiers.new("GN_Terrain", "NODES").node_group = gT

# ================================================================ GN_Forest
gF = new_gn("GN_Forest")
in_sock(gF, "Geometry", "NodeSocketGeometry")
in_sock(gF, "Seed", "NodeSocketInt", 23, 0, 99999, "随机种子")
in_sock(gF, "Density_Max", "NodeSocketFloat", 0.055, 0.0, 1.0, "树密度(株/㎡)")
in_sock(gF, "Distance_Min", "NodeSocketFloat", 4.6, 0.5, 30.0, "树最小间距(m)")
in_sock(gF, "Conifer_Ratio", "NodeSocketFloat", 0.52, 0.0, 1.0, "针叶树占比")
in_sock(gF, "Broadleaf_Ratio", "NodeSocketFloat", 0.36, 0.0, 1.0, "阔叶树占比")
in_sock(gF, "Scale_Min", "NodeSocketFloat", 0.72, 0.2, 3.0)
in_sock(gF, "Scale_Max", "NodeSocketFloat", 1.26, 0.2, 3.0)
in_sock(gF, "Glade_Threshold", "NodeSocketFloat", 0.56, 0.0, 1.0, "林间空地阈值")
in_sock(gF, "Forest_Radius", "NodeSocketFloat", 26.0, 4.0, 42.0, "森林半径(m)")
in_sock(gF, "Clearing_Radius", "NodeSocketFloat", 5.5, 0.0, 30.0, "入口空地半径(m)")
in_sock(gF, "Autumn", "NodeSocketBool", False, desc="季节")
in_sock(gF, "Understory_Density", "NodeSocketFloat", 0.75, 0.0, 20.0, "林下植被密度")
in_sock(gF, "Understory_Spacing", "NodeSocketFloat", 1.6, 0.2, 20.0, "林下植被间距(m)")
out_sock(gF, "Geometry", "NodeSocketGeometry")
nt = gF
gi = NN(nt, "NodeGroupInput", -2600, 0); go = NN(nt, "NodeGroupOutput", 2000, 0)

# ---- WhiteNoise random helper (per-point, position-based) ----
POSW = NN(nt, "GeometryNodeInputPosition", -2200, -200, "Pos_Random")
def R(label, x, y, vmin=0.0, vmax=1.0):
    """WhiteNoise per-point random float; returns a node with outputs[0] = mapped float."""
    off = NN(nt, "ShaderNodeCombineXYZ", x, y, label+"_off")
    # Deterministic per-label offsets (sha256) — `hash()` is salted per process and would
    # make every build produce a different forest layout.
    _h = int(hashlib.sha256(label.encode("utf-8")).hexdigest()[:8], 16)
    off.inputs[0].default_value = (_h % 997) * 0.137 + 1.13
    off.inputs[1].default_value = ((_h >> 8) % 991) * 0.173 + 2.71
    off.inputs[2].default_value = ((_h >> 16) % 983) * 0.191 + 3.19
    add = NN(nt, "ShaderNodeVectorMath", x+120, y, label+"_pos", operation="ADD")
    LL(nt, POSW.outputs[0], add.inputs[0]); LL(nt, off.outputs[0], add.inputs[1])
    wn = NN(nt, "ShaderNodeTexWhiteNoise", x+260, y, label+"_wn")
    wn.noise_dimensions = '3D'; LL(nt, add.outputs[0], wn.inputs["Vector"])
    if vmin == 0.0 and vmax == 1.0: return wn
    mm = NN(nt, "ShaderNodeMath", x+420, y, label+"_map", operation="MULTIPLY_ADD")
    LL(nt, wn.outputs[0], mm.inputs[0]); mm.inputs[1].default_value = vmax-vmin; mm.inputs[2].default_value = vmin
    return mm

def FLOOR_int(src_node, x, y, label):
    fl = NN(nt, "ShaderNodeMath", x, y, label, operation="FLOOR")
    LL(nt, src_node.outputs[0], fl.inputs[0])
    return fl

def CMP(x_socket, y_socket_or_val, op, x, y, label):
    n = NN(nt, "FunctionNodeCompare", x, y, label, data_type="FLOAT", operation=op)
    LL(nt, x_socket, n.inputs[0])
    if hasattr(y_socket_or_val, "is_output") or hasattr(y_socket_or_val, "node"): LL(nt, y_socket_or_val, n.inputs[1])
    else: n.inputs[1].default_value = float(y_socket_or_val)
    return n

def BOOL(a, b, op, x, y, label):
    n = NN(nt, "FunctionNodeBooleanMath", x, y, label, operation=op)
    LL(nt, a, n.inputs[0]); LL(nt, b, n.inputs[1])
    return n

# ================= TREE DISTRIBUTION =================
dist_t = NN(nt, "GeometryNodeDistributePointsOnFaces", -2000, 700, "Dist_Trees", distribute_method="POISSON")
LL(nt, gi.outputs[0], dist_t.inputs[0])
LL(nt, gi.outputs["Density_Max"], dist_t.inputs["Density Max"])
LL(nt, gi.outputs["Distance_Min"], dist_t.inputs["Distance Min"])
LL(nt, gi.outputs["Seed"], dist_t.inputs["Seed"])

# ---- filters: glade / radius / clearing ----
noise_g = NN(nt, "ShaderNodeTexNoise", -1900, 1100, "GladeNoise")
LL(nt, POSW.outputs[0], noise_g.inputs["Vector"]); noise_g.inputs["Scale"].default_value = 0.065
in_glade = CMP(noise_g.outputs["Fac"], gi.outputs["Glade_Threshold"], "LESS_THAN", -1700, 1100, "InGlade")

c_center = NN(nt, "ShaderNodeCombineXYZ", -2100, 1350, "CenterForest")
c_center.inputs[0].default_value = 0.0; c_center.inputs[1].default_value = 2.0
sub_c = NN(nt, "ShaderNodeVectorMath", -1950, 1350, "SubCenter", operation="SUBTRACT")
LL(nt, POSW.outputs[0], sub_c.inputs[0]); LL(nt, c_center.outputs[0], sub_c.inputs[1])
len_c = NN(nt, "ShaderNodeVectorMath", -1800, 1350, "LenCenter", operation="LENGTH")
LL(nt, sub_c.outputs[0], len_c.inputs[0])
in_rad = CMP(len_c.outputs["Value"], gi.outputs["Forest_Radius"], "LESS_THAN", -1650, 1350, "InRadius")

c_clear = NN(nt, "ShaderNodeCombineXYZ", -2100, 1500, "CenterClearing")
c_clear.inputs[0].default_value = 5.0; c_clear.inputs[1].default_value = -19.0
sub_cl = NN(nt, "ShaderNodeVectorMath", -1950, 1500, "SubClear", operation="SUBTRACT")
LL(nt, POSW.outputs[0], sub_cl.inputs[0]); LL(nt, c_clear.outputs[0], sub_cl.inputs[1])
len_cl = NN(nt, "ShaderNodeVectorMath", -1800, 1500, "LenClear", operation="LENGTH")
LL(nt, sub_cl.outputs[0], len_cl.inputs[0])
not_clear = CMP(len_cl.outputs["Value"], gi.outputs["Clearing_Radius"], "GREATER_EQUAL", -1650, 1500, "NotInClearing")

keep_a = BOOL(in_glade.outputs["Result"], in_rad.outputs["Result"], "AND", -1500, 1300, "KeepA")
keep = BOOL(keep_a.outputs["Boolean"], not_clear.outputs["Result"], "AND", -1350, 1300, "Keep")
del_sel = NN(nt, "FunctionNodeBooleanMath", -1200, 1300, "DeleteSel", operation="NOT")
LL(nt, keep.outputs["Boolean"], del_sel.inputs[0])
del_t = NN(nt, "GeometryNodeDeleteGeometry", -1000, 700, "DelTrees", domain="POINT")
LL(nt, dist_t.outputs["Points"], del_t.inputs[0]); LL(nt, del_sel.outputs["Boolean"], del_t.inputs[1])

# ================= SPECIES SELECTION (separate InstanceOnPoints per species) =================
r1 = R("Species", -1800, 300)      # 0-1 for species
r2 = R("BirchOak", -1800, 100)     # 0-1 for birch vs oak
ri_t = R("TreeIdx", -1800, -100, vmin=0.0, vmax=4.0)  # variant index 0-3
rs_t = R("TreeScale", -1000, 300)  # 0-1 for scale
rz_t = R("TreeRot", -1000, 100, vmin=0.0, vmax=6.283185)  # rotation

# species conditions
c_spruce = CMP(r1.outputs[0], gi.outputs["Conifer_Ratio"], "LESS_THAN", -1600, 300, "C_Spruce")
m_cw = NN(nt, "ShaderNodeMath", -1600, 150, "SumCB", operation="ADD")
LL(nt, gi.outputs["Conifer_Ratio"], m_cw.inputs[0]); LL(nt, gi.outputs["Broadleaf_Ratio"], m_cw.inputs[1])
c_broad_raw = CMP(r1.outputs[0], m_cw.outputs[0], "LESS_THAN", -1450, 150, "C_BroadRaw")
# (v2 fix) species classes must be mutually exclusive: broadleaf is [Conifer_Ratio, Conifer+Broadleaf).
not_spruce = NN(nt, "FunctionNodeBooleanMath", -1600, 450, "NotSpruce", operation="NOT")
LL(nt, c_spruce.outputs["Result"], not_spruce.inputs[0])
c_broad = BOOL(c_broad_raw.outputs["Result"], not_spruce.outputs["Boolean"], "AND", -1450, 300, "C_Broad")
c_dead = CMP(r1.outputs[0], m_cw.outputs[0], "GREATER_EQUAL", -1450, 0, "C_Dead")
c_birch = CMP(r2.outputs[0], 0.55, "LESS_THAN", -1300, 100, "C_Birch")
not_birch = NN(nt, "FunctionNodeBooleanMath", -1300, 250, "NotBirch", operation="NOT")
LL(nt, c_birch.outputs["Result"], not_birch.inputs[0])
c_oak = BOOL(c_broad.outputs["Boolean"], not_birch.outputs["Boolean"], "AND", -1150, 50, "C_Oak")  # broad AND NOT birch
c_birch_sel = BOOL(c_broad.outputs["Boolean"], c_birch.outputs["Result"], "AND", -1150, 150, "C_BirchSel")

# seasonal switch: use a Switch node per species
def season_switch(coll_summer, coll_autumn, x, y, label):
    ci_s = NN(nt, "GeometryNodeCollectionInfo", x, y, label+"_S"); ci_s.inputs[0].default_value = coll_summer
    ci_a = NN(nt, "GeometryNodeCollectionInfo", x, y-200, label+"_A"); ci_a.inputs[0].default_value = coll_autumn
    for _ci in (ci_s, ci_a):
        _ci.inputs["Separate Children"].default_value = True
        _ci.inputs["Reset Children"].default_value = True
    sw = NN(nt, "GeometryNodeSwitch", x+200, y-100, label, input_type="GEOMETRY")
    LL(nt, gi.outputs["Autumn"], sw.inputs[0]); LL(nt, ci_s.outputs[0], sw.inputs[1]); LL(nt, ci_a.outputs[0], sw.inputs[2])
    return sw

# per-species InstanceOnPoints
def tree_inst(coll_or_switch, sel_cond, label, x, y, n_variants):
    if isinstance(coll_or_switch, bpy.types.Collection):
        ci = NN(nt, "GeometryNodeCollectionInfo", x, y, label+"_info"); ci.inputs[0].default_value = coll_or_switch
        ci.inputs["Separate Children"].default_value = True
        ci.inputs["Reset Children"].default_value = True
        inst_geo = ci.outputs[0]
    else:
        inst_geo = coll_or_switch.outputs[0]
    # variant index
    rv = R(label+"_idx", x-100, y-200, vmin=0.0, vmax=float(n_variants))
    rv_f = FLOOR_int(rv, x+50, y-200, label+"_idx_int")
    # scale
    srange = NN(nt, "ShaderNodeMath", x-100, y+100, label+"_sr", operation="SUBTRACT")
    LL(nt, gi.outputs["Scale_Max"], srange.inputs[0]); LL(nt, gi.outputs["Scale_Min"], srange.inputs[1])
    rs = R(label+"_sc", x-100, y+200)
    sval = NN(nt, "ShaderNodeMath", x+80, y+150, label+"_sv", operation="MULTIPLY_ADD")
    LL(nt, rs.outputs[0], sval.inputs[0]); LL(nt, srange.outputs[0], sval.inputs[1]); LL(nt, gi.outputs["Scale_Min"], sval.inputs[2])
    svec = NN(nt, "ShaderNodeCombineXYZ", x+250, y+150, label+"_svec")
    LL(nt, sval.outputs[0], svec.inputs[0]); LL(nt, sval.outputs[0], svec.inputs[1]); LL(nt, sval.outputs[0], svec.inputs[2])
    # rotation
    rr = R(label+"_rot", x-100, y+350, vmin=0.0, vmax=6.283185)
    rvec = NN(nt, "ShaderNodeCombineXYZ", x+250, y+350, label+"_rvec"); LL(nt, rr.outputs[0], rvec.inputs[2])
    e2r = NN(nt, "FunctionNodeEulerToRotation", x+400, y+350, label+"_rot"); LL(nt, rvec.outputs[0], e2r.inputs[0])
    # instance
    io = NN(nt, "GeometryNodeInstanceOnPoints", x+550, y, label)
    LL(nt, del_t.outputs[0], io.inputs[0]); LL(nt, sel_cond, io.inputs[1]); LL(nt, inst_geo, io.inputs[2])
    io.inputs[3].default_value = True; LL(nt, rv_f.outputs[0], io.inputs[4])
    LL(nt, e2r.outputs[0], io.inputs[5]); LL(nt, svec.outputs[0], io.inputs[6])
    return io

sw_birch = season_switch(C_birch, C_birchA, -900, 200, "SeasonBirch")
sw_oak = season_switch(C_oak, C_oakA, -900, -100, "SeasonOak")

inst_spruce = tree_inst(C_spruce, c_spruce.outputs["Result"], "InstSpruce", -600, 700, 4)
inst_birch = tree_inst(sw_birch, c_birch_sel.outputs["Boolean"], "InstBirch", -600, 300, 2)
inst_oak = tree_inst(sw_oak, c_oak.outputs["Boolean"], "InstOak", -600, -100, 2)
inst_dead = tree_inst(C_dead, c_dead.outputs["Result"], "InstDead", -600, -500, 4)

# ================= UNDERSTORY =================
dist_u = NN(nt, "GeometryNodeDistributePointsOnFaces", -2000, -700, "DistUnder", distribute_method="POISSON")
LL(nt, gi.outputs[0], dist_u.inputs[0])
LL(nt, gi.outputs["Understory_Density"], dist_u.inputs["Density Max"])
LL(nt, gi.outputs["Understory_Spacing"], dist_u.inputs["Distance Min"])
LL(nt, gi.outputs["Seed"], dist_u.inputs["Seed"])
del_u = NN(nt, "GeometryNodeDeleteGeometry", -1000, -700, "DelUnder", domain="POINT")
LL(nt, dist_u.outputs["Points"], del_u.inputs[0]); LL(nt, del_sel.outputs["Boolean"], del_u.inputs[1])

# understory kinds: separate inst per kind (simpler & more reliable)
ru = R("UnderKind", -1800, -700)
kinds = [
    ("Fern", C_fern, "LESS_THAN", 0.28, 2),
    ("Grass", C_grass, "LESS_THAN", 0.63, 3),
    ("Shrub", C_bush, "LESS_THAN", 0.80, 3),
    ("Rock", C_rock, "LESS_THAN", 0.90, 3),
    ("Mushroom", C_mush, "LESS_THAN", 0.95, 2),
    ("Log", C_log, "LESS_THAN", 1.01, 2),
]
under_insts = []
prev_thr = 0.0
for i, (kname, kcoll, op, thr, nvar) in enumerate(kinds):
    # (v2 fix) each kind owns the half-open interval [prev_thr, thr) of the random field;
    # v1 re-used a bare `ru < thr` test so every earlier kind was also re-instanced by later kinds.
    up = CMP(ru.outputs[0], thr, op, -1700, -700 - i*80, "C_"+kname+"_up")
    lo = CMP(ru.outputs[0], prev_thr, "GREATER_EQUAL", -1700, -660 - i*80, "C_"+kname+"_lo")
    ck = BOOL(lo.outputs["Result"], up.outputs["Result"], "AND", -1600, -680 - i*80, "C_"+kname)
    prev_thr = thr
    ci = NN(nt, "GeometryNodeCollectionInfo", -1400, -700-i*80, "Info_"+kname); ci.inputs[0].default_value = kcoll
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    rv = R("UIdx_"+kname, -1300, -800-i*80, vmin=0.0, vmax=float(nvar)); rvf = FLOOR_int(rv, -1150, -800-i*80, "UIdxF_"+kname)
    rsu = R("USc_"+kname, -1300, -900-i*80, vmin=0.65, vmax=1.35)
    svec = NN(nt, "ShaderNodeCombineXYZ", -1100, -900-i*80, "USvec_"+kname)
    LL(nt, rsu.outputs[0], svec.inputs[0]); LL(nt, rsu.outputs[0], svec.inputs[1]); LL(nt, rsu.outputs[0], svec.inputs[2])
    rru = R("URot_"+kname, -1300, -1000-i*80, vmin=0.0, vmax=6.283185)
    rvec = NN(nt, "ShaderNodeCombineXYZ", -1100, -1000-i*80, "URvec_"+kname); LL(nt, rru.outputs[0], rvec.inputs[2])
    e2r = NN(nt, "FunctionNodeEulerToRotation", -950, -1000-i*80, "UR2R_"+kname); LL(nt, rvec.outputs[0], e2r.inputs[0])
    io = NN(nt, "GeometryNodeInstanceOnPoints", -750, -700-i*80, "Inst_"+kname)
    LL(nt, del_u.outputs[0], io.inputs[0]); LL(nt, ck.outputs["Boolean"], io.inputs[1]); LL(nt, ci.outputs[0], io.inputs[2])
    io.inputs[3].default_value = True; LL(nt, rvf.outputs[0], io.inputs[4])
    LL(nt, e2r.outputs[0], io.inputs[5]); LL(nt, svec.outputs[0], io.inputs[6])
    under_insts.append(io)

# ================= JOIN ALL =================
join = NN(nt, "GeometryNodeJoinGeometry", 1200, 200, "JoinAll")
LL(nt, gi.outputs[0], join.inputs[0])  # ground
for io in [inst_spruce, inst_birch, inst_oak, inst_dead] + under_insts:
    LL(nt, io.outputs[0], join.inputs[0])
LL(nt, join.outputs[0], go.inputs[0])

mF = ground.modifiers.new("GN_Forest", "NODES"); mF.node_group = gF

# ================================================================ world / lights / cameras
world = bpy.data.worlds.new("Forest_Sky"); sc.world = world; world.use_nodes = True
wn = world.node_tree; bg = wn.nodes["Background"]; bg.inputs["Strength"].default_value = 0.11
try:
    sky = wn.nodes.new("ShaderNodeTexSky"); sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(32); sky.sun_rotation = math.radians(140)
    wn.links.new(sky.outputs[0], bg.inputs["Color"])
except Exception as e: print("sky err", e)

sun_data = bpy.data.lights.new("Sun_Key", 'SUN'); sun_data.energy = 2.4; sun_data.angle = math.radians(2.5); sun_data.color = (1.0,0.93,0.82)
sun = bpy.data.objects.new("Sun_Key", sun_data); sc.collection.objects.link(sun); sun.rotation_euler = Euler((math.radians(52),math.radians(8),math.radians(128)),'XYZ')
fill_data = bpy.data.lights.new("Sky_Fill", 'AREA'); fill_data.energy = 160; fill_data.size = 22; fill_data.color = (0.72,0.82,1.0)
fill = bpy.data.objects.new("Sky_Fill", fill_data); sc.collection.objects.link(fill); fill.location = (-22,-14,16)
fill.rotation_euler = (Vector((0,0,2))-Vector(fill.location)).to_track_quat('-Z','Y').to_euler()

def make_camera(name, loc, target, lens=35.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36.0
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); co.location = Vector(loc)
    co.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return co
cam_wide = make_camera("Cam_01_Forest_Overview", (0,-45,14.0), (0,1,5.2), 32)
cam_path = make_camera("Cam_02_Inside_Forest", (5.0,-19.3,1.9), (-2.0,2.0,6.0), 24)
cam_canopy = make_camera("Cam_03_Canopy_Up", (5.0,-19.0,1.2), (8.5,1.0,15.0), 20)
cam_birch = make_camera("Cam_04_Birch_Detail", (8.2,-18.0,1.7), (1.5,-8.0,6.0), 50)
cam_autumn = make_camera("Cam_05_Autumn_Overview", (0,-45,14.0), (0,1,5.2), 32)
sc.camera = cam_wide

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except: pass
sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x = 1920; sc.render.resolution_y = 1080
sc.render.image_settings.file_format = 'PNG'
try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
except: pass

doc = bpy.data.texts.new("README_PARAMETERS.md")
doc.write("""# Geometry Nodes Forest — 参数化 GT（原创）
Blender 5.0.0 / Cycles / 原创程序化几何与材质（无外部图片、无导入模型）

对象 Ground_Terrain 上有两个 Geometry Nodes 修改器：
 [1] GN_Terrain: Terrain_Amplitude(起伏m) / Terrain_Scale(噪声频率)
 [2] GN_Forest: 全部参数在修改器面板

## GN_Forest 参数
Seed / Density_Max / Distance_Min / Conifer_Ratio / Broadleaf_Ratio
Scale_Min / Scale_Max / Glade_Threshold / Forest_Radius / Clearing_Radius
Autumn (False=夏 True=秋) / Understory_Density / Understory_Spacing

## 资产集合（GN Collection Info 引用，不直接渲染）
INST_Spruce(4) / INST_Birch_Summer(2) / INST_Birch_Autumn(2)
INST_Oak_Summer(2) / INST_Oak_Autumn(2) / INST_DeadSnags(4)
INST_Fern / INST_Shrub / INST_Rock / INST_Mushroom / INST_Log / INST_Grass

## 验证示例
- Density_Max 0.055→0.02: 树数量约减少 60%
- Conifer_Ratio 0.52→1.0: 全部变为云杉
- Autumn False→True: 阔叶树叶变为秋季色
- Forest_Radius 26→15: 森林范围缩小
""")
ground["GT_title"] = "Geometry Nodes Forest — parametric forest system"
ground["GT_blender"] = "5.0.0"
ground["GT_license"] = "Original work; authorized for internal evaluation, analysis and task authoring"

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT)
print("BUILD DONE %.1fs" % (time.time()-T0))
