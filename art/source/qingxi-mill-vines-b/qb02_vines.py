"""QB02 wall vines (work pack 2026-12-04 B, batch 2): old vines that climb a lime-plaster wall.

The pack's order: grow the vine first, then the leaves.
  1. Stems: space colonisation on the wall plane (x along the wall, z up) from a few roots at the wall foot. Attractor points are
     scattered with clumpy noise (dense near the main runs, thin at the edges, gaps where the wall shows) and kept out of any window
     holes, so the stems branch round a window instead of across it. Radius by the pipe rule from the count of tips above each node:
     the old vine leaves the foot 2-4 cm thick and thins to a few millimetres at the tips. Every 10 cm or so on the older stems
     small rootlets grip the wall.
  2. Leaves: three-lobed (ivy-like) or heart-shaped, each a bent little mesh (folded along the midrib, tip drooping, a little twist)
     on a petiole, held out from the wall at an angle, not pressed flat. Sizes differ by two; old leaves low and dark, young ones
     at the tips small and fresh. Material kit section 8 (ct_mats.leaf_mat: midrib, side veins, dark margin, translucency).

Asset frame: the back lies flat on the wall plane y = 0, growth towards -y (front), at most 0.35 m deep; origin at the bottom centre;
x across, z up; 1 unit = 1 m. Every variant can be mirrored in x.
"""
import math, random, os, sys
import bpy, bmesh
from mathutils import Vector, noise, kdtree
KIT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(KIT_DIR, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'docs', 'standards', 'material-kit'))
import ct_mats as CT

DEPTH = .35
LAST = {}          # the last vine's numbers (build_qb02 checks read them)


def _smooth_keys(keys):
    def f(u):
        u = min(1., max(0., u))
        for (a, va), (b, vb) in zip(keys, keys[1:]):
            if u <= b:
                t = (u - a) / (b - a); t = t * t * (3 - 2 * t)
                return max(.02, va + (vb - va) * t)
        return .02
    return f


LOBED = _smooth_keys([(0., .42), (.1, .78), (.28, 1.), (.4, .72), (.48, .44), (.6, .56), (.78, .36), (1., .0)])   # three lobes
HEART = _smooth_keys([(0., .5), (.12, .95), (.3, 1.), (.55, .78), (.8, .4), (1., .0)])

# v004 (cand-1): a palmate ivy leaf laid out round its petiole, not along a strip. Outline keys (angle from the leaf axis, radius as a
# share of the length): the pointed terminal lobe, two lateral lobes, two small basal lobes and a heart-shaped sinus at the petiole.
PALM_KEYS = [(0., 1.), (.42, .52), (.9, .86), (1.38, .48), (1.85, .6), (2.3, .3), (2.6, .12)]
PALM_SPAN = 2.6
PALM_PERIOD = .9 / (2 * PALM_SPAN)   # the main veins (lobe tips at 0, ~.95, ~1.9 rad) one period apart in v
PALM_F, PALM_V = 48, 39       # per leaf: the petiole, an inner ring of 13 (half way, bent) and a 25-point toothed margin; 48 triangles


HEART_KEYS = [(0., 1.), (.45, .74), (1.0, .6), (1.55, .52), (2.05, .46), (2.4, .3), (2.6, .12)]   # QB02d: a pointed heart, smooth margin


def palm_outline(R, keys=PALM_KEYS, teeth=True):
    """25 (angle, radius) margin points, -span..span: the lobe tips and sinuses are the keys, a tooth (pushed out, leaning
    towards the next tip) between each pair."""
    side = []
    for (a0, r0), (a1, r1) in zip(keys, keys[1:]):
        side.append((a0, r0))
        side.append((a0 + (a1 - a0) * (.62 if teeth else .5), (r0 + r1) / 2 * (R.uniform(1.08, 1.16) if teeth else 1.06)))
    side.append(keys[-1])
    if not teeth: return [(-a, r) for a, r in reversed(side[1:])] + side
    j = [(a, r * (1. if k % 2 or k == 0 else R.uniform(.92, 1.06))) for k, (a, r) in enumerate(side)]
    return [(-a, r) for a, r in reversed(j[1:])] + j


