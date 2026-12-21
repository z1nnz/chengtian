# QY01 豬圈 b 款（工作包 2026-12-07 B QY01「木柵＋瓦頂 1」，12/15 B 包，joshsu54）
#   QY01b：四面木柵（低石腳上立一排鋸開的扁方板，兩道扁木條橫木）＋後半一片單坡小青瓦頂（板瓦＋筒瓦，簷口瓦當）。
#          正面一扇關著的木柵門，木門閂插著。裡面被踩爛的泥地和稻草，後半瓦頂下鋪乾草；左邊柵欄內一條短石槽；門外一個木提桶。沒有動物。
#   和 QY01a 不一樣：牆（木柵 vs 亂石牆）、頂（青瓦 vs 茅草）、新舊（木頭用了幾年、暖黃褐 vs 發黑的老木）、門（關著、門閂 vs 半開、麻繩）。
#   原點：底部中心、z = 0 在地面；正面（柵門）朝 −Y。
#   blender -b -P art/source/qingxi-yards-b/qy01b.py -- look=<資料夾> tag=r1 [clay] [samples=96] [shots=a,b]
#   blender -b -P art/source/qingxi-yards-b/qy01b.py -- build          烘貼圖、LOD、碰撞、匯出到 art/exports/qingxi-yards-b/QY01b_PigPen/
import bpy, bmesh, os, sys, math, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qy_common as Q
from qy_common import K, arg, AV

SID, VER = 'QY01b_PigPen', arg('ver', 'v001')
Q.clear()
R = random.Random(202)

W2, D2 = 1.25, 1.0                              # 半寬、半深（外緣）
FI = .12                                        # 柵欄中線離外緣
SH, ST = .22, .21                               # 石腳高、厚（比柵板厚一點就好，不要凸出一大圈）
FH = 1.02                                       # 柵板頂（平均）
GATE = .36                                      # 門洞半寬（門柱中線）
YF, YB = .02, D2 - FI                           # 瓦頂前、後柱的 y（後柱就是後面兩根角柱）
HF, HB = 1.42, 1.90                             # 前、後柱頂高
SLP = (HB - HF) / (YB - YF)

# ---------- 材質 ----------
GR = Q.granite('QY01b_Footing', moss=.7, reach=.08, lichen=.15, pale=.15, speck=.1, cavity=.85, mcol=((.020, .032, .008), (.085, .105, .028)))
TR = Q.granite('QY01b_TroughStone', cols=((.10, .088, .068), (.29, .255, .20)), moss=.35, reach=.05, lichen=.15, splash=.2, grain=120, streak=.2)
MO = Q.mortar('QY01b_Mortar')
TL = Q.clay_tile('QY01b_Tile')
STR = Q.straw_mat('QY01b_Straw', wet=.03)
THX = Q.thatch('QY01b_StrawBed', age=1.1, axis='X')
MUD = Q.mud_floor('QY01b_Mud')
SW = Q.swill('QY01b_Swill')
FZ = Q.wood('QY01b_FenceZ', 'Z', Q.WOOD_TAN, 1.0, damp=.55, moss=.08, ring=.055)          # 柵板：下段被泥水濺黑
FX = Q.wood('QY01b_FenceX', 'X', Q.WOOD_TAN, 1.0, damp=.1, ring=.055)
FY = Q.wood('QY01b_FenceY', 'Y', Q.WOOD_TAN, 1.0, damp=.1, ring=.055)
PZ = Q.wood('QY01b_PostZ', 'Z', Q.WOOD_TAN, 1.2, damp=.5, moss=.1, ring=.055)
RX = Q.wood('QY01b_RoofX', 'X', Q.WOOD_OLD, 1.1)                                # 瓦下的木料在陰影裡、比較舊
RY = Q.wood('QY01b_RoofY', 'Y', Q.WOOD_OLD, 1.1)
GZ = Q.wood('QY01b_GateZ', 'Z', Q.WOOD_TAN, 1.1, damp=.5, moss=.06, ring=.055)
GX = Q.wood('QY01b_GateX', 'X', Q.WOOD_TAN, 1.1, damp=.15, ring=.055)
PL = Q.wood('QY01b_Pail', 'Z', Q.WOOD_MID, .9, damp=.2)
for m_, ax_ in ((FZ, 'Z'), (PZ, 'Z'), (GZ, 'Z'), (FX, 'X'), (FY, 'Y'), (GX, 'X')):   # 露天的柵板、柱、橫桿、門：曬灰、起毛、乾裂、雨痕
    Q.board_weather(m_, ax_, grey=.3, warm=True, stain=1. if m_ in (FZ, GZ, PZ) else .35)
for m_ in (FZ, PZ, GZ):                                                          # 直立木料：纖維溝、往下流的水漬、下段被豬拱濺的泥（到 0.45 m）
    Q.stave_weather(m_, (0, 0), foot=.6, rim=(5., 5.1))
FE = Q.rust_iron('QY01b_Iron')
RP = Q.rope_mat('QY01b_Rope')


# ---------- 石腳：一層方一點的花崗岩，比 QY01a 的牆石扁、整齊，上面平，柵板插在上面 ----------
def footing_run(bm, tv, a0, a1, fixed, axis, seed, gaps=()):
    rr = random.Random(seed)
    rot0 = 0 if axis == 'x' else math.pi / 2
    a = a0
    while a < a1 - .04:
        ln = rr.uniform(.26, .46)
        s0, s1 = a, min(a1, a + ln); a += ln
        for g0, g1 in gaps:
            if s0 < g0 < s1: s1 = g0
            if s0 < g1 < s1: s0 = g1
        if any(g0 <= (s0 + s1) / 2 <= g1 for g0, g1 in gaps) or s1 - s0 < .08: continue
        L_ = s1 - s0 - rr.uniform(.012, .025)
        h = SH + rr.uniform(-.025, .01)
        mid = (s0 + s1) / 2
        c = (mid, fixed + rr.uniform(-.01, .01), h / 2 - .03) if axis == 'x' else (fixed + rr.uniform(-.01, .01), mid, h / 2 - .03)
        n = Q.stone_block(bm, c, (L_, ST * rr.uniform(.95, 1.05), h + .03), rr.uniform(0, 99), rot=rot0 + rr.uniform(-.04, .04),
                          ex=rr.uniform(4., 5.), cuts=rr.randint(4, 6), lump=.025, sub=2 if L_ > .3 else 1, face=.7)
        tv.extend([rr.random()] * n)


