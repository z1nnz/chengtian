"""QB02 wall vines (work pack 2026-12-04 B, batch 2): qb02_vines.py grows them; this runs them through the village-houses-b pipeline
(build_village_houses_b.py: atlas unwrap, bake, LODs, FBX/GLB, ten views, checks) into art/exports/qingxi-mill-vines-b/<ID>/.

  blender -b -P art/source/qingxi-mill-vines-b/build_qb02.py -- QB02a_WallVine_A --force        full build
  blender -b -P art/source/qingxi-mill-vines-b/build_qb02.py -- QB02a_WallVine_A look=<dir> tag=v1   procedural look on a lime wall
Do not add --factory-startup (it switches the installed extensions off on this machine).

What the pipeline does differently for a vine (kind 'qbvine'):
  * two atlases: Main = the leaves (2048), Wood = stems, rootlets and petioles (1024); the shaders read the authored leaf / stem
    coordinates from the 'qb_uv' attribute, so the bake still draws the veins along each leaf after the atlas unwrap;
  * LODs after undergrowth-c (the work pack's rule for plants): the leaves are thinned, not decimated (LOD1 keeps about one leaf in
    two, LOD2 one in seven, each kept leaf enlarged about its petiole so the far vine keeps its mass); petioles go with their leaf,
    rootlets go at LOD1, the thin twigs at LOD2, and the rest of the wood is decimated to bring the totals to 50 % / 15 %;
  * no collision (a vine is walked past, not on); the leaf material is two-sided (Unity: Render Face = Both).
"""
import sys, os, math, json, random
import bpy, bmesh
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'art', 'source', 'village-houses-b'))
sys.path.insert(0, HERE)
import build_village_houses_b as B
import ti_core, ti_mats as tm, ti_pipeline as pl
from ti_core import S
import qb02_vines as V
CT = V.CT

B.KIT = 'qingxi-mill-vines-b'
ART_PREV = os.path.join(REPO, 'art', 'previews', 'qingxi-mill-vines-b')


# ------------------------------------------------------------------ materials (baked: ti_mats trees, coordinates from qb_uv)
def _uv(N, L):
    a = N.new('ShaderNodeAttribute'); a.attribute_type = 'GEOMETRY'; a.attribute_name = 'qb_uv'; return a.outputs['Vector']


def stem_mat():
    """qb02_vines.stem_mat on the baking tree: grey-brown bark with lengthwise fibres, younger stems green-brown (vertex colour Age)."""
    m, g = tm._new('QB02_Vine_Stem', 'Wood')
    N, L = m.node_tree.nodes, m.node_tree.links
    uv = _uv(N, L)
    fib = CT.nz(N, L, 18, 6, .65, (1., 9., 1.), uv)
    c = CT.ramp(N, L, fib, [(.28, (.075, .06, .045)), (.5, (.16, .135, .1)), (.72, (.28, .25, .205))])      # v004: paler tan-grey bark (cand-1)
    fis = CT.mask(N, L, CT.nz(N, L, 7, 4, .55, (1., 14., 1.), uv), .56, .62)                         # deep lengthwise fissures between bark strips
    c = CT.mix(N, L, CT.mth(N, L, 'MULTIPLY', fis, .8), c, (.035, .027, .02))
    flk = CT.mask(N, L, CT.nz(N, L, 26, 3, .5, (1., 3., 1.), uv), .66, .72)                          # pale flaking skin on the ridges
    c = CT.mix(N, L, CT.mth(N, L, 'MULTIPLY', flk, .5), c, (.36, .33, .28))
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Age'
    sp = N.new('ShaderNodeSeparateColor'); L.new(vc.outputs[0], sp.inputs[0])
    c = CT.mix(N, L, sp.outputs[0], c, (.09, .1, .035))
    c = CT.mix(N, L, CT.mth(N, L, 'SUBTRACT', sp.outputs[1], sp.outputs[0], clamp=True), c, (.55, .33, .16))   # hair roots (Age G > R): rust-tan (cand-1)
    h = CT.mth(N, L, 'SUBTRACT', fib, CT.mth(N, L, 'MULTIPLY', fis, .5))
    tm._finish(g, c, .85, 0., normal=CT.bump(N, L, h, .8, .003), spec=.3)
    return m