def palm_leaf(lb, R, org, al, sd, upv, ln, fold=.3, cup=.12, droop=.2, tint=(1, 1, 1), tip=None, twist=0., heart=False):
    """One palmate leaf into a CT.LeafBuf: the centre at the petiole, a fan to the margin; radial creases (the main veins) fold
    the halves up along the midrib and cup the blade; the far part droops. UV: u = radius (0 petiole, 1 margin),
    v = .5 + angle / (2 span) (the midrib at v = .5); Tint runs from tint at the petiole to tip at the margin."""
    tip = tip or tint
    b = len(lb.V)
    out = palm_outline(R, HEART_KEYS, False) if heart else palm_outline(R)
    pts = [(0., 0.)] + [(a, r * .5) for a, r in out[::2]] + out
    for k, (a, r) in enumerate(pts):
        x = math.sin(a) * r * ln; y = math.cos(a) * r * ln
        z = abs(x) * fold - cup * (r * 2. - 1.) ** 2 * ln * .25 + cup * .25 * ln                 # the blade arches between the midrib and the margin
        an = twist * max(0., y / ln)
        p = org + al * y + sd * (x * math.cos(an) - z * math.sin(an)) + upv * (x * math.sin(an) + z * math.cos(an)) - Vector((0, 0, droop * max(0., y / ln) ** 2.2 * ln))
        lb.V.append(tuple(p)); lb.UV.append((r, .5 + a / (2 * PALM_SPAN)))
        lb.C.append((*[tint[i] * (1 - r) + tip[i] * r for i in range(3)], 1))
    I = lambda j: b + 1 + j; O = lambda j: b + 14 + j
    for j in range(12):
        lb.F.append((b, I(j), I(j + 1)))
        lb.F.append((I(j), O(2 * j), O(2 * j + 1))); lb.F.append((I(j), O(2 * j + 1), I(j + 1))); lb.F.append((I(j + 1), O(2 * j + 1), O(2 * j + 2)))


# ------------------------------------------------------------------ stems
def grow(R, w, h, roots, holes=(), n_attr=1400, infl=.36, kill=.05, step=.035, clump=1.5, seed=0., edge=.4, top=1., up=.06, trunk=None, flow=.62, zmin=.05, band=1., fan=0., open_from=None, splay=0.):
    """Space colonisation on the wall plane. Returns nodes [(x, z)] and parents. holes: [(x0, x1, z0, z1)] the stems keep out of."""
    def inhole(x, z, pad=0.):
        return any(x0 - pad < x < x1 + pad and z0 - pad < z < z1 + pad for x0, x1, z0, z1 in holes)
    A = []
    tries = 0
    while len(A) < n_attr and tries < n_attr * 40:
        tries += 1
        x, z = R.uniform(-w / 2, w / 2), R.uniform(zmin, h * band)
        if inhole(x, z, .04): continue
        if fan:                                                                       # cand-1/2: a fan from each root, narrow at the foot, wide and ragged on top
            t_ = z / h; nz = .5 + .5 * noise.noise(Vector((x * 1.7 + seed, z * 1.7, seed * .9)))
            hw = w * (.07 + fan * min(1., t_ / .62) ** 1.4) * (.75 + .5 * nz)
            if all(abs(x - r_[0]) > hw for r_ in roots): continue
            if z > h * (.7 + .3 * (.5 + .5 * noise.noise(Vector((x * 2.3 + seed, 7.7, seed))))): continue
        if z > h * (.9 + .1 * (.5 + .5 * noise.noise(Vector((x * 1.1 + seed, 3.3, seed * .3))))): continue   # a ragged top, not a clipped line
        d = .5 + .9 * noise.noise(Vector((x * clump + seed, z * clump, seed * .7)))
        d *= min(1., (w / 2 - abs(x)) / edge + .15)                                  # thin at the sides
        d *= 1. - (1. - top) * (z / h)                                                 # and towards the top if asked
        if R.random() < d: A.append(Vector((x, z)))
    N = [Vector(r) for r in roots]; P = [-1] * len(N); shut = set()
    if trunk:                                                                         # cand-1: each root rises as one old trunk before it forks
        for k in range(len(roots)):
            th = R.uniform(*trunk); i = k; lean = R.uniform(-.5, .5); ph = R.uniform(0, 6.3)
            lean += splay * roots[k][0] / (w / 2)                                         # v002b (QB02a): the outer trunks lean out, a fan over the wall
            if open_from is not None and abs(roots[k][0]) > w / 2 - .06: lean = -math.copysign(abs(lean) + .2, roots[k][0])   # v002: a corner leader leans into the edge
            while N[i].y < th:
                a = math.pi / 2 + lean * .5 + .35 * math.sin(N[i].y * 5. + ph)
                q = N[i] + Vector((math.cos(a), math.sin(a))) * step
                q.x = max(-w / 2 + .01, min(w / 2 - .01, q.x))                           # a trunk at the wall edge (QB02b corner) runs up the edge
                if inhole(q.x, q.y, .05): break
                if open_from is None or N[i].y < open_from or R.random() > .17: shut.add(i)   # v002 (QB02b): above open_from the leader forks, about every 20 cm
                N.append(q); P.append(i); i = len(N) - 1
        A = [a for a in A if not any(P[j] >= 0 and (a - N[j]).length < .12 for j in shut | set(range(len(roots))))]
    def open_nodes(): return [i for i in range(len(N)) if i not in shut]
    for it in range(400):
        if not A: break
        ids = open_nodes()
        kd = kdtree.KDTree(len(ids))
        for i in ids: kd.insert((N[i].x, N[i].y, 0.), i)
        kd.balance()
        pull = {}
        for a in A:
            co, i, dist = kd.find((a.x, a.y, 0.))
            if dist < infl: pull.setdefault(i, []).append((a - N[i]).normalized())
        if not pull: break
        added = 0
        for i, ds in pull.items():
            a = 3.3 * noise.noise(Vector((N[i].x * 1.3 + seed, N[i].y * 1.3, 2.)))            # a slow flow field: runs wander and lean
            v = sum(ds, Vector((0., 0.))) / len(ds) + Vector((0., up)) + Vector((math.cos(a), math.sin(a))) * flow + Vector((R.uniform(-.3, .3), R.uniform(-.15, .15)))
            if v.length < 1e-4: continue
            q = N[i] + v.normalized() * step
            if inhole(q.x, q.y) or q.y < .02 or abs(q.x) > w / 2 or q.y > h: continue
            N.append(q); P.append(i); added += 1
        if not added: break
        kd = kdtree.KDTree(len(N))
        for i, n in enumerate(N): kd.insert((n.x, n.y, 0.), i)
        kd.balance()
        A = [a for a in A if kd.find((a.x, a.y, 0.))[2] > kill]
    return N, P