bm = bmesh.new(); tv = []
footing_run(bm, tv, -W2, W2, -D2 + FI, 'x', 21, gaps=((-GATE + .05, GATE - .05),))
footing_run(bm, tv, -W2, W2, D2 - FI, 'x', 22)
footing_run(bm, tv, -D2 + FI + ST * .5, D2 - FI - ST * .5, -W2 + FI, 'y', 23)
footing_run(bm, tv, -D2 + FI + ST * .5, D2 - FI - ST * .5, W2 - FI, 'y', 24)
n = Q.stone_block(bm, (0, -D2 + FI, .04), (2 * GATE - .06, ST + .06, .11), 7.7, ex=4, cuts=5, lump=.02, sub=2, face=.4)   # 門檻石：被踩得低、平
tv.extend([.75] * n)
footing = K.mesh_obj(bm, 'QY01b_Footing', GR); Q.set_attr(footing, 'tv', tv); Q.sharp_by_angle(footing, 38)


# ---------- 柵板：鋸開的扁方板（照 tv-2、scene-2），稜邊小倒角、面微微翹（瓦形）；每片寬窄、高矮、頂的斷法都不一樣 ----------
def slab(name, w, t, h, mat, kind, rr, chew=0.):
    """在自己的座標做：x 橫、y 厚（−y 是圓背、朝外）、z 往上，底在 z = 0。kind：flat 斜切平頂、point 削尖、rag 劈斷參差。"""
    nseg = max(4, int(h / .05))
    cup = rr.uniform(-.12, .12)                                                 # 乾了以後翹成淺瓦形
    sec = [(-.5, -.12), (-.5, -.88), (-.47, -1.), (-.25, -1. - .5 * cup), (0., -1. - cup), (.25, -1. - .5 * cup), (.47, -1.), (.5, -.88), (.5, -.12), (.47, 0.), (0., cup * .6), (-.47, 0.)]
    sd = Vector((rr.uniform(0, 99), rr.uniform(0, 99), 0))
    tilt = rr.uniform(-.05, .05) if kind == 'flat' else 0
    bm = bmesh.new(); rings = []
    for q in range(nseg + 1):
        z = h * q / nseg
        sw = 1 + .06 * K.fb(sd + Vector((0, 0, z * 2)), 1, 2)
        ring = []
        for u, v in sec:
            x = u * w * sw + .004 * K.fb(sd + Vector((u * 9, z * 6, 3)), 1, 2)
            y = v * t * (1 + .1 * K.fb(sd + Vector((u * 5, z * 4, 7)), 1, 2))
            zz = z
            if q == nseg:                                                       # 頂端
                if kind == 'flat': zz = z + tilt * x / (w / 2) * w
                elif kind == 'point': zz = z - (abs(x) / (w / 2)) * w * .55
                else: zz = z - .045 * (1 + K.fb(sd + Vector((x * 30, 1, 0)), 1, 2)) - .035 * abs(math.sin(x * 55 + sd.x)) - .03 * max(0, math.sin(x * 23 + sd.y))   # 斷口參差、有幾根尖刺
            if chew and z < .16 and x > 0:                                      # 豬啃掉一角（板子下段、靠一邊）
                k = max(0, 1 - z / .16) * max(0, x / (w / 2))
                x -= k * chew * (1 + .3 * K.fb(sd + Vector((z * 40, 5, 0)), 1, 2)); y *= 1 - .4 * k
            ring.append(bm.verts.new((x, y, zz)))
        rings.append(ring)
    m_ = len(sec)
    for q in range(nseg):
        for e in range(m_):
            bm.faces.new((rings[q][e], rings[q][(e + 1) % m_], rings[q + 1][(e + 1) % m_], rings[q + 1][e]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return K.mesh_obj(bm, name, mat, False)


fence, fence_tv = [], []
def fence_run(a0, a1, fixed, axis, side, seed, gaps=()):
    """side = 朝外的方向（+1 / −1，沿另一軸）。板子立在石腳頂上（插進一點）。"""
    rr = random.Random(seed)
    a = a0
    while a < a1 - .03:
        w = rr.uniform(.10, .16); gap = rr.uniform(.004, .016)
        mid = a + w / 2; a += w + gap
        if mid > a1 - .02: break
        if any(g0 - .02 < mid < g1 + .02 for g0, g1 in gaps): continue
        h = FH - SH + .03 + rr.uniform(-.07, .05)
        kind = rr.choices(('flat', 'point', 'rag'), (.45, .15, .4))[0]
        chew = rr.uniform(.03, .05) if rr.random() < .06 else 0.
        o = slab('QY01b_Board', w, rr.uniform(.024, .032), h, FZ, kind, rr, chew)
        z0 = SH - .03 + rr.uniform(-.01, .01)
        lean = rr.uniform(-.025, .025)
        if axis == 'x':
            o.location = (mid, fixed + rr.uniform(-.006, .006), z0); o.rotation_euler = (lean * side, rr.uniform(-.02, .02), 0 if side < 0 else math.pi)
        else:
            o.location = (fixed + rr.uniform(-.006, .006), mid, z0); o.rotation_euler = (rr.uniform(-.02, .02), lean, -math.pi / 2 if side < 0 else math.pi / 2)
        fence.append(o)


fence_run(-W2 + FI + .06, W2 - FI - .06, -D2 + FI, 'x', -1, 31, gaps=((-GATE - .03, GATE + .03),))
fence_run(-W2 + FI + .06, W2 - FI - .06, D2 - FI, 'x', 1, 32)
fence_run(-D2 + FI + .06, D2 - FI - .06, -W2 + FI, 'y', -1, 33, gaps=((YF - .06, YF + .06),))
fence_run(-D2 + FI + .06, D2 - FI - .06, W2 - FI, 'y', 1, 34, gaps=((YF - .06, YF + .06),))

# 角柱、門柱、前面兩根瓦頂柱（立在石腳上、一路到頂），兩道橫木（鋸開的扁木條，釘在柵板外面）
posts = []
def post(x, y, top, s):
    posts.append(K.hewn_box('QY01b_Post', (x, y, (SH - .04 + top) / 2), (s, s, top - SH + .04), PZ, wob=1.3))
post(-W2 + FI, -D2 + FI, FH + .06, .11); post(W2 - FI, -D2 + FI, FH + .06, .11)
post(-W2 + FI, YB, HB, .13); post(W2 - FI, YB, HB, .13)
post(-W2 + FI, YF, HF, .12); post(W2 - FI, YF, HF, .12)
for sx in (-1, 1): post(sx * GATE, -D2 + FI, FH + .1, .11)
rails = []
for z in (.44, .86):
    zz = z + R.uniform(-.015, .015)
    io = FI - .052                                                               # 橫木是鋸開的扁木條，釘在柵板外面（參考 tv-2、scene-2）
    def batten(x0, x1, y, z, mat, ax):
        L_ = abs(x1 - x0); c = ((x0 + x1) / 2, y, z) if ax == 'x' else (y, (x0 + x1) / 2, z)
        sz = (L_, .032, .075) if ax == 'x' else (.032, L_, .075)
        return K.hewn_box('QY01b_Rail', c, sz, mat, rot=(0, R.uniform(-.008, .008), 0) if ax == 'x' else (R.uniform(-.008, .008), 0, 0), wob=.35)
    rails.append(batten(-W2 + io - .045, -GATE - .06, -D2 + io, zz, FX, 'x'))
    rails.append(batten(GATE + .06, W2 - io + .045, -D2 + io, zz + .004, FX, 'x'))
    rails.append(batten(-W2 + io - .045, W2 - io + .045, D2 - io, zz - .006, FX, 'x'))
    for sx in (-1, 1):
        rails.append(batten(-D2 + io - .02, D2 - io + .02, sx * (W2 - io), zz + .012, FY, 'y'))
pegs = []                                                                        # 木釘頭：每片板在橫木上一顆（釘頭在橫木外側）
for o in fence:
    p = Vector(o.location)
    onx = abs(abs(p.y) - (D2 - FI)) < .05
    for z in (.44, .86):
        if R.random() > .85: continue
        if onx: pegs.append(((p.x, math.copysign(D2 - FI + .052 + .018, p.y), z), Vector((0, math.copysign(1, p.y), 0))))      # 鐵釘頭在木條外面
        else: pegs.append(((math.copysign(W2 - FI + .052 + .018, p.x), p.y, z), Vector((math.copysign(1, p.x), 0, 0))))

# ---------- 柵門：五塊直板＋上下兩道橫檔，關著；左邊兩片鐵板鉸鏈，右邊一根木門閂插進門柱上的木栓座 ----------
gate = []
gw = 2 * GATE - .13
for i in range(5):
    w = gw / 5 - .008
    x = -GATE + .065 + w / 2 + i * (w + .008)
    h = .80 + R.uniform(-.02, .02)
    o = slab('QY01b_GateBoard', w, .04, h, GZ, 'flat', R)
    o.location = (x, -D2 + FI, .09)
    gate.append(o)
for z in (.24, .74):
    gate.append(K.hewn_box('QY01b_GateRail', (0, -D2 + FI + .018, z), (gw - .02, .035, .07), GX, wob=.8))
hinges, nails_pts = [], []
for z in (.24, .74):                                                             # 鐵板鉸鏈：從門柱包到門板上
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(.2, .006, .04), verts=bm.verts)
    o = K.mesh_obj(bm, 'QY01b_Hinge', FE, False); o.location = (-GATE + .07, -D2 + FI - .043, z); hinges.append(o)
    for dx in (-.07, 0, .07): nails_pts.append((-GATE + .07 + dx, -D2 + FI - .047, z))
br = math.atan2(.5, gw - .2)                                                     # 斜撐：從鉸鏈那邊下面斜上到門閂那邊
gate.append(K.hewn_box('QY01b_GateBrace', (0, -D2 + FI + .018, .49), (math.hypot(.5, gw - .2), .032, .06), GX, rot=(0, -br, 0), wob=.8))
bolt = K.hewn_box('QY01b_Bolt', (GATE - .12, -D2 + FI + .05, .5), (.3, .04, .045), GX, wob=.6)          # 門閂：插進右門柱的孔
keeps = [K.hewn_box('QY01b_Keep', (GATE - .2, -D2 + FI + .052, .5), (.06, .06, .09), GZ, wob=.6)]
Q.nail_stains(GZ, nails_pts)
nails = []
for c, d in [(c, Vector((0, -1, 0))) for c in nails_pts] + pegs:
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=.011, radius2=.009, depth=.012)
    o = K.mesh_obj(bm, 'QY01b_Nail', FE if c in nails_pts else PZ, False); o.location = c
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    nails.append(o)


