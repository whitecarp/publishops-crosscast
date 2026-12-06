<div align="center">

<img src="assets/hero-zh-tw.svg" alt="概念示意，不是實際發布記錄：一句話經 AI 助手和你電腦上的 vpub 分到五個平台，Bilibili 和 YouTube 已核驗，抖音已提交待核驗，Instagram 發布中，X 排隊中" width="100%">

<br>

<a href="https://github.com/whitecarp/publishops-crosscast/releases"><img src="https://img.shields.io/badge/version-0.17.1%20alpha-f59e0b" alt="版本 0.17.1 alpha"></a> <img src="https://img.shields.io/badge/python-3.10%E2%80%933.14-3776ab" alt="Python 3.10–3.14"> <img src="https://img.shields.io/badge/Windows-%E5%B7%B2%E5%AF%A6%E6%B8%AC-555" alt="Windows 已實測"> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-17213a" alt="MIT 授權"></a>

[简体中文](README.md) | **繁體中文** | [English](README_EN.md)

</div>

## 💡 這是什麼

做完一支影片，還要給每個平台寫標題、改封面、一個個上傳。**CrossCast 讓你的 AI 助手替你做完這些**：你說一句，它為 B站、YouTube、抖音、Instagram 和 X 各寫一版文案、調整好封面，再由你電腦上的 vpub 逐一到各平台提交。發完之後，改稿、回留言、看數據也能交給它。

> 🎬 五個平台 · 🤖 Codex、Claude Code 都能用 · 🔑 不用另外設定 API Key · 🛡️ 預設帶護欄 · 🆓 開源核心免費

<p align="center">
  <img src="assets/console-dashboard-zh.png" alt="CrossCast vpub ui 本機控制台概覽介面截圖（展示示範資料，非真實發布資料）" width="100%">
  <br>
  <sub><code>vpub ui</code> 本機唯讀控制台實際介面截圖（示範資料，支援淺／深色切換與中英雙語）。</sub>
</p>

## 🧾 一句話之後，這四件事有人管

### 一句話發全平台
你說一句，AI 助手依平台寫好標題和簡介、調整好封面，vpub 只發到你選的平台。不會因為某個平台已登入，就順手把它加進來。`vpub go final-crosscast` 發布準備好的資料夾：調整封面、檢查、發出並讀回。

### 冪等防重發
每次嘗試先記進本機帳本。同一個檔案在同一平台、同一帳號上試過，再執行只會給出下一步，不會再發一遍；提交結果不明時，去平台上核對，不自動重新提交。`vpub status` 只讀本機記錄，列出沒做完的事和下一步的確切指令。

### 斷點續傳
上傳途中斷了，`vpub resume KEY` 接著原來的任務走：能用上已存好的素材或平台留下的草稿，就從那裡接著完成。還沒提交的嘗試，有時需要重新上傳。

### 回執核驗
每一步都留下回執。只有在平台頁面或 API 上讀回到作品，才標為「已核驗」；排隊、登入連結和本機回執都不算發布成功。`vpub verify KEY` 到平台上核對作品，不會上傳。

