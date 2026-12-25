# A2 村外官道：場景與 Unity 匯出工具

| 項目 | 內容 |
|---|---|
| 誰做的 | 核心組（z1nnz） |
| ID | A2-ROAD |
| 分支 | game/core-1226-a2-road-unity |
| 版本／狀態 | v021（Blender 定版）、Unity 可玩版 1226 |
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

## 效能（RTX 5070 Ti，2560×1440）
打鬥 102–114 幀，走路跑步 108–157 幀。一百萬株草木的挑選由 `A2World` 用 Burst 多核心處理，主執行緒約 1 ms。

腳本裡的路徑是核心組電腦的路徑，換電腦要改開頭的資料夾。