# ---------- 瓦頂架：前後兩道樑、七根椽、椽上一層薄望板 ----------
beams = [K.hewn_box('QY01b_Beam', (0, YF, HF + .04), (2.62, .11, .1), RX, wob=1.1),
         K.hewn_box('QY01b_Beam', (0, YB, HB + .04), (2.62, .12, .11), RX, wob=1.1)]
ra = math.atan(SLP)
EY0, EY1, EX = YF - .34, YB + .16, W2 + .2                                      # 瓦面前簷、後緣、半寬（出簷）
def roof_z(y): return HF + .09 + (y - YF) * SLP                                 # 椽頂
rafters = []
Lr = (EY1 - EY0) / math.cos(ra); ym = (EY0 + EY1) / 2
for i in range(7):
    x = -1.2 + i * .4 + R.uniform(-.02, .02)
    rafters.append(K.hewn_box('QY01b_Rafter', (x, ym, roof_z(ym) - .03), (.065, Lr, .06), RY, rot=(ra, 0, 0), wob=1.2))
bm = bmesh.new(); BT = .018                                                      # 望板（從底下看得到一條條木板縫）
k = 0; x = -EX
while x < EX - .01:
    bw = min(R.uniform(.16, .24), EX - x)
    o = K.hewn_box('QY01b_Sheath', (x + bw / 2, ym, roof_z(ym) + BT / 2 + .001), (bw - .006, Lr, BT), RY, rot=(ra, 0, 0), wob=.4)
    rafters.append(o); x += bw; k += 1
