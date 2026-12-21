# 12/20 大樟樹樹冠重匯出（Unity 裡又稀又平又亮）：
#  1) 減面時隨機拿掉的葉片 → 留下來的葉片放大補回覆蓋面積（樹冠不再稀）
#  2) 烘 AO 進頂點色（Blender 樹冠內部、下面自然暗；Unity 頂點色只有葉子本身的顏色）
import bpy, bmesh, sys, os, random, time
sc = bpy.context.scene
AV = sys.argv + ['exp_out=D:/chengtian/4-素材與快取/a1-scene/unity_a1_crown']
src = open('D:/chengtian/4-素材與快取/a1-scene/zones/a1_unity_export.py', encoding='utf-8').read().split('# ---------------------------------------------------------------- 1) 原型')[0]
exec(compile(src, 'a1_unity_export_head', 'exec'))
names = [o.name for o in bpy.data.objects if o.name.startswith('CrownLeaves')]
print('CF objs', names, flush=True)
o = bpy.data.objects['CrownLeaves']
TARGET = 1500000

def reduce_keep(ob, target):
    tri = ntri(ob.data)
    if tri <= target: return 1.0
    dm = ob.modifiers.new('dec', 'DECIMATE'); dm.ratio = max(min(1, target * 2 / tri), .004)   # 只減到 2 倍，剩下的拿掉整片葉子（減面會把葉子縮小變稀）
    with bpy.context.temp_override(object=ob, active_object=ob): bpy.ops.object.modifier_apply(modifier='dec')
    tri = ntri(ob.data); print('CF after decimate', tri, flush=True)
    if tri <= target * 1.3: return 1.0
    bm_ = bmesh.new(); bm_.from_mesh(ob.data); bm_.faces.ensure_lookup_table()
    seen_, isl_ = set(), []
    for f0 in bm_.faces:
        if f0.index in seen_: continue
        st_, cur_ = [f0], []
        while st_:
            f = st_.pop()
            if f.index in seen_: continue
            seen_.add(f.index); cur_.append(f)
            for e in f.edges: st_ += [g for g in e.link_faces if g.index not in seen_]
        isl_.append(cur_)
    isl_.sort(key=lambda fs: -sum(f.calc_area() for f in fs))
    rr = random.Random(5); big_n = max(1, len(isl_) // 50)
    rest = sum(sum(len(f.verts) - 2 for f in fs) for fs in isl_[big_n:]); keep_p = max(0., min(1., (target - (tri - rest)) / max(rest, 1)))
    s = min(1.7, max(1.0, keep_p ** -.5)); kill = []
    for i, fs in enumerate(isl_):
        if i < big_n: continue
        if rr.random() > keep_p: kill += fs; continue
        vs = {v for f in fs for v in f.verts}; c = sum((v.co for v in vs), Vector()) / len(vs)
        for v in vs: v.co = c + (v.co - c) * s
    print('CF islands', len(isl_), 'keep', round(keep_p, 3), 'scale', round(s, 3), flush=True)
    bmesh.ops.delete(bm_, geom=kill, context='FACES'); bm_.to_mesh(ob.data); bm_.free()
    return s

ob = realize([o], 'A1B_CrownLeaves'); t_ = ntri(ob.data); print('CF tris', t_, flush=True)
reduce_keep(ob, TARGET); print('CF reduced', ntri(ob.data), f'{time.time()-t0:.0f}s', flush=True)
bake_vcol(ob, [o]); print('CF diffuse baked', f'{time.time()-t0:.0f}s', flush=True)
me = ob.data
# 天空可見度（每片葉子一個值）：從葉片中心往上半球和側面射 12 條線，6 m 內沒被擋到的比例。
# 不用 Blender 的 AO 烘焙：它沿葉子法線射，樹冠太密，連外圍葉子都算成全黑（第一版平均 0.05）。
import numpy as np, math
from mathutils.bvhtree import BVHTree
dgx = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(ob, dgx)
dirs = []
for i in range(12):
    el = math.radians(15 + 60 * ((i * 0.618) % 1)); az = 2 * math.pi * i / 12
    dirs.append(Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))))
bm_ = bmesh.new(); bm_.from_mesh(me); bm_.faces.ensure_lookup_table(); bm_.verts.ensure_lookup_table()
seen = bytearray(len(bm_.faces)); vis_f = np.zeros(len(bm_.faces), np.float32); nis = 0
for f0 in bm_.faces:
    if seen[f0.index]: continue
    st_, cur_ = [f0], []
    while st_:
        f = st_.pop()
        if seen[f.index]: continue
        seen[f.index] = 1; cur_.append(f)
        for e in f.edges: st_ += [g for g in e.link_faces if not seen[g.index]]
    c = sum((f.calc_center_median() for f in cur_), Vector()) / len(cur_)
    hit = 0
    for d_ in dirs:
        r = bvh.ray_cast(c + d_ * .25, d_, 6.0)
        if r[0] is not None: hit += 1
    v_ = 1 - hit / len(dirs)
    for f in cur_: vis_f[f.index] = v_
    nis += 1
    if nis % 50000 == 0: print('CF vis', nis, f'{time.time()-t0:.0f}s', flush=True)
bm_.free()
print('CF islands', nis, 'vis mean', float(vis_f.mean()), 'p10', float(np.percentile(vis_f, 10)), 'p90', float(np.percentile(vis_f, 90)), flush=True)
pl = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', pl)
vis_l = np.repeat(vis_f, pl)
n = len(me.loops); d = np.empty(n * 4, np.float32); me.color_attributes['UXBake'].data.foreach_get('color', d); d = d.reshape(-1, 4)
d[:, 3] = np.sqrt(vis_l)   # 12/20 v4：顏色不動；alpha = √天空可見度，Unity 只拿它壓暗天光（A1Lit _VegAO）
np.save('D:/chengtian/4-素材與快取/a1-scene/unity_a1_crown/crown_vis.npy', vis_f)
me.color_attributes['UXBake'].data.foreach_set('color', d.ravel())
files = lods_of(ob, 'A1B_CrownLeaves', (.2, .05))
print('CF DONE', files, ntri(ob.data), f'{time.time()-t0:.0f}s', flush=True)
