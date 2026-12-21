# 12/18 廣場擴大（他說攤販還是擠 → 房子往外移、廣場變大）。village_zones.py 的 plaza2 旗標，從 l56 接著做。
#   廣場周圍 7 間房子連同附屬物（房子範圍外擴 2 m 內的東西：招牌、燈籠、煙囪、藤、門口雜物…）沿廣場中心往外推 D 公尺，高度跟著地面。
#   石板地、裂縫草、彩旗繩：半徑 13 m 以內不動（大樹、石圍牆），13→24 m 漸漸外推到 D，24 m 以外整個外推 D。
#   攤子、廣場小物件照同樣的比例移位置；新空出來的地上原本的草叢、路邊雜草關掉（不刪），地被網格挖掉。
import math, re
from mathutils import Vector as _V, Matrix as _M
D = float(next((a[3:] for a in AV if a.startswith('pd=')), 3.5))
C0 = _V((0, -6)); R0, R1 = 13.0, 24.0
HOUSES = ['HOUSE_廣場東 茶屋', 'HOUSE_廣場東北 老夫婦', 'HOUSE_廣場東南 陶器店', 'HOUSE_廣場西 小屋', 'HOUSE_廣場西南 店屋', 'HOUSE_樹後 L 院', 'HOUSE_樹後 兩層店住']
def f(r): return r if r < R0 else r + D * (r - R0) / (R1 - R0) if r < R1 else r + D
def remap(p):
    v = p.xy - C0; r = v.length
    if r < 1e-6: return p.copy()
    q = C0 + v * (f(r) / r); return _V((q.x, q.y, p.z))
def _rt(o):
    while o.parent: o = o.parent
    return o
def ctr(o): return sum((o.matrix_world @ _V(c) for c in o.bound_box), _V()) / 8
BIG = lambda o: max(o.dimensions.x, o.dimensions.y) > 30
FIXED = ('PZ', 'PLAZA', 'Crown', 'Creek', 'Ground', 'V_Ground', 'V_Hills', 'V_Road', 'V_Bank', 'V_Flower', 'ZONE_EAST_V', 'ZONE_EAST_Road', 'ZONE_P4', 'ZONE_ISL', 'V_Rapids', 'V_Creek', 'Haze', 'zone_cam')
bpy.context.view_layer.update()
# 1) 每間房子的範圍（房子自己的座標系，所有子物件的外框）
HZ = {}
for hn in HOUSES:
    h = bpy.data.objects.get(hn)
    if not h: print('PL2 missing', hn, flush=True); continue
    iv = h.matrix_world.inverted(); b = [1e9, -1e9, 1e9, -1e9]
    for o in [h] + list(h.children_recursive):
        if o.type != 'MESH' or o.hide_render or max(o.dimensions) > 16: continue      # 很長的東西（繩子、彩旗）不算房子範圍
        for c in o.bound_box:
            p = iv @ (o.matrix_world @ _V(c)); b = [min(b[0], p.x), max(b[1], p.x), min(b[2], p.y), max(b[3], p.y)]
    hp = h.matrix_world.translation; v = (hp.xy - C0).normalized(); new = hp.xy + v * D
    dz = ground_z(new.x, new.y) - ground_z(hp.x, hp.y)
    HZ[hn] = (h, iv, b, _V((v.x * D, v.y * D, dz))); print('PL2 zone', hn[6:], [round(x, 1) for x in b], flush=True)
def in_zone(c, iv, b, m):
    p = iv @ c; return b[0] - m < p.x < b[1] + m and b[2] - m < p.y < b[3] + m
# 2) 要跟著房子走的：房子本身（根物件）＋範圍外擴 2 m 內、不是地面／廣場／攤子的其他根物件
carry = {hn: [h] for hn, (h, iv, b, d) in HZ.items()}; taken = set(HZ)
roots = {}
for o in bpy.data.objects:
    if o.hide_render or o.type not in ('MESH', 'EMPTY', 'VOLUME', 'LIGHT', 'CURVE'): continue
    r = _rt(o)
    if r.name in taken or r.name.startswith(FIXED) or r.name.startswith(('MARKET', 'HOUSE', 'ANNEX')) or (o.type == 'MESH' and BIG(o)): continue
    roots.setdefault(r.name, r)
