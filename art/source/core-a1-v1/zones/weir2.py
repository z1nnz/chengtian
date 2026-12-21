# 12/18 K5 石堰：溪水在壩前後分兩個高度、壩頂壓到水面、整排落水、石頭變深長苔、兩岸大石頭；小島下游水尾用樹遮住。village_zones.py 的 weir2 旗標，從 l50 接著做
import random as _r6; sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit'); import ct_mats as K; from mathutils import noise
R = _r6.Random(1241); WM = Matrix.Translation((-37.5, -62, 0)) @ Matrix.Rotation(math.radians(-20), 4, 'Z'); WI = WM.inverted(); ZU, ZD_ = -.85, -1.35
def hide(o): o.hide_render = True; o.hide_viewport = True
# 溪面：在壩的位置切開，上游 -0.85、下游 -1.35
cr = bpy.data.objects['Creek']; Mc = cr.matrix_world; Ci = Mc.inverted(); bm = bmesh.new(); bm.from_mesh(cr.data); L_ = lambda v: WI @ (Mc @ v.co)
fs = [f for f in bm.faces if any(-12 < L_(v).x < 11 and -7 < L_(v).y < 7 for v in f.verts)]; geom = list({e for f in fs for e in f.edges} | {v for f in fs for v in f.verts}) + fs
r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Ci @ (WM @ Vector((0, -.2, 0))), plane_no=(Ci.to_3x3() @ (WM.to_3x3() @ Vector((0, 1, 0)))).normalized(), dist=1e-4); ce = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]; bmesh.ops.split_edges(bm, edges=ce); n = 0
for f in bm.faces:
    c = L_(f.verts[0]) * 0
    for v in f.verts: c += L_(v) / len(f.verts)
    if not (-14 < c.x < 13 and -8 < c.y < 8): continue
    for v in f.verts:
        l = L_(v)
        if abs(l.y) < 5.5 and abs(l.x) < 13: w = Mc @ v.co; w.z = ZU if c.y > -.2 else ZD_; v.co = Ci @ w; n += 1
bm.to_mesh(cr.data); bm.free(); print('W2 creek cut', len(ce), 'verts', n, flush=True)
# 壩：中段壓低到水面、石頭變深長苔
ws = bpy.data.objects['ZN03_WeirStones']; Ws = ws.matrix_world; Si = Ws.inverted()
for v in ws.data.vertices:
    w = Ws @ v.co; l = WI @ w
    if -8.7 < l.x < 2.95 and w.z > -1.5: w.z -= .24 * min(1, (w.z + 1.5) / .5); v.co = Si @ w
ms = bpy.data.materials['ZN03_WeirStone']; N, L = ms.node_tree.nodes, ms.node_tree.links; B = next(q for q in N if q.type == 'BSDF_PRINCIPLED'); s0 = B.inputs['Base Color'].links[0].from_socket; pos = N.new('ShaderNodeNewGeometry').outputs['Position']
L.new(K.mix(N, L, 1, s0, K.ramp(N, L, K.nz(N, L, 1.3, 7, .62, None, pos), [(.36, (.26, .23, .18)), (.50, (.50, .45, .36)), (.66, (.78, .71, .58))]), 'MULTIPLY'), B.inputs['Base Color']); K.mossify(ms, 1.0, .22, .25)
# 落水
for k in ('ZN03_Spill', 'ZN03_GateSpill'): hide(bpy.data.objects[k])
bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); path = [(.75, ZU + .012), (.35, ZU + .03), (-.05, ZU + .03), (-.40, ZU + .015), (-.52, ZU - .04), (-.60, ZU - .13), (-.66, ZU - .25), (-.70, ZU - .38), (-.73, ZD_ + .02), (-.95, ZD_ + .015), (-1.5, ZD_ + .01)]; n = 220; X0, X1 = -8.6, 2.95; rows = []; acc = 0
for i, (y, z) in enumerate(path):
    if i: acc += math.dist(path[i], path[i - 1])
    rows.append([(bm.verts.new(WM @ Vector((X0 + (X1 - X0) * k / n, y + .10 * noise.noise(Vector((k * .12, i * .2, 1))) + .05 * noise.noise(Vector((k * .7, i * .5, 2))), z + (.02 * noise.noise(Vector((k * .5, i * .5, 4))) if i else 0)))), ((X1 - X0) * k / n, acc)) for k in range(n + 1)])