def leaf_mat(dark=(.014, .05, .007), light=(.05, .15, .016), vein=(.17, .24, .07), veins=5, gloss=.58):      # v003: deeper green, less sheen (cand-1)
    """ct_mats.leaf_mat (material kit section 8) on the baking tree: midrib, side veins towards the tip, a dark margin, mottling,
    times the per-leaf Tint (old leaves dark, young ones yellow-green). The translucency is not baked: in Unity the leaf shader's own."""
    m, g = tm._new('QB02_Leaf', 'Main')
    N, L = m.node_tree.nodes, m.node_tree.links
    uv = _uv(N, L)
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv, sp.inputs[0])
    u = sp.outputs['X']                                              # v004 palmate leaf: u = radius from the petiole, v = angle (midrib .5)
    wv = CT.mth(N, L, 'DIVIDE', CT.mth(N, L, 'SUBTRACT', sp.outputs['Y'], .5), V.PALM_PERIOD)
    dn = CT.mth(N, L, 'ABSOLUTE', CT.mth(N, L, 'SUBTRACT', wv, CT.mth(N, L, 'ROUND', wv)))     # 0 on a main vein (one per lobe), .5 between two
    main = CT.mth(N, L, 'SUBTRACT', 1, CT.mask(N, L, CT.mth(N, L, 'MULTIPLY', dn, CT.mth(N, L, 'ADD', u, .25)), .006, .03))
    w = CT.mth(N, L, 'MULTIPLY', CT.mth(N, L, 'SUBTRACT', u, CT.mth(N, L, 'MULTIPLY', dn, .55)), veins * 6.283)
    sv = CT.mask(N, L, CT.mth(N, L, 'SINE', w), .86, 1.0)                                         # side veins off each main vein, towards the margin
    sv = CT.mth(N, L, 'MULTIPLY', sv, CT.mth(N, L, 'SUBTRACT', 1, CT.mask(N, L, dn, .18, .36)))                # they fade out before the sinus
    vn = CT.mth(N, L, 'MAXIMUM', main, CT.mth(N, L, 'MULTIPLY', sv, .3))
    c = CT.mix(N, L, CT.nz(N, L, 9, 6, .6, None, uv), dark, light)
    c = CT.mix(N, L, CT.mth(N, L, 'MULTIPLY', vn, .65), c, vein)
    c = CT.mix(N, L, CT.mask(N, L, u, .8, 1.), c, (.6, .55, .42), 'MULTIPLY')                    # a darker rim at the toothed margin
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    c = CT.mix(N, L, 1, c, vc.outputs[0], 'MULTIPLY')
    tm._finish(g, c, gloss, 0., normal=CT.bump(N, L, CT.mth(N, L, 'SUBTRACT', 1, vn), .6, .002), spec=.3)
    return m


def flower_mat():
    """QB02d flowers: the per-vertex Tint carries the colour (pink-purple petals, paler at the rim, a pale yellow eye, magenta buds);
    fine radial streaks and a soft sheen on the petals."""
    m, g = tm._new('QB02_Flower', 'Main')
    N, L = m.node_tree.nodes, m.node_tree.links
    uv = _uv(N, L)
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv, sp.inputs[0])
    st = CT.mask(N, L, CT.mth(N, L, 'SINE', CT.mth(N, L, 'MULTIPLY', sp.outputs['Y'], 6.283 * 30)), .7, 1.)
    c = CT.mix(N, L, CT.mth(N, L, 'MULTIPLY', st, CT.mth(N, L, 'MULTIPLY', sp.outputs['X'], .25)), (1., 1., 1.), (.82, .7, .85), 'MULTIPLY')
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    c = CT.mix(N, L, 1, c, vc.outputs[0], 'MULTIPLY')
    tm._finish(g, c, .72, 0., spec=.08)                             # matte petals, so the pink does not wash out in sun
    return m


def palette():
    return {'stem': stem_mat(), 'leaf': leaf_mat(), 'flower': flower_mat()}