for rn, r in roots.items():
    objs = [r] + list(r.children_recursive); ms = [o for o in objs if o.type == 'MESH' and not o.hide_render]
    c = sum((ctr(o) for o in ms), _V()) / len(ms) if ms else r.matrix_world.translation
    if (c.xy - C0).length < 15: continue          # 大樹、石圍牆、長椅一帶絕對不動
    for hn, (h, iv, b, d) in HZ.items():
        if in_zone(c, iv, b, 2.0): carry[hn].append(r); taken.add(rn); break
nm_ = 0
for hn, rs in carry.items():
    d = HZ[hn][3]
    for r in rs: r.matrix_world = _M.Translation(d) @ r.matrix_world; nm_ += 1
bpy.context.view_layer.update()
print('PL2 carried', {hn[6:]: len(rs) for hn, rs in carry.items()}, flush=True)
# 3) 石板地、裂縫草、廣場邊石、彩旗繩：逐點外推
nv = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    r = _rt(o).name
    if not (r.startswith(('PLAZA',)) or o.name.startswith(('PZ_',)) or 'Lines' in r): continue
    if not BIG(o) and 'Lines' not in r:      # 廣場上的小物件：整個移位置
        c = ctr(o); n = remap(c); o.matrix_world = _M.Translation(n - c) @ o.matrix_world; continue
    if o.data.users > 1: o.data = o.data.copy()
    M = o.matrix_world; Mi = M.inverted()
    for v in o.data.vertices: v.co = Mi @ remap(M @ v.co)
    nv += len(o.data.vertices)
# 4) 攤子、地攤：整組照比例移位置（彩旗繩上面已經逐點處理）
ns = 0
for o in bpy.data.objects:
    if o.parent is None and o.name.startswith(('MARKET_', 'MARKETP_')) and 'Lines' not in o.name:
        c = o.matrix_world.translation.copy(); n = remap(c); o.matrix_world = _M.Translation(n - c) @ o.matrix_world; ns += 1
bpy.context.view_layer.update()
# 5) 新變成廣場的那一圈（半徑 23.5 → 24+D+0.5）：原本的草叢、雜草、小石頭關掉；地被網格挖掉
RA, RB = R1 - .5, R1 + D + .6
NEWIV = [(h.matrix_world.inverted(), b) for hn, (h, iv, b, d) in HZ.items()]
def in_new_houses(c): return any(in_zone(c, iv2, b, .3) for iv2, b in NEWIV)
hid = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or BIG(o): continue
    r = _rt(o).name
    if r in taken or r.startswith(FIXED) or r.startswith(('MARKET', 'HOUSE', 'ANNEX')): continue
    c = ctr(o); rr = (c.xy - C0).length
    veg = re.match(r'(ZONE_VERGE|ZONE_LAWN|ZONE_R3_(Tuft|Rock|Shrub|Flower)|GREEN|ZONE_D2_Br(Tuft|Rock)|V_Weed|V_Tuft|ZONE_GRASS|ZONE_FLW)', r)
    if (RA < rr < RB and veg) or in_new_houses(c):
        o.hide_render = True; o.hide_viewport = True; hid += 1
cut = []
for nm in ('V_Ground2', 'V_GroundCover', 'V_Ground2_E', 'V_GroundCover_E', 'ZONE_EAST_V_Ground2_E', 'ZONE_EAST_V_GroundCover_E', 'V_FlowerP', 'V_FlowerW', 'V_RoadGrass', 'ZONE_EAST_RoadGrass'):
    o = bpy.data.objects.get(nm)
    if not o: continue
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
    kill = [v for v in bm.verts if (lambda w: RA - .3 < (w.xy - C0).length < RB or in_new_houses(w))(M @ v.co)]
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free(); cut.append(f'{nm}:{len(kill)}')
print('PL2 DONE moved roots', nm_, 'plaza verts', nv, 'stalls', ns, 'hidden', hid, 'cut', cut, flush=True)
