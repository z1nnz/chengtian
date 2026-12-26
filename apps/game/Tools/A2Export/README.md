# A2 村外官道：場景與 Unity 匯出工具

| 項目 | 內容 |
|---|---|
| 誰做的 | 核心組（z1nnz） |
| ID | A2-ROAD |
| 分支 | game/core-1226-a2-road-unity |
| 版本／狀態 | v021（Blender 定版）、Unity 可玩版 1226（單獨官道版、官道＋青溪村合併版） |
| 需要先有 | #219（主角）、#220（A1 材質和流暢度，A2 共用 A1Gpu、A1MeshPack、A1Inst） |
| 沒放進來 | Blender 大檔案、匯出的網格和貼圖（約 4.8 GB，在核心組電腦和備份） |

## 裡面有什麼
| 資料夾 | 用途 |
|---|---|
| `a2_v9.py` → `a2_v9e.py`、`a2_look.py` | 從零產生整個 A2 場景（地形、水、田、樹、花草、光線） |
| `a2_plan_map.py` | 擺放圖 |
| `houses/` | 客棧、農舍兩戶、茶亭＋茶攤（`hk.py` 是共用的瓦、灰泥、木料工具） |
| `adds/` | 雷擊老樹、荷塘生物、茶園／蕎麥、洗衣石階、灌木 |
| `unity/` | 匯出到 Unity：`a2x.py`（主程式）＋ `g_*.py`（各群組）、`lawn.py`（草皮）、`pathfix.py`（小路墊高）、`pack_world.py`（座標表） |

## 重新產生
1. Blender：`run9.sh`／`rc.sh` 產生場景 → 存成 `scene/v21/A2_scene.blend`
2. 匯出：`a2x.py -- flora,trees,ground,props,walls,terrain,tex` → `lawn.py` → `pack_world.py`
3. Unity：`ub.sh Rebuild`（建場景）→ `hero.sh`（放主角）→ `ub.sh BuildGame`（打包）
4. 檢查：`walk.sh run`（自動走一圈，記錄卡住的地方和幀數）、`bench.sh`（逐項量效能）、`cmpu.py`／`gz.py`（跟 Blender 並排）

## 官道和青溪村接起來（A12）
兩張地圖用同一套座標（老樟樹＝原點），接縫在 Unity z = −177 的小坡頂。

| 檔案 | 用途 |
|---|---|
| `unity/joinfix.py` | 先用一般 Python 跑一次，算出接縫兩邊的高度差、要整平和要拿掉的部分（存成 `joinfix.npz`，不放進 Git） |
| `Editor/A12Join.cs` | 把兩個場景併成一個、把村子的植物和小物換成 A2 的畫法、碰撞、打包 |
| `Runtime/A12Blend.cs` | 走過接縫時，陽光、霧、天空慢慢過渡 |
| `unity/play12.sh all` | 重建場景 → 放主角 → 打包 → 自動走一趟 |

自動走一趟（官道起點 → 牌樓 → 老樟樹廣場 → 走出來）：0 次卡住。村子的小巷和後院還沒走過。

合併後的幀數：官道 73–129、村口到廣場 58–73、打鬥（官道起點）80–100。

## 效能（官道單獨版，RTX 5070 Ti，2560×1440）
打鬥 102–114 幀，走路跑步 108–157 幀。一百萬株草木的挑選由 `A2World` 用 Burst 多核心處理，主執行緒約 1 ms。

腳本裡的路徑是核心組電腦的路徑，換電腦要改開頭的資料夾。