# ------------------------------------------------------------------ the variants
VARIANTS = {
    # QB02a: a whole wall, 3 x 3 m, from the wall foot up, round a window (the hole: 0.9 x 1.0 m, right of centre)
    'QB02a_WallVine_A': dict(w=3., h=3., roots=[(-1.05, 0.), (-.35, 0.), (.75, 0.)], holes=[(.2, 1.1, 1.05, 2.05)], seed=2, leaf=.17,
                             leaf_density=.62, n_attr=760, trunk=(.5, .9), up=.0, infl=.55, shape='palm', zh='青溪爬牆藤 QB02a 整面牆 A（繞窗）'),
    # B: a high narrow window in the middle; two old vines either side of it meet over the top
    'QB02a_WallVine_B': dict(ver='v002', twine=(3, 1.9, .62, 1.2), leaf_dark=1.8, rosette=(1, 2), open_from=.45, kill=.17, rscale=1.5, leaf_rs=1.,
                             w=3., h=3., roots=[(-1.2, 0.), (-.05, 0.), (1.15, 0.)], edge=.12, splay=.9, holes=[(-.3, .4, 1.5, 2.4)], seed=7, leaf=.2, zmin=.35, fan=.75,
                             leaf_density=.85, n_attr=1500, trunk=(1.1, 1.5), up=.04, infl=.65, flow=.5, shape='palm', zh='青溪爬牆藤 QB02a 整面牆 B（高窗兩側）'),
    # C: a blank wall, four roots of different age, the right half thinner
    'QB02a_WallVine_C': dict(ver='v002', twine=(3, 1.9, .62, 1.2), leaf_dark=1.8, rosette=(1, 2), open_from=.45, kill=.17, rscale=1.5, leaf_rs=1.,
                             w=3., h=3., roots=[(-1.3, 0.), (-.45, 0.), (.35, 0.), (1.2, 0.)], edge=.12, splay=.9, seed=4, leaf=.2, zmin=.35, fan=.85,
                             leaf_density=.8, n_attr=1500, trunk=(.6, 1.7), up=.04, infl=.65, flow=.25, shape='palm', zh='青溪爬牆藤 QB02a 整面牆 C（無窗、四根）'),
    # QB02b: an outside corner, each wall 1.5 x 2.8 m; the old vine climbs the corner edge and branches on to both walls
    'QB02b_CornerVine_A': dict(ver='v002', twine=(3, 1.9, .62, 1.2), leaf_dark=1.8, rosette=(1, 2), open_from=.5, kill=.2, rscale=1.65, leaf_rs=1.3, fan=.85, corner=True, h=2.8, leaf=.21, n_attr=640, trunk=(2.4, 2.65), up=.07, infl=.6, shape='palm', flow=.45,
                               front=dict(w=1.5, roots=[(-.73, 0.)], seed=21, leaf_density=.66), side=dict(w=1.5, roots=[(.73, 0.)], seed=22, leaf_density=.82), zmin=.75,
                               zh='青溪爬牆藤 QB02b 轉角 A（轉角一根老藤）'),
    'QB02b_CornerVine_B': dict(ver='v002', twine=(3, 1.9, .62, 1.2), leaf_dark=1.8, rosette=(1, 2), open_from=.5, kill=.2, rscale=1.65, leaf_rs=1.3, fan=.85, corner=True, h=2.8, leaf=.21, n_attr=700,
                               trunk=(2.3, 2.6), up=.07, infl=.6, shape='palm', flow=.45, zmin=.75,
                               front=dict(w=1.5, roots=[(-.73, 0.), (.66, 0.)], holes=[(-.25, .45, 1.15, 1.95)], seed=31, leaf_density=.7),
                               side=dict(w=1.5, roots=[(.73, 0.)], seed=32, leaf_density=.55, top=.8, n_attr=900),
                               zh='青溪爬牆藤 QB02b 轉角 B（正面有窗、側面較稀）'),
    # QB02c: under an eave or over a window, a run along the top that trails down (grown from the top edge, down=True); no bare foot
    'QB02c_EaveVine_A': dict(ver='v002', even_trails=True, leaf_dark=1.8, rscale=1.45, rosette=(2, 3), w=2.5, h=.9, roots=[(-1.1, 0.), (-.25, 0.), (.6, 0.)], seed=41, leaf=.17, leaf_density=.9, n_attr=900, up=.22, infl=.3,
                             flow=.5, top=.3, hang=.35, down=True, floor=None, trails=10, band=.36, shape='palm', zh='青溪爬牆藤 QB02c 簷下 A（2.5 m 寬、垂 0.9 m）'),
    'QB02c_EaveVine_B': dict(ver='v002', even_trails=True, leaf_dark=1.8, rscale=1.45, rosette=(2, 3), w=3., h=1., roots=[(-1.3, 0.), (-.3, 0.), (.75, 0.)], holes=[(-.55, .55, 0., .32)], seed=43, leaf=.17, leaf_density=.95,
                             n_attr=1000, up=.22, infl=.3, flow=.5, top=.3, hang=.35, down=True, floor=None, trails=12, band=.36, shape='palm',
                             zh='青溪爬牆藤 QB02c 簷下 B（窗上，3 m 寬、垂 1 m、窗頂留空）'),
    'QB02c_EaveVine_C': dict(ver='v002', even_trails=True, leaf_dark=1.8, rosette=(2, 3), w=2., h=.65, roots=[(-.72, 0.), (-.12, 0.), (.55, 0.)], seed=47, leaf=.15, leaf_density=1., n_attr=900, up=.18, infl=.3,
                             flow=.55, top=.3, hang=.4, down=True, floor=None, trails=8, band=.5, rscale=1.6, shape='palm', zh='青溪爬牆藤 QB02c 簷下 C（2 m 寬、垂 0.65 m，短垂）'),
    # QB02d: a flowering vine, 2.5 x 2 m, heart-shaped leaves, clusters of pink-purple five-petal flowers and buds on the upper growth
    'QB02d_FlowerVine_A': dict(ver='v002', petal_k=8, twine=(3, 1.9, .62, 1.2), leaf_dark=1.8, rosette=(1, 2), open_from=.45, kill=.17, rscale=1.6, leaf_rs=1.6, fcl=(.09, .125), fnum=(9, 13), fsep=.24,
                               fan=.8, w=2.5, h=2., roots=[(-.12, 0.)], seed=51, leaf=.16, leaf_density=.75, n_attr=900, trunk=(1.55, 1.85), zmin=.5, up=.1,
                               infl=.32, flow=.6, shape='heart', flower=1., zh='青溪爬牆藤 QB02d 開花 A（兩股老藤絞在一起，花團在上半）'),
    'QB02d_FlowerVine_B': dict(ver='v002', petal_k=8, twine=(3, 1.9, .62, 1.2), leaf_dark=1.8, rosette=(1, 2), open_from=.45, kill=.17, rscale=1.75, leaf_rs=1.75, fcl=(.09, .125), fnum=(9, 13), fsep=.24,
                               fan=.42, w=2.5, h=2., roots=[(-.95, 0.), (.95, 0.)], holes=[(-.4, .4, .62, 1.3)], seed=57, leaf=.16, leaf_density=.8, n_attr=1000,
                               trunk=(1.45, 1.75), zmin=.45, up=.1, infl=.32, flow=.6, shape='heart', flower=1., zh='青溪爬牆藤 QB02d 開花 B（繞窗，花較多）'),
}
FLOOR = .22