> **目前是 0.17.1 alpha。** 五個平台都有真實公開發布記錄，但有些功能還沒在真實帳號上試過；登入會過期，平台也可能臨時要求驗證，長時間無人值守還沒驗收。各版本、各功能試到哪一步見[使用說明](docs/GUIDE_ZH_TW.md#-能做什麼試到哪一步)和[驗證記錄](docs/VALIDATION.md)。

## 開始之前

- 能在你電腦上執行指令的 AI 助手，如 Codex 或 Claude Code；只有聊天功能的視窗不夠。
- 在中國大陸使用 YouTube、Instagram 或 X，需要自己想辦法哦。
- X 需要訂閱，而且帳號確實能進入 Media Studio；僅付費不保證可用。

## 🚀 一句話開始

**把下面這段話交給你的 AI 助手**，把檔名和內容換成你的，它會自己裝好，再帶你登入：

```text
請安裝 https://github.com/whitecarp/publishops-crosscast
執行 vpub doctor，讀取它給出的 skill 檔案。
把 final.mp4 公開發布到[我選的平台]，封面用 cover.jpg，標題和簡介依平台來寫。
每個平台首次發布前，先展示目前方案並等我明確同意；不要把確認碼當成我的同意。
這支影片是中文的，（有/沒有）用 AI 製作，講的是：（用一句話說說）
```

每個平台第一次都要你自己掃碼或輸入驗證碼登入一次，之後就在背景發布。

[不熟悉電腦？複製這段更完整的新手提示詞](docs/GUIDE_ZH_TW.md#新手完整提示詞)，裡面有首次預覽和安全回報步驟。

<details>
<summary>或者自己在終端機裡裝</summary>

```bash
pip install https://github.com/whitecarp/publishops-crosscast/archive/refs/heads/main.zip
vpub doctor              # 檢查本機缺什麼
vpub capabilities        # 本機實際能走哪些發布路線
vpub auth login douyin   # 每個平台登入一次
```

需要 Python 3.10–3.14 和 Google Chrome。Windows 已實測，macOS 和 Linux 尚未驗收。Windows 也可以用儲存庫裡的 `install.ps1`。完整步驟見[使用說明](docs/GUIDE_ZH_TW.md#-安裝)。

</details>

## 🎬 發一支影片是什麼樣子

> **你**：把 final.mp4 公開發到這五個平台，標題口語一點。

```text
✍️  寫文案    B站、抖音用簡體中文，YouTube、Instagram、X 用英文；需翻譯時原文在前
🖼️  調封面    依每個平台的尺寸調好，原圖不動
🧾  出方案    發到哪、用哪個帳號、誰能看，都列清楚
🔁  先預演    跑一遍流程，不會真的發布
📮  發出去    背景一個個平台提交，每一步記進帳本、留下回執
🔎  讀回來    在平台上看到作品，才標為「已核驗」
```

> **AI 助手**：五個平台都提交好了。已經在平台上看到作品的標成「已核驗」，還在審核的，通過後我再更新。Instagram 的封面請在手機上換成那張直式圖。

<sub>流程示意，不是實際發布記錄。</sub>

## ✨ 它還能幫你做什麼

### ✍️ 寫好每個平台的文案
標題、簡介和標籤由你的 AI 助手寫，CrossCast 檢查。B站、抖音用簡體中文，YouTube、Instagram、X 用英文；影片語言不同時，先保留原文，再附譯文。中文內容在 B站、抖音只用簡體。

### 🖼️ 調好封面
依每個平台的尺寸另存一份，不裁切、不拉伸，也不碰原圖。抖音和 Instagram 要直式封面，可以讓 AI 助手畫一張，也可以從原圖重新排版。

### 📮 登入一次，之後背景發布
依平台支援排程發布（Instagram 除外）、存草稿或停在預覽、帶章節，上傳時加入合集或播放清單。中斷後可以恢復，但尚未提交的嘗試可能需要重新上傳。

### ✏️ 發完還能改
改標題、簡介、封面和章節，各平台不一樣。不是 CrossCast 發的舊作品，認領後也能改。

### 🗑️ 刪除一條已發布作品
刪除前用 `vpub delete RECEIPT_KEY --dry-run` 預覽，並逐條取得使用者明確同意。YouTube、抖音、Instagram、X 四條瀏覽器路線已實作，也都在真實帳號上試過，但 CrossCast 還沒有一次自己刪掉作品並確認刪除成功；B站不支援。命令、批准與驗證限制見[指南](docs/GUIDE_ZH_TW.md#刪除一條已發布作品)。

### 💬 回留言和私訊
讀留言、只用留言者的語言回覆，看 @ 提及，發單則私訊，按讚和收藏，還能置頂、隱藏或刪除留言。每次只做你說的那一則，不群發。

### 📊 看數據
看作品列表、播放和互動，也能一次看多個平台的新留言和數據變化。還能告訴你哪些事沒做完、下一步做什麼。

### 🖥️ 本機控制台
`vpub ui` 在瀏覽器裡開啟一個唯讀的本機控制台，只監聽 127.0.0.1：各平台在本機留下的登入記錄、每支影片在各平台的回執狀態和下一步指令、邊寫邊查的預檢，以及本機設定；支援淺／深色主題切換、中英雙語和鍵盤快速鍵（`1–4` / `R`）。它不連線到任何平台，也不替你執行指令；要發布或重試，仍在命令列裡執行它給出的指令。

<p align="center">
  <img src="assets/console-queue-zh.png" alt="CrossCast vpub ui 發布佇列與狀態回執介面截圖（展示示範資料）" width="100%">
</p>

### 🎛️ B站互動組件
給自己的 B站影片加關聯影片、關注按鈕、投票和評分。

## 📺 支援的平台

- **B站**：用 B站 App 掃碼登入
- **YouTube、抖音**：在 CrossCast 開啟的 Chrome 視窗裡登入一次
- **Instagram**：同樣登入一次；封面要在手機上改，不能排程發布
- **X**：同樣登入一次；帳號需要已訂閱，並能進入 Media Studio

TikTok 暫停支援。注意事項見[使用說明](docs/GUIDE_ZH_TW.md#-平台支援)。

## 🧩 開源核心與 Pro 附加元件

發布和日常營運都在 MIT 開源的核心裡。Pro 是單獨安裝的付費附加元件（使用說明裡叫「付費附加元件」），只多出下面列出的幾項；現在還買不到，其他功能也都不需要它。

**開源核心**（MIT，現在就能用；不需要模型 API Key，也不需要平台的官方 API）

- **發布**：五個平台，讀回核驗，排程、草稿、章節，上傳時加入合集或播放清單，AI 聲明
- **文案和封面**：AI 助手為每個平台寫文案，vpub 檢查並調整封面
- **發布之後**：修改作品，認領舊作品，作品列表和數據，巡檢和簡短摘要
- **互動**：留言和回覆，單則留言管理，@ 提及，單則私訊，按讚和收藏
- **合集和播放清單**：建立、修改、增刪作品（調整順序除外）
- **B站互動組件**：關聯影片、關注、投票和評分
- **安全和恢復**：護欄、帳本和回執，`vpub status` 和 `vpub resume`
- **本機控制台**：`vpub ui`，唯讀，看本機登入記錄、發布佇列和回執

**Pro 附加元件**（付費，還沒開賣，單獨安裝）

- YouTube、X 和 Instagram 的官方 API 路線
- 營運報告（`vpub report`）
- 完整讀取（`vpub read-all`）
- 郵件提醒（只支援 Gmail，預設關閉）
- 播放清單調整順序
- YouTube 待審核留言佇列
- 計畫中，還沒有做出來：雲端規則熱更新，平台網頁改版後更快取得新的適配規則

Pro 還沒開賣，這裡也沒有購買連結；新版本見[版本發布](https://github.com/whitecarp/publishops-crosscast/releases)。完整清單見[使用說明](docs/GUIDE_ZH_TW.md#-免費與付費)。另外，你的 AI 助手訂閱和 X 的訂閱（發布要用 Media Studio）由各自的公司收費，本專案不承諾免費或無限使用。

## 🗺️ 在你的電腦上，它是這樣運作的

1. **你和 AI 助手**：你說一句話。Codex、Claude Code 這類能執行本機指令的助手寫文案、調整封面，替你執行 vpub。
2. **vpub，你電腦上的命令列工具**：護欄管用量上限，碰到驗證、風控或限流就停；帳本先記下每次嘗試，同一個檔案不重發；回執給每一步留證據，讀回才算核驗。
3. **發布路線**：開源核心走本機路線，B站用內建的 bili-cli，YouTube、抖音、Instagram、X 由 vpub 在背景操作你自己的專用 Chrome，登入由你在官方頁面完成。Pro 另有 YouTube、X 和 Instagram 的官方 API 路線。
4. **平台**：B站、YouTube、抖音、Instagram 和 X 負責審核和公開；vpub 去平台上讀回作品，看到了才標為已核驗。

## 🔬 依據都公開

- [驗證記錄](docs/VALIDATION.md)：每個版本在真實帳號上試了什麼、結果如何，沒確認的和失敗的也寫在裡面
- [上傳方式研究](docs/RESEARCH.md)：各平台官方 API 的前提和限制，以及預設路線為什麼這樣選，附官方來源
- **存檔資料集**：可重現的工程資料集已存檔於 Zenodo，引用時請使用 DOI [10.5281/zenodo.24758398](https://doi.org/10.5281/zenodo.24758398)
- [本機稽核匯出](docs/AUDIT_SCHEMA.md)：`vpub audit export --out public-audit.json` 只匯出已去識別的本機記錄，不開啟瀏覽器，也不存取平台；同樣的記錄，匯出的檔案也一樣
- 開源程式碼和測試：MIT 授權，測試只用假平台和本機頁面，不連接真實帳號

## 🛡️ 安全護欄

用的是你自己的帳號，所以預設都開著：

- ⏱️ **有上限**：回覆、私訊和按讚都有每日上限，不對同一個人重複相同的話，並標註 AI
- 🛑 **碰到風控就停**：平台要求驗證、風控或限流時，所有平台都停下，等你處理
- 🔁 **不盲目重發**：提交結果不明時去平台上核對，不自動重新提交
- 🔑 **登入你自己來**：不要把 Cookie、密碼或驗證碼貼進對話
- 🖼️ **原素材不動**：封面另存為新檔案，原影片和原圖保持原樣

## ❓ 常見問題

<details>
<summary>發布前還要我再確認嗎？</summary>

目前本機資料目錄裡，每個平台首次正式發布前，助手都要展示目前方案並停下來，等你說「發」。這按平台判斷，不追蹤帳號或頻道是否首次使用。該平台後續依你的發布指令執行；儲存了「每次先給我看」或臨時要求預覽時，每次都要等你同意。需要審閱時，目前的 `--confirm CODE` 必須與獨立的 `--person-approved` 一起使用；確認碼本身不代表同意，參數也只是呼叫者的聲明，軟體無法證明你真的說過「可以」。內容、帳號、平台、受眾或範圍改變，仍需確認。偏好不等於長期發布授權。

</details>

<details>
<summary>同一支影片會不會被發兩次？</summary>

不會自動再發。每次嘗試都先記進本機帳本：同一個檔案在同一平台、同一帳號上已經試過，再執行只會給出下一步的指令，例如用 `vpub verify KEY` 讀回核對，或用 `vpub resume KEY` 接著完成。提交結果不明時，CrossCast 去平台上核對，不會重新提交。只存了草稿或停在預覽、還沒按下發布的記錄，不會擋住之後的正式發布。

</details>

<details>
<summary>上傳到一半斷了怎麼辦？</summary>

用 `vpub resume KEY` 接著原來的任務：X 接著已經存好的 Studio 素材，YouTube 免費路線和抖音回到上傳留下的草稿，Pro 的 YouTube API 路線從同一個上傳工作階段續傳。Instagram 在按下分享前不會留下任何內容，停在那之前的嘗試會從頭開始；沒有可用的草稿或素材時，也會重新上傳。結果不明的提交不會被自動再按一次。

</details>

<details>
<summary>會不會被封號？</summary>

自動化總有風險。CrossCast 預設限制用量，碰到驗證、風控或限流就停下，等你處理。平台也可能把它的專用瀏覽器當成新裝置，要求你驗證身分，這要你自己在官方頁面完成。

</details>

<details>
<summary>現在能放心用於正式發布嗎？</summary>

目前是 0.17.1 alpha，還在測試階段。登入會過期，平台也可能臨時要求驗證，長時間無人值守還沒驗收。第一次用時，可以讓 AI 助手先預演一遍，看過方案再正式發布。

</details>

更多問題見[使用說明](docs/GUIDE_ZH_TW.md#-常見問題)。

## 📚 文件

這個儲存庫專注於打磨軟體本身。專案的來歷、研究和製作記錄見 [agentic-work-lab](https://github.com/whitecarp/agentic-work-lab)。

- [使用說明](docs/GUIDE_ZH_TW.md)：每個功能試到哪一步、平台注意事項、安裝步驟
- [功能範圍](docs/FEATURES.md)：各平台能做什麼
- [驗證記錄](docs/VALIDATION.md)：每個版本的真實測試結果
- [上傳方式研究](docs/RESEARCH.md)：為什麼預設走官方網頁，附官方來源
- [線上介紹](https://whitecarp.github.io/publishops-crosscast/?lang=zh-TW)
- [回報問題](https://github.com/whitecarp/publishops-crosscast/issues)：請先移除帳號與私密資訊

來源鳴謝：[agentic-work-lab](https://github.com/whitecarp/agentic-work-lab)（開發來源）· [bili-cli](https://github.com/kukemc/bili-cli)（Bilibili 功能，其程式碼已包含在內）。第三方授權詳見 [NOTICE](NOTICE.md)。CrossCast 以 [MIT 授權](LICENSE) 發布，是獨立整合工具，並非任何影音平台的官方產品。