barge = []                                                                       # 兩側封簷板
for sx in (-1, 1):
    barge.append(K.hewn_box('QY01b_Barge', (sx * (EX + .012), ym, roof_z(ym) + .0), (.024, Lr + .02, .13), RY, rot=(ra, 0, 0), wob=.5))
barge.append(K.hewn_box('QY01b_Fascia', (0, EY0 - .01, roof_z(EY0) - .005), (2 * EX + .05, .025, .1), RX, rot=(ra, 0, 0), wob=.5))


# ---------- 小青瓦：板瓦一壟一壟往上疊（壓七露三的意思，這裡露一半），兩壟板瓦之間扣一壟筒瓦；簷口筒瓦有瓦當 ----------
up_s = Vector((0, math.cos(ra), math.sin(ra)))                                   # 沿坡往上
nrm = Vector((0, -math.sin(ra), math.cos(ra)))                                   # 坡面法線
def on_roof(x, s, h):                                                            # s：從前簷沿坡往上的距離；h：離望板頂的高度
    base = Vector((x, EY0, roof_z(EY0) + BT + .001))
    return base + up_s * s + nrm * h

PW, PSAG, TLN, TTH = .2, .028, .25, .013                                         # 板瓦寬、弧深、長、厚
STEP = .125                                                                      # 每一層往上 12.5 cm（瓦長 25 cm，露一半）
RR = .062                                                                        # 筒瓦半徑
SL = (EY1 - EY0) / math.cos(ra)
NCO = int((SL - TLN) / STEP) + 1
npan = int((2 * EX) / PW)
px0 = -npan * PW / 2 + PW / 2
tiles_bm = bmesh.new(); ttv, tch, ttr, ttl, ttu = [], [], [], [], []
rt = random.Random(77)
def tile_mesh(kind, x, s, lift, tv_, broken=0., w=None):
    """一片瓦：kind pan（凹面朝上的板瓦）／roll（凸面朝上的筒瓦）。沿坡 4 段、橫向 6 段，有厚度。"""
    nu, nv = (8 if kind == 'pan' else 10 if kind == 'arch' else 12), 4
    ang = rt.uniform(-.005, .005); dx = rt.uniform(-.0025, .0025); trv = rt.random()    # 擺得整齊：只差一點點
    warp, sag2 = rt.uniform(-.0015, .0015), rt.uniform(-.0012, .0012)            # 燒窯的微扭、微塌
    jit = {(i, j): (rt.uniform(-.0006, .0006), rt.uniform(-.0012, .0012) if j == 0 else 0.)
           for i in range(nu + 1) for j in range(nv + 1)}                           # 手工瓦的小起伏；下緣差 1 mm 左右
    cut = rt.uniform(.5, .7), rt.uniform(.25, .45), rt.choice((-1, 1))          # 斷瓦：一條斜的斷線
    out = []
    grid = {}
    for side in (0, 1):
        for j in range(nv + 1):
            v = j / nv
            for i in range(nu + 1):
                u = i / nu - .5
                vv = v
                if broken: vv = min(v, cut[0] + cut[1] * cut[2] * u)                # 斷瓦：把斷線外的點收到斷線上，斷口是一條乾淨的斜線
                edge_u = i in (0, nu); edge_v = j == 0 or (j == nv and not broken) or (broken and vv < v)
                ch_in = .35 * TTH if (edge_u or edge_v) else 0.                     # 切口倒角：外皮那一圈往裡收一點，邊角圓一點
                if kind == 'arch':                                                # 板瓦拱面朝上（魚鱗疊法，參考使用者給的板瓦照片）
                    taper = 1 - .05 * vv
                    xx = u * w * taper; hh = ARCH * (1 - (2 * u) ** 2) + side * (TTH - (ch_in if side else -ch_in * .3)) + lift + .5 * TTH
                    chv = (2 * u) ** 2 * .7
                elif kind == 'pan':
                    taper = 1 - .08 * vv
                    xx = u * PW * taper; hh = PSAG * (2 * u) ** 2 + side * (TTH - (ch_in if side else -ch_in * .3)) + lift + .5 * TTH
                    chv = 1 - abs(2 * u)
                else:
                    a = u * math.pi
                    r_ = (RR + side * TTH - (ch_in if side else -ch_in * .3)) * (1.06 - .12 * vv)   # 筒瓦一頭大一頭小：上一片大口套住下一片小口
                    xx = math.sin(a) * r_; hh = math.cos(a) * r_ + lift - RR * .55
                    chv = 0.
                jh, js = jit[(i, j)]
                hh += jh + warp * u * (2 * vv - 1) + sag2 * math.sin(math.pi * vv)
                p = on_roof(x + dx + xx + ang * vv * TLN, s + vv * TLN + js, hh + (1 - vv) * (TTH + .004))   # 下端墊在下面那片瓦上，上下兩片才不會穿插
                grid[(side, i, j)] = tiles_bm.verts.new(p)
                ttr.append(trv); ttl.append(vv); ttu.append(abs(2 * u)); ttv.append(tv_); tch.append(chv * (1 if kind != 'roll' else 0) * (.6 + .4 * (1 - v)) + (.35 if j == nv else 0) * (kind != 'roll'))
    def f(*ks):
        vs = [grid.get(k_) for k_ in ks]
        if all(vs): tiles_bm.faces.new(vs if True else vs[::-1])
    for j in range(nv):
        for i in range(nu):
            f((1, i, j), (1, i + 1, j), (1, i + 1, j + 1), (1, i, j + 1))        # 上面
            f((0, i, j + 1), (0, i + 1, j + 1), (0, i + 1, j), (0, i, j))        # 底面
    for j in range(nv):                                                          # 兩側邊
        f((0, 0, j), (1, 0, j), (1, 0, j + 1), (0, 0, j + 1))
        f((1, nu, j), (0, nu, j), (0, nu, j + 1), (1, nu, j + 1))
    for i in range(nu):                                                          # 下緣（看得到的那條）
        f((0, i, 0), (0, i + 1, 0), (1, i + 1, 0), (1, i, 0))
        f((1, i, nv), (1, i + 1, nv), (0, i + 1, nv), (0, i, nv))