def _grow(aid, v, P):
    return V.vine(aid, v['w'], v['h'], roots=v['roots'], holes=v.get('holes', ()), seed=v['seed'], leaf=v['leaf'], leaf_density=v['leaf_density'],
                  n_attr=v['n_attr'], materials=P, lite=True, leaf_floor=v.get('floor', FLOOR), trunk=v.get('trunk'), up=v.get('up', .06),
                  infl=v.get('infl', .36), shape=v.get('shape', V.LOBED), flow=v.get('flow', .62), hang=v.get('hang', 0.), down=v.get('down', False),
                  flower=v.get('flower', 0.), top=v.get('top', 1.), zmin=v.get('zmin', .05), trails=v.get('trails', 0), band=v.get('band', 1.), rscale=v.get('rscale', 1.), fan=v.get('fan', 0.), open_from=v.get('open_from'), kill=v.get('kill', .05), rosette=v.get('rosette', (3, 5)), leaf_rs=v.get('leaf_rs', 1.), fcl=v.get('fcl', (.12, .16)), fnum=v.get('fnum', (8, 12)), fsep=v.get('fsep', .26), twine=v.get('twine'), petal_k=v.get('petal_k', 4), even_trails=v.get('even_trails', False), edge=v.get('edge', .4), leaf_dark=v.get('leaf_dark', 1.), splay=v.get('splay', 0.))


def _xform(o, M):
    o.data.transform(M)
    if 'leaf_base' in o.data.attributes:
        at = o.data.attributes['leaf_base']; a = np.zeros(len(at.data) * 3, np.float32); at.data.foreach_get('vector', a)
        a = a.reshape(-1, 3); a = (np.c_[a, np.ones(len(a))] @ np.array(M, np.float64).T)[:, :3]; at.data.foreach_set('vector', a.astype(np.float32).ravel())


def _join(a, b):
    bpy.ops.object.select_all(action='DESELECT'); a.select_set(True); b.select_set(True); bpy.context.view_layer.objects.active = a
    bpy.ops.object.join(); return a


def corner_walls(v):
    """QB02b: the two walls of an outside corner. The corner edge is the z axis; the front wall runs along +x (its face y = 0, growth
    towards -y), the side wall back along +y (its face x = 0, growth towards -x); the house fills x > 0, y > 0."""
    return v['front'], v['side']


def build(P):
    aid = S['asset']; v = VARIANTS[aid]
    if v.get('corner'):                                                # QB02b: grow each wall flat, then fold the side wall round the corner
        from mathutils import Matrix
        f, sd = corner_walls(v); lasts = []
        so, lo = _grow(aid, dict(v, **f), P); lasts.append(dict(V.LAST))
        M = Matrix.Translation((f['w'] / 2, 0, 0)); _xform(so, M); _xform(lo, M)
        s2, l2 = _grow(aid + '_S', dict(v, **sd), P); lasts.append(dict(V.LAST))
        for o in (s2, l2):                                             # a different set of leaf ids for the side wall
            at = o.data.attributes['leaf_id']; a = np.zeros(len(at.data), np.int32); at.data.foreach_get('value', a)
            a[a > 0] += 100000; at.data.foreach_set('value', a)
        M = Matrix(((0, 1, 0, 0), (-1, 0, 0, sd['w'] / 2), (0, 0, 1, 0), (0, 0, 0, 1))); _xform(s2, M); _xform(l2, M)
        so = _join(so, s2); lo = _join(lo, l2)
        for o in (so, lo):                                             # a stem ring at the corner edge stays outside both walls
            for vt in o.data.vertices:
                if vt.co.x > -.0015 and vt.co.y > -.0015:
                    if vt.co.x < vt.co.y: vt.co.x = -.0015
                    else: vt.co.y = -.0015
        st = dict(name=aid, corner=True, walls=[dict(w=f['w'], h=v['h'], holes=[list(x) for x in f.get('holes', ())], axis='x'),
                                                 dict(w=sd['w'], h=v['h'], holes=[list(x) for x in sd.get('holes', ())], axis='y')],
                  w=f['w'], h=v['h'], holes=[], nodes=sum(x['nodes'] for x in lasts), leaves=sum(x['leaves'] for x in lasts),
                  rootlets=sum(x['rootlets'] for x in lasts), root_diameter_m=[d for x in lasts for d in x['root_diameter_m']],
                  leaf_len_m=[min(x['leaf_len_m'][0] for x in lasts), max(x['leaf_len_m'][1] for x in lasts)], in_hole=sum(x['in_hole'] for x in lasts))
        V.LAST.clear(); V.LAST.update(st)
        objs = [so, lo]
    else:
        objs = _grow(aid, v, P)
    so, lo = objs[:2]
    lz = min(min(vv.co.z for vv in o.data.vertices) for o in objs)
    for o in objs:                                                     # the root's underside on z = 0
        o.data.transform(__import__('mathutils').Matrix.Translation((0, 0, -lz)))
        if 'leaf_base' in o.data.attributes:
            at = o.data.attributes['leaf_base']; a = np.zeros(len(at.data) * 3, np.float32); at.data.foreach_get('vector', a)
            a = a.reshape(-1, 3); a[:, 2] -= lz; at.data.foreach_set('vector', a.ravel())
    S['vine_lift'] = round(-lz, 4)
    ti_core.finish(so, f'{aid}_Stems', None, grain='z', group='Wood')
    ti_core.finish(lo, f'{aid}_Leaves', None, grain='z', group='Main')
    if len(objs) > 2: ti_core.finish(objs[2], f'{aid}_Flowers', None, grain='z', group='Main')     # QB02d: the flowers share the leaf atlas
    S['vine'] = dict(V.LAST)
    S['prop'] = dict(kind='qbvine')


