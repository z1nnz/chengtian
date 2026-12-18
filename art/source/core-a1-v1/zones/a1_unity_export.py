# 12/18 A1 青溪村 → Unity（改自 core-d2-v1/d2_unity_export.py）。village_zones.py 的 uexp 旗標在 SHOTS 定義好之後 exec。
#   不存檔；只把模型、貼圖、A1_layout.json 寫到 exp_out（預設 a1-scene/unity_a1）。
#   原型：同一個網格被 3 個以上物件用到（草、花、石頭、竹…）→ 匯出一次＋三級 LOD，位置寫進 JSON。
#   其他物件每 50 m 一格合併，分兩組：
#     密的（葉子、草、花，平均三角形小）→ 顏色烘進頂點色
#     疏的（牆、屋瓦、地面、石板，平均三角形大）→ 新 UV＋烘一張底色貼圖（頂點色會糊掉貼圖細節）
#   每格也做 LOD1、LOD2。烘焙用「選取到作用中」：從原物件（原本的 UV、材質）投到合併後的新網格。
#   旗標：exp_only=<格子 x_y,...> 或原型名片段；exp_out=<資料夾>；noproto；nocell
import collections, os, time, json, math, random
from mathutils import Matrix, Vector, Euler

OUT = next((a[8:] for a in AV if a.startswith('exp_out=')), 'D:/chengtian/4-素材與快取/a1-scene/unity_a1')
ONLY_ = next((a[9:].split(',') for a in AV if a.startswith('exp_only=')), None)
os.makedirs(OUT, exist_ok=True)
CELL = 50.0
CAP_UNIQUE = 250000        # 單一獨立物件最多面數
CAP_PROTO = 60000          # 原型 LOD0 最多面數
CAP_CELL = {'d': 1500000, 's': 1000000}   # 每格合併後最多面數（Decimate 依誤差減，平的地方先減）
CAP_SPECIAL = {'CrownLeaves': 1500000, 'CrownWood': 600000}   # 大樟樹（玩家最常看的主角）
SPARSE = .004              # 平均每個三角形面積 > 這個（m²）→ 用貼圖
SKIP = ('zone_cam',)
t0 = time.time()
sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'GPU'
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x in pf.devices: x.use = x.type == 'OPTIX'
except Exception as e: print('DEV', e)
sc.render.bake.use_selected_to_active = False; sc.render.bake.cage_extrusion = .03; sc.render.bake.max_ray_distance = .12; sc.render.bake.margin = 4

C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # Blender (x,y,z) → Unity (x,z,y)，跟 D2 一樣（bakeAxisConversion=true）
Ci = C.inverted()


def to_unity(mw):
    loc, rot, scl = (C @ mw @ Ci).decompose()
    return [round(loc.x, 4), round(loc.y, 4), round(loc.z, 4)], [round(rot.x, 6), round(rot.y, 6), round(rot.z, 6), round(rot.w, 6)], [round(scl.x, 4), round(scl.y, 4), round(scl.z, 4)]


# 烘焙前把 AirFog（距離霧）拆掉：它看的是鏡頭距離，烘出來顏色會變淡；遊戲裡由 Unity 的霧負責
nf = 0
for m in bpy.data.materials:
    if not m.node_tree: continue
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'GROUP' and n.node_tree and n.node_tree.name.startswith('AirFog'):
            src = next((l.from_socket for i in n.inputs if i.type == 'SHADER' for l in i.links), None)
            outs = [l.to_socket for o_ in n.outputs for l in o_.links]
            if src:
                for t in outs: nt.links.new(src, t)
                nt.nodes.remove(n); nf += 1
print('UX airfog removed', nf, flush=True)

_SHOWN = set()
def show(objs):
    """只讓這些物件留在場景裡（其他全部關掉）：烘焙和修改器計算才不會載入整座村子（會吃到 60 GB 以上）。"""
    global dg
    want_ = {o.name for o in objs}
    for n in list(_SHOWN - want_):
        o = bpy.data.objects.get(n)
        if o: o.hide_viewport = True; o.hide_render = True
    for o in objs: o.hide_viewport = False; o.hide_render = False
    _SHOWN.clear(); _SHOWN.update(want_)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()


