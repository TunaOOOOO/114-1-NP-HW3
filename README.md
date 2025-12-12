# NP HW3

這是一個基於 Python Socket 的多人遊戲平台。系統採用 **Client-Server 架構**，分為 **Main Server (大廳)**、**Developer Client (開發者)** 與 **Player Client (玩家)** 三大模組。

開發者可以上傳自製的 Python 遊戲，玩家則可以從大廳瀏覽、下載遊戲，並建立房間進行多人連線對戰。

## 目錄
1. 專案結構
2. 環境需求
3. 快速啟動指南
    - Step 1: 啟動 Server
    - Step 2: 開發者上架遊戲
    - Step 3: 玩家遊玩遊戲
4. 功能特色
5. 如何新增自製遊戲
6. 系統重置

---

## 專案結構

```text
Project_Root/
├── common/                 # 共用模組
│   └── protocol.py         # 通訊協定 (Send/Recv JSON & File)
├── server/                 # 伺服器端
│   ├── server.py           # 主伺服器程式
│   ├── db/                 # JSON 資料庫 (自動生成)
│   └── uploaded_games/     # 存放上傳遊戲的資料夾 (自動生成)
├── developer/              # 開發者端
│   ├── developer_client.py # 開發者客戶端
│   ├── create_game_template.py # 遊戲樣板產生器
│   └── games/              # 存放待上傳的遊戲原始碼
│       ├── tictactoe/      # [內建] 井字遊戲 (CLI)
│       ├── Gomoku/         # [內建] 五子棋 (GUI)
│       └── GuessNumber/    # [內建] 終極密碼 (多人 CLI)
├── player/                 # 玩家端
│   ├── lobby_client.py     # 玩家大廳客戶端
│   └── downloads/          # 存放下載遊戲的資料夾 (自動生成)
└── reset_project.py        # 系統重置工具 (清空 DB 與檔案)
```

## 環境需求
- OS: Windows / Linux / macOS
- Python: 3.6+
- Libraries: 皆使用 Python 標準函式庫，無需 `pip install`。
  - `socket`, `threading`, `json`, `subprocess`, `tkinter` (用於 GUI 遊戲)

## 快速啟動指南

請依照以下順序執行程式，建議開啟 3 個 Terminal 分別操作。
### Step 1: 啟動 Server
1. 開啟終端機，執行 Server：
```bash
python3 server/server.py
```
2. **注意**： 終端機會顯示 Server 監聽的 Port (例如 `23456`)，請記下此數字，後續 Client 連線需要輸入。

### Step 2: 開發者上架遊戲 (Developer)
必須先有遊戲上架，玩家才能遊玩。
1. 開啟終端機，執行 Developer Client：
```bash
python3 developer/developer_client.py
```
2. 操作流程： 
    - 輸入 Server Port (剛剛 Server 顯示的 Port)。
    - 選擇 `2. Register` 註冊帳號 (例如: `dev1` / `123`)。
    - 選擇 `1. Login` 登入。
    - 選擇 `2. Upload/Update Game` 上傳遊戲。
    - 輸入資料夾名稱：例如 `tictactoe` 或 `Gomoku` (對應 `developer/games/` 下的資料夾)。
    - 確認驗證資訊無誤後，輸入 `y` 完成上架。

### Step 3: 玩家遊玩遊戲 (Player)
1. 開啟終端機，執行 Lobby Client：
```bash
python3 player/lobby_client.py
```
2. 操作流程： 
    - 輸入 Server Port (剛剛 Server 顯示的 Port)。
    - 註冊並登入玩家帳號 。
    - 下載遊戲： 進入 `1. Store` -> 選擇遊戲編號 -> `1. Download Game`。
    - 開始遊戲： 回到主選單 -> `2. Play Game` -> 選擇遊戲。
    - 建立/加入房間：
        - 玩家 A: 選擇 `1. Create Room`。
        - 玩家 B: (開啟另一個 Terminal 重複步驟) -> `2. Join Room` -> 選擇對應的房間。
    - 當房間人數額滿 (由 `config.json` 定義)，遊戲將會自動啟動。


## 功能特色
1. 動態 Port 分配 :
    - Main Server 僅負責大廳邏輯。
    - 當遊戲開始時，Server 會自動尋找閒置 Port 並啟動獨立的 Game Server Process。
    - Client 端會自動收到轉向指令，連線至專屬的遊戲 Port。
2. Game Validation :
    - 上傳前會檢查 `config.json` 格式、必要欄位以及檔案是否存在。
    - 支援版本控制，若 Client 端版本舊於 Server，遊玩前會強制自動更新。
3. 豐富的互動系統 :
    - 評論系統: 玩家玩過遊戲後可給予 1-5 星評分與留言，開發者可即時查看反饋。
    - 多人支援: 支援 2 人對戰 (五子棋) 或 多人同樂 (終極密碼需 3 人)。
5. 跨平台 GUI 支援 :
    - 內建 `Gomoku` (五子棋) 使用 `tkinter` 實作，展示了如何在 Socket 架構下傳輸 GUI 動作。

## 如何新增自製遊戲
你可以使用內建工具快速產生遊戲骨架：
1. 進入 `developer` 資料夾。
2. 執行樣板產生器：
```bash
python3 create_game_template.py
```
3. 輸入遊戲名稱 (例如 `MyGame`)。
4. 程式會在 `developer/games/MyGame` 產生以下檔案：
    - `config.json`: 設定檔 (定義人數、腳本名稱)。
    - `server.py`: 遊戲伺服器邏輯 (處理勝負判定、廣播)。
    - `client.py`: 遊戲客戶端邏輯 (處理輸入、顯示)。
5. 修改程式碼後，即可透過 `developer_client.py` 上架！

**config.json 範例**
```json
{
    "game_name": "MyGame",
    "version": "1.0",
    "type": "CLI",
    "desc": "A simple description",
    "server_script": "server.py",
    "client_script": "client.py",
    "min_players": 2,
    "max_players": 4
}
```

## 系統重置
若想清除所有註冊使用者、遊戲存檔與下載紀錄，讓專案回到初始狀態：
1. 回到專案根目錄。
2. 執行：
```bash
python reset_project.py
```
3. 輸入 `y` 確認，系統將自動清空 `server/db/`、`server/uploaded_games/` 與 `player/downloads/`。