def radii(N, P, r_tip=.0022, r_max=.019, expo=.52):
    """Pipe rule on the tips above each node (r^2 adds up at a fork); cnt (nodes above) picks the main run at a fork."""
    cnt = [1] * len(N); kids = [0] * len(N)
    for p in P:
        if p >= 0: kids[p] += 1
    tips = [1 if k == 0 else 0 for k in kids]
    for i in range(len(N) - 1, -1, -1):
        if P[i] >= 0: cnt[P[i]] += cnt[i]; tips[P[i]] += tips[i]
    return [min(r_max, r_tip * t ** expo) for t in tips], cnt


def chains(N, P, cnt):
    """Each chain follows its heaviest child; the others start new chains at the fork."""
    kids = [[] for _ in N]
    for i, p in enumerate(P):
        if p >= 0: kids[p].append(i)
    out, stack = [], [i for i, p in enumerate(P) if p < 0]
    while stack:
        s = stack.pop()
        ch = [P[s]] if P[s] >= 0 else []
        i = s
        while True:
            ch.append(i)
            if not kids[i]: break
            ks = sorted(kids[i], key=lambda k: -cnt[k])
            stack.extend(ks[1:]); i = ks[0]
        if len(ch) > 4 or (len(ch) > 1 and P[ch[0]] < 0 and P[s] < 0): out.append(ch)      # no bare stubs at the forks
    return out


def _chaikin(pts, n=2):
    for _ in range(n):
        q = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            q.append(a.lerp(b, .25)); q.append(a.lerp(b, .75))
        q.append(pts[-1]); pts = q
    return pts


def tube(bm, uvl, pts, rad, sides, tag=None):
    """A tapering tube along 3D points; ring frames keep one side to the wall. tag: (layer, value) pairs written on its faces."""
    rings = []; s = 0.
    for k, (p, r) in enumerate(zip(pts, rad)):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)])
        t = t.normalized() if t.length > 1e-6 else Vector((0, 0, 1))
        sd = t.cross(Vector((0, -1, 0)))
        sd = sd.normalized() if sd.length > 1e-4 else Vector((1, 0, 0))
        nm = sd.cross(t)
        if k: s += (p - pts[k - 1]).length
        rings.append(([bm.verts.new(p + (sd * math.cos(a) + nm * math.sin(a)) * r) for a in (2 * math.pi * i / sides for i in range(sides))], s))
    for k in range(len(rings) - 1):
        (A, sa), (B, sb) = rings[k], rings[k + 1]
        for i in range(sides):
            j = (i + 1) % sides
            f = bm.faces.new((A[i], A[j], B[j], B[i]))
            for lay, val in (tag or ()): f[lay] = val
            for lp, uv in zip(f.loops, ((i / sides, sa * 6), ((i + 1) / sides, sa * 6), ((i + 1) / sides, sb * 6), (i / sides, sb * 6))):
                lp[uvl].uv = uv


def stem_mat(name='QB02_Vine_Stem'):
    """Old vine bark: grey-brown, fine lengthwise fibres, a paler skin on the ridges; younger stems greener (vertex colour Age)."""
    m = bpy.data.materials.new(name)
    N, L, B = CT.nodes(m)
    uv = N.new('ShaderNodeTexCoord').outputs['UV']
    fib = CT.nz(N, L, 18, 6, .65, (1., 9., 1.), uv)
    c = CT.ramp(N, L, fib, [(.3, (.035, .028, .02)), (.55, (.07, .057, .042)), (.75, (.13, .115, .09))])
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Age'
    sp = N.new('ShaderNodeSeparateColor'); L.new(vc.outputs[0], sp.inputs[0])
    c = CT.mix(N, L, sp.outputs[0], c, (.09, .1, .035))                                  # young stems: green-brown
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .82
    L.new(CT.bump(N, L, fib, .5, .002), B.inputs['Normal'])
    return m


