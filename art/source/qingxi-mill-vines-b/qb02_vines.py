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


# ------------------------------------------------------------------ stems
def grow(R, w, h, roots, holes=(), n_attr=1400, infl=.36, kill=.05, step=.035, clump=1.5, seed=0., edge=.4, top=1., up=.06):
    """Space colonisation on the wall plane. Returns nodes [(x, z)] and parents. holes: [(x0, x1, z0, z1)] the stems keep out of."""
    def inhole(x, z, pad=0.):
        return any(x0 - pad < x < x1 + pad and z0 - pad < z < z1 + pad for x0, x1, z0, z1 in holes)
    A = []
    tries = 0
    while len(A) < n_attr and tries < n_attr * 40:
        tries += 1
        x, z = R.uniform(-w / 2, w / 2), R.uniform(.05, h)
        if inhole(x, z, .04): continue
        d = .5 + .9 * noise.noise(Vector((x * clump + seed, z * clump, seed * .7)))
        d *= min(1., (w / 2 - abs(x)) / edge + .15)                                  # thin at the sides
        d *= 1. - (1. - top) * (z / h)                                                 # and towards the top if asked
        if R.random() < d: A.append(Vector((x, z)))
    N = [Vector(r) for r in roots]; P = [-1] * len(N)
    for it in range(400):
        if not A: break
        kd = kdtree.KDTree(len(N))
        for i, n in enumerate(N): kd.insert((n.x, n.y, 0.), i)
        kd.balance()
        pull = {}
        for a in A:
            co, i, dist = kd.find((a.x, a.y, 0.))
            if dist < infl: pull.setdefault(i, []).append((a - N[i]).normalized())
        if not pull: break
        added = 0
        for i, ds in pull.items():
            a = 3.3 * noise.noise(Vector((N[i].x * 1.3 + seed, N[i].y * 1.3, 2.)))            # a slow flow field: runs wander and lean
            v = sum(ds, Vector((0., 0.))) / len(ds) + Vector((0., up)) + Vector((math.cos(a), math.sin(a))) * .4 + Vector((R.uniform(-.3, .3), R.uniform(-.15, .15)))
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


def radii(N, P, r_tip=.0016, r_max=.017, expo=.5):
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