# ------------------------------------------------------------------ LODs: thin the leaves, decimate the wood
KEEP = {1: 2, 2: 7}             # one leaf in n kept
GROW = {1: 1.3, 2: 2.2}         # a kept leaf's scale about its petiole (leaf area: 1.3^2/2 = .85, 2.2^2/7 = .69 of LOD0)
_make_lods = B.make_lods


def _kept(lid, n):
    return lid > 0 and (lid * 2654435761 % 4294967296) / 4294967296 < 1. / n


def vine_lods():
    if B.ASSETS[S['asset']]['kind'] != 'qbvine': return _make_lods()
    tris = lambda me: sum(len(p.vertices) - 2 for p in me.polygons)
    for src in S['lod0'].values():
        S.setdefault('twins_parted', {})[src.name] = B.part_twins(src.data)
    lv0 = S['lod0']; lods = {0: dict(lv0)}; report = {g: {'LOD0': tris(o.data)} for g, o in lv0.items()}
    n0 = sum(r['LOD0'] for r in report.values())
    for lv in (1, 2):
        lods[lv] = {}
        out = {}
        for gname, src in lv0.items():
            me = src.data.copy(); bm = bmesh.new(); bm.from_mesh(me)
            lid = bm.faces.layers.int.get('leaf_id'); vd = bm.faces.layers.int.get('vd')
            gone = [f for f in bm.faces if (f[lid] > 0 and not _kept(f[lid], KEEP[lv])) or f[vd] >= (2 if lv == 1 else 1) and f[lid] == 0]
            bmesh.ops.delete(bm, geom=gone, context='FACES')
            if gname == 'Main':                                        # the kept leaves grow about their petiole
                base = bm.verts.layers.float_vector.get('leaf_base'); k = GROW[lv]
                for vt in bm.verts:
                    b = Vector(vt[base]); vt.co = b + (vt.co - b) * k
                    bx = B.ASSETS[S['asset']]['box']
                    if S['vine'].get('corner'):                                   # QB02b: out of the house quadrant, within 0.35 m of either wall
                        vt.co.x = max(vt.co.x, -V.DEPTH + .01); vt.co.y = max(vt.co.y, -V.DEPTH + .01)
                        if vt.co.x > -.0015 and vt.co.y > -.0015:
                            if vt.co.x < vt.co.y: vt.co.x = -.0015
                            else: vt.co.y = -.0015
                        vt.co.y = min(vt.co.y, bx[1][1] - .01)
                    else:
                        vt.co.y = min(max(vt.co.y, -V.DEPTH + .01), -.0015)      # an enlarged leaf held out from the wall stays inside the 0.35 m
                    vt.co.x = min(max(vt.co.x, bx[0][0] + .01), bx[1][0] - .01); vt.co.z = min(max(vt.co.z, bx[0][2] + .005), bx[1][2] - .01)   # and inside the box
            bm.to_mesh(me); bm.free()
            o = src.copy(); o.data = me; S['lodcol'].objects.link(o)
            o.name = src.name.replace('_LOD0', f'_LOD{lv}'); me.name = o.name
            out[gname] = o
        want_wood = max(200, LODT[lv] * n0 - tris(out['Main'].data))   # the wood brings the total to the target
        o = out['Wood']
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        r = min(1., want_wood / max(tris(o.data), 1))
        if r < .999:
            m = o.modifiers.new('LOD_decimate', 'DECIMATE'); m.use_collapse_triangulate = True; m.ratio = r
            for _ in range(6):
                dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); t_ = e.to_mesh(); n = tris(t_); e.to_mesh_clear()
                if abs(n - want_wood) <= max(2, want_wood * .01): break
                m.ratio = min(1., m.ratio * want_wood / max(n, 1))
            bpy.ops.object.modifier_apply(modifier=m.name)
            pl.orient_faces(o.data, flush=False); pl.spread_zero_uv([o])
        for gname, o in out.items():
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
            except Exception: pass
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
            lods[lv][gname] = o; report[gname][f'LOD{lv}'] = tris(o.data)
    if S['vine'].get('corner'):                                        # QB02b: after twin parting and decimation, nothing inside the walls
        for g in lods.values():
            for o in g.values():
                me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) + np.array(o.location, np.float32)
                m = (co[:, 0] > -.0015) & (co[:, 1] > -.0015)
                if m.any():
                    sx = m & (co[:, 0] < co[:, 1]); sy = m & ~sx
                    co[sx, 0] = -.0015; co[sy, 1] = -.0015
                    me.vertices.foreach_set('co', (co - np.array(o.location, np.float32)).ravel()); me.update()
    S['lods'] = lods
    return report


