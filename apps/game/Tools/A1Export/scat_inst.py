# 12/20 地上撒的東西（草、碎石、溪石、稻子…）改成 instance：
#   原本 59 萬個合併成 38 格大網格（11 GB，遠景減面也縮不下來）。
#   現在每種只存一份網格（A1K_*.fbx），另存每一個的位置＋顏色深淺（A1_scatter.bytes），Unity 用 GPU instancing 畫。
#   顏色：照舊整格烘頂點色（材質跟位置有關的變化都烘得到），再拆回每一種的平均色＋每一個的深淺倍率。
import bpy, bmesh, sys, os, random, time, struct
sc = bpy.context.scene
OUTDIR = 'D:/chengtian/4-素材與快取/a1-scene/unity_a1_scat'
AV = sys.argv + ['exp_out=' + OUTDIR, 'scatter', 'nocell', 'noproto']
src = open('D:/chengtian/4-素材與快取/a1-scene/zones/a1_unity_export.py', encoding='utf-8').read()
head, rest = src.split('# ---------------------------------------------------------------- 1) 原型')
sec1 = rest.split('def roof_mesh')[0]
exec(compile(head, 'a1_unity_export_head', 'exec'))
exec(compile('# 1) 原型' + sec1, 'a1_unity_export_sec1', 'exec'))
import numpy as np, collections, math
os.makedirs(OUTDIR, exist_ok=True)
HI_CAP = 1500   # 近處網格最多面數


def _tgt(k):
    if k.startswith('V_Rice'): return 60
    h = k[:1]; return {'r': 12, 'c': 12, 'b': 80, 'p': 60, 'l': 60}.get(h, 60)


SC_OBJ = [o for o in vis if o.type == 'MESH' and o.name not in proto_objs and o.name not in GN_SET and o.name != 'V_Hills' and any(md.type == 'NODES' for md in o.modifiers)]
buck = collections.defaultdict(list); nrow = 0
for o in SC_OBJ:
    show([o]); rows = []
    for ins in dg.object_instances:
        if ins.is_instance and ins.parent and ins.parent.original == o: rows.append((ins.object.data.name, ins.matrix_world.copy()))
    show([])
    for k in {r[0] for r in rows}:
        if k not in _TILE and bpy.data.meshes.get(k):
            m_ = bpy.data.meshes[k].copy(); tile_bm(m_, k, _tgt(k)); bpy.data.meshes.remove(m_)
    for k, mw in rows:
        t_ = mw.translation; buck[(math.floor(t_.x / CELL), math.floor(t_.y / CELL))].append((k, mw))
    nrow += len(rows); print('SI src', o.name, len(rows), flush=True)
print('SI cells', len(buck), nrow, flush=True)

KD = {}
for k, (bm_, ml) in _TILE.items():
    m2 = bpy.data.meshes.new('kd'); bm_.to_mesh(m2)
    nv = len(m2.vertices); nl = len(m2.loops); nf = len(m2.polygons)
    if nf == 0: bpy.data.meshes.remove(m2); continue
    V = np.empty(nv * 3, np.float32); m2.vertices.foreach_get('co', V)
    LV = np.empty(nl, np.int32); m2.loops.foreach_get('vertex_index', LV)
    LS = np.empty(nf, np.int32); m2.polygons.foreach_get('loop_start', LS)
    MI = np.empty(nf, np.int32); m2.polygons.foreach_get('material_index', MI)
    UV = np.zeros(nl * 2, np.float32)
    if m2.uv_layers: m2.uv_layers[0].data.foreach_get('uv', UV)
    AT = {}
    for at in m2.attributes:
        if at.name.startswith('.') or at.name in ('position', 'sharp_face', 'material_index', 'UVMap') or at.domain not in ('POINT', 'CORNER', 'FACE'): continue
        fld = {'FLOAT': 'value', 'INT': 'value', 'FLOAT_COLOR': 'color', 'BYTE_COLOR': 'color', 'FLOAT_VECTOR': 'vector', 'FLOAT2': 'vector'}.get(at.data_type)
        if not fld: continue
        w = {'value': 1, 'color': 4, 'vector': 3 if at.data_type == 'FLOAT_VECTOR' else 2}[fld]
        a_ = np.empty(len(at.data) * w, np.int32 if at.data_type == 'INT' else np.float32); at.data.foreach_get(fld, a_)
        AT[at.name] = (at.domain, at.data_type, fld, a_.reshape(len(at.data), w))
    KD[k] = (V.reshape(-1, 3), LV, LS, MI, UV.reshape(-1, 2), ml, AT); bpy.data.meshes.remove(m2)