for i, (a, b) in enumerate(zip(rows, rows[1:])):
    for k in range(n):
        if 4 <= i <= 7 and noise.noise(Vector((k * .16, 0, 33))) > .34: continue      # 有些地方水薄，露出石頭
        q = (a[k], a[k + 1], b[k + 1], b[k]); f = bm.faces.new([t[0] for t in q]); f.smooth = True
        for l, t in zip(f.loops, q): l[ul].uv = t[1]
gp = [(.5, ZU + .01), (.0, ZU + .03), (-.35, ZU + .01), (-.50, ZU - .06), (-.58, ZU - .18), (-.64, ZU - .32), (-.68, ZD_ + .02), (-1.2, ZD_ + .012)]; gr = []; acc = 0      # 水閘口的落水
for i, (y, z) in enumerate(gp):
    if i: acc += math.dist(gp[i], gp[i - 1])
    gr.append([(bm.verts.new(WM @ Vector((5.12 + .86 * k / 18, y + .06 * noise.noise(Vector((k * .5, i * .4, 8))), z))), (.86 * k / 18 + 3, acc)) for k in range(19)])
for a, b in zip(gr, gr[1:]):
    for k in range(18):
        q = (a[k], a[k + 1], b[k + 1], b[k]); f = bm.faces.new([t[0] for t in q]); f.smooth = True
        for l, t in zip(f.loops, q): l[ul].uv = t[1]
mf = bpy.data.materials['MILL_Fall'].copy(); mf.name = 'W2_Fall'; rp = next(q for q in mf.node_tree.nodes if q.type == 'VALTORGB'); rp.color_ramp.elements[0].position = .44; rp.color_ramp.elements[1].position = .80; rp.color_ramp.elements[0].color = (.03, .03, .03, 1); next(q for q in mf.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.62, .72, .74, 1)
for q in bpy.data.objects:
    if q.name.startswith('ZN03_Gate') and q.type == 'MESH' and 'Spill' not in q.name: q.data.materials[0] = bpy.data.materials['TS_Log' if 'Post' in q.name else 'TS_Plank']
me = bpy.data.meshes.new('ZONE_W2_Fall'); bm.to_mesh(me); bm.free(); me.materials.append(mf); sc.collection.objects.link(bpy.data.objects.new('ZONE_W2_Fall', me))
fo = bmesh.new(); ufo = fo.loops.layers.uv.new('UVMap')
for k in range(2200):
    d = abs(R.gauss(0, .55)); x = R.uniform(X0 + .3, X1 - .2); s = R.uniform(.02, .075) * (1.2 if d < .3 else .8); c = WM @ Vector((x, -.85 - d * 1.3, ZD_ + .015)); a0 = R.uniform(0, 6.28); vs = [fo.verts.new((c.x + math.cos(a0 + t * .785) * s * R.uniform(.6, 1.2), c.y + math.sin(a0 + t * .785) * s * R.uniform(.6, 1.2), c.z + R.uniform(0, .03) * (d < .4))) for t in range(8)]; f = fo.faces.new(vs)
    for l in f.loops: l[ufo].uv = (l.vert.co.x * .3, l.vert.co.y * 4)
me = bpy.data.meshes.new('ZONE_W2_Foam'); fo.to_mesh(me); fo.free(); me.materials.append(bpy.data.materials['V_Foam']); sc.collection.objects.link(bpy.data.objects.new('ZONE_W2_Foam', me))
# 壩和水閘上的芒草、花拿掉；擋住視線的灌木移走
h = 0
for o in list(bpy.data.objects):
    if o.type != 'MESH' or o.hide_render or not o.name.startswith(('QP', 'ZONE_BANK', 'ZONE_LAWN', 'SH0', 'UG0', 'ZONE_CREEK_T', 'WS')): continue
    b = [o.matrix_world @ Vector(c) for c in o.bound_box]; c = sum(b, Vector()) / 8; l = WI @ c
    if max(o.dimensions) < 5 and ((-8.8 < l.x < 7.6 and abs(l.y) < 1.15) or (o.name.startswith(('SH01', 'QP02')) and 3 < l.x < 13 and -9 < l.y < 3)): hide(o); h += 1