caps = []                                                                        # 魚鱗疊法沒有筒瓦、瓦當
TW, ARCH = .2, .032                                                              # 板瓦寬、拱高
nc = int(2 * EX / TW)
TW = 2 * EX / nc
for c_ in range(NCO):                                                            # 一列一列直直往上疊（參考照片），每片壓住下一片的上半段
    s = c_ * STEP + rt.uniform(-.002, .002)
    xs = [(-EX + TW / 2 + j * TW + rt.uniform(-.002, .002), TW) for j in range(nc)]
    for x, w in xs:
        brk = c_ == 0 and rt.random() < .12
        tile_mesh('arch', x, s, c_ * .0015, rt.random(), broken=brk, w=w - .004)
# 後緣收頭：一道泥灰壓著一排橫放的筒瓦
sT = NCO * STEP + TLN * .4
ridge_mid = on_roof(0, sT, .03)
ridge = [Q.tube('QY01b_RidgeMortar', [on_roof(-EX - .02, sT - .03, .035), on_roof(EX + .02, sT - .03, .035)], .085, MO, 10)]   # 泥灰要厚到把筒瓦上端的口封住
for i in range(int(2 * EX / .22) + 1):
    x = -EX + .12 + i * .22
    if x > EX: break
    c = on_roof(x, sT, .06)
    o = Q.lathe('QY01b_RidgeTile', [(0, -.13), (RR + .012, -.13), (RR + .012, .13), (0, .13)], TL, 10)        # 實心：兩片相接處不會看到瓦筒裡面
    o.rotation_euler = (0, math.pi / 2, 0); o.location = c
    nv_ = len(o.data.vertices); Q.set_attr(o, 'tv', [rt.random()] * nv_); Q.set_attr(o, 'ch', [.1] * nv_)
    Q.set_attr(o, 'tr', [rt.random()] * nv_); Q.set_attr(o, 'tl', [.3] * nv_); Q.set_attr(o, 'tu', [.5] * nv_)
    ridge.append(o)
tiles = K.mesh_obj(tiles_bm, 'QY01b_Tiles', TL, True)
Q.set_attr(tiles, 'tv', ttv); Q.set_attr(tiles, 'ch', tch); Q.set_attr(tiles, 'tr', ttr); Q.set_attr(tiles, 'tl', ttl); Q.set_attr(tiles, 'tu', ttu)


# ---------- 泥地：被踩爛（蹄印、拱過的坑），靠石槽和門口最爛、最濕 ----------
IN = FI + .05
FX0, FX1, FY0, FY1 = -W2 + IN, W2 - IN, -D2 + IN, D2 - IN
TRX, TRY0, TRY1, TRW, TRH = -W2 + FI + ST / 2 + .02 + .17, -D2 + FI + ST / 2 + .03, -D2 + FI + ST / 2 + .81, .34, .27      # 短石槽：沿左邊柵欄，前段露天
dents = [(R.uniform(FX0, FX1), R.uniform(FY0, FY1), R.uniform(.018, .034), R.uniform(.012, .028)) for _ in range(300)]
pits = [(.25, -.25, .22, .045), (-.3, .25, .17, .03), (.45, .1, .14, .03)]
def floor_h(x, y):
    h = .03 + .03 * K.fb(Vector((x * 2.2, y * 2.2, 5)), 1, 4) + .009 * K.fb(Vector((x * 9, y * 9, 6)), 1, 3) + .006 * K.fb(Vector((x * 30, y * 30, 7)), 1, 2)
    dw = min(x - FX0, FX1 - x, y - FY0, FY1 - y)
    h += .03 * max(0, 1 - dw / .14)
    for cx, cy, r, d in dents:
        q = ((x - cx) / r) ** 2 + ((y - cy) / (r * .8)) ** 2
        if q < 1.6: h -= d * max(0, 1 - q) + .004 * max(0, 1 - abs(q - 1.15) / .3)
    for cx, cy, r, d in pits:
        q = ((x - cx) ** 2 + (y - cy) ** 2) / r ** 2
        if q < 1.3: h -= d * max(0, 1 - q) ** 1.5
    if TRX + TRW / 2 < x < TRX + TRW / 2 + .3 and TRY0 < y < TRY1: h -= .012 * (1 - (x - TRX - TRW / 2) / .3)
    return max(h, .008)
bm = bmesh.new(); res = .022
nx, ny = int((FX1 - FX0) / res), int((FY1 - FY0) / res)
G = [[bm.verts.new((FX0 + (FX1 - FX0) * i / nx, FY0 + (FY1 - FY0) * j / ny, 0)) for i in range(nx + 1)] for j in range(ny + 1)]
wet, hs = [], []
for row in G:
    for v in row:
        v.co.z = floor_h(v.co.x, v.co.y); hs.append(v.co.z)
hmin, hmax = min(hs), max(hs)
for row in G:
    for v in row:
        x, y = v.co.x, v.co.y
        w = 1 - (v.co.z - hmin) / (hmax - hmin)
        w = w ** 1.6 + .35 * max(0, 1 - math.hypot(x - (TRX + .3), y - (TRY0 + .3)) / .55) + .25 * max(0, 1 - math.hypot(x, y - FY0) / .45)
        wet.append(min(1, w))
for j in range(ny):
    for i in range(nx):
        bm.faces.new((G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]))
floor = K.mesh_obj(bm, 'QY01b_Floor', MUD); Q.set_attr(floor, 'wet', wet)