SUMC = {k: np.zeros((len(KD[k][1]), 4), np.float64) for k in KD}; CNT = collections.Counter()
INST = collections.defaultdict(list)   # k -> [(4x4 Unity 矩陣 (12 float), 平均色 rgb)]
Cm = np.array(C, np.float64); Cim = np.array(Ci, np.float64)
for key, rows in sorted(buck.items()):
    ck = f'{key[0]}_{key[1]}'
    mats = []; mix = {}; byk = collections.defaultdict(list)
    for k, mw in rows:
        if k in KD: byk[k].append(mw)
    Vs = []; LVs = []; LSs = []; MIs = []; UVs = []; ATs = collections.defaultdict(list); vo = 0; lo = 0; blocks = []
    for k, mws in byk.items():
        V, LV, LS, MI, UV, ml, AT = KD[k]; idx = []
        for m_ in (ml or [None]):
            kk = m_.name if m_ else ''
            if kk not in mix: mix[kk] = len(mats); mats.append(m_)
            idx.append(mix[kk])
        idx = np.array(idx, np.int32); M = np.array([np.array(m) for m in mws], np.float32)
        n = len(mws); nv = len(V); nl = len(LV)
        W = np.einsum('kij,vj->kvi', M[:, :3, :3], V) + M[:, None, :3, 3]
        Vs.append(W.reshape(-1, 3))
        LVs.append((LV[None, :] + (vo + np.arange(n) * nv)[:, None]).reshape(-1))
        LSs.append((LS[None, :] + (lo + np.arange(n) * nl)[:, None]).reshape(-1))
        MIs.append(np.tile(idx[np.minimum(MI, len(idx) - 1)], n)); UVs.append(np.tile(UV, (n, 1)))
        for an, (dom, dt, fld, arr) in AT.items(): ATs[(an, dom, dt, fld)].append((vo, lo, sum(len(x) for x in MIs) - n * len(MI), np.tile(arr, (n, 1))))
        blocks.append((k, lo, n, nl, M))
        vo += n * nv; lo += n * nl
    if not Vs: continue
    V = np.concatenate(Vs); LV = np.concatenate(LVs); LS = np.concatenate(LSs); MI = np.concatenate(MIs); UV = np.concatenate(UVs)
    me = bpy.data.meshes.new('SI_' + ck)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(len(LV)); me.loops.foreach_set('vertex_index', LV)
    me.polygons.add(len(LS)); me.polygons.foreach_set('loop_start', LS)
    me.update(calc_edges=True)
    me.polygons.foreach_set('material_index', MI)
    uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', UV.ravel())
    for m_ in mats: me.materials.append(m_)
    for (an, dom, dt, fld), parts in ATs.items():
        tot = {'POINT': len(V), 'CORNER': len(LV), 'FACE': len(LS)}[dom]
        full = np.zeros((tot, parts[0][3].shape[1]), parts[0][3].dtype)
        if fld == 'color': full[:] = 1
        for vo_, lo_, fo_, arr in parts:
            st = {'POINT': vo_, 'CORNER': lo_, 'FACE': fo_}[dom]; full[st:st + len(arr)] = arr
        na = me.attributes.new(an, dt, dom); na.data.foreach_set(fld, full.ravel())
    me.update()   # 不 validate：迴圈順序要跟上面的區塊對得上
    if len(me.loops) != len(LV): print('SI WARN loop count changed', ck, flush=True)
    ob = bpy.data.objects.new('SI_' + ck, me); sc.collection.objects.link(ob)
    bake_vcol(ob, [ob])
    col = np.empty(len(me.loops) * 4, np.float32); me.color_attributes['UXBake'].data.foreach_get('color', col); col = col.reshape(-1, 4)
    for k, lo_, n, nl, M in blocks:
        c = col[lo_:lo_ + n * nl].reshape(n, nl, 4)
        SUMC[k] += c.sum(0); CNT[k] += n
        mean = c[:, :, :3].mean(1)
        MU = np.einsum('ij,njk,kl->nil', Cm, M.astype(np.float64), Cim)[:, :3, :].reshape(n, 12)
        for j in range(n): INST[k].append((MU[j], mean[j]))
    drop(ob)
    print('SI cell', ck, len(rows), len(LS), f'{time.time() - t0:.0f}s', flush=True)

