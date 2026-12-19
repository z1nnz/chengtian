# 12/18 廣場攤子離房子太近（貼住或不到 1.5 m）→ 往遠離房子的方向挪，留 1.6 m 走道；不撞別的攤子、不進大樹圍牆（半徑 12.3 m）。village_zones.py 的 gap1 旗標，從 l55 接著做
import math
from mathutils import Vector as _V, Matrix as _M
def _rt(o):
    while o.parent: o = o.parent
    return o
_H = {}; _S = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    r = _rt(o)
    if r.name.startswith(('HOUSE', 'ANNEX')): _H.setdefault(r.name, [r, []])[1].append(o)
    elif r.name.startswith(('MARKET_', 'MARKETP_')) and 'Lines' not in r.name and r.name != 'MARKETP_08_FlagIndigo': _S.setdefault(r.name, [r, []])[1].append(o)
def _fp(root, objs):
    iv = root.matrix_world.inverted(); b = [1e9, -1e9, 1e9, -1e9]
    for o in objs:
        for c in o.bound_box:
            p = iv @ (o.matrix_world @ _V(c)); b = [min(b[0], p.x), max(b[1], p.x), min(b[2], p.y), max(b[3], p.y)]
    M = root.matrix_world; return [(M @ _V((x, y, 0))).xy for x, y in ((b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3]))]
def _sd(p, a, b):
    d = b - a; t = max(0, min(1, (p - a).dot(d) / max(d.length_squared, 1e-9))); return (p - a - d * t).length
def _in(p, P):
    c = False
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x: c = not c
    return c
def _pd(A, B):
    if any(_in(p, B) for p in A) or any(_in(p, A) for p in B): return 0.0
    return min(min(_sd(p, B[i], B[(i + 1) % 4]) for p in A for i in range(4)), min(_sd(p, A[i], A[(i + 1) % 4]) for p in B for i in range(4)))
HF = {k: _fp(*v) for k, v in _H.items()}
NEED = 1.6; moved = []
for it in range(6):
    SF = {k: _fp(*v) for k, v in _S.items()}; worst = []
    for k, F in SF.items():
        g, hk = min((_pd(F, H), h) for h, H in HF.items())
        if g < NEED - .05: worst.append((g, k, hk))
    if not worst: break
    for g, k, hk in worst:
        F = SF[k]; c = sum(F, _V((0, 0))) / 4; H = HF[hk]; hc = sum(H, _V((0, 0))) / 4
        # 遠離房子最近的那一邊（邊的法線方向），而不是房子中心
        best = min(((_sd(c, H[i], H[(i + 1) % 4]), i) for i in range(4)))[1]; a, b = H[best], H[(best + 1) % 4]
        nrm = _V((-(b - a).y, (b - a).x)).normalized()
        if nrm.dot(c - (a + b) / 2) < 0: nrm = -nrm
        step = (NEED - g) + .1
        r = _S[k][0]; r.matrix_world = _M.Translation((nrm.x * step, nrm.y * step, 0)) @ r.matrix_world
        bpy.context.view_layer.update(); moved.append((k, round(g, 2), round(step, 2)))
SF = {k: _fp(*v) for k, v in _S.items()}
rep = []
for k, F in SF.items():
    g = min(_pd(F, H) for H in HF.values()); o_ = min((_pd(F, G) for k2, G in SF.items() if k2 != k), default=9)
    c = sum(F, _V((0, 0))) / 4; ring = min((p - _V((0, -6))).length for p in F)
    if g < 1.5 or o_ < .4 or ring < 12.3: rep.append((k, round(g, 2), round(o_, 2), round(ring, 1)))
fi = bpy.data.objects.get('MARKETP_08_FlagIndigo')
if fi: print('GAP flag', [(c.name, c.type, tuple(round(v, 1) for v in c.dimensions)) for c in fi.children][:8], tuple(round(v, 1) for v in fi.matrix_world.translation), flush=True)
print('GAP moved', moved, flush=True); print('GAP still tight (house gap, other stall gap, ring dist)', rep, flush=True)