def tube(bm, uvl, pts, rad, sides):
    """A tapering tube along 3D points; ring frames keep one side to the wall."""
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
def vine(name, w=3., h=3., roots=None, holes=(), seed=1, n_attr=1400, leaf=.1, shape=LOBED, leaf_density=1., leaf_r=.012,
         flower=0., top=1., hang=0., down=False, materials=None):
    """One vine. Returns its objects (stems with rootlets, leaves). hang > 0: the leaves hang more; down: grown from the top
    (roots given from the top edge, QB02c under an eave or over a window), the runs trail downwards."""
    R = random.Random(f'{name}{seed}')
    roots = roots or [(R.uniform(-w * .3, w * .3), 0.)]
    N2, P = grow(R, w, h, roots, holes, n_attr, seed=seed * 3.1, top=top)
    if down: N2 = [Vector((n.x, h - n.y)) for n in N2]
    rad, cnt = radii(N2, P)
    mats = materials or {}
    sm = mats.get('stem') or stem_mat(); lm = mats.get('leaf') or leaf_material()
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    age_col = []
    lb = CT.LeafBuf()
    n_leaf = n_root = 0
    for ch in chains(N2, P, cnt):
        pts = [Vector((N2[i].x, 0., N2[i].y)) for i in ch]
        rr = [rad[i] for i in ch]
        # lift off the wall a little where the stem is young; wiggle across
        p3 = []
        for k, (p, r) in enumerate(zip(pts, rr)):
            lift = .004 + .012 * max(0., noise.noise(Vector((p.x * 3 + seed, p.z * 3, 1.)))) * (1. - min(1., r / .01))
            wig = .01 * noise.noise(Vector((p.x * 9, p.z * 9, seed)))
            p3.append(Vector((p.x + wig, -(r + lift), p.z)))
        sp = _chaikin(p3, 1); sr = _chaikin([Vector((r, 0, 0)) for r in rr], 1)
        sr = [v.x for v in sr]
        sides = 6 if max(sr) > .009 else 5 if max(sr) > .005 else 4 if max(sr) > .0028 else 3
        v0 = len(bm.verts)
        tube(bm, uvl, sp, sr, sides)
        young = 1. - min(1., max(sr) / .008)
        age_col += [young] * (len(bm.verts) - v0)
        # rootlets on the older stems, leaves along the younger growth
        acc = 0.; nxt_root = R.uniform(.06, .14); nxt_leaf = R.uniform(.03, .08); sgn = 1
        for k in range(1, len(sp)):
            seg = (sp[k] - sp[k - 1]); acc += seg.length; p = sp[k]; r = sr[k]
            t = seg.normalized() if seg.length > 1e-6 else Vector((0, 0, 1))
            if r > .005 and acc > nxt_root:
                nxt_root = acc + R.uniform(.1, .2)
                for _ in range(R.randint(1, 3)):
                    d = Vector((R.uniform(-.35, .35), 1., R.uniform(-.4, .1))).normalized()      # short, towards the wall: they grip, not spike
                    e = p + d * (r + R.uniform(.008, .02)); e.y = min(e.y, -.0006)
                    v1 = len(bm.verts); tube(bm, uvl, [p, e], [.0013, .0006], 3); age_col += [.3] * (len(bm.verts) - v1)
                    n_root += 1
            dens = .55 + .7 * noise.noise(Vector((p.x * 2.2 + seed, p.z * 2.2, 5.)))
            if r < leaf_r and acc > nxt_leaf:
                nxt_leaf = acc + R.uniform(.025, .055) / max(.35, leaf_density * dens)
                if R.random() > .35 + .6 * dens * leaf_density: continue
                sgn = -sgn
                side_w = t.cross(Vector((0, -1, 0))).normalized()
                age = min(1., r / leaf_r)                                                   # 0 at the tips, 1 on old wood
                ln = leaf * R.uniform(.72, 1.2) * (.7 + .55 * age)
                pl = R.uniform(.03, .065) * (.7 + .5 * age)
                pd = (side_w * sgn * R.uniform(.3, .8) + Vector((0, -1, 0)) * R.uniform(.6, 1.) + Vector((0, 0, R.uniform(-.4, .3)))).normalized()
                base = p + pd * pl; base.y = max(base.y, -DEPTH + .12)
                v1 = len(bm.verts); tube(bm, uvl, [p, p.lerp(base, .5) + Vector((0, 0, .006)), base], [.0018, .0014, .001], 3); age_col += [.9] * (len(bm.verts) - v1)
                hz = R.uniform(.25, .95) + hang
                al = (side_w * sgn * R.uniform(.05, .7) + Vector((0, -1, 0)) * R.uniform(.15, .5) + Vector((0, 0, -hz))).normalized()
                if R.random() < .15 * (1 - age): al = (al + Vector((0, 0, 1.4))).normalized()   # a few young leaves still lift at the tips
                n0 = Vector((R.uniform(-.25, .25), -1., R.uniform(.15, .65))).normalized()
                sd = al.cross(n0)
                if sd.length < 1e-3: continue
                sd.normalize(); upv = sd.cross(al).normalized()
                if upv.dot(n0) < 0: upv = -upv; sd = -sd
                g = R.uniform(.85, 1.15)
                if age > .6: t0, t1 = (.7 * g, .78 * g, .8 * g), (.8 * g, .85 * g, .85 * g)            # old: dark
                elif age < .25: t0, t1 = (1.25 * g, 1.3 * g, .9 * g), (1.6 * g, 1.5 * g, .85 * g)    # young: yellow-green
                else: t0, t1 = (g, g, g), (1.15 * g, 1.12 * g, .95 * g)
                if R.random() < .05: t0, t1 = (2.4 * g, 1.6 * g, .7 * g), (3.2 * g, 1.7 * g, .6 * g)  # the odd turning leaf
                lb.leaf(base, al, sd, upv, ln, ln * (.5 if shape is LOBED else .42), shape, fold=R.uniform(.18, .38), curl=-.15,
                        droop=R.uniform(.08, .3), tint=t0, tip=t1, nu=8, nv=2, twist=R.uniform(-.35, .35))
                n_leaf += 1
    # stems
    me = bpy.data.meshes.new(f'{name}_Stems'); bm.to_mesh(me); bm.free()
    ca = me.color_attributes.new('Age', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', [c for a in age_col for c in (a, a, a, 1.)])
    for p in me.polygons: p.use_smooth = True
    me.materials.append(sm)
    so = bpy.data.objects.new(f'{name}_Stems', me); bpy.context.scene.collection.objects.link(so)
    # leaves: never behind the wall, never deeper than DEPTH
    lb.V = [(x, min(-.0015, max(-DEPTH, y)), z) for x, y, z in lb.V]
    lo = lb.build(f'{name}_Leaves', lm)
    print('VINE', name, 'nodes', len(N2), 'leaves', n_leaf, 'rootlets', n_root, 'stem_tris', sum(len(p.vertices) - 2 for p in me.polygons),
          'leaf_tris', sum(len(p.vertices) - 2 for p in lo.data.polygons), flush=True)
    return [so, lo]
