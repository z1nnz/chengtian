| 項目 | 內容 |
|---|---|
| 誰做的 | A（Johnnnny0823） |
| 工作包 | docs/execution/2026-12-04/A-150h-stone-and-water.md 第二批（共同標準：00-共同標準.md；做法：docs/standards/material-kit/核心組的做法細節.md） |
| ID | QS04 石砌水渠（直段 2、彎 30° 左右各 1、出水口 1、過路石板蓋 1） |
| 分支／PR | art/a-1204-qs-channel ／ draft PR（未開） |
| 版本 | v002 |
| 狀態 | Exported ／ Visually Verified（Blender 驗收渲染：埋進地面的渠溝場景、玩家高度、四段串接）／ Imported：未驗 ／ In-game Verified：未驗 |
| 素材來源 | 原創；程序建模（Blender 5.2），材質用 material-kit `ct_mats.py`（stone、mossify、cut_stone、rubble_wall、rock）；三視圖 `art/references/QS04/`（Codex CLI 生成，option3 選定） |

# QS04 石砌水渠

村裡田邊的灌溉渠。兩側亂石砌壁、壁頂一排長短不一的長條蓋石、渠底一層石板加卵石。材質和 QS01 溪石同一家（灰褐花崗石）。

## 介面（QR03 淤塞、QR09 修好的渠沿用）

| 項目 | 數值 |
|---|---|
| 內寬 | 1.0 m |
| 內深 | 0.6 m（渠底 z = −0.45 到壁頂 z = +0.15） |
| 壁厚 | 0.35 m |
| 一段長 | 4 m（出水口 2 m） |
| 地面 | z = 0（模型要埋進地裡，只露出蓋石 15 公分） |
| 水面 | z = −0.15（渠底往上 0.30 m），空物件 `Socket_WaterSurface`；水本身是核心組的 |
| 接頭 | 水往 +X 流；起點端面在 x = −2，`Socket_FlowIn`／`Socket_FlowOut` 在兩端渠底中心 |

## 材質（每種髒都有原因）

| 層 | 位置怎麼決定 |
|---|---|
| 顆粒、斑駁、雨水痕 | `ct_mats.stone()` 三個尺度 |
| 每塊石頭深淺不同 | 每塊一個 `tv` 值 |
| 青苔 | 朝上的面（蓋石頂、壁縫）× 大尺度雜訊，往側面爬 22 公分 |
| 濕痕帶、水漬線、綠藻 | 物件高度對水面：水面以下深、亮（濕）；水面上緣褐色水漬；水面下 6–14 公分一片片綠藻 |

## 每輪改了什麼（玩家高度、同角度）

| 輪 | 改的東西 | 結果 |
|---|---|---|
| r1 | 基準 | 形對了；蓋石偏白、苔太少，渠底空 |
| r2 | 苔 1.3、往側面爬 0.3 | 蓋石整片綠，太滿 |
| r3 | 苔退回 1.0、爬 0.22 | 一塊塊的苔，蓋石露灰 |
| r4 | 渠底卵石 ×3 | 定稿 |

對照圖：`art/previews/qingxi-stone-a/QS04/QS04_rounds_r1-r4.jpg`、串接圖 `chain_*.png`。

## 規格

| ID | 名稱 | 長 m | 彎 ° | 三角形 LOD0/1/2 |
|---|---|---|---|---|
| QS04_Straight_A | 石砌水渠 直段 A | 4.0 | 0.0 | 15998/7998/2368 |
| QS04_Straight_B | 石砌水渠 直段 B（石塊排法不同、苔較多） | 4.0 | 0.0 | 16000/8000/2372 |
| QS04_Bend30_L | 石砌水渠 彎 30°（往左） | 4.0 | 30.0 | 16000/8000/2364 |
| QS04_Bend30_R | 石砌水渠 彎 30°（往右） | 4.0 | -30.0 | 15998/7998/2364 |
| QS04_Outlet | 石砌水渠 出水口（兩側八字擋牆、渠口唇石往下一階） | 2.0 | 0.0 | 8000/4000/1173 |
| QS04_Cover | 石砌水渠 過路石板蓋（直段，中間三塊厚石板跨過） | 4.0 | 0.0 | 16000/8000/2360 |

- 貼圖 2048：Albedo、Normal、ORM（R=AO、G=粗糙、B=金屬）、MaskURP（R=金屬、G=AO、A=光滑）。
- 碰撞：兩面牆與渠底三個方塊（彎段跟著彎），物件名 `_Collision_*`。
- 重建：`blender -b --factory-startup -P art/source/qingxi-stone-a/build_qs04.py -- <material-kit 目錄> art/source/qingxi-stone-a <輸出目錄>`；預覽 `preview_channel.py`。

## v002（2026-12-13）質感重做

依審查意見「不夠細緻、跟三視圖和現有青溪村風格不同」整包重做材質，幾何與尺寸、插槽、碰撞、Socket 不變（另有註明者除外）。

- 石料：改用 Poly Haven `mossy_rock` 掃描（CC0）當底色與法線，去飽和後往原本的色調拉；每塊石頭各自明暗；朝上乾面長橄欖色地衣，底部返潮、石縫長苔，近水處有濕帶；凹處用曲率壓暗。
- 泥土與爛泥：改用 `brown_mud_02` 掃描（CC0）；樹皮殘片用 `bark_brown_02` 掃描（CC0）。原始掃描檔不進版控，只有烘焙後的貼圖。
- 木料：整體壓暗（在 v002 的暖色日光下原本會發白）。
- 檔名從 `<ID>_v001` 改為 `<ID>_v002`，照核心組慣例直接取代 v001；貼圖檔名不變、內容更新。

- 重建 v002 需要 Poly Haven 掃描（CC0，2k）：`mossy_rock`、`brown_mud_02`、`bark_brown_02`，放同一個資料夾（檔名 `<名稱>_diff_2k.png`、`_nor_gl_2k.png`、`_rough_2k.png`），用環境變數 `YJ_POLYHAVEN` 指過去（預設 `D:/yj-assets/polyhaven/`）。共用外觀在 `look_v2.py`；驗收場景渲染用 `scene_v2.py`，各類總表在 `art/previews/<包>/<類>/<類>_v002_scene.jpg`。