def ntri(me): return sum(len(p.vertices) - 2 for p in me.polygons)


def area_tri(o):
    me = o.data; t = ntri(me)
    if not t: return 0, 0
    s = o.matrix_world.to_scale(); k = abs(s.x * s.y + s.y * s.z + s.x * s.z) / 3
    return sum(p.area for p in me.polygons) * k, t


def is_volume(o):
    ms = [s.material for s in o.material_slots if s.material]
    return bool(ms) and all(m.node_tree and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].links and not n.inputs['Surface'].links for n in m.node_tree.nodes) for m in ms)


def realize(objs, name, base_inv=None):
    """合併成一個網格（含修改器）；base_inv=None 用世界座標。"""
    show(objs); bm_all = bmesh.new(); mats = []
    for o in objs:
        ev = o.evaluated_get(dg)
        try: m = ev.to_mesh()
        except Exception: continue
        if not m or not m.polygons: ev.to_mesh_clear(); continue
        mw = o.matrix_world if base_inv is None else base_inv @ o.matrix_world
        ra = next((u for u in m.uv_layers if u.active_render), None)
        for u in list(m.uv_layers):
            if u != ra: m.uv_layers.remove(u)
        if ra: ra.name = 'UVMap'
        else: m.uv_layers.new(name='UVMap')
        tb = bmesh.new(); tb.from_mesh(m); tb.transform(mw)
        if mw.determinant() < 0: bmesh.ops.reverse_faces(tb, faces=tb.faces)
        off = len(mats); mats += [s.material for s in o.material_slots] or [None]
        for f in tb.faces: f.material_index = min(f.material_index, max(len(o.material_slots) - 1, 0)) + off
        tmp = bpy.data.meshes.new('tmp'); tb.to_mesh(tmp); tb.free(); ev.to_mesh_clear()
        bm_all.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name); bm_all.to_mesh(me); bm_all.free()
    for u in list(me.uv_layers):
        if u.name != 'UVMap': me.uv_layers.remove(u)
    for m_ in mats: me.materials.append(m_)      # 原本的頂點顏色留著（樹葉等材質會用到）
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    show([])      # 來源關掉，烘焙時場景裡只有合併後的這一個
    return ob


def reduce_to(ob, target):
    tri = ntri(ob.data)
    if tri <= target: return
    dm = ob.modifiers.new('dec', 'DECIMATE'); dm.ratio = max(target / tri, .004)
    with bpy.context.temp_override(object=ob, active_object=ob): bpy.ops.object.modifier_apply(modifier='dec')
    tri = ntri(ob.data)
    if tri <= target * 1.3: return
    # 很多分開的小葉片減不下去 → 隨機拿掉一部分小島，大的（樹幹、粗枝）留著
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
    kill = [f for i, fs in enumerate(isl_) if i >= big_n and rr.random() > keep_p for f in fs]
    bmesh.ops.delete(bm_, geom=kill, context='FACES'); bm_.to_mesh(ob.data); bm_.free()


def select_only(objs, active):
    for x in bpy.context.selected_objects: x.select_set(False)
    for x in objs: x.hide_set(False); x.hide_viewport = False; x.select_set(True)
    active.select_set(True); bpy.context.view_layer.objects.active = active


def bake_vcol(target, sources=None):
    me = target.data
    a = me.color_attributes.new('UXBake', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = a   # 烘到這組；算圖用的還是原本那組
    select_only([], target)
    try: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='VERTEX_COLORS', use_selected_to_active=False)
    except Exception as e: print('UX bake vcol fail', target.name, e, flush=True)
    for c_ in list(me.color_attributes):
        if c_.name != 'UXBake': me.color_attributes.remove(c_)
    me.color_attributes.active_color = me.color_attributes['UXBake']
    try: me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception: pass
    if me.uv_layers.get('UVMap'): me.uv_layers.remove(me.uv_layers['UVMap'])