LODT = {1: .50, 2: .15}
B.make_lods = vine_lods

_export_materials_multi = B.export_materials_multi


def export_materials_multi(cfg):
    """The leaves are single sheets: two-sided (Blender, glTF doubleSided; Unity URP Lit Render Face = Both)."""
    mats = _export_materials_multi(cfg)
    if cfg['kind'] == 'qbvine' and 'Main' in mats:
        m = mats['Main']; m.use_backface_culling = False
        u = dict(m['unity'].to_dict() if hasattr(m['unity'], 'to_dict') else m['unity']); u.update(render_face='Both', note='leaf sheets, two-sided; translucency left to the leaf shader')
        m['unity'] = u
    return mats


B.export_materials_multi = export_materials_multi


# ------------------------------------------------------------------ checks
def _coverage(o, w, h, holes, cell=.02, wall=None):
    """Share of the w x h wall the vine covers seen from the front (-Y), and the share of each window hole. wall (QB02b): 'x' the
    front wall of a corner (x 0..w), 'y' its side wall seen from -X (u = w/2 - y)."""
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) + np.array(o.location, np.float32)
    nx, nz = int(round(w / cell)), int(round(h / cell)); grid = np.zeros((nz, nx), bool)
    xs = -w / 2 + (np.arange(nx) + .5) * cell; zs = (np.arange(nz) + .5) * cell
    me.calc_loop_triangles()
    tri = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
    if wall == 'x': P = np.c_[co[:, 0] - w / 2, co[:, 2]]
    elif wall == 'y': P = np.c_[w / 2 - co[:, 1], co[:, 2]]
    else: P = co[:, [0, 2]]
    for a, b, c in P[tri]:
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0]); z0, z1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        i0, i1 = max(0, int((x0 + w / 2) / cell)), min(nx - 1, int((x1 + w / 2) / cell)); k0, k1 = max(0, int(z0 / cell)), min(nz - 1, int(z1 / cell))
        if i1 < i0 or k1 < k0: continue
        X, Z = np.meshgrid(xs[i0:i1 + 1], zs[k0:k1 + 1])
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12: continue
        l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Z - c[1])) / d; l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Z - c[1])) / d
        grid[k0:k1 + 1, i0:i1 + 1] |= (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)
    wall = np.ones_like(grid)
    hole = []
    for hx0, hx1, hz0, hz1 in holes:
        mk = (xs[None, :] > hx0) & (xs[None, :] < hx1) & (zs[:, None] > hz0) & (zs[:, None] < hz1)
        hole.append(round(float(grid[mk].mean()), 3)); wall &= ~mk
    return round(float(grid[wall].mean()), 3), hole