print('W2 hidden', h, flush=True)
# 大石頭：壩兩端、下游兩岸、水裡
BP = sorted({q.data for q in bpy.data.objects if q.name.startswith('ZONE_ISL_Rock')}, key=lambda d: d.name); BM_ = bpy.data.materials['CREEK_Boulder']; DM = {d: max(max(v.co[i] for v in d.vertices) - min(v.co[i] for v in d.vertices) for i in range(3)) for d in BP}; RK = []
def brock(x, y, w):
    if any(math.hypot(x - a, y - b) < (w + c) * .37 for a, b, c in RK): return
    d = R.choice(BP); q = bpy.data.objects.new('ZONE_W2_Rock_%03d' % len(RK), d); sc.collection.objects.link(q); q.material_slots[0].link = 'OBJECT'; q.material_slots[0].material = BM_; s = w / DM[d]
    q.matrix_world = Matrix.Translation((x, y, ground_z(x, y) + w * R.uniform(.06, .18))) @ Matrix.Rotation(R.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(R.gauss(0, .15), 4, 'X') @ Matrix.Diagonal((s, s, s * R.uniform(.8, 1.1), 1)); RK.append((x, y, w))
for lx, ly, w in ((3.5, -1.6, 1.5), (4.3, -2.6, 1.1), (2.6, -2.7, .8), (7.9, -1.0, 1.4), (7.4, -2.2, .9), (-9.3, -1.4, 1.5), (-8.6, -2.6, 1.0), (-9.6, .9, 1.2), (8.3, .9, 1.0)): p = WM @ Vector((lx, ly, 0)); brock(p.x, p.y, w)
for _ in range(9000):
    p = WM @ Vector((R.uniform(-13, 12), R.uniform(-13, 9), 0)); l = WI @ p
    if abs(l.y) < 1.5: continue
    d = (ZU if l.y > 0 else ZD_) - ground_z(p.x, p.y); nn = noise.noise(Vector((p.x * .3, p.y * .3, 6)))
    if -.55 < d < .35 and R.random() < .18 + nn * .8: brock(p.x, p.y, R.choice((.35, .5, .7, .9, 1.2, 1.6)) * R.uniform(.85, 1.15))
    elif .35 <= d < 1.1 and l.y < -2 and nn > .22 and R.random() < .05: brock(p.x, p.y, d * R.uniform(1.4, 2.1))
    if len(RK) > 95: break
PR_ = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); TF = [PR_[i] for i in (6, 8, 9, 11, 12, 13, 19, 21)]; ng = 0
for x, y, w in RK:      # 石頭旁邊長草
    for _ in range(int(5 + w * 5)):
        a = R.uniform(0, 6.28); q = w * R.uniform(.35, .75); px, py = x + math.cos(a) * q, y + math.sin(a) * q; l = WI @ Vector((px, py, 0)); gz = ground_z(px, py)
        if (ZU if l.y > 0 else ZD_) - gz > .05 or abs(l.y) < .7: continue
        o = bpy.data.objects.new('ZONE_W2_Tuft', R.choice(TF).data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((px, py, gz - .03)) @ Matrix.Rotation(R.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(R.uniform(1.1, 2.3), 4); ng += 1
print('W2 rocks', len(RK), 'tufts', ng, flush=True)
# 小島下游水尾：樹遮住盡頭
for k, (x, y) in enumerate(((-88, -181), (-93, -191), (-100, -199))):
    sW, sL = bpy.data.objects['FOREST_024_W'], bpy.data.objects['FOREST_024_L']; c0 = sW.matrix_world.translation.copy(); rr = Matrix.Rotation(R.uniform(0, 6.28), 4, 'Z'); s = R.uniform(.9, 1.1)
    for q in (sW, sL): o = q.copy(); sc.collection.objects.link(o); o.parent = None; o.name = 'ZONE_W2_Tree%d%s' % (k, q.name[-2:]); o.matrix_world = Matrix.Translation((x, y, ground_z(x, y) - .05)) @ rr @ Matrix.Scale(s, 4) @ Matrix.Translation((-c0.x, -c0.y, -ground_z(c0.x, c0.y))) @ q.matrix_world
print('W2 tree src', [round(v, 1) for v in c0], flush=True)
p = WM @ Vector((4.6, -8.6, 0)); t = WM @ Vector((-2.2, .6, -.6)); gz = ground_z(p.x, p.y); SHOTS['D_K5'] = ((round(p.x, 2), round(p.y, 2), round(max(gz, -1.3) + 1.6, 2)), tuple(round(v, 2) for v in t), 24); print('W2 cam', SHOTS['D_K5'], 'DONE', flush=True)