def bake_tex(target, sources, size, path):
    """新 UV（Bake）攤平 → 原本的材質照舊用 UVMap 取色 → 烘到一張貼圖；最後只留 Bake 那組 UV。"""
    me = target.data
    if not me.uv_layers.get('UVMap'): me.uv_layers.new(name='UVMap')
    me.uv_layers['UVMap'].active_render = True
    uv = me.uv_layers.new(name='Bake'); me.uv_layers.active = uv
    select_only([], target)
    with bpy.context.temp_override(object=target, active_object=target, selected_objects=[target], selected_editable_objects=[target]):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.003, area_weight=0.0, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers.active = me.uv_layers['Bake']; me.uv_layers['UVMap'].active_render = True
    img = bpy.data.images.new(os.path.basename(path)[:-4], size, size, alpha=False)
    added = []
    for m in {m for m in me.materials if m}:
        if not m.use_nodes: m.use_nodes = True
        nt = m.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
        un = nt.nodes.new('ShaderNodeUVMap'); un.uv_map = 'Bake'; nt.links.new(un.outputs[0], tn.inputs[0])
        nt.nodes.active = tn; added.append((m, tn, un))
    if None in list(me.materials) or not me.materials:
        dm = bpy.data.materials.new('UX_default'); dm.use_nodes = True; tn = dm.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = img; dm.node_tree.nodes.active = tn
        for k, m in enumerate(me.materials):
            if m is None: me.materials[k] = dm
        if not me.materials: me.materials.append(dm)
    try: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='IMAGE_TEXTURES', use_selected_to_active=False, margin=4)
    except Exception as e: print('UX bake tex fail', target.name, e, flush=True)
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    for m, tn, un in added: m.node_tree.nodes.remove(tn); m.node_tree.nodes.remove(un)
    bpy.data.images.remove(img)
    me.uv_layers.remove(me.uv_layers['UVMap'])
    for c_ in list(me.color_attributes): me.color_attributes.remove(c_)


def leafy(m):
    """帶透明的葉片貼圖材質（樹葉、草葉、綠籬片…）：回傳 alpha 的來源 (kind, socket/值)；不是就 None。"""
    if not m or not m.node_tree or not any(n.type == 'TEX_IMAGE' and n.image for n in m.node_tree.nodes): return None
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED' and (n.inputs['Alpha'].links or n.inputs['Alpha'].default_value < .999): return 'P'
        if n.type == 'BSDF_TRANSPARENT' and any(l for o in n.outputs for l in o.links): return 'T'
    return None


def alpha_socket(nt):
    """在材質裡接出「透明度」：回傳一個輸出 socket（或常數）。"""
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED' and (n.inputs['Alpha'].links or n.inputs['Alpha'].default_value < .999):
            return n.inputs['Alpha'].links[0].from_socket if n.inputs['Alpha'].links else n.inputs['Alpha'].default_value
    for n in nt.nodes:
        if n.type == 'MIX_SHADER':
            a_, b_ = n.inputs[1], n.inputs[2]
            ta = a_.links and a_.links[0].from_node.type == 'BSDF_TRANSPARENT'; tb = b_.links and b_.links[0].from_node.type == 'BSDF_TRANSPARENT'
            if ta or tb:
                f = n.inputs[0]
                src = f.links[0].from_socket if f.links else None
                if src is None: return f.default_value if ta else 1 - f.default_value
                if tb:
                    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; nt.links.new(src, inv.inputs[1]); _tmp_nodes.append((nt, inv)); return inv.outputs[0]
                return src
    return 1.0