def qbvine_checks(aid, check, cfg):
    st = S['vine']; o = S['lods'][0]['Main']
    lo, hi = pl.eval_bounds(list(S['lods'][0].values()))
    if st.get('corner'):                                               # nothing inside the house quadrant, nothing further than 0.35 m out
        co = np.concatenate([_co(x) for g in S['lods'].values() for x in g.values()])
        inside = int(((co[:, 0] > .001) & (co[:, 1] > .001)).sum())
        check('back_flat_on_wall_depth_035', inside == 0 and lo.x >= -V.DEPTH - .001 and lo.y >= -V.DEPTH - .001,
              {'vertices_inside_the_walls': inside, 'x_min_m': round(lo.x, 4), 'y_min_m': round(lo.y, 4), 'depth_limit_m': V.DEPTH})
    else:
        check('back_flat_on_wall_depth_035', hi.y <= .001 and lo.y >= -V.DEPTH - .001, {'y_min_m': round(lo.y, 4), 'y_max_m': round(hi.y, 4), 'depth_limit_m': V.DEPTH})
    rd = max(st['root_diameter_m'])
    check('old_stem_2_to_4_cm', .02 <= rd <= .04, {'root_diameters_m': st['root_diameter_m']})
    a, b = st['leaf_len_m']
    check('leaf_sizes_differ_by_two', b >= 1.9 * a, {'leaf_length_min_max_m': st['leaf_len_m'], 'leaves': st['leaves']})
    check('rootlets_grip_the_wall', st['rootlets'] >= 40, {'rootlets': st['rootlets']})
    if st.get('corner'):
        cs = [_coverage(o, wl['w'], wl['h'], wl['holes'], wall=wl['axis']) for wl in st['walls']]
        cov = min(c for c, _ in cs); hole = [x for _, hs in cs for x in hs]
    else:
        cov, hole = _coverage(o, st['w'], st['h'], st['holes'])
    check('wall_shows_through_40_to_80', .2 <= cov <= .6,        # the wall shows through 40-80 %: leaves cover 20-60 %
          {'covered_share_of_wall': cov, 'note': 'front view, 2 cm cells, LOD0'})
    check('window_kept_clear', st['in_hole'] == 0 and all(x <= .15 for x in hole), {'stem_nodes_in_window': st['in_hole'], 'window_covered_share': hole})
    lids = {f'LOD{lv}': len({i for i in np.unique(_attr(S['lods'][lv]['Main'], 'leaf_id')) if i > 0}) for lv in (0, 1, 2)}
    check('lods_thin_the_leaves', lids['LOD0'] > lids['LOD1'] > lids['LOD2'] > 0, {'leaves_per_lod': lids})
    if VARIANTS[aid].get('flower'):                                    # QB02d: the pink-purple flowers come in clusters, not scattered
        check('flowers_in_clusters', st.get('clusters', 0) >= 12 and st.get('flowers', 0) >= 6 * st.get('clusters', 1),
              {'flowers': st.get('flowers'), 'clusters': st.get('clusters'), 'note': 'open five-petal flowers, at least 6 a cluster; buds besides'})
    return {'coverage': cov, 'window_covered_share': hole, 'leaves_per_lod': lids, 'root_diameter_m': st['root_diameter_m'],
            'leaf_length_m': st['leaf_len_m'], 'rootlets': st['rootlets'], 'lifted_m': S.get('vine_lift')}


def _co(o):
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); return co.reshape(-1, 3) + np.array(o.location, np.float32)


def _attr(o, name):
    at = o.data.attributes.get(name)
    if at is None: return np.zeros(0, np.int32)
    a = np.zeros(len(at.data), np.int32); at.data.foreach_get('value', a); return a


B.qbvine_checks = qbvine_checks


# ------------------------------------------------------------------ register
NOTE = ('青溪爬牆藤 QB02（工作包 2026-12-04 B 第二批）：先長藤再長葉。藤在牆面上用空間殖民法從牆腳長出、繞過窗洞，粗細照管徑法則，'
        '老藤出牆腳 2–4 公分、越往上越細，老藤上每 10–20 公分有小氣根抓牆；葉子是掌狀三大裂＋兩小基裂、心形葉基、邊緣有齒的彎小網格（每片 48 面，葉面拱起、葉尖下垂、微扭），'
        '離牆有角度，大小差兩倍，老葉深、新葉嫩黃綠。背面平貼 y = 0 的牆面、往 -Y 長，最厚 0.35 m；原點在底邊中點，'
        '可左右鏡射用（葉子雙面）。牆腳 22 公分內不長葉（老藤裸露）。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H24_RoadEast2'].items() if k in ('cond', 'minTier', 'uv_shape')}
    for aid, v in VARIANTS.items():
        if v.get('corner'):
            wf, ws, h = v['front']['w'], v['side']['w'], v['h']
            geo = dict(limit=(wf + V.DEPTH + .2, ws + V.DEPTH + .2, h + .3), box=((-V.DEPTH, -V.DEPTH, 0.), (wf + .2, ws + .2, h + .3)),
                       origin='the foot of the outside corner: the front wall face y = 0 along +x, the side wall face x = 0 along +y, the house in x > 0, y > 0; '
                              'growth towards -y and -x; z = 0 at the root', slot='A1_QingxiVillage_CornerVine')
        else:
            w, h = v['w'], v['h']
            geo = dict(limit=(w + .4, V.DEPTH, h + .3), box=((-w / 2 - .2, -V.DEPTH, 0.), (w / 2 + .2, 0., h + .3)), slot='A1_QingxiVillage_WallVine',
                       origin='bottom centre of the wall patch: x across the wall, the back on the wall plane y = 0, growth towards -Y; z = 0 at the root')
        ASSETS[aid] = dict(common, kind='qbvine', ver=v.get('ver', 'v001'), zh=v['zh'], palette=palette, build=build, tex=2048, tex_atlas={'Main': 2048, 'Wood': 1024},
                           atlases={'Main': ['Main'], 'Wood': ['Wood']}, no_collision=True, clamp_max=.02, **geo,
                           ref='QB02', reference='docs/execution/2026-12-04/refs/QB02 (the work pack reference crops, K2 and K5) and the K4 concept (磨坊放大)',
                           note=NOTE, method='procedural growth (art/source/qingxi-mill-vines-b/qb02_vines.py: space colonisation on the wall plane, pipe-rule radii, '
                                             'bent leaf meshes after docs/standards/material-kit section 8); procedural shaders baked to two atlases (leaves 2048, wood 1024); '
                                             'leaf LODs thinned and enlarged after undergrowth-c',
                           based_on='new piece (work pack 2026-12-04 QB02)')


