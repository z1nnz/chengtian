# 12/18 主路石板：村口石燈到廣場（設計圖 E1、OV3 是石板路），中間鋪滿、兩邊漸疏露土。village_zones.py 的 pave4 旗標，從 l54 接著做
import random as _r4
_w = open(ZD + 'lawns.py', encoding='utf-8').read(); _d = _w[_w.index('def lib(path'):_w.index('kd = lambda')]; _w = _w[:_w.index("# 木芙蓉、柚子、樹、竹")]
exec(compile(_w.replace('-60 < x0 < 62', '-60 < x0 < 80').replace('-100 < y0 < 40', '-200 < y0 < 80'), 'lawn_defs', 'exec')); exec(compile(_d, 'lib_def', 'exec')); npz = 12000; kd = lambda w: [k for k in F_ if w in k]
R4 = _r4.Random(1251); PR_ = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); TF = [PR_[i] for i in (6, 8, 9, 11, 12, 13, 19, 21)]
from mathutils.bvhtree import BVHTree as _BT
_rm = RS.matrix_world.copy(); _rb = _BT.FromPolygons([_rm @ v.co for v in RS.data.vertices], [tuple(q.vertices) for q in RS.data.polygons])
def surf(x, y): g = ground_z(x, y); h_ = _rb.ray_cast(Vector((x, y, g + 1.5)), Vector((0, 0, -1)), 1.7); return max(g, h_[0].z) if h_[0] else g
def onroad(x, y): return _rb.ray_cast(Vector((x, y, ground_z(x, y) + 1.5)), Vector((0, 0, -1)), 1.7)[0] is not None
def blocked(x, y, r): return any(a - r < x < b + r and c - r < y < d + r for a, b, c, d, _ in BX)
def edges(y, x0):      # 路在這個 y 的左右邊
    if not onroad(x0, y): return None
    a = b = x0
    while onroad(a - .1, y) and x0 - a < 8: a -= .1
    while onroad(b + .1, y) and b - x0 < 8: b += .1
    return a, b
def paving(nm, X, y0, y1, hw, thr):
    CE = []; ny = int((y1 - y0) / .52)
    for i in range(ny):
        for j in range(-6, 7): CE.append(Vector((X(y0 + i * .52) + j * .62 + (i % 2) * .3 + R4.uniform(-.16, .16), y0 + i * .52 + R4.uniform(-.14, .14))))
    kt = KDTree(len(CE)); [kt.insert((c.x, c.y, 0), i) for i, c in enumerate(CE)]; kt.balance(); bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); ns = 0
    for a_, c in enumerate(CE):
        e = edges(c.y, X(c.y))
        if not e or not e[0] + .35 < c.x < e[1] - .35 or noise.noise(Vector((c.x * .42, c.y * .22, 13))) < thr + max(0, abs(c.x - (e[0] + e[1]) / 2) - 1.2) * .16 or blocked(c.x, c.y, .45): continue
        pl = [c + Vector(q) for q in ((-.7, -.7), (.7, -.7), (.7, .7), (-.7, .7))]
        for co, b_, ds in kt.find_range((c.x, c.y, 0), 1.5):
            if b_ == a_: continue
            d = CE[b_]; n_ = (d - c).normalized(); m_ = (c + d) / 2 - n_ * .022; out = []
            for k in range(len(pl)):
                p, q = pl[k], pl[(k + 1) % len(pl)]; dp, dq = (p - m_).dot(n_), (q - m_).dot(n_)
                if dp <= 0: out.append(p)
                if dp * dq < 0: out.append(p + (q - p) * (dp / (dp - dq)))
            pl = out
            if len(pl) < 3: break
        if len(pl) < 3: continue
        ring = []
        for k in range(len(pl)):
            p, q = pl[k], pl[(k + 1) % len(pl)]; n_ = max(1, int((q - p).length / .08))
            for t in range(n_): v = p.lerp(q, t / n_); ring.append(v + (c - v) * (.03 + .08 * max(0, noise.noise(Vector((v.x * 6, v.y * 6, a_))))))
        z0 = surf(c.x, c.y) + R4.uniform(.004, .026); tx, ty = R4.uniform(-.02, .02), R4.uniform(-.02, .02); lay = []
        for s_, z_ in ((1, -.08), (1, -.012), (.96, 0), (.65, .004)): lay.append([bm.verts.new(((u := c + (v - c) * s_).x, u.y, z0 + z_ + (u.x - c.x) * tx + (u.y - c.y) * ty + (noise.noise(Vector((u.x * 5, u.y * 5, 2))) * .009 if s_ < 1 else 0))) for v in ring])
        for r0, r1 in zip(lay, lay[1:]):
            for k in range(len(ring)): k2 = (k + 1) % len(ring); bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
        cc = bm.verts.new((c.x, c.y, z0 + .005))
        for k in range(len(ring)): bm.faces.new((lay[-1][k], lay[-1][(k + 1) % len(ring)], cc))
        ns += 1
    for f in bm.faces:
        f.smooth = True
        for l in f.loops: l[ul].uv = l.vert.co.xy
    bm.normal_update(); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials['PZ_Flag2']); me.set_sharp_from_angle(angle=.7); sc.collection.objects.link(bpy.data.objects.new(nm, me)); print('R3 paving', ns, flush=True)
RM = [(0, -22), (1, -44), (-2, -64), (0, -82), (3, -100), (1, -124)]
def XM(y):
    for (xa, ya), (xb, yb) in zip(RM, RM[1:]):
        if yb <= y <= ya: return xa + (xb - xa) * (ya - y) / (ya - yb)
    return RM[0][0] if y > RM[0][1] else RM[-1][0]
print('R4 road', [(y, [round(t, 1) for t in (edges(y, XM(y)) or (0, 0))]) for y in (-30, -50, -70, -90, -100)], flush=True)
paving('ZONE_P4_Pave', XM, -103, -29, 3, -.42); print('R4 DONE', flush=True)