_tmp_nodes = []
def bake_leaf(target, size, path):
    """葉片：用原本的 UV（葉片卡都疊在同一張葉子貼圖上）烘底色，再烘透明度，合成一張 RGBA。"""
    real = target
    # 幾十萬片葉子都疊在同一塊 UV 上，全部畫一遍很慢 → 隨機留 400 片當樣本來烘（結果一樣）
    pm = target.data.copy(); bm_ = bmesh.new(); bm_.from_mesh(pm); bm_.faces.ensure_lookup_table()
    if len(bm_.faces) > 400:
        keep = set(random.Random(3).sample(range(len(bm_.faces)), 400))
        bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if f.index not in keep], context='FACES')
    bm_.to_mesh(pm); bm_.free()
    target = bpy.data.objects.new(real.name + '_bk', pm); sc.collection.objects.link(target)
    me = target.data
    if not me.uv_layers.get('UVMap'): me.uv_layers.new(name='UVMap')
    me.uv_layers.active = me.uv_layers['UVMap']; me.uv_layers['UVMap'].active_render = True
    select_only([], target)
    imgs = []
    for kind in ('col', 'alpha'):
        img = bpy.data.images.new(os.path.basename(path)[:-4] + kind, size, size, alpha=False, float_buffer=False)
        if kind == 'alpha': img.colorspace_settings.name = 'Non-Color'
        added = []; rel = []
        for m in {m for m in me.materials if m}:
            nt = m.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn; added.append((nt, tn))
            if kind == 'alpha':
                out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) or next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
                old = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].links else None
                em = nt.nodes.new('ShaderNodeEmission'); added.append((nt, em)); a_ = alpha_socket(nt)
                if isinstance(a_, float): em.inputs['Color'].default_value = (a_, a_, a_, 1)
                else: nt.links.new(a_, em.inputs['Color'])
                nt.links.new(em.outputs[0], out.inputs['Surface']); rel.append((nt, out, old))
        try:
            if kind == 'col': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='IMAGE_TEXTURES', use_selected_to_active=False, margin=2)
            else: bpy.ops.object.bake(type='EMIT', target='IMAGE_TEXTURES', use_selected_to_active=False, margin=2)
        except Exception as e: print('UX bake leaf fail', target.name, kind, e, flush=True)
        for nt, out, old in rel:
            if old: nt.links.new(old, out.inputs['Surface'])
        for nt, n in added + _tmp_nodes: nt.nodes.remove(n)
        _tmp_nodes.clear(); imgs.append(img)
    import numpy as np
    c = np.empty(size * size * 4, np.float32); imgs[0].pixels.foreach_get(c)
    a = np.empty(size * size * 4, np.float32); imgs[1].pixels.foreach_get(a)
    c = c.reshape(-1, 4); c[:, 3] = a.reshape(-1, 4)[:, 0]
    out = bpy.data.images.new(os.path.basename(path)[:-4], size, size, alpha=True); out.alpha_mode = 'STRAIGHT'
    out.pixels.foreach_set(c.ravel()); out.filepath_raw = path; out.file_format = 'PNG'; out.save()
    for im in imgs + [out]: bpy.data.images.remove(im)
    drop(target); me = real.data
    for u in list(me.uv_layers):
        if u.name != 'UVMap': me.uv_layers.remove(u)
    for c_ in list(me.color_attributes): me.color_attributes.remove(c_)


def split_by_material(ob):
    """合併後的網格依材質拆開（每個葉片材質要自己一張貼圖）。回傳 [(物件, 材質)]。"""
    me = ob.data; out = []
    for k, m in enumerate(me.materials):
        bm_ = bmesh.new(); bm_.from_mesh(me)
        bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if f.material_index != k], context='FACES')
        if not bm_.faces: bm_.free(); continue
        for f in bm_.faces: f.material_index = 0
        nm_ = bpy.data.meshes.new(f'{ob.name}_{k}'); bm_.to_mesh(nm_); bm_.free()
        while len(nm_.materials): nm_.materials.pop()
        nm_.materials.append(m)
        o2 = bpy.data.objects.new(f'{ob.name}_{k}', nm_); sc.collection.objects.link(o2); out.append((o2, m))
    drop(ob); return out


def is_leafy_obj(o): return any(leafy(s.material) for s in o.material_slots)


