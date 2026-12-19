| 誰做的 | 工作包 | ID | 資料夾 |
|---|---|---|---|
| 核心組 | A1 青溪村搬進 Unity | A1-UNITY | apps/game/Tools/A1Export |

# A1 青溪村：Blender → Unity

1. Blender（村子 l57）跑匯出：`blender -b A1_village_l57.blend -P village_zones.py -- uexp exp_out=<資料夾>`
   - 村子裡的東西（房子、牆、地面、攤子）每樣烘自己的清楚貼圖＋凹凸（每公尺 96 像素），植物用頂點色。
   - 只重做村子附近：`exp_only=<格子> skiphuge`（遠山不重做）。
2. 檔案和 A1_layout.json 放進 `Assets/YunJing/Models/A1/`（16 GB，不進 git，各自在電腦上產生）。
3. Unity：`YunJing.Editor.A1SceneBuilder.BuildAndCapture` 建場景、拍對照圖到 `Captures/A1/`。
   - 著色器 A1Lit：AgX 色調（跟 Blender 一樣）、陰影 250 m、角落陰影（SSAO）。植物另用 `_Veg` 材質（深橄欖綠）。
