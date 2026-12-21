// 12/20 A1 青溪村地上撒的東西（草、碎石、溪石、稻子…）：每種一份網格，GPU instancing 畫。
//   資料：A1_scatter.bytes（Blender zones/scat_inst.py 匯出）＝每一個的位置矩陣＋顏色深淺。
//   原本 59 萬個合併成 38 格大網格，檔案 11 GB、遠景減面也縮不下來。
//   遠近：依 50 m 一格分組，近處全畫，遠處只畫前面一部分（Blender 已經打亂順序 = 隨機抽）。
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing
{
    [ExecuteAlways]
    public class A1Scatter : MonoBehaviour
    {
        public TextAsset data;
        public Mesh[] meshes;          // 跟資料裡的種類同順序
        public Mesh[] meshesHi;        // 12/20 近處用的原本網格（沒有就用 meshes）
        public float hiDist = 25f;
        public bool[] hiNoShadow;      // 12/20 葉子類地被的完整網格：葉片很密，自己擋自己的影子 → 一片黑；不投影
        public Matrix4x4[] locals;     // FBX 匯入後網格自己的轉換（通常是單位矩陣）
        public Material material;
        public Material[] kindMaterials;   // 12/21 個別種類自己的材質（稻子另外調色）；沒有就用 material
        public float fullDist = 120f, halfDist = 250f, maxDist = 450f;
        public float[] kindFar;
        public float[] kindWiden;   // 12/21 遠處（簡化版）橫向放寬倍數：細莖的稻子從上往下看會透出泥土
        Mesh[] wide;
        public float[] kindCanopy;      // 12/21 遠處在稻子中間高度鋪一層稻草色的面（格子大小 m），高空看稻田才是整片金黃
        public Material canopyMaterial; public Color canopyColour = new Color(.56f, .42f, .13f); public float canopyNear = 60f, canopyHeight = .45f;   // 12/21 個別種類畫得更遠（稻田從高空看原本是光禿禿的土）；距離除以這個數
        public ShadowCastingMode shadows = ShadowCastingMode.On;

        const float Cell = 50f;
        const int Chunk = 1023;

        class Group
        {
            public int kind; public Vector3 centre; public int count; public Mesh canopy;
            public List<Matrix4x4[]> mats = new List<Matrix4x4[]>();
            public List<MaterialPropertyBlock> props = new List<MaterialPropertyBlock>();
        }
        List<Group> groups;
        static readonly int TintId = Shader.PropertyToID("_InstTint");

        public int InstanceCount { get; private set; }

        void OnEnable() { Load(); RenderPipelineManager.beginCameraRendering += Draw; }
        void OnDisable() { RenderPipelineManager.beginCameraRendering -= Draw; }

        public void Load()
        {
            wide = null;
            if (kindWiden != null && meshes != null)
            {
                wide = new Mesh[meshes.Length];
                for (int k = 0; k < meshes.Length && k < kindWiden.Length; k++)
                {
                    if (meshes[k] == null || kindWiden[k] <= 1f) continue;
                    var src = meshes[k]; var m = Instantiate(src); var b = src.bounds.size;
                    int up = b.y >= b.x && b.y >= b.z ? 1 : b.z >= b.x ? 2 : 0;   // 最長的軸＝高度，不放寬
                    var v = m.vertices; var c = src.bounds.center;
                    for (int i = 0; i < v.Length; i++) for (int a2 = 0; a2 < 3; a2++) if (a2 != up) v[i][a2] = c[a2] + (v[i][a2] - c[a2]) * kindWiden[k];
                    m.vertices = v; m.RecalculateBounds(); wide[k] = m;
                }
            }
            groups = new List<Group>(); InstanceCount = 0;
            if (data == null || meshes == null) return;
            using (var r = new BinaryReader(new MemoryStream(data.bytes)))
            {
                if (new string(r.ReadChars(4)) != "A1SC") { Debug.LogWarning("A1Scatter: bad data"); return; }
                int ver = r.ReadInt32(); int kinds = r.ReadInt32();
                for (int k = 0; k < kinds; k++)
                {
                    int nb = r.ReadInt32(); r.ReadBytes(nb);
                    if (ver >= 2) { nb = r.ReadInt32(); r.ReadBytes(nb); }
                    int n = r.ReadInt32();
                    var byCell = new Dictionary<Vector2Int, (List<Matrix4x4> m, List<Vector4> t)>();
                    for (int j = 0; j < n; j++)
                    {
                        var m = Matrix4x4.identity;
                        for (int row = 0; row < 3; row++) for (int col = 0; col < 4; col++) m[row, col] = r.ReadSingle();
                        var t = new Vector4(r.ReadSingle(), r.ReadSingle(), r.ReadSingle(), r.ReadSingle());
                        var p = m.GetColumn(3);
                        var key = new Vector2Int(Mathf.FloorToInt(p.x / Cell), Mathf.FloorToInt(p.z / Cell));
                        if (!byCell.TryGetValue(key, out var lst)) { lst = (new List<Matrix4x4>(), new List<Vector4>()); byCell[key] = lst; }
                        if (locals != null && k < locals.Length) m = m * locals[k];
                        lst.m.Add(m); lst.t.Add(t);
                    }
                    if (k >= meshes.Length || meshes[k] == null) continue;
                    foreach (var kv in byCell)
                    {
                        var g = new Group { kind = k, count = kv.Value.m.Count };
                        var sum = Vector3.zero; foreach (var m in kv.Value.m) sum += (Vector3)m.GetColumn(3);
                        g.centre = sum / g.count;
                        for (int s = 0; s < g.count; s += Chunk)
                        {
                            int c = Mathf.Min(Chunk, g.count - s);
                            g.mats.Add(kv.Value.m.GetRange(s, c).ToArray());
                            var mp = new MaterialPropertyBlock(); mp.SetVectorArray(TintId, kv.Value.t.GetRange(s, c)); g.props.Add(mp);
                        }
                        if (kindCanopy != null && k < kindCanopy.Length && kindCanopy[k] > 0) g.canopy = Canopy(kv.Value.m, kindCanopy[k]);
                        groups.Add(g); InstanceCount += g.count;
                    }
                }
            }
        }

        Mesh Canopy(List<Matrix4x4> ms, float gs)
        {
            var cells = new Dictionary<Vector2Int, Vector2>();
            foreach (var m in ms)
            {
                var p = (Vector3)m.GetColumn(3); float top = p.y + canopyHeight * ((Vector3)m.GetColumn(1)).magnitude;
                var key = new Vector2Int(Mathf.FloorToInt(p.x / gs), Mathf.FloorToInt(p.z / gs));
                cells.TryGetValue(key, out var a); cells[key] = new Vector2(a.x + top, a.y + 1);
            }
            var v = new List<Vector3>(); var tri = new List<int>(); var col = new List<Color>(); var nrm = new List<Vector3>();
            foreach (var kv in cells)
            {
                float y = kv.Value.x / kv.Value.y, x0 = kv.Key.x * gs, z0 = kv.Key.y * gs; int b = v.Count;
                v.Add(new Vector3(x0, y, z0)); v.Add(new Vector3(x0 + gs, y, z0)); v.Add(new Vector3(x0 + gs, y, z0 + gs)); v.Add(new Vector3(x0, y, z0 + gs));
                float jit = .78f + .34f * Mathf.Abs(Mathf.Sin(kv.Key.x * 12.9898f + kv.Key.y * 78.233f) * 43758.5453f % 1f); var cc = canopyColour * jit; cc.a = 1;   // 每格一點深淺
                for (int i = 0; i < 4; i++) { nrm.Add(Vector3.up); col.Add(cc); }
                tri.Add(b); tri.Add(b + 2); tri.Add(b + 1); tri.Add(b); tri.Add(b + 3); tri.Add(b + 2);
            }
            var me = new Mesh { indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            me.SetVertices(v); me.SetNormals(nrm); me.SetColors(col); me.SetTriangles(tri, 0); me.RecalculateBounds();
            return me;
        }

        void Draw(ScriptableRenderContext ctx, Camera cam)
        {
            if (groups == null || material == null) return;
            var cp = cam.transform.position;
            foreach (var g in groups)
            {
                float d = Vector3.Distance(cp, g.centre) - Cell * .7f;
                if (g.canopy != null && canopyMaterial != null && d > canopyNear) Graphics.RenderMesh(new RenderParams(canopyMaterial) { shadowCastingMode = ShadowCastingMode.Off, receiveShadows = true }, g.canopy, 0, Matrix4x4.identity);
                if (kindFar != null && g.kind < kindFar.Length && kindFar[g.kind] > 0) d /= kindFar[g.kind];
                if (d > maxDist) continue;
                float frac = d < fullDist ? 1f : d < halfDist ? .5f : .25f;
                int want = Mathf.CeilToInt(g.count * frac);
                var mesh = d < hiDist && meshesHi != null && g.kind < meshesHi.Length && meshesHi[g.kind] != null ? meshesHi[g.kind] : meshes[g.kind];
                bool hiUsed = mesh != meshes[g.kind];
                if (!hiUsed && wide != null && g.kind < wide.Length && wide[g.kind] != null) mesh = wide[g.kind];
                var sh = hiUsed && hiNoShadow != null && g.kind < hiNoShadow.Length && hiNoShadow[g.kind] ? ShadowCastingMode.Off : shadows;
                for (int c = 0; c < g.mats.Count && want > 0; c++)
                {
                    int n = Mathf.Min(want, g.mats[c].Length); want -= n;
                    var km = kindMaterials != null && g.kind < kindMaterials.Length && kindMaterials[g.kind] != null ? kindMaterials[g.kind] : material;
                    var rp = new RenderParams(km) { camera = cam, matProps = g.props[c], shadowCastingMode = sh, receiveShadows = true,
                        worldBounds = new Bounds(g.centre, Vector3.one * Cell * 2f) };
                    Graphics.RenderMeshInstanced(rp, mesh, 0, g.mats[c], n);
                }
            }
        }
    }
}