# 門口外一片爛泥（放射狀網格，邊緣薄）
bm = bmesh.new(); AX, AYD = .58, .44
NR, NA = 20, 56
adents = [(R.uniform(-.4, .4), R.uniform(-D2 - .36, -D2), R.uniform(.02, .034), R.uniform(.008, .016)) for _ in range(90)]
def mud_z(x, y, fade):
    h = .006 + .006 * K.fb(Vector((x * 6, y * 6, 13)), 1, 3) + .003 * K.fb(Vector((x * 25, y * 25, 14)), 1, 2)
    for cx, cy, r, d in adents:
        qq = ((x - cx) / r) ** 2 + ((y - cy) / (r * .8)) ** 2
        if qq < 1.6: h -= d * max(0, 1 - qq) - .003 * max(0, 1 - abs(qq - 1.15) / .3)
    return .0015 + max(0., h + .004) * fade
rings_ = []
for ri in range(1, NR + 1):
    t = ri / NR; ring = []
    for ai in range(NA + 1):
        th = math.pi + math.pi * ai / NA
        edge = 1 + .16 * K.fb(Vector((math.cos(th) * 2, math.sin(th) * 2, 19)), 1, 3)
        x = AX * t * edge * math.cos(th); y = -D2 + .03 + (AYD + .03) * t * edge * math.sin(th)
        ring.append(bm.verts.new((x, y, mud_z(x, y, (1 - t) ** .7))))
    rings_.append(ring)
c0 = bm.verts.new((0, -D2 + .03, mud_z(0, -D2 + .03, 1.)))
for ai in range(NA): bm.faces.new((c0, rings_[0][ai], rings_[0][ai + 1]))
for p_, q_ in zip(rings_, rings_[1:]):
    for ai in range(NA): bm.faces.new((p_[ai], q_[ai], q_[ai + 1], p_[ai + 1]))
bm.verts.index_update()
awet = [0.] * len(bm.verts)
for v in bm.verts: awet[v.index] = max(0., (.008 - v.co.z) / .008) * (1 if v.co.z > .0025 else .2)
apron = K.mesh_obj(bm, 'QY01b_GateMud', MUD); Q.set_attr(apron, 'wet', awet)

# 後半瓦頂下的乾草窩＋散落的稻草
bm = bmesh.new(); vt = []
BX0, BX1, BY0, BY1 = FX0 + .02, FX1 - .02, YF + .02, FY1 - .01
def bed_h(x, y):
    t = min(1, max(0, (y - BY0) / .28)) * min(1, max(0, (BX1 - x) / .2)) * min(1, max(0, (x - BX0) / .25))
    return floor_h(x, y) + t * (.065 + .04 * K.fb(Vector((x * 3, y * 3, 12)), 1, 3)) + .012 * max(0, (y - .3) / .4)
nb, mb = 40, 14
Gb = [[bm.verts.new((BX0 + (BX1 - BX0) * i / nb, BY0 + (BY1 - BY0) * j / mb, 0)) for i in range(nb + 1)] for j in range(mb + 1)]
for row in Gb:
    for v in row: v.co.z = bed_h(v.co.x, v.co.y) - .004
for j in range(mb):
    for i in range(nb): bm.faces.new((Gb[j][i], Gb[j][i + 1], Gb[j + 1][i + 1], Gb[j + 1][i]))
bed = K.mesh_obj(bm, 'QY01b_StrawBed', THX); Q.set_attr(bed, 'tv', [R.uniform(.5, .8) for _ in bed.data.vertices])
bm = bmesh.new()
for k in range(2400):
    if k < 1700:
        x, y = R.uniform(BX0, BX1), R.uniform(BY0 - .06, BY1)
        z = bed_h(x, y) + R.uniform(-.005, .03)
    else:
        x, y = R.uniform(FX0 + .05, FX1 - .05), R.uniform(FY0 + .03, BY0)
        if TRX - TRW / 2 - .02 < x < TRX + TRW / 2 + .02 and y < TRY1: continue
        z = floor_h(x, y) + R.uniform(-.004, .006)
    a = R.uniform(0, math.tau); L_ = R.uniform(.08, .26)
    d = Vector((math.cos(a), math.sin(a), R.uniform(-.15, .35) if k < 1700 else R.uniform(-.08, .08)))
    p0 = Vector((x, y, z))
    Q.ribbon_strand(bm, p0, p0 + d.normalized() * L_, R.uniform(.0022, .0032)); vt.extend([R.random()] * 4)
loose = K.mesh_obj(bm, 'QY01b_LooseStraw', STR); Q.set_attr(loose, 'tv', vt)

# ---------- 短石槽：整塊鑿的，槽口磨光，裡面一點餿水 ----------
trough = K.cut_stone('QY01b_Trough', (TRW, TRY1 - TRY0, TRH), TR, seed=11, chip=1.2)
trough.location = (TRX, (TRY0 + TRY1) / 2, TRH / 2 - .02)
bpy.context.view_layer.update()
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
bmesh.ops.scale(bm, vec=(TRW - .11, TRY1 - TRY0 - .12, .3), verts=bm.verts)
cut = K.mesh_obj(bm, 'CUT', MO, False); cut.location = (TRX, (TRY0 + TRY1) / 2, TRH - .02 + .15 - .16)
bv = cut.modifiers.new('b', 'BEVEL'); bv.width = .05; bv.segments = 5
Q.apply_mods([cut])
bo = trough.modifiers.new('cut', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
Q.apply_mods([trough]); bpy.data.objects.remove(cut)
Q.sel([trough]); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
Q.set_attr(trough, 'tv', [.5] * len(trough.data.vertices))
Q.set_attr(trough, 'wr', [max(0, 1 - (TRH - .02 - v.co.z) / .045) for v in trough.data.vertices])
N_, L_ = TR.node_tree.nodes, TR.node_tree.links
B_ = next(n for n in N_ if n.type == 'BSDF_PRINCIPLED')
at = N_.new('ShaderNodeAttribute'); at.attribute_name = 'wr'
src = B_.inputs['Base Color'].links[0].from_socket
pol = K.mth(N_, L_, 'MULTIPLY', at.outputs['Fac'], K.mask(N_, L_, K.nz(N_, L_, 6, 4, .6), .3, .55))
L_.new(K.mix(N_, L_, K.mth(N_, L_, 'MULTIPLY', pol, .55), src, (.36, .32, .26)), B_.inputs['Base Color'])
L_.new(K.mth(N_, L_, 'SUBTRACT', .86, K.mth(N_, L_, 'MULTIPLY', pol, .5)), B_.inputs['Roughness'])
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=8, y_segments=18, size=.5)
for v in bm.verts:
    v.co.x *= (TRW - .12) / 1.0; v.co.y *= (TRY1 - TRY0 - .13) / 1.0; v.co.z = .003 * K.fb(v.co * 8, 1, 2)