def export_leafy(objs, base, ratios, base_inv=None):
    """有葉片材質的一組物件：依材質拆開；葉片 → 原 UV＋RGBA 貼圖，其他 → 頂點色。回傳 [rec]（每片一個）。"""
    ob = realize(objs, base, base_inv=base_inv); recs = []
    for k, (o2, m) in enumerate(split_by_material(ob)):
        nm = f'{base}_m{k}'; rec = {'tris': ntri(o2.data)}
        if leafy(m):
            print('UX  leafy part', nm, ntri(o2.data), f'{time.time() - t0:.0f}s', flush=True); reduce_to(o2, CAP_PROTO * 4); print('UX  reduced', ntri(o2.data), f'{time.time() - t0:.0f}s', flush=True); fn = nm + '_Albedo.png'; bake_leaf(o2, 1024 if base_inv is not None and ntri(o2.data) < 4000 else 2048, os.path.join(OUT, fn)); rec['albedo'] = fn; rec['cut'] = 1
        else:
            reduce_to(o2, CAP_PROTO * 4); bake_vcol(o2)
        rec['lods'] = lods_of(o2, nm, ratios); rec['fbx'] = rec['lods'][0]; rec['tris'] = ntri(o2.data); drop(o2); recs.append(rec)
    return recs


def export_fbx(ob, path):
    select_only([], ob)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', use_mesh_modifiers=False,
                             add_leaf_bones=False, bake_anim=False, path_mode='STRIP', colors_type='SRGB', apply_scale_options='FBX_SCALE_ALL')


def lods_of(ob, base, ratios, minimum=200):
    """LOD0 = ob；之後每級複製一份減面（頂點色／UV 會跟著保留）。回傳檔名清單。"""
    files = [base + '.fbx']; export_fbx(ob, os.path.join(OUT, files[0])); t = ntri(ob.data)
    for li, r in enumerate(ratios, 1):
        if t * r < minimum: break
        lo = ob.copy(); lo.data = ob.data.copy(); sc.collection.objects.link(lo)
        reduce_to(lo, int(t * r)); fn = f'{base}_LOD{li}.fbx'; export_fbx(lo, os.path.join(OUT, fn)); files.append(fn)
        me_ = lo.data; bpy.data.objects.remove(lo); bpy.data.meshes.remove(me_)
    return files


def drop(ob):
    me_ = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me_)


def safe(s): return ''.join(ch if ch.isalnum() or ch in '_-' else '_' for ch in s)


def tex_size(area, near):
    px = math.sqrt(max(area, 1)) * (90 if near else 45)      # 約每公尺 90 像素（近村）／45（外圍）
    return 4096 if px > 3000 else 2048 if px > 1400 else 1024 if px > 700 else 512


vis = [o for o in sc.objects if not o.hide_render and o.type in ('MESH', 'CURVE') and not o.name.startswith(SKIP)]
vis = [o for o in vis if not is_volume(o) and not o.name.startswith(('ZONE_W2_Foam',)) and not any(s_.material and s_.material.name.startswith(('V_Foam', 'ZN03_Foam')) for s_ in o.material_slots)]
print('UX visible', len(vis), flush=True)
for o in sc.objects:
    if o.type not in ('LIGHT', 'CAMERA'): o.hide_viewport = True; o.hide_render = True
bpy.context.view_layer.update(); print('UX hidden all', f'{time.time() - t0:.0f}s', flush=True)
layout = {'prototypes': [], 'instances': [], 'cells': [], 'cameras': [], 'notes': []}

# ---------------------------------------------------------------- 1) 原型
users = collections.defaultdict(list)
for o in vis:
    if o.type == 'MESH' and not any(md.type in ('NODES',) for md in o.modifiers): users[o.data.name].append(o)
