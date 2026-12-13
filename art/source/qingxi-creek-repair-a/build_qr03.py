# QR03 silted irrigation channel = broken QS04 (A, Johnnnny0823) - docs/execution/2026-12-07/A-150h-creek-repair-states.md batch 1.
#   Same section and end faces as QS04 (v002b: inner 0.8, depth 0.38, wall 0.3, 4 m; ground z=0, bed z=-0.14, top z=+0.24) so they swap.
#   Pieces: Silted (sample, mud almost flush with the wall top), HalfCleared (one side dug to the bed, hoe marks on the cut face),
#   Blocked (downstream mouth plugged with mud and dead branches). A few capstones loose and leaning inwards.
#   Mud is its own object <ID>_Mud_LOD0-2 with its own 1024 textures (core's QR01 cracked-mud material can replace it later).
#   blender -b --factory-startup -P build_qr03.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
src = open(os.path.join(COM, 'build_qs04.py'), encoding='utf-8').read()
exec(src[src.index('IW, WT, BED'):src.index('PIECES = {')])      # IW WT BED TOP CAPH WL WALL_TOP, bend_obj, wall(), bed() from QS04
PKG = 'docs/execution/2026-12-07/A-150h-creek-repair-states.md'


def mud_mat(name, pz=None):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']; oz = K.obj_z(N, L)
    big = K.nz(N, L, 1.2, 4, .55, None, ob)
    vec, _ = V.scan_vec(N, L, 1.6, False)                         # v002: scanned mud (brown_mud_02) instead of noise
    c = K.mix(N, L, 1, V.img(N, 'brown_mud_02_diff_2k.png', vec).outputs['Color'], (.8, .75, .7), 'MULTIPLY')
    dry = K.mask(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', big, .5), K.mth(N, L, 'MULTIPLY', oz, 2.0)), .38, .52)       # higher mud dries paler
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', dry, .8), c, K.ramp(N, L, K.nz(N, L, 9, 5, .6, None, ob), CFG.get('dryc', [(.4, (.2, .155, .105)), (.6, (.27, .215, .15))])))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 30, 3, .5, None, ob), .68, .71), .7), c, (.20, .19, .16))   # grit
    rgh = K.mth(N, L, 'ADD', CFG.get('wetr', .62), K.mth(N, L, 'MULTIPLY', dry, .95 - CFG.get('wetr', .62)))
    if pz is not None:                                                # v002b review: puddles standing in the low spots of the mud
        pud = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 3, .5, None, ob), .008)), pz, pz + .012))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', pud, .9), c, (.028, .032, .026)); rgh = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', rgh, K.mth(N, L, 'SUBTRACT', 1, pud)), K.mth(N, L, 'MULTIPLY', pud, .04))
    L.new(c, B.inputs['Base Color'])
    L.new(rgh, B.inputs['Roughness'])                                 # wet = glossy
    nm = N.new('ShaderNodeNormalMap'); L.new(V.img(N, 'brown_mud_02_nor_gl_2k.png', vec, 'Non-Color').outputs['Color'], nm.inputs['Color'])
    L.new(K.bump(N, L, K.nz(N, L, 18, 8, .7, None, ob), .3, .008, nm.outputs['Normal']), B.inputs['Normal'])
    return m


def mud_surface(name, L, rr, zf, res=.04):
    """grid over the channel inside (x -L/2..L/2, y -IW/2..IW/2), height zf(x, y) (None = no mud), solidified down to the bed"""
    import bmesh
    nx, ny = int(L / res), int(IW / res)
    bm = bmesh.new(); V = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = -L / 2 + L * i / nx, -IW / 2 + .01 + (IW - .02) * j / ny
            z = zf(x, y)
            if z is not None: V[i, j] = bm.verts.new((x, y, max(BED + .005, z)))
    for i in range(nx):
        for j in range(ny):
            q = [V.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if all(q): bm.faces.new(q)
    bnd = [e for e in bm.edges if e.is_boundary]
    ex = bmesh.ops.extrude_edge_only(bm, edges=bnd)
    nv = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in nv: v.co.z = BED + .002                                            # vertical skirt straight down to the bed
    ne = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMEdge) and all(v in nv for v in g.verts)]
    bmesh.ops.holes_fill(bm, edges=ne, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.data.update(); return o


def lean_caps(parts, rr, n):
    caps = [o for o in parts if '_Cap_' in o.name]; rr.shuffle(caps)
    for o in caps[:n]:
        c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices); side = 1 if c.y > 0 else -1
        a = side * math.radians(rr.uniform(14, 24)); ca, sa = math.cos(a), math.sin(a)
        piv = Vector((c.x, side * IW / 2, WALL_TOP))                     # tip over the inner edge
        for v in o.data.vertices:
            d = v.co - piv; v.co = piv + Vector((d.x, d.y * ca - d.z * sa, d.y * sa + d.z * ca)) + Vector((0, -side * .04, -.03))
        o.data.update()


