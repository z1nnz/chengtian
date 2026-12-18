using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace YunJing.Editor
{
    // A1 青溪村 Unity v1（Claude Code, 12/18），做法跟 D2SceneBuilder 一樣。
    // Blender（a1-scene/zones/a1_unity_export.py，village_zones.py 的 uexp 旗標）匯出：
    //   Assets/YunJing/Models/A1/A1P_*.fbx   重複擺放的原型（草、花、石頭、竹…），三級 LOD，位置在 A1_layout.json
    //   Assets/YunJing/Models/A1/A1C_x_y_d   每 50 m 一格合併的「密」物件（葉、草）：顏色在頂點色
    //   Assets/YunJing/Models/A1/A1C_x_y_s   每 50 m 一格合併的「疏」物件（牆、瓦、地面、石板）：烘好的底色貼圖 *_Albedo.png
    //   Assets/YunJing/Models/A1/A1B_*       單獨減面的大物件（大樟樹、石板廣場…）
    // 材質全部用 YunJing/A1Lit（D2VertexColour 的複製＋_CUT 葉片裁切；_HERO = 用貼圖）。
    // 批次：Unity.exe -batchmode -projectPath apps/game -executeMethod YunJing.Editor.A1SceneBuilder.BuildAndCapture -quit -logFile <log>
    public static class A1SceneBuilder
    {
        const string Root = "Assets/YunJing/Models/A1";
        const string ScenePath = "Assets/YunJing/Generated/A1_QingxiVillage.unity";
        const string MatPath = Root + "/A1_VertexColour.mat";
        const string CaptureDir = "Captures/A1";   // apps/game/Captures/A1（不進 git）
        const string FirstCam = "E1";

        [Serializable] class Proto { public string name; public string fbx; public string[] lods; public string albedo; public int cut; public int tris; public int count; }
        [Serializable] class Inst { public string proto; public float[] pos; public float[] rot; public float[] scl; }
        [Serializable] class Cell { public string fbx; public string[] lods; public string albedo; public int cut; public int tris; public int objects; public string cell; }
        [Serializable] class Cam { public string name; public float[] pos; public float[] target; public float vfov; }
        [Serializable] class Layout { public Proto[] prototypes; public Inst[] instances; public Cell[] cells; public Cam[] cameras; public float[] sunDir; public float[] sunColour; public float sunEnergy; public float[] fogColour; public float[] skyColour; }

        struct Part { public Mesh mesh; public Matrix4x4 local; }

        static string AssetPath(string f) => Root + "/" + f;

        [MenuItem("YunJing/A1/Build scene")]
        public static void Build() => BuildScene();

        [MenuItem("YunJing/A1/Build scene and capture views")]
        public static void BuildAndCapture() => Capture(BuildScene());

        static readonly Dictionary<string, Material> TexMats = new Dictionary<string, Material>();

        static Material TexMat(string albedo, Material fallback, bool cut = false)
        {
            if (string.IsNullOrEmpty(albedo)) return fallback;
            if (TexMats.TryGetValue(albedo, out var m)) return m;
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(AssetPath(albedo));
            if (tex == null) { Debug.LogWarning("A1 missing texture " + albedo); return fallback; }
            var mp = AssetPath(Path.GetFileNameWithoutExtension(albedo) + ".mat");
            m = AssetDatabase.LoadAssetAtPath<Material>(mp);
            if (m == null)
            {
                m = new Material(Shader.Find("YunJing/A1Lit")) { enableInstancing = true };
                AssetDatabase.CreateAsset(m, mp);
            }
            m.SetTexture("_MainTex", tex); m.EnableKeyword("_HERO"); m.SetFloat("_Hero", 1); m.SetFloat("_Wet", 0);
            if (cut) { m.EnableKeyword("_CUT"); m.SetFloat("_Cut", 1); m.SetFloat("_Wrap", .45f); m.renderQueue = 2450; }
            EditorUtility.SetDirty(m);
            TexMats[albedo] = m;
            return m;
        }

        static Layout BuildScene()
        {
            FixImporters();
            TexMats.Clear();
            var layout = JsonUtility.FromJson<Layout>(File.ReadAllText(AssetPath("A1_layout.json")));
            var mat = AssetDatabase.LoadAssetAtPath<Material>(MatPath);
            if (mat == null)
            {
                mat = new Material(Shader.Find("YunJing/A1Lit")) { enableInstancing = true };
                AssetDatabase.CreateAsset(mat, MatPath);
            }
            mat.SetFloat("_Wet", 0);

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = new GameObject("A1_QingxiVillage").transform;

            // 格子與大物件：LOD0 近、LOD1 中、LOD2 遠（格子 50 m，大約在 60 m / 200 m 換）
            long cellTris = 0;
            var cells = new GameObject("Cells").transform; cells.SetParent(root, false);
            float[] ch = { .30f, .07f, .004f };
            foreach (var c in layout.cells)
            {
                var m = TexMat(c.albedo, mat, c.cut == 1);
                var files = c.lods != null && c.lods.Length > 0 ? c.lods : new[] { c.fbx };
                var hold = new GameObject(Path.GetFileNameWithoutExtension(c.fbx)).transform; hold.SetParent(cells, false);
                var la = new List<LOD>();
                for (int li = 0; li < files.Length; li++)
                {
                    var rs = new List<Renderer>();
                    foreach (var part in Meshes(files[li])) { rs.Add(Make(hold, "LOD" + li, part, m, true)); if (li == 0) cellTris += part.mesh.GetIndexCount(0) / 3; }
                    if (rs.Count > 0) la.Add(new LOD(ch[Mathf.Min(li, ch.Length - 1)], rs.ToArray()));
                }
                if (la.Count > 1) { var lg = hold.gameObject.AddComponent<LODGroup>(); lg.SetLODs(la.ToArray()); lg.RecalculateBounds(); }
            }

            // 原型：每種三級
            var protoLods = new Dictionary<string, List<List<Part>>>();
            var protoMat = new Dictionary<string, Material>();
            foreach (var p in layout.prototypes)
            {
                var lods = new List<List<Part>>();
                foreach (var f in (p.lods != null && p.lods.Length > 0 ? p.lods : new[] { p.fbx }))
                {
                    var parts = Meshes(f);
                    if (parts.Count > 0) lods.Add(parts);
                }
                protoLods[p.name] = lods; protoMat[p.name] = TexMat(p.albedo, mat, p.cut == 1);
            }
            var inst = new GameObject("Instances").transform; inst.SetParent(root, false);
            var groups = new Dictionary<string, Transform>();
            int n = 0;
            float[] h = { .06f, .015f, .002f };
            foreach (var i in layout.instances)
            {
                if (!protoLods.TryGetValue(i.proto, out var lods) || lods.Count == 0) continue;
                var pm = protoMat[i.proto];
                if (!groups.TryGetValue(i.proto, out var g)) { g = new GameObject(i.proto).transform; g.SetParent(inst, false); groups[i.proto] = g; }
                var holder = new GameObject(i.proto).transform; holder.SetParent(g, false);
                holder.SetPositionAndRotation(new Vector3(i.pos[0], i.pos[1], i.pos[2]), new Quaternion(i.rot[0], i.rot[1], i.rot[2], i.rot[3]));
                holder.localScale = new Vector3(i.scl[0], i.scl[1], i.scl[2]);
                if (lods.Count == 1) { foreach (var m in lods[0]) Make(holder, "LOD0", m, pm, false); }
                else
                {
                    var lodArr = new LOD[lods.Count];
                    for (int li = 0; li < lods.Count; li++)
                    {
                        var rs = new List<Renderer>();
                        foreach (var m in lods[li]) rs.Add(Make(holder, "LOD" + li, m, pm, false));
                        lodArr[li] = new LOD(h[Mathf.Min(li, h.Length - 1)], rs.ToArray());
                    }
                    var lg = holder.gameObject.AddComponent<LODGroup>(); lg.SetLODs(lodArr); lg.RecalculateBounds();
                }
                n++;
            }

            // 白天：高太陽、藍天、淡淡的空氣感（Blender 算圖是白天，看得清楚細節）
            var sunGo = new GameObject("Sun"); sunGo.transform.SetParent(root, false);
            var sun = sunGo.AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 2.0f;
            sun.color = layout.sunColour != null && layout.sunColour.Length >= 3 ? new Color(layout.sunColour[0], layout.sunColour[1], layout.sunColour[2]) : new Color(1f, .96f, .9f);
            sun.shadows = LightShadows.Soft;
            var sd = layout.sunDir != null && layout.sunDir.Length == 3 ? new Vector3(layout.sunDir[0], layout.sunDir[1], layout.sunDir[2]) : new Vector3(-.3f, -.85f, .4f);
            if (sd.y > 0) sd = -sd;   // Blender 太陽的 -Z 是照射方向；換算後朝上就反過來
            sunGo.transform.rotation = Quaternion.LookRotation(sd);
            RenderSettings.sun = sun;
            var sky = new Color(layout.skyColour[0], layout.skyColour[1], layout.skyColour[2]);
            var fogC = new Color(layout.fogColour[0], layout.fogColour[1], layout.fogColour[2]);
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = sky * 1.1f;
            RenderSettings.ambientEquatorColor = fogC * .85f;
            RenderSettings.ambientGroundColor = new Color(.24f, .22f, .17f);
            RenderSettings.fog = true; RenderSettings.fogColor = fogC; RenderSettings.fogMode = FogMode.Exponential; RenderSettings.fogDensity = .0022f;
            RenderSettings.skybox = null;

            var camRoot = new GameObject("Cameras").transform; camRoot.SetParent(root, false);
            foreach (var c in layout.cameras)
            {
                var go = new GameObject("Cam_" + c.name); go.transform.SetParent(camRoot, false);
                var cam = go.AddComponent<Camera>();
                go.transform.position = new Vector3(c.pos[0], c.pos[1], c.pos[2]);
                go.transform.LookAt(new Vector3(c.target[0], c.target[1], c.target[2]));
                cam.fieldOfView = c.vfov; cam.nearClipPlane = .1f; cam.farClipPlane = 3000;
                cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = sky;
                go.SetActive(c.name == FirstCam);
            }

            Directory.CreateDirectory(Path.GetDirectoryName(ScenePath));
            EditorSceneManager.SaveScene(scene, ScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log($"A1_BUILT cells={layout.cells.Length} cellTris={cellTris} protos={layout.prototypes.Length} instances={n} -> {ScenePath}");
            return layout;
        }

        static void Capture(Layout layout)
        {
            Directory.CreateDirectory(CaptureDir);
            var rt = new RenderTexture(1600, 900, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            var camRoot = GameObject.Find("A1_QingxiVillage")?.transform.Find("Cameras");
            foreach (var c in layout.cameras)
            {
                var camT = camRoot != null ? camRoot.Find("Cam_" + c.name) : null;
                if (camT == null) continue;
                var go = camT.gameObject; go.SetActive(true);
                var cam = go.GetComponent<Camera>();
                cam.targetTexture = rt; cam.Render();
                RenderTexture.active = rt;
                var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0); tex.Apply();
                File.WriteAllBytes(Path.Combine(CaptureDir, $"A1_unity_{c.name}.png"), tex.EncodeToPNG());
                RenderTexture.active = null; cam.targetTexture = null;
                UnityEngine.Object.DestroyImmediate(tex);
                go.SetActive(c.name == FirstCam);
                Debug.Log("A1_CAPTURED " + c.name);
            }
            rt.Release();
        }

        static Renderer Make(Transform parent, string name, Part part, Material mat, bool isStatic)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = part.local.GetColumn(3);
            go.transform.localRotation = part.local.rotation;
            go.transform.localScale = part.local.lossyScale;
            go.AddComponent<MeshFilter>().sharedMesh = part.mesh;
            var r = go.AddComponent<MeshRenderer>();
            var mats = new Material[Mathf.Max(1, part.mesh.subMeshCount)];
            for (int k = 0; k < mats.Length; k++) mats[k] = mat;
            r.sharedMaterials = mats;
            r.shadowCastingMode = ShadowCastingMode.On; r.receiveShadows = true;
            if (isStatic) GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic);
            return r;
        }

        static List<Part> Meshes(string fbx)
        {
            var list = new List<Part>();
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(AssetPath(fbx));
            if (go != null)
                foreach (var mf in go.GetComponentsInChildren<MeshFilter>(true))
                    if (mf.sharedMesh != null) list.Add(new Part { mesh = mf.sharedMesh, local = mf.transform.localToWorldMatrix });
            if (list.Count == 0) Debug.LogWarning("A1 no mesh in " + fbx);
            return list;
        }

        static void FixImporters()
        {
            AssetDatabase.Refresh();
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { Root }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                if (!(AssetImporter.GetAtPath(path) is ModelImporter im)) continue;
                bool dirty = !im.bakeAxisConversion || im.materialImportMode != ModelImporterMaterialImportMode.None || im.importAnimation
                             || im.indexFormat != ModelImporterIndexFormat.UInt32 || im.importBlendShapes || im.importCameras || im.importLights;
                if (!dirty) continue;
                im.bakeAxisConversion = true;
                im.materialImportMode = ModelImporterMaterialImportMode.None;
                im.importAnimation = false; im.animationType = ModelImporterAnimationType.None;
                im.indexFormat = ModelImporterIndexFormat.UInt32; im.importBlendShapes = false; im.importCameras = false; im.importLights = false;
                im.SaveAndReimport();
            }
            foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { Root }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                if (!(AssetImporter.GetAtPath(path) is TextureImporter ti)) continue;
                if (ti.maxTextureSize == 4096 && ti.sRGBTexture && ti.mipmapEnabled) continue;
                ti.textureType = TextureImporterType.Default; ti.sRGBTexture = true; ti.maxTextureSize = 4096; ti.mipmapEnabled = true;
                ti.SaveAndReimport();
            }
        }
    }
}