protos = {k: v for k, v in users.items() if len(v) >= 3}
proto_objs = {o.name for v in protos.values() for o in v}
if 'noproto' not in AV:
    for pi, (mname, us) in enumerate(sorted(protos.items(), key=lambda kv: -len(kv[1]))):
        nm = 'A1P_' + safe(mname)
        if ONLY_ and not any(k in nm for k in ONLY_): continue
        if (os.path.exists(os.path.join(OUT, nm + '.fbx')) or os.path.exists(os.path.join(OUT, nm + '_m0.fbx'))) and 'redo' not in AV:   # 中斷後接著做
            layout['prototypes'].append({'name': nm, 'skip': 1}); continue
        src = us[0]; inv = src.matrix_world.inverted()
        if is_leafy_obj(src):
            for k, rec in enumerate(export_leafy([src], nm, (.15, .04), base_inv=inv)):
                rec.update({'name': f'{nm}_m{k}', 'count': len(us)}); layout['prototypes'].append(rec)
                for u in us:
                    p, r, s_ = to_unity(u.matrix_world); layout['instances'].append({'proto': rec['name'], 'pos': p, 'rot': r, 'scl': s_})
            print('UX proto leafy', pi, nm, len(us), f'{time.time() - t0:.0f}s', flush=True); continue
        ob = realize([src], nm, base_inv=inv)
        reduce_to(ob, CAP_PROTO)
        ar, t = area_tri(src); sparse = t and ar / t > SPARSE
        rec = {'name': nm, 'count': len(us), 'tris': ntri(ob.data)}
        if sparse:
            fn = nm + '_Albedo.png'; bake_tex(ob, [src], tex_size(ar, True) // 2, os.path.join(OUT, fn)); rec['albedo'] = fn
        else: bake_vcol(ob, [src])
        rec['lods'] = lods_of(ob, nm, (.15, .04)); rec['fbx'] = rec['lods'][0]
        drop(ob); layout['prototypes'].append(rec)
        for u in us:
            p, r, s_ = to_unity(u.matrix_world); layout['instances'].append({'proto': nm, 'pos': p, 'rot': r, 'scl': s_})
        print('UX proto', pi, nm, len(us), rec['tris'], 'tex' if sparse else 'vcol', f'{time.time() - t0:.0f}s', flush=True)

# ---------------------------------------------------------------- 2) 每 50 m 一格
if 'nocell' not in AV:
    cells = collections.defaultdict(lambda: {'d': [], 's': [], 'a': [], 'big': []})
    for o in vis:
        if o.name in proto_objs: continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; c = sum(bb, Vector()) / 8
        key = (math.floor(c.x / CELL), math.floor(c.y / CELL))
        ar, t = area_tri(o) if o.type == 'MESH' else (0, 1000)
        lim = next((v for k, v in CAP_SPECIAL.items() if o.name.startswith(k)), CAP_UNIQUE)
        if o.type == 'MESH' and is_leafy_obj(o): cells[key]['a'].append(o)
        elif t > lim: cells[key]['big'].append((o, lim))
        else: cells[key]['s' if t and ar / t > SPARSE else 'd'].append(o)
    print('UX cells', len(cells), f'{time.time() - t0:.0f}s', flush=True)
    for key, g in sorted(cells.items()):
        ck = f'{key[0]}_{key[1]}'
        if ONLY_ and ck not in ONLY_: continue
        near = math.hypot((key[0] + .5) * CELL, (key[1] + .5) * CELL + 40) < 120
        for kind in ('d', 's'):
            objs = g[kind]
            if not objs: continue
            nm = f'A1C_{ck}_{kind}'
            if os.path.exists(os.path.join(OUT, nm + '.fbx')) and 'redo' not in AV: layout['cells'].append({'fbx': nm + '.fbx', 'skip': 1}); continue
            ob = realize(objs, nm); t_ = ntri(ob.data); reduce_to(ob, CAP_CELL[kind]); rec = {'fbx': nm + '.fbx', 'objects': len(objs), 'tris': ntri(ob.data), 'from': t_, 'cell': ck}
            if kind == 's':
                ar = sum(area_tri(o)[0] for o in objs); fn = nm + '_Albedo.png'; rec['albedo'] = fn
                bake_tex(ob, objs, tex_size(ar, near), os.path.join(OUT, fn))
            else: bake_vcol(ob, objs)
            rec['lods'] = lods_of(ob, nm, (.25, .06)); drop(ob); layout['cells'].append(rec)
            print('UX cell', nm, len(objs), rec['tris'], f'{time.time() - t0:.0f}s', flush=True)
        if g['a']:
            nm = f'A1C_{ck}_a'
            if not (os.path.exists(os.path.join(OUT, nm + '_m0.fbx')) and 'redo' not in AV):
                for rec in export_leafy(g['a'], nm, (.25, .06)): rec['cell'] = ck; layout['cells'].append(rec)
                print('UX cell leafy', nm, len(g['a']), f'{time.time() - t0:.0f}s', flush=True)
        for o, lim in g['big']:
            nm = 'A1B_' + safe(o.name)
            if os.path.exists(os.path.join(OUT, nm + '.fbx')) and 'redo' not in AV: layout['cells'].append({'fbx': nm + '.fbx', 'skip': 1}); continue
            ob = realize([o], nm); t_ = ntri(ob.data); reduce_to(ob, lim)
            ar, t = area_tri(o); rec = {'fbx': nm + '.fbx', 'objects': 1, 'tris': ntri(ob.data), 'decimatedFrom': t_, 'cell': ck}
            if t and ar / t > SPARSE:
                fn = nm + '_Albedo.png'; bake_tex(ob, [o], tex_size(ar, near), os.path.join(OUT, fn)); rec['albedo'] = fn
            else: bake_vcol(ob, [o])
            rec['lods'] = lods_of(ob, nm, (.2, .05)); drop(ob); layout['cells'].append(rec)
            print('UX big', nm, t_, '->', rec['tris'], f'{time.time() - t0:.0f}s', flush=True)

# ---------------------------------------------------------------- 3) 鏡頭、太陽、天空
for k, (loc, tg, lens) in SHOTS.items():
    if not k.startswith('D_'): continue
    ul = C @ Vector(loc).to_4d(); ut = C @ Vector(tg).to_4d()
    vfov = 2 * math.degrees(math.atan((36 * 900 / 1600) / 2 / lens))
    layout['cameras'].append({'name': k[2:], 'pos': [ul.x, ul.y, ul.z], 'target': [ut.x, ut.y, ut.z], 'vfov': vfov})
sun = next((o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN' and not o.hide_render), None)
if sun:
    d = sun.matrix_world.to_3x3() @ Vector((0, 0, -1)); layout['sunDir'] = [d.x, d.z, d.y]
    layout['sunColour'] = list(sun.data.color); layout['sunEnergy'] = sun.data.energy
    print('UX sun', sun.name, [round(v, 3) for v in d], sun.data.energy, flush=True)
layout['fogColour'] = [.70, .78, .86]; layout['skyColour'] = [.52, .68, .88]
layout['notes'].append('A1 v1: vertex colour for dense meshes, baked albedo atlas for sparse ones; AirFog removed before bake; volumes (smoke, fog) not exported')
old = os.path.join(OUT, 'A1_layout.json')
if os.path.exists(old) and 'fresh' not in AV:   # 分段跑、中斷後接著做：合併進舊的
    prev = json.load(open(old, encoding='utf-8'))
    for k in ('prototypes', 'cells'):
        mine = {r.get('name', r.get('fbx')) for r in layout[k] if not r.get('skip')}
        layout[k] = [r for r in prev.get(k, []) if r.get('name', r.get('fbx')) not in mine] + [r for r in layout[k] if not r.get('skip')]
    mine = {r['name'] for r in layout['prototypes']}
    newp = {i['proto'] for i in layout['instances']}
    layout['instances'] = [i for i in prev.get('instances', []) if i['proto'] not in newp] + layout['instances']
else:
    for k in ('prototypes', 'cells'): layout[k] = [r for r in layout[k] if not r.get('skip')]
json.dump(layout, open(old, 'w', encoding='utf-8'))
print('UX DONE', len(layout['prototypes']), 'protos', len(layout['instances']), 'inst', len(layout['cells']), 'cells', f'{time.time() - t0:.0f}s', flush=True)