def leaf_material(name='QB02_Leaf'):
    return CT.leaf_mat(name, dark=(.028, .068, .012), light=(.085, .155, .028), vein=(.2, .26, .08), veins=5, trans=.3, gloss=.45)


# ------------------------------------------------------------------ the vine
def _copy_uv(me):
    """The authored UVs once more as a corner vector attribute 'qb_uv' (not a UV map: the export keeps one UV map, the atlas)."""
    uv = me.uv_layers[0].data; at = me.attributes.new('qb_uv', 'FLOAT_VECTOR', 'CORNER')
    at.data.foreach_set('vector', [c for d in uv for c in (d.uv[0], d.uv[1], 0.)])


def vine(name, w=3., h=3., roots=None, holes=(), seed=1, n_attr=1400, leaf=.1, shape=LOBED, leaf_density=1., leaf_r=.012,
         flower=0., top=1., hang=0., down=False, materials=None, lite=False, leaf_floor=None, trunk=None, up=.06, infl=.36, flow=.62, zmin=.05, trails=0, band=1., rscale=1., fan=0., open_from=None, kill=.05, rosette=(3, 5), leaf_rs=1., fcl=(.12, .16), fnum=(8, 12), fsep=.26, twine=None, petal_k=4, even_trails=False, edge=.4, leaf_dark=1., splay=0.):
    """One vine. Returns its objects (stems with rootlets, leaves). hang > 0: the leaves hang more; down: grown from the top
    (roots given from the top edge, QB02c under an eave or over a window), the runs trail downwards.
    lite (the game export, build_qb02): fewer rings along the thin runs, one ring step less round, straight petioles, leaves of
    6 x 2 quads; the shapes are the same. Every face carries 'leaf_id' (its leaf, 0 = none; a petiole carries its leaf's) and
    'vd' (2 rootlet, 1 thin twig, 0 old wood) for the LODs; the leaves carry 'leaf_base' (the petiole's end, the LOD scales
    a kept leaf about it) and the authored UVs again as 'qb_uv' (the atlas unwrap replaces the UV map the shaders would read).
    leaf_floor: no leaf reaches below this z (the bare old foot; the asset then sits on z = 0)."""
    R = random.Random(f'{name}{seed}')
    roots = roots or [(R.uniform(-w * .3, w * .3), 0.)]
    N2, P = grow(R, w, h, roots, [(x0, x1, h - z1, h - z0) for x0, x1, z0, z1 in holes] if down else holes, n_attr, seed=seed * 3.1, top=top, trunk=trunk, up=up, infl=infl, flow=flow, zmin=zmin, band=band, fan=fan, open_from=open_from, kill=kill, edge=edge, splay=splay)
    if down: N2 = [Vector((n.x, h - n.y)) for n in N2]
    rad, cnt = radii(N2, P, r_tip=.0022 * rscale)                             # rscale: a short vine (QB02c C) still has old wood
    leaf_r *= leaf_rs                                                          # v002 (QB02b): thicker wood, the same young/old leaf split
    mats = materials or {}
    sm = mats.get('stem') or stem_mat(); lm = mats.get('leaf') or leaf_material()
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    L_ID = bm.faces.layers.int.new('leaf_id'); L_VD = bm.faces.layers.int.new('vd')
    age_col = []; leaf_len = []; nu, nv = (6, 2) if lite else (8, 2)
    lb = CT.LeafBuf(); lb_base = []
    n_leaf = n_root = 0
    def put_leaf(p, t, r, young=False):
        nonlocal sgn, n_leaf
        sgn = -sgn
        side_w = t.cross(Vector((0, -1, 0))).normalized()
        age = min(1., r / leaf_r)                                                   # 0 at the tips, 1 on old wood
        ln = leaf * R.uniform(.72, 1.2) * (.7 + .55 * age) * (R.uniform(.42, .65) if young else 1.)
        pl = R.uniform(.03, .065) * (.7 + .5 * age)
        if not young: age = min(1., age * leaf_dark + (leaf_dark - 1.) * .12)           # v002b: a deeper green body (colour only, not size), the yellow-green kept to the tips
        pd = (side_w * sgn * R.uniform(.3, .8) + Vector((0, -1, 0)) * R.uniform(.6, 1.) + Vector((0, 0, R.uniform(-.4, .3)))).normalized()
        base = p + pd * pl; base.y = max(base.y, -DEPTH + .12)
        if leaf_floor is not None and base.z - ln * 1.25 < leaf_floor: return                    # the old foot stays bare
        lid = n_leaf + 1
        v1 = len(bm.verts)
        tube(bm, uvl, [p, base] if lite else [p, p.lerp(base, .5) + Vector((0, 0, .006)), base], [.0018, .001] if lite else [.0018, .0014, .001], 3,
             tag=((L_ID, lid), (L_VD, 1)))
        age_col.extend([.9] * (len(bm.verts) - v1))
        hz = R.uniform(.05, .6) + hang                                                  # v002: held out, facing the room (cand-1)
        al = (side_w * sgn * R.uniform(.05, .7) + Vector((0, -1, 0)) * R.uniform(.3, .85) + Vector((0, 0, -hz))).normalized()
        if R.random() < .15 * (1 - age): al = (al + Vector((0, 0, 1.4))).normalized()   # a few young leaves still lift at the tips
        n0 = Vector((R.uniform(-.25, .25), -1., R.uniform(.15, .65))).normalized()
        sd = al.cross(n0)
        if sd.length < 1e-3: return
        sd.normalize(); upv = sd.cross(al).normalized()
        if upv.dot(n0) < 0: upv = -upv; sd = -sd
        g = R.uniform(.85, 1.15)
        if young: t0, t1 = (6.5 * g, 3.6 * g, 1. * g), (8.5 * g, 4.2 * g, .9 * g)            # the fresh rosette at a tip (cand-1)
        elif age > .6: t0, t1 = (.58 * g, .68 * g, .72 * g), (.7 * g, .78 * g, .78 * g)            # old: dark
        elif age < .25: t0, t1 = (2.2 * g, 1.8 * g, .85 * g), (3.6 * g, 2.4 * g, .75 * g)    # young: yellow-green
        else: t0, t1 = (g, g, g), (1.15 * g, 1.12 * g, .95 * g)
        if R.random() < .05: t0, t1 = (2.4 * g, 1.6 * g, .7 * g), (3.2 * g, 1.7 * g, .6 * g)  # the odd turning leaf
        c = base + al * ln * .45                                                         # v004: no blade hangs over a window
        if any(x0 - .3 * ln < c.x < x1 + .3 * ln and z0 - .3 * ln < c.z < z1 + .3 * ln for x0, x1, z0, z1 in holes): return
        if shape in ('palm', 'heart'):
            palm_leaf(lb, R, base, al, sd, upv, ln, fold=R.uniform(.05, .14), cup=R.uniform(.03, .09), droop=R.uniform(.08, .26),
                      tint=t0, tip=t1, twist=R.uniform(-.3, .3), heart=shape == 'heart')
        else:
            lb.leaf(base, al, sd, upv, ln, ln * (.5 if shape is LOBED else .42), shape, fold=R.uniform(.18, .38), curl=-.15,
                    droop=R.uniform(.08, .3), tint=t0, tip=t1, nu=nu, nv=nv, twist=R.uniform(-.35, .35))
        lb_base.append(tuple(base)); leaf_len.append(ln)
        n_leaf += 1
    sgn = 1; fsites = []
    for ch in chains(N2, P, cnt):
        pts = [Vector((N2[i].x, 0., N2[i].y)) for i in ch]
        rr = [rad[i] for i in ch]
        # lift off the wall a little where the stem is young; wiggle across
        p3 = []
        for k, (p, r) in enumerate(zip(pts, rr)):
            lift = .004 + .012 * max(0., noise.noise(Vector((p.x * 3 + seed, p.z * 3, 1.)))) * (1. - min(1., r / .01))
            wig = .01 * noise.noise(Vector((p.x * 9, p.z * 9, seed)))
            p3.append(Vector((p.x + wig, -(r + lift), p.z)))
        if lite and max(rr) < .006 and len(p3) > 4:                                    # thin runs: every second node (7 cm rings)
            keep = list(range(0, len(p3), 2)) + ([len(p3) - 1] if (len(p3) - 1) % 2 else [])
            p3 = [p3[k] for k in keep]; rr = [rr[k] for k in keep]
        sp = _chaikin(p3, 1); sr = _chaikin([Vector((r, 0, 0)) for r in rr], 1)
        sr = [v.x for v in sr]
        sr = [r * (1. + .3 * noise.noise(Vector((q.x * 14 + seed, q.z * 14, 4.))) + .12 * noise.noise(Vector((q.x * 40, q.z * 40, 7.)))) if r > .005 else r
              for q, r in zip(sp, sr)]   # knots and swellings on the old wood (v004: a finer second set)
        sides = (6 if max(sr) > .012 else 5 if max(sr) > .009 else 4 if max(sr) > .006 else 3) if lite else (6 if max(sr) > .009 else 5 if max(sr) > .005 else 4 if max(sr) > .0028 else 3)
        v0 = len(bm.verts)
        tube(bm, uvl, sp, sr, sides, tag=((L_VD, 0 if max(sr) > .003 else 1),))
        young = 1. - min(1., max(sr) / .008)
        age_col += [young] * (len(bm.verts) - v0)
        if max(sr) > .01:                                                              # v004 (cand-1): an old trunk is two or three stems twined
            tw_n, tw_z, tw_r, tw_s = (tuple(twine) + (.85,))[:4] if twine else (0, 1.7, .42, .85)   # v002: twine = (strands, top z, radius factor[, spread])
            idx = [k for k, r in enumerate(sr) if r > (.007 if twine else .009) and sp[k].z < tw_z]
            for ph0 in ((0., 2.1, 4.2)[:tw_n] if twine else (0., 2.4) if max(sr) > (.014 if leaf_rs == 1. else .011) else (0.,)):
                if len(idx) < 4: break
                tp, tr = [], []; s_ = 0.
                for n_, k in enumerate(idx):
                    q, r = sp[k], sr[k]
                    if n_: s_ += (q - sp[idx[n_ - 1]]).length
                    tt = (sp[min(k + 1, len(sp) - 1)] - sp[max(k - 1, 0)]).normalized()
                    sx = tt.cross(Vector((0, -1, 0))); sx = sx.normalized() if sx.length > 1e-4 else Vector((1, 0, 0))
                    nm = sx.cross(tt); a_ = ph0 + s_ * 9.
                    tp.append(q + (sx * math.cos(a_) + nm * math.sin(a_) * .8) * r * tw_s); tr.append(r * tw_r)
                for q, r_ in zip(tp, tr): q.y = min(q.y, -r_ - .0008)
                v1 = len(bm.verts); tube(bm, uvl, tp, tr, 3 if lite else 4, tag=((L_VD, 0),)); age_col += [0.] * (len(bm.verts) - v1)
        # rootlets on the older stems, leaves along the younger growth
        acc = 0.; nxt_root = R.uniform(.06, .14); nxt_leaf = R.uniform(.03, .08); sgn = 1
        for k in range(1, len(sp)):
            seg = (sp[k] - sp[k - 1]); acc += seg.length; p = sp[k]; r = sr[k]
            t = seg.normalized() if seg.length > 1e-6 else Vector((0, 0, 1))
            if r > .005 and acc > nxt_root:
                nxt_root = acc + R.uniform(.07, .15)
                sx = t.cross(Vector((0, -1, 0))); sx = sx.normalized() if sx.length > 1e-4 else Vector((1, 0, 0))
                for _ in range(R.randint(6, 10) if r > .008 else R.randint(2, 4)):          # v004 (cand-1): a tuft of hair roots splayed on the wall
                    sgn_r = R.choice((-1, 1))
                    d = (sx * sgn_r + t * R.uniform(-.5, .35)).normalized()
                    l_ = R.uniform(.006, .015) * (1.3 if r > .01 else 1.)
                    a0 = p + sx * sgn_r * r * .7 + Vector((0, R.uniform(.2, .6) * r, 0))
                    m_ = a0 + d * l_ * .5 + Vector((0, .5 * r, 0)); e = a0 + d * l_ + t * R.uniform(-.01, .01)
                    for q in (a0, m_, e): q.y = min(q.y, -.0012)
                    v1 = len(bm.verts); tube(bm, uvl, [a0, e] if lite else [a0, m_, e], [.0013, .0005] if lite else [.0013, .0009, .0005], 3, tag=((L_VD, 2),)); age_col += [-1.] * (len(bm.verts) - v1)
                    n_root += 1
            dens = .55 + .7 * noise.noise(Vector((p.x * 2.2 + seed, p.z * 2.2, 5.)))
            if flower and r < leaf_r * .8: fsites.append((p.copy(), t.copy()))
            if r < leaf_r and acc > nxt_leaf:
                nxt_leaf = acc + R.uniform(.025, .055) / max(.35, leaf_density * dens)
                if R.random() > .35 + .6 * dens * leaf_density: continue
                put_leaf(p, t, r)
        if sr[-1] < .004 and len(sp) > 3:                                              # cand-1: each run ends in a rosette of fresh leaves
            te = (sp[-1] - sp[-3]).normalized()
            for k in range(R.randint(*rosette)):
                put_leaf(sp[-1] - te * (.012 * k), te, 0., young=True)
            if flower and sp[-1].z > h * .3 and R.random() < .55 * flower:          # QB02d (cand-2): a cluster at the end of a run
                for _ in range(3): fsites.insert(0, (sp[-1].copy(), te.copy()))
    for t_k in range(trails):                                                 # QB02c (cand-2): long thin strands trailing from the top band
        lo_ = min(n.y for n in N2); tops = [n for n in N2 if n.y < lo_ + .12]           # from the lower edge of the band
        if not tops: break
        if even_trails:                                                       # v002: spread evenly along the band, not in clumps
            tx = -w / 2 + (t_k + .5 + R.uniform(-.3, .3)) * w / trails
            near = [n for n in N2 if abs(n.x - tx) < .12] or tops
            n0 = min(near, key=lambda n: n.y)
        else: n0 = R.choice(tops)
        x0 = n0.x; z = n0.y; L = R.uniform(.7 if even_trails else .45, 1.) * (z - .04)
        stop = .03
        for hx0, hx1, hz0, hz1 in holes:
            if hx0 - .2 < x0 < hx1 + .2: stop = max(stop, hz1 + .16)            # no strand hangs over a window
        if z - L < stop: L = z - stop
        if L < .15: continue
        L = min(L, z - stop); m = max(4, int(L / .04)); ph = R.uniform(0, 6.3); dep = R.uniform(.012, .05)
        tp = [Vector((x0 + .02 * math.sin(ph + k * .5) + .015 * (k / m) * R.uniform(-1, 1), -(.004 + dep * k / m), z - L * k / m)) for k in range(m + 1)]
        tr = [.0026 - .0016 * k / m for k in range(m + 1)]
        v1 = len(bm.verts); tube(bm, uvl, tp, tr, 3, tag=((L_VD, 1),)); age_col += [.8] * (len(bm.verts) - v1)
        acc = 0.; nxt = R.uniform(.03, .06); sgn = 1
        for k in range(1, len(tp)):
            acc += (tp[k] - tp[k - 1]).length
            if acc > nxt:
                nxt = acc + R.uniform(.065, .1)
                put_leaf(tp[k], (tp[k] - tp[k - 1]).normalized(), .004 * (1 - k / m), young=k > m * .5)
        for k in range(2): put_leaf(tp[-1], Vector((0, 0, -1)), 0., young=True)
    # stems
    me = bpy.data.meshes.new(f'{name}_Stems'); bm.to_mesh(me); bm.free()
    _copy_uv(me)
    ca = me.color_attributes.new('Age', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', [c for a in age_col for c in ((0., 1., 0., 1.) if a < 0 else (a, a, a, 1.))])   # G > R: a hair root
    for p in me.polygons: p.use_smooth = True
    me.materials.append(sm)
    so = bpy.data.objects.new(f'{name}_Stems', me); bpy.context.scene.collection.objects.link(so)
    # leaves: never behind the wall, never deeper than DEPTH
    lb.V = [(x, min(-.0015, max(-DEPTH, y)), z) for x, y, z in lb.V]
    lo = lb.build(f'{name}_Leaves', lm)
    _copy_uv(lo.data)
    per, per_v = (PALM_F, PALM_V) if shape in ('palm', 'heart') else (nu * nv, (nu + 1) * (nv + 1))
    at = lo.data.attributes.new('leaf_id', 'INT', 'FACE'); at.data.foreach_set('value', [1 + i // per for i in range(len(lo.data.polygons))])
    at = lo.data.attributes.new('vd', 'INT', 'FACE'); at.data.foreach_set('value', [0] * len(lo.data.polygons))
    at = lo.data.attributes.new('leaf_base', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', [c for i in range(len(lo.data.vertices)) for c in lb_base[i // per_v]])
    out = [so, lo]
    n_fl = n_cl = 0
    if flower:                                                         # QB02d: clusters of pink-purple flowers on the upper, younger growth
        fb = CT.LeafBuf(); f_lid, f_base = [], []
        kd = None; taken = []
        R.shuffle(fsites)
        for p, t in fsites:
            if p.z < h * .45 or R.random() > flower * (p.z / h) ** 2: continue           # cand-2: the clusters sit on the upper growth
            if any((p - q).length < fsep for q in taken): continue
            if any(x0 - .08 < p.x < x1 + .08 and z0 - .08 < p.z < z1 + .12 for x0, x1, z0, z1 in holes): continue
            taken.append(p); n_cl += 1; cid = 200000 + n_cl
            cn = Vector((R.uniform(-.3, .3), -1., R.uniform(-.1, .5))).normalized()
            cc = p + cn * R.uniform(.03, .07); cc.y = max(cc.y, -DEPTH + .05)
            a1 = cn.cross(Vector((0, 0, 1))).normalized(); a2 = a1.cross(cn).normalized()
            cr = R.uniform(*fcl)
            for k in range(R.randint(*fnum)):
                rr_, aa = cr * math.sqrt(R.random()), R.uniform(0, 6.283)
                off = a1 * math.cos(aa) * rr_ + a2 * math.sin(aa) * rr_ * .8
                c = cc + off + cn * (.035 * (1 - (rr_ / cr) ** 2))
                nn = (cn + off * 7).normalized(); s1 = nn.cross(Vector((0, 0, 1))); s1 = s1.normalized() if s1.length > 1e-4 else Vector((1, 0, 0)); s2 = s1.cross(nn)
                g = R.uniform(.85, 1.12); b0 = len(fb.V)
                if R.random() < .3:                                    # a bud: a closed little cone
                    br = R.uniform(.005, .008); col = (.62 * g, .12 * g, .32 * g)
                    fb.V.append(tuple(c + nn * br * 2.2)); fb.UV.append((0., .5)); fb.C.append((*col, 1))
                    for j in range(4):
                        a_ = j * 1.5708; fb.V.append(tuple(c + (s1 * math.cos(a_) + s2 * math.sin(a_)) * br)); fb.UV.append((1., j / 4)); fb.C.append((*col, 1))
                    for j in range(4): fb.F.append((b0, b0 + 1 + j, b0 + 1 + (j + 1) % 4))
                    nf, nvx = 4, 5
                else:                                                  # an open flower: five rounded petals round a pale yellow eye
                    fr = R.uniform(.045, .058); ph = R.uniform(0, 1.26)
                    eye = (1., .78 * g, .2 * g); thr = (.38 * g, .04 * g, .24 * g); pet = (.5 * g, .06 * g, .3 * g); tip = (.66 * g, .16 * g, .44 * g)   # cand-2: a clear pink-purple
                    if petal_k == 8: thr = (.46 * g, .03 * g, .27 * g); pet = (.56 * g, .05 * g, .34 * g); tip = (.72 * g, .15 * g, .5 * g)   # v002: deep throat, the yellow only in the eye
                    def fv(a_, r_, col, u_):
                        q = c + (s1 * math.cos(a_) + s2 * math.sin(a_)) * r_ * fr + nn * (r_ * .28 - .12 * r_ * r_) * fr
                        fb.V.append(tuple(q)); fb.UV.append((r_, u_)); fb.C.append((*col, 1))
                    fb.V.append(tuple(c + nn * fr * .1)); fb.UV.append((0., .5)); fb.C.append((*eye, 1))
                    for j in range(5): fv(ph + (j + .5) * 1.2566, .2 if petal_k == 4 else .34, thr, j / 5)   # the throat ring, between the petals
                    OUT = (((-.63, .62, pet), (-.36, .96, tip), (0., 1.04, tip), (.36, .96, tip)) if petal_k == 4 else          # rounded petals, a shallow notch
                           ((-.63, .6, pet), (-.52, .8, pet), (-.38, .94, tip), (-.2, 1.02, tip), (0., 1.05, tip), (.2, 1.02, tip), (.38, .94, tip), (.52, .8, pet)))
                    K = len(OUT)
                    for j in range(5):                                                      # each petal: the notch, the shoulders, the rounded tip
                        a0 = ph + j * 1.2566
                        for da, r_, col in OUT:
                            fv(a0 + da, r_, col, (j + .5 + da / 1.2566) / 5)
                    I = lambda j: b0 + 1 + j % 5; O = lambda k: b0 + 6 + k % (5 * K)
                    for j in range(5): fb.F.append((b0, I(j - 1), I(j)))
                    for j in range(5):                                                      # notch k = Kj sits between throat j-1 and j
                        fb.F.append((I(j - 1), O(K * j), O(K * j + 1))); fb.F.append((I(j - 1), O(K * j + 1), I(j)))
                        for m in range(1, K): fb.F.append((I(j), O(K * j + m), O(K * j + m + 1)))
                    nf, nvx = 5 + 5 * (K + 1), 6 + 5 * K; n_fl += 1
                f_lid += [cid] * nf; f_base += [tuple(cc)] * nvx
        if fb.F:
            fb.V = [(x, min(-.0015, max(-DEPTH, y)), z) for x, y, z in fb.V]
            fo = fb.build(f'{name}_Flowers', mats.get('flower') or lm)
            _copy_uv(fo.data)
            at = fo.data.attributes.new('leaf_id', 'INT', 'FACE'); at.data.foreach_set('value', f_lid)
            at = fo.data.attributes.new('vd', 'INT', 'FACE'); at.data.foreach_set('value', [0] * len(f_lid))
            at = fo.data.attributes.new('leaf_base', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', [c for b in f_base for c in b])
            out.append(fo)
    roots_r = [rad[i] for i, p in enumerate(P) if p < 0]
    LAST.clear(); LAST.update(name=name, w=w, h=h, holes=[list(x) for x in holes], nodes=len(N2), leaves=n_leaf, rootlets=n_root,
                              root_diameter_m=[round(2 * r, 4) for r in roots_r], leaf_len_m=[round(min(leaf_len), 4), round(max(leaf_len), 4)] if leaf_len else [0, 0],
                              in_hole=sum(1 for n in N2 if any(x0 < n.x < x1 and z0 < n.y < z1 for x0, x1, z0, z1 in holes)), flowers=n_fl, clusters=n_cl)
    print('VINE', name, 'nodes', len(N2), 'leaves', n_leaf, 'rootlets', n_root, 'stem_tris', sum(len(p.vertices) - 2 for p in me.polygons),
          'leaf_tris', sum(len(p.vertices) - 2 for p in lo.data.polygons), flush=True)
    return out