def branches(name, rr, n, x0, x1, zc):
    wm = K.old_wood(name + '_WoodProc', axis='X', cols=((.075, .048, .026), (.2, .135, .075), (.33, .24, .15))); out = []
    for i in range(n):
        ln = rr.uniform(.6, 1.4); r = rr.uniform(.025, .05)
        b = K.hewn_box(f'{name}_Br{i}', (0, 0, 0), (ln, r * 2, r * 2), wm, wob=2.0)
        b.rotation_euler = (rr.uniform(-.3, .3), rr.uniform(-.12, .12), rr.uniform(-.9, .9)); b.location = (rr.uniform(x0, x1), rr.uniform(-.35, .35), zc + rr.uniform(-.05, .08))
        Q.apply_all(b); bpy.ops.object.transform_apply(location=True); out.append(b)
    return out


def litter(name, rr, zf, n):
    pts = []
    for _ in range(200):
        x, y = rr.uniform(-1.9, 1.9), rr.uniform(-.45, .45); z = zf(x, y)
        if z is not None and z > BED + .08: pts.append((x, y, z + .005))
    atlas = os.path.join(OUT, '_shared', 'QS_LeafAtlas.png'); os.makedirs(os.path.dirname(atlas), exist_ok=True)
    if not os.path.exists(atlas): Q.leaf_atlas(atlas)
    return Q.ground_detail(name, pts[:max(8, n // 3)], rr, atlas, leaves=n, tufts=4, h=.18)


def build(pid, P):
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); return
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')
    rr = random.Random(P['seed']); L = 4.0; x0, x1 = -2, 2
    mat = Q.qs01_granite(pid + '_Proc', moss=1.2, wl=WL, reach=.25)
    walls = wall(pid + '_WallL', x0, x1, 1, mat, rr) + wall(pid + '_WallR', x0, x1, -1, mat, rr)
    lean_caps(walls, rr, P.get('lean', 3))
    falls = []                                                        # v002b review: stretches of wall collapsed, their blocks lying in the ditch
    for zi, (cx, side, w) in enumerate(P.get('collapse', ())):
        for o in walls:
            if o.get('keepmat'): continue
            c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
            if abs(c.x - cx) < w / 2 and c.y * side > 0 and c.z > (FOUND + WALL_TOP) / 2 - .02: falls.append((o, c, side))
    parts = walls + bed(pid + '_Bed', x0, x1, mat, rr)
    sd = Vector((rr.uniform(0, 50), rr.uniform(0, 50), 0))
    lump = lambda x, y, a=CFG.get('lump', .1): a * noise.noise(sd + Vector((x * 1.6, y * 1.6, 0))) + a * .6 * noise.noise(sd + Vector((x * 4, y * 4, 7))) + .012 * noise.noise(sd + Vector((x * 7, y * 7, 3)))
    kind = P['kind']
    if kind == 'silted':
        zf = lambda x, y: TOP - .13 + lump(x, y) - .05 * (1 - (2 * y / IW) ** 2) * 0 + .03 * (abs(2 * y / IW) ** 3)   # mud rises against the walls
    elif kind == 'half':
        def zf(x, y):
            e = .05 * math.sin(x * 1.3 + 1) + .04 * noise.noise(sd + Vector((x * 2, 0, 0)))                        # dig edge wanders
            if y < e - .12: return BED + .02 + .015 * noise.noise(sd + Vector((x * 5, y * 5, 1)))                 # dug side: thin wet mud
            t = min(1, (y - (e - .12)) / .22)                                                                        # cut slope 22 cm
            hoe = .018 * math.sin(x * 2 * math.pi / .16) * (1 - abs(2 * t - 1))                                    # hoe strokes across the slope
            return BED + .02 + (TOP - .12 - BED) * (t * t * (3 - 2 * t)) + lump(x, y) * t + hoe
    else:                                                                                                            # blocked mouth at +X
        def zf(x, y):
            t = max(0, min(1, (x - .2) / 1.3))
            return BED + .03 + (TOP - .02 - BED) * (t * t * (3 - 2 * t)) + lump(x, y) * t + .03 * (1 - t) * noise.noise(sd + Vector((x * 4, y * 4, 2)))
    for i in range(CFG.get('fallen', 4) if kind != 'blocked' else 2):          # wall stones fallen in, lying on the mud
        x = rr.uniform(-1.7, 1.7); sd_ = rr.choice((1, -1)); y = sd_ * rr.uniform(.18, .36); z = zf(x, y)
        st = K.cut_stone(f'{pid}_Fall{i}', (rr.uniform(.26, .4), rr.uniform(.18, .26), rr.uniform(.13, .18)), mat, seed=rr.randint(1, 999), chip=1.3, res=.03)
        st.rotation_euler = (rr.uniform(-.5, .5), sd_ * rr.uniform(.2, .6), rr.uniform(0, 3.1)); st.location = (x, y, z + .03)
        Q.apply_all(st); bpy.ops.object.transform_apply(location=True); K.set_tv(st, [rr.random()] * len(st.data.vertices)); parts.append(st)
    for o, c, side in falls:                                         # tip each fallen block over into the channel and drop it onto the mud
        a = side * rr.uniform(.6, 1.5); ca, sa = math.cos(a), math.sin(a); tx = Vector((rr.uniform(-.15, .15), -side * rr.uniform(.25, .5), 0))
        for v in o.data.vertices:
            d_ = v.co - c; v.co = c + Vector((d_.x, d_.y * ca - d_.z * sa, d_.y * sa + d_.z * ca)) + tx
        o.data.update(); zmin = min(v.co.z for v in o.data.vertices); nc = c + tx
        zs = zf(nc.x, max(-IW / 2 + .05, min(IW / 2 - .05, nc.y))) or BED
        for v in o.data.vertices: v.co.z += zs - zmin - .04
        o.data.update()
    mud = mud_surface(pid + '_Mud', L, rr, zf)
    mzs = sorted(v.co.z for v in mud.data.vertices if v.co.z > BED + .01)
    mud.data.materials.append(mud_mat(pid + '_MudProc', mzs[int(len(mzs) * .12)] if mzs else None))
    extra = branches(pid, rr, P.get('branches', 3), -1.6, 1.6, TOP - .08) if kind != 'blocked' else branches(pid, rr, 11, .5, 1.9, TOP - .05)
    for o in parts:
        if o.get('keepmat'): continue
        o.data.materials.clear(); o.data.materials.append(mat)
    o = Q.join(parts, pid); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    Q.decimate(o, min(1, 16000 / Q.tris(o))); Q.uv_unwrap(o, margin=.004, angle=50)
    Q.bake(o, os.path.join(d, 'Textures', pid), 2048, off=(P['seed'] % 37, P['seed'] % 23, 0))
    br = Q.join(extra, pid + '_Branches'); Q.decimate(br, min(1, 2500 / Q.tris(br))); Q.uv_unwrap(br)
    Q.bake(br, os.path.join(d, 'Textures', pid + '_Branches'), 512)
    Q.decimate(mud, min(1, 5000 / Q.tris(mud))); Q.uv_unwrap(mud, angle=66)
    Q.bake(mud, os.path.join(d, 'Textures', pid + '_Mud'), 1024, off=(P['seed'] % 11, 0, 0))
    Ls = Q.lods(o, pid); Lm = Q.lods(mud, pid + '_Mud'); Lb = Q.lods(br, pid + '_Branches')
    allL = {**Ls, **{f'Mud_{k}': v for k, v in Lm.items()}, **{f'Branches_{k}': v for k, v in Lb.items()}}
    det = litter(f'{pid}_Detail_Litter', rr, zf, 60 if kind != 'half' else 30)
    cols = []
    for nm, cy in (('WallL', IW / 2 + WT / 2), ('WallR', -(IW / 2 + WT / 2))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, cy, (BED + TOP) / 2)); b = bpy.context.object; b.scale = (L, WT, TOP - BED); Q.apply_all(b)
        bpy.ops.object.transform_apply(location=True); b.name = f'{pid}_Collision_{nm}'; cols.append(b)
    cm = mud.copy(); cm.data = Lm['LOD2'].data.copy(); bpy.context.scene.collection.objects.link(cm); cm.name = f'{pid}_Collision_Mud'; cm.data.materials.clear(); cols.append(cm)
    info = {'name_zh': P['zh'], 'package': PKG, 'slot': 'A1_QingxiCreek_SiltedChannel', 'state': 'broken (dry creek stage)',
            'interface': {'same_as': 'QS04', 'inner_width_m': IW, 'inner_depth_m': round(TOP - BED, 2), 'wall_thickness_m': WT, 'segment_length_m': L,
                          'ground_z': 0, 'bed_top_z': BED, 'wall_top_z': TOP, 'flow': '+X'},
            'meshes': 'LOD0-2 = walls+bed (2048 textures); <ID>_Mud_LOD0-2 (1024); <ID>_Branches_LOD0-2 (512); Collision_Mud is the mud LOD2 (non-convex MeshCollider)',
            'texture_resolution_px': {f'{pid}{s}_{t}.png': [n, n] for s, n in (('', 2048), ('_Mud', 1024), ('_Branches', 512)) for t in ('Albedo', 'Normal', 'ORM', 'MaskURP')}}
    Q.export(d, pid, info, allL, cols, details=[det], sockets=[Q.socket('Socket_FlowIn', (x0, 0, BED)), Q.socket('Socket_FlowOut', (x1, 0, BED))], blend_dir=os.path.join(OUT, '_blend'))


PIECES = {
    'QR03_Silted': dict(zh='淤住的水渠 淤滿（泥面跟渠壁頂差不多平、三塊蓋石往內倒）', kind='silted', seed=3031, lean=3, collapse=((-.9, 1, .9), (1.1, -1, .7))),
    'QR03_HalfCleared': dict(zh='淤住的水渠 清了一半（一邊挖到見底、一邊還是泥，切面有鋤頭痕）', kind='half', seed=3047, lean=2, branches=1, collapse=((.6, 1, .8),)),
    'QR03_Blocked': dict(zh='淤住的水渠 渠口堵住（下游端被泥和枯枝塞滿）', kind='blocked', seed=3061, lean=2, collapse=((1.2, -1, .9),)),
}
for pid, P in PIECES.items():
    if not ONLY or pid in ONLY: build(pid, P)
print('QR03 BUILD DONE')