sw = K.mesh_obj(bm, 'QY01b_TroughSwill', SW); sw.location = (TRX, (TRY0 + TRY1) / 2, TRH - .15)

# ---------- 門外的木提桶：兩片加高的耳板，中間穿一根橫把；比 QY01a 的餿水桶小、新、窄口 ----------
PXc, PYc, PZc = W2 - FI + .33, -.32, .575                               # 掛在右側柵欄中段、釘進柵板的木樁上，離開角柱和橫木（參考 tv-2、scene-2）
pail = []
NSP = 13
RB = random.Random(404)
for i in range(NSP):
    a = 2 * math.pi * i / NSP + math.pi / 2 + RB.uniform(-.01, .01)              # 耳板朝 ±Y，提把橫在木樁上面
    ear = i in (0, NSP // 2 + 1 if NSP % 2 else NSP // 2)
    prof = [(.128, 0), (.136, .08), (.144, .18), (.15, .27)] + ([(.15, .42)] if ear else [])
    th, pr = RB.uniform(.013, .016), RB.uniform(-.002, .002)
    top, tilt = RB.uniform(-.005, .008), RB.uniform(-.004, .004)
    bm = bmesh.new(); rings = []
    wdt = 2 * math.pi / NSP * .985
    for r, z in prof:
        ring = []
        for e, (dr, da) in enumerate(((0, -wdt / 2), (0, wdt / 2), (-th, wdt / 2), (-th, -wdt / 2))):
            rr_ = r + pr + dr + .0015 * K.fb(Vector((i, z * 8, e)), 1, 2)
            ring.append(bm.verts.new((rr_ * math.cos(a + da), rr_ * math.sin(a + da), z + ((top + tilt * (1 if e in (1, 2) else -1)) if z > .26 and not ear else 0))))
        rings.append(ring)
    for p, q in zip(rings, rings[1:]):
        for e in range(4): bm.faces.new((p[e], p[(e + 1) % 4], q[(e + 1) % 4], q[e]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.0018, segments=1, affect='EDGES', clamp_overlap=True)
    o = K.mesh_obj(bm, 'QY01b_PailStave', PL, False)
    Q.set_attr(o, 'tv', [RB.random()] * len(o.data.vertices))
    pail.append(o)
pail.append(Q.lathe('QY01b_PailBottom', [(0, .02), (.13, .02), (.13, .038), (0, .038)], PL, 26))
a0 = math.pi / 2; a1 = a0 + 2 * math.pi * (NSP // 2 + 1 if NSP % 2 else NSP // 2) / NSP
pail.append(Q.tube('QY01b_PailHandle', [(.17 * math.cos(a0), .17 * math.sin(a0), .385), (0, 0, .39), (.17 * math.cos(a1), .17 * math.sin(a1), .385)], .014, PL, 8))
for z, r in ((.06, .133), (.23, .149)):
    pail.append(Q.lathe('QY01b_PailHoop', [(r + .001, z - .012), (r + .006, z - .011), (r + .006, z + .011), (r + .001, z + .012)], FE, 36))
for o in pail:
    o.location = Vector(o.location) + Vector((PXc, PYc, PZc))
pail.append(K.hewn_box('QY01b_HangPeg', (W2 - FI + .19, PYc, PZc + .39 - .02), (.38, .04, .04), PZ, rot=(0, -.12, 0), wob=.5))   # 斜插進柵板的木樁
Q.stave_weather(PL, (PXc, PYc), foot=.01, rim=(PZc + .2, PZc + .27))
Q.bucket_marks(PL, (PXc, PYc), (PZc + .06, PZc + .23), PZc + .2)

PARTS = [footing] + fence + posts + rails + gate + hinges + [bolt] + keeps + nails + beams + rafters + barge + [tiles] + caps + ridge + [floor, apron, bed, loose, trough, sw] + pail
dg = bpy.context.evaluated_depsgraph_get()
TRI = sum(len(o.evaluated_get(dg).to_mesh().loop_triangles) for o in PARTS)
lo, hi = Q.bounds(PARTS)
print('QY01b TRIS', TRI, 'SIZE', [round(v, 3) for v in hi - lo], 'MIN', [round(v, 3) for v in lo], flush=True)

look = arg('look')
if look:
    os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1')
    if 'clay' in AV: Q.clay()
    Q.stage(wall='nowall' not in AV, samples=int(arg('samples', 96)))
    shots = [('front34', (-3.4, -4.3, 2.1), (0, -.1, .7), 35), ('player', (2.6, -3.3, 1.65), (0, 0, .6), 32),
             ('back', (2.9, 3.0, 2.6), (0, .2, .9), 35), ('top', (.3, -1.3, 5.6), (0, 0, .3), 30),
             ('inside', (-.1, -2.5, 3.3), (0, -.15, 0), 30), ('close_fence', (-1.9, -1.75, .95), (-1.0, -1.0, .5), 45),
             ('close_gate', (.25, -2.05, .8), (0, -1.0, .45), 40), ('close_pail', (2.3, -1.0, 1.1), (1.46, -.32, .75), 40),
             ('close_eave', (-.35, -1.25, 1.05), (-.2, -.3, 1.5), 38), ('close_tiles', (-1.9, -1.4, 2.1), (-.7, .2, 1.55), 40), ('under_roof', (.35, -.45, .75), (-.3, .65, 1.55), 30),
             ('back_low', (1.8, 3.9, 1.6), (0, .3, 1.5), 35)]
    only = arg('shots')
    for nm, loc, tg, ln in shots:
        if only and nm not in only.split(','): continue
        wl = bpy.data.objects.get('REF_Wall')
        if wl: wl.hide_render = nm in ('back', 'top', 'back_low')
        Q.shoot(os.path.join(look, f'{SID}_{nm}_{tag}.png'), loc, tg, ln)
    if 'save' in AV:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(look, f'{SID}_{tag}.blend'), compress=True)

if 'build' in AV:
    gate_set = gate + hinges + [bolt] + keeps + [n_ for n_ in nails if n_.data.materials[0] == FE] + pail      # 門、鉸鏈、門閂、提桶：近看最多，自己一張
    fence_set = fence + posts + rails + [n_ for n_ in nails if n_.data.materials[0] != FE]
    roof_wood = beams + rafters + barge
    tile_set = [tiles] + caps + [o for o in ridge if o.name.startswith('QY01b_RidgeTile')] + [bed]               # 乾草窩跟瓦同一張（散草的 UV 指到乾草窩）
    ground = [footing, trough, sw, floor, apron] + [o for o in ridge if o.name.startswith('QY01b_RidgeMortar')]
    info = dict(
        name_zh='青溪村豬圈 QY01b（木柵＋瓦頂）',
        work_pack='docs/execution/2026-12-15/B-150h-josh.md（規格：docs/execution/2026-12-07/B-150h-yard-life.md QY01）',
        placement='Z2 後院 H11／H13（擺放由核心組做）',
        note='平面 2.5 × 2 m。四面木柵：一層低花崗岩石腳（約 0.22 m），上面一排鋸開的扁方板（厚 2.4–3.2 cm、寬 10–16 cm、留縫、面微翹，頂端有斜切／削尖／斷口參差三種），'
             '外面兩道扁木條橫木、每片板一顆鐵釘；柵頂約 1.0 m。正面中間一扇關著的木柵門（五塊直板、兩道橫檔、一道斜撐、兩片鐵板鉸鏈、一根木門閂插進右門柱）。'
             '後面約六成搭一片單坡小青瓦頂：前柱頂 1.42 m、後柱頂 1.90 m，兩道樑、七根椽、一層望板、兩側封簷板；瓦是拱面朝上的板瓦，一列一列直直往上疊、每片壓住下一片的上半段（照使用者給的板瓦照片），中灰素燒色，'
             '後緣一道泥灰壓一排橫放的筒瓦。裡面被踩爛的泥地，瓦頂下鋪乾草，前半散落稻草；左邊柵欄內一條短石槽（0.78 × 0.34 × 0.27 m，槽口磨亮，剩一點餿水）；'
             '右前角柵欄外插一根木樁，掛一個木提桶。沒有動物。和 QY01a 不同：牆（木柵 vs 亂石牆）、頂（青瓦 vs 茅草）、新舊（暖黃褐、用了幾年、下段大片水漬 vs 發黑的老木）、門（關著、門閂 vs 半開、麻繩）。',
        reference='art/references/QY01b/（Codex image_gen 出的情境圖 4 張、三視圖 4 張；選用與理由見 prompt.txt）',
        method='程序建模（art/source/qingxi-yards-b/qy01b.py＋qy_common.py），材質照 docs/standards/material-kit 的 ct_mats 做法；瓦的顏色照使用者給的板瓦照片（中灰素燒），'
               '烘成五套 2048 貼圖（柵欄、門與提桶、瓦與乾草窩、瓦下木料、地面與石腳）；地上的細稻草不另外烘，UV 指到乾草窩',
        double_sided='稻草材質要雙面（Unity：Render Face = Both）',
    )
    def cull_dir(objs, n, thr):                                                   # 刪掉朝 n 方向、被別的東西壓住看不到的面：不佔貼圖，看得到的面解析度才夠
        k = 0
        for o in objs:
            bm_ = bmesh.new(); bm_.from_mesh(o.data); M3 = o.matrix_world.to_3x3()
            dead = [f for f in bm_.faces if (M3 @ f.normal).normalized().dot(n) > thr]
            bmesh.ops.delete(bm_, geom=dead, context='FACES_ONLY')
            bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if not v.link_faces], context='VERTS')
            bm_.to_mesh(o.data); bm_.free(); k += len(dead)
        return k
    print('CULLED',
          cull_dir([tiles], -nrm, .6),                                            # 瓦底面：貼在望板／下面那片瓦上
          cull_dir([o for o in rafters if o.name.startswith('QY01b_Sheath')], nrm, .6),   # 望板頂面：被瓦蓋住
          cull_dir([o for o in rafters if o.name.startswith('QY01b_Rafter')], nrm, .6),   # 椽頂面：被望板蓋住
          cull_dir([footing], Vector((0, 0, -1)), .45), cull_dir([trough], Vector((0, 0, -1)), .45))   # 石頭貼地的底面（泥地、乾草是單層面，不刪）
    io = FI - .085
    cols = [((-W2, -D2, 0), (-GATE + .05, -D2 + FI + .06, FH)), ((GATE - .05, -D2, 0), (W2, -D2 + FI + .06, FH)),
            ((-W2, D2 - FI - .06, 0), (W2, D2, FH)), ((-W2, -D2, 0), (-W2 + FI + .06, D2, FH)), ((W2 - FI - .06, -D2, 0), (W2, D2, FH)),
            ((-GATE, -D2 + FI - .05, 0), (GATE, -D2 + FI + .08, .92)),
            ((PXc - .16, PYc - .16, PZc), (PXc + .16, PYc + .16, PZc + .42))]
    socks = [('Socket_Gate', (0, -D2, 0)), ('Socket_TroughFill', (-W2 - .05, (TRY0 + TRY1) / 2, FH)), ('Socket_Pail', (PXc, PYc, PZc + .39))]
    d, L, cl = Q.run_build(SID, VER, [('Fence', fence_set, int(arg('fence_tex', 4096))), ('GatePail', gate_set), ('Tiles', tile_set), ('RoofWood', roof_wood), ('Ground', ground)],
                           int(arg('tex', 2048)), info, cols, socks, ratios=((1, .5), (2, .2)), strands=[(loose, 'Tiles', 4)])
    Q.validate(d, SID, VER, {'size': (round(hi.x - lo.x, 2), round(hi.y - lo.y, 2), round(hi.z - lo.z, 2)), 'materials': 5, 'ctol': .3})