register(B.ASSETS)


# ------------------------------------------------------------------ look: the vine on a lime wall, procedural (no bake)
def look(aid, out, tag, samples=64):
    B.build(aid)
    ti_core.write_grain_attributes()
    S['cut'].hide_render = True
    sc = bpy.context.scene
    v = VARIANTS[aid]; corner = v.get('corner')
    w, h = (v['front']['w'], v['h']) if corner else (v['w'], v['h'])
    wm = bpy.data.materials.new('Look_Wall'); wm.use_nodes = True; bs = next(n for n in wm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    Nn, Ll = wm.node_tree.nodes, wm.node_tree.links
    Ll.new(CT.mix(Nn, Ll, CT.nz(Nn, Ll, 3, 6, .6), (.62, .58, .5), (.78, .75, .68)), bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .9
    if corner:                                                         # the house block behind the corner
        bpy.ops.mesh.primitive_cube_add(location=(1.2, 1.2, h / 2 + .2)); wall = bpy.context.object; wall.scale = (1.198, 1.198, h / 2 + .4)
    else:
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, .002, h / 2 + .2)); wall = bpy.context.object
        wall.scale = (w + 1.4, h + 1., 1); wall.rotation_euler.x = math.pi / 2
    wall.data.materials.append(wm)
    if v.get('down'):                                                  # QB02c: a dark tiled eave edge just above the vine
        bpy.ops.mesh.primitive_cube_add(location=(0, -.3, h + .12)); e = bpy.context.object; e.scale = (w / 2 + .7, .34, .06); e.rotation_euler.x = -.25
        em = bpy.data.materials.new('Look_Eave'); em.use_nodes = True
        next(n for n in em.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.06, .06, .065, 1); e.data.materials.append(em)
    holes = [(x0 + w / 2, x1 + w / 2, z0, z1) for x0, x1, z0, z1 in v['front'].get('holes', ())] if corner else v.get('holes', ())
    for hx0, hx1, hz0, hz1 in holes:                     # the window: a dark recess with a timber frame
        bpy.ops.mesh.primitive_cube_add(location=((hx0 + hx1) / 2, -.0005 if corner else .03, (hz0 + hz1) / 2)); c = bpy.context.object
        c.scale = ((hx1 - hx0) / 2 - .02, .002 if corner else .03, (hz1 - hz0) / 2 - .02)
        cm_ = bpy.data.materials.new('Look_Window'); cm_.use_nodes = True
        next(n for n in cm_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.05, .035, .025, 1); c.data.materials.append(cm_)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, -6, 0)); g = bpy.context.object
    gm = bpy.data.materials.new('Look_Ground'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.12, .1, .07, 1); g.data.materials.append(gm)
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.; s.data.color = (1, .86, .7); s.data.angle = math.radians(2)
    az, el = math.radians(-60), math.radians(32)
    s.rotation_euler = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))).to_track_quat('Z', 'Y').to_euler()
    wd = bpy.data.worlds.new('W'); sc.world = wd; wd.use_nodes = True
    bg = next(n for n in wd.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.55, .62, .72, 1); bg.inputs['Strength'].default_value = .8
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    os.makedirs(out, exist_ok=True)
    def shoot(name, loc, target, lens, res=(1400, 1400)):
        bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = lens; c.data.sensor_width = 36
        c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.filepath = os.path.join(out, f'{aid}_{name}_{tag}.png'); bpy.ops.render.render(write_still=True); print('RENDERED', sc.render.filepath, flush=True)
    if corner:
        shoot('front', (-3.6, -3.6, h / 2 + .3), (.3, .3, h / 2), 35)
        shoot('three_quarter', (1.2, -5.2, 1.9), (.5, 0, 1.4), 35)
        shoot('close', (-1.0, -1.0, 1.1), (0, 0, 1.), 40, (1400, 1000))
    else:
        shoot('front', (0, -6.2, h / 2 + .1), (0, 0, h / 2 + .1), 35)
        shoot('three_quarter', (3.6, -4.6, 2.2), (0, 0, 1.5), 35)
        shoot('close', (-.6, -1.5, 1.0), (-.65, 0, .85), 40, (1400, 1000))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f'{aid}_look_{tag}.blend'))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    kv = {a.split('=')[0]: a.split('=', 1)[1] for a in argv if '=' in a}
    ids = [a for a in argv if a in VARIANTS]
    for aid in ids:
        if 'look' in kv: look(aid, kv['look'], kv.get('tag', 'v1'), int(kv.get('samples', 64)))
        else: B.run(aid, '--force' in argv)