# 每種一份網格（平均色）＋每一個的深淺倍率
random.seed(1)
recs = []
for k in sorted(INST):
    V, LV, LS, MI, UV, ml, AT = KD[k]
    pc = (SUMC[k] / max(1, CNT[k])).astype(np.float32); pc[:, 3] = 1
    pm = np.maximum(pc[:, :3].mean(0), 1e-4)
    nm = 'A1K_' + safe(k)
    me = bpy.data.meshes.new(nm)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(len(LV)); me.loops.foreach_set('vertex_index', LV)
    me.polygons.add(len(LS)); me.polygons.foreach_set('loop_start', LS)
    me.update(calc_edges=True)
    ca = me.color_attributes.new('UXBake', 'BYTE_COLOR', 'CORNER'); ca.data.foreach_set('color', pc.ravel())
    me.color_attributes.active_color = ca
    try: me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception: pass
    ob = bpy.data.objects.new(nm, me); sc.collection.objects.link(ob)
    export_fbx(ob, os.path.join(OUTDIR, nm + '.fbx')); drop(ob)
    hi = ''
    me0 = bpy.data.meshes.get(k)
    if me0 is not None and ntri(me0) > len(LS) * 1.5:   # 12/20 近處用原本的網格（減到 140 面的稻子只剩幾根，看起來稀）
        from mathutils import kdtree
        vc = np.zeros((len(V), 3)); vn = np.zeros(len(V))
        np.add.at(vc, LV, pc[:, :3]); np.add.at(vn, LV, 1); vc /= np.maximum(vn, 1)[:, None]
        used = np.nonzero(vn)[0]   # 12/20 只用網格真的用到的點（沒用到的點顏色是 0 → 草一片黑）
        kt = kdtree.KDTree(len(used))
        for vi in used: kt.insert(V[vi], int(vi))
        kt.balance()
        mh = me0.copy(); obh = bpy.data.objects.new(nm + '_HI', mh); sc.collection.objects.link(obh)
        if ntri(mh) > HI_CAP:
            dm = obh.modifiers.new('d', 'DECIMATE'); dm.ratio = HI_CAP / ntri(mh)
            with bpy.context.temp_override(object=obh, active_object=obh): bpy.ops.object.modifier_apply(modifier='d')
        mh = obh.data
        for c_ in list(mh.color_attributes): mh.color_attributes.remove(c_)
        hl = np.array([mh.loops[i].vertex_index for i in range(len(mh.loops))])
        hv = np.array([kt.find(mh.vertices[i].co)[1] for i in range(len(mh.vertices))])
        hc = np.ones((len(hl), 4), np.float32); hc[:, :3] = vc[hv[hl]]
        ca = mh.color_attributes.new('UXBake', 'BYTE_COLOR', 'CORNER'); ca.data.foreach_set('color', hc.ravel())
        mh.color_attributes.active_color = ca
        try: mh.color_attributes.render_color_index = mh.color_attributes.active_color_index
        except Exception: pass
        for i in range(len(mh.materials)): mh.materials[i] = None
        hi = nm + '_HI.fbx'; export_fbx(obh, os.path.join(OUTDIR, hi)); drop(obh)
        print('SI hi', hi, ntri(me0), flush=True)
    rows = INST[k]; random.shuffle(rows)   # 打亂 → Unity 遠處只畫前面一部分 = 隨機抽
    recs.append((nm + '.fbx', rows, pm, hi))
    print('SI kind', nm, len(rows), len(LS), np.round(pm, 3), flush=True)

with open(os.path.join(OUTDIR, 'A1_scatter.bytes'), 'wb') as f:
    f.write(b'A1SC'); f.write(struct.pack('<ii', 2, len(recs)))
    for fbx, rows, pm, hi in recs:
        b = fbx.encode('utf-8'); f.write(struct.pack('<i', len(b))); f.write(b)
        b = hi.encode('utf-8'); f.write(struct.pack('<i', len(b))); f.write(b); f.write(struct.pack('<i', len(rows)))
        arr = np.zeros((len(rows), 16), np.float32)
        for j, (mu, mean) in enumerate(rows):
            arr[j, :12] = mu; arr[j, 12:15] = np.clip(mean / pm, .25, 4); arr[j, 15] = 1
        f.write(arr.tobytes())
print('SI DONE', len(recs), 'kinds', sum(len(r[1]) for r in recs), 'inst', f'{time.time() - t0:.0f}s', flush=True)
