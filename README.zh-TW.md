# Phantom Cut｜影子剪輯師 👻🎬

[English](README.md)

**讓你的 AI 先看懂你過去怎麼剪片，再照你的指示，用你的風格剪新的一集。**

![打一句意見，AI 就改好這一段影片](docs/images/demo.zh-TW.webp)

[![Phantom Cut 介紹網站](docs/images/phantom-cut-site.jpg)](https://phantom-cut-skills.pages.dev/)

介紹網站：https://phantom-cut-skills.pages.dev/

## ✨ 它能幫你做什麼

- **學你的風格**：AI 看你的舊片、讀你的剪輯專案檔，整理出一本你專屬的風格指南。
- **照你的風格剪新片**：選歌、排鏡頭、對字幕、出預覽，一段一段改到你點頭。
- **時間軸自己排好**：每段定稿後，VEGAS 跑一行指令就排好；Final Cut 和 DaVinci 用匯入檔（都用測試素材在軟體裡實測過）；其他軟體給你鏡頭表，照著手動排。
- **長片剪完，順便切 Shorts**：先問你要什麼風格，再從原始素材重剪直式短片，字幕對準人聲，封面和標題也一起做。任何類型的影片都適用。
- **免費公開**，不綁 AI 廠商。剪出來的影片可以營利，但不可以拿這套工具去賣（[授權說明](LICENSE.zh-TW.md)）。

**你當導演，AI 動手剪。** 你當下說的話最優先，風格指南只是起點。想試沒剪過的手法，直接說就好。工具包裡來自我自己 vlog 的做法都標成範例，不會套到你身上。

## 🧰 兩個 skill

| skill | 做什麼 | 多久用一次 |
|---|---|---|
| [`phantom-cut-learn`](skills/phantom-cut-learn/SKILL.md) | 從你自己的舊片和剪輯專案檔，整理出一本風格指南 | 做一次，之後隨時可改 |
| [`phantom-cut-edit`](skills/phantom-cut-edit/SKILL.md) | 照風格指南一段一段剪，最後產生剪輯軟體的時間軸；長片剪完可以再切 Shorts（[規則](skills/phantom-cut-edit/rules/shorts.md)） | 每一集 |

## 🚀 開始用

**最簡單的裝法**：把這段貼給你的 AI 助理，讓它幫你裝。

> 請幫我安裝 https://github.com/erwin50331/phantom-cut ：下載後照 README.zh-TW.md 的「自己裝」做，最後執行 check_setup.py，告訴我缺什麼。

**自己裝**

1. **下載**：按這一頁上方綠色的 Code → Download ZIP 再解壓縮，或執行 `git clone https://github.com/erwin50331/phantom-cut`。
2. **裝套件**：先裝好 Python 3.10 以上和 ffmpeg（Windows：`winget install Gyan.FFmpeg`；Mac：`brew install ffmpeg`），再到下載的資料夾裡執行 `pip install -r requirements.txt`。
3. **放進 skill 資料夾**：把 `skills/` 裡的兩個資料夾一起複製過去。資料夾不存在就自己建一個。

   | 你用的 AI | Mac／Linux | Windows |
   |---|---|---|
   | Claude Code | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` |
   | Codex、Gemini CLI、GitHub Copilot、Cursor、Antigravity | `~/.agents/skills/` | `%USERPROFILE%\.agents\skills\` |

4. **確認裝好了**：執行 `python ~/.claude/skills/phantom-cut-learn/scripts/check_setup.py`（Windows PowerShell：`python "$HOME\.agents\skills\phantom-cut-learn\scripts\check_setup.py"`；路徑換成你放的位置），會列出缺什麼、怎麼補。然後完全關閉 AI 再打開，開一個新對話，問它：「你有 phantom-cut-learn 這個 skill 嗎？」如果沒有，直接請它讀那個資料夾裡的 `SKILL.md`，照著做。

**開始**

1. 跟 AI 說：「我想讓你學會我的剪輯風格」。它會先問影片是不是你自己的，再一步一步帶你做。
2. 風格指南完成後，開新的一集：「用我的風格剪這一集」。

[`examples/`](examples/) 有一份真實的風格指南，是旅遊 vlog 的**範例**。你的指南要從你自己的舊片產生；類型不同（例如 true crime 紀錄片）會差很多。

## 📋 需要什麼

- **自己剪過的成片，和它的剪輯專案檔。** 兩樣都要有。這套工具是給已經有自己作品的創作者，不適合還沒剪過片的新手。
- **能在你電腦上讀寫檔案、執行指令的 AI 助理。** 這次用 Claude Code 實測；Antigravity 也實測可用（安裝、分析舊片、剪一段 30 秒的片，還沒剪過整支）；Codex、Gemini CLI、GitHub Copilot、Cursor 應該也能用（未實測）。
- **建議用每月 US$100 以上方案的 AI。** 這一集 32 分鐘是用 Claude Max 剪完的。US$20 的方案只適合很短的影片，剪長片很快就會把一週的額度用完。
- **每一集開一個專屬專案，並讓它在一個專屬資料夾裡工作。** 用 Claude 就開一個 Project，用其他 AI 也一樣開專案，再把這一集的資料夾連給它（Claude Code、Codex 這類工具就是在那個資料夾裡開啟）。
  - AI 要能讀寫這個資料夾，才能整理素材、寫鏡頭表和腳本。
  - 這一集的對話、記憶和檔案都在同一個地方，換新對話好接手，剪完也算得出這一集用了多少 token。
  - 學風格也另外開一個專案和資料夾。開工時 AI 會先確認這兩件事。
- **Python 3.10 以上、ffmpeg**（新舊版都可以，已用 6.1 和 9.0 測過），以及 `requirements.txt` 裡的套件。其中 `faster-whisper` 是聽寫用的，不需要聽寫可以不裝。
- **學風格時 AI 要看大量畫面，不限 AI 廠商。** 可以用 Anthropic、OpenAI、Google Gemini 或任何 OpenAI 相容服務的 API key，也可以不用 API，直接讓你正在用的 AI 助理自己看（用它的月費額度）。不知道 API 是什麼也沒關係，AI 會先解釋、比較優缺點，再讓你選。有些月費方案每個月附 API 額度，它也會提醒你查。這次用 Claude 看 6 支舊片，API 費用約 US$21。該選哪一級方案、看幾支舊片，見 [docs/cost.md](docs/cost.md#該用哪個方案看幾支舊片)。

## 🎵 開工只問 3 題

AI 開工時只問風格指南看不出來的 3 件事：

1. **這一集的目的和觀眾**：拍給誰看、想達成什麼？
2. **語氣**：好笑、溫馨、嚴肅、緊張，還是混搭？
3. **敏感內容**：有沒有要打碼、刪掉或小心處理的人和資訊？

其他項目，AI 會先從你的風格指南推出預設值，一行一項列給你看，例如片長、節奏、開場、配樂、字幕、結尾。你看一眼回「OK」，或只改不對的地方就好。最後它會問一句：這次有沒有想做得不一樣的地方？

檢查有多嚴格也由你決定。例如字幕提早出現、句尾被切斷，預設會擋下來；如果那是你故意的剪法，跟 AI 說一聲就能關掉。

其中一行是**剪輯順序**，有四種可以選：

1. **先挑歌**：先找好聽的歌，再照歌的長度剪畫面。
2. **先寫稿、錄旁白**：稿子和旁白準備好，AI 照你的旁白配畫面，字幕直接用你的稿子。
3. **先剪故事**：先把故事剪好，再找適合的歌。
4. **都不是**：用你自己的話說給 AI 聽，它照著做。

切 Shorts 也是一樣：先問同樣 3 題，其他項目列成預設值讓你確認。

## 🌍 實際案例：《再訪阿曼》

嗨，我是 [erwin50331](https://github.com/erwin50331)，經營 YouTube 頻道[「艾蜜莉的翼想世界」](https://www.youtube.com/channel/UCJhBl1woG8jm8R_uYbdmatA)。這套工具就是我剪自己的旅遊 vlog 時做出來的。

**先讓 AI 看完我的 6 支舊片**

- [約旦](https://www.youtube.com/watch?v=kQ1VIPWFX-M)
- [義大利 上集](https://www.youtube.com/watch?v=mpsEJnMvxyQ)・[下集](https://www.youtube.com/watch?v=Jl-HdzZ7jvM)
- [阿曼 EP.1](https://www.youtube.com/watch?v=UkSi4oOs3Q4)
- [東非歷險記 EP1](https://www.youtube.com/watch?v=YeXV1d5FeOo)・[EP2](https://www.youtube.com/watch?v=j2dUAPGoLF8)

**再用它剪出新的一集：[再訪阿曼](https://youtu.be/pX8dAfb-teU)**

- 成片 **32 分鐘**
- **239 個**原始檔，AI 全部看過、聽過
- 每段定稿後跑**一行指令**，VEGAS 自己排好時間軸
- 手動剪接 **0 次**

![一行指令，VEGAS 自己排好時間軸](docs/images/one-command.gif)

完整過程記錄在 [docs/case-oman2.md](docs/case-oman2.md)。

## 📱 長片剪完，順便切 Shorts

長片定稿後，跟 AI 說「幫這集切一支 Shorts」。它會從**原始素材**重剪直式短片，不是把成品裁一裁。旅遊 vlog、true crime、紀錄片、教學都適用：

1. **先問 3 題**：這支的目的和觀眾、語氣、有沒有要打碼的內容。鉤子、節奏、旁白、封面這些，AI 先從你的風格推出預設值，你看一眼確認就好。
2. 從長片挑 2～3 個陌生人也會想看的片段，讓你選。
3. 2 秒內進正題，高潮不要拖到後半段。
4. 字幕用強制對齊，對準人聲開口的那一刻；畫面上的事實先查證。
5. 一次做 2 張封面讓你挑，再寫好標題、內文，並建議發布時間。

**實際成果**

| Short | 來源 | 成效（截至 12/20） |
|---|---|---|
| [沙漠國家的峽谷裡，竟然藏著一個洞穴](https://youtube.com/shorts/Z-YNIiMlbr0) | 再訪阿曼 | 發布 3.5 小時 1,083 次觀看，99% 是非訂閱者，56.6% 的人留下來看 |
| [帶網美咖啡廳派的朋友走進原始部落](https://youtube.com/shorts/pWrM-VBgkpI) | 再訪阿曼（12/24 發布） | |
| [死海真的漂得起來嗎？](https://youtube.com/shorts/xJH7pQbV3cg) | 2024 年的舊片《約旦》（12/22 發布） | |

**舊片也可以。** 只要剪輯原檔還在，AI 就找得到每個鏡頭的原始素材和用過的歌。死海那支就是從 2024 年的舊片切出來的。

規則寫在 [`skills/phantom-cut-edit/rules/shorts.md`](skills/phantom-cut-edit/rules/shorts.md)：開工的 3 題和預設值清單、各類型通用的規則，最後一節是旅遊 vlog 的範例（例如「每一秒都要有劇情」「封面用風景」只是這個範例的選擇，不是通用規則）。

## ⚙️ 怎麼運作

兩個步驟，各自一個資料夾：

```
第一步 學風格（只做一次）                第二步 剪新的一集（每集一個資料夾）
style/                                   <這一集>/
├── videos/     你的舊片                 ├── 00_instructions/  守則、工作紀錄
├── timelines/  剪輯軟體匯出的時間線     ├── 01_inventory/     素材盤點、聽寫、不能用清單
├── songs/      舊片用過的歌             ├── 02_sections/      每段的時間軸 JSON（每改一次存一版）
├── music/      配樂分析                 ├── 03_scripts/       剪輯軟體腳本、紀錄
├── notes/      每小段畫面筆記           ├── 04_assets/        字卡、梗圖
├── profiles/   每支舊片的側寫           ├── 05_songs/         候選歌
└── style_guide.md  ← 成果               └── 06_check/         預覽、檢查輸出
```

![AI 排好的 VEGAS 時間軸](docs/images/vegas-timeline.jpg)

<sub>↑ AI 排好的《再訪阿曼》VEGAS 時間軸</sub>

**為什麼要剪輯專案檔？**
AI 看成片聽不出用了哪首歌、從第幾秒開始、放多大聲，專案檔裡全都有。這也是一道門檻：只有剪片的人自己才有專案檔。有些軟體要先匯出一個檔案 AI 才讀得到，你不用自己研究，AI 會看你用哪套軟體，一步一步帶你做。

**剪輯軟體不同怎麼辦？**
選歌、排鏡頭、對字幕都和軟體無關。中間用一份中立的時間軸 JSON，最後一步才交給各軟體的轉接層。

| 剪輯軟體 | 狀態 |
|---|---|
| VEGAS Pro 21 | ✅ 已實測（C# 腳本，一行指令執行；輸出建議用 Intel QSV 範本） |
| DaVinci Resolve（Mac、Windows） | 🧪 有轉接程式，用 FCPXML 匯入匯出。已在 21.2.2 免費版（Windows）用測試素材實際匯入並輸出過；時間軸標記要另外匯入一個檔案，還沒用整支真的影片測過，見 [說明](skills/phantom-cut-edit/adapters/fcpxml/NOTES.md) |
| Final Cut Pro（Mac） | 🧪 用同一套轉接程式。已在 13.0.1 匯入並輸出過一支 33 分鐘影片的完整時間軸（畫面用替身素材）；還沒從頭到尾剪過一支，請先拿一小段試，見 [說明](skills/phantom-cut-edit/adapters/fcpxml/NOTES.md) |
| Premiere Pro | 🧪 學風格：可以讀它匯出的 XML（File > Export > Final Cut Pro XML），只用範例檔測過，還沒用真的專案測過。自動排時間軸：還沒有轉接程式，可以匯出鏡頭表（CSV）手動排 |
| 剪映／CapCut | ✋ 沒有公開腳本介面，最後一步匯出鏡頭表（CSV），照著手動排 |

**實測紀錄（2026 年 12 月）**

| Final Cut Pro 13.0.1（Mac） | DaVinci Resolve 21.2.2 免費版（Windows） |
|---|---|
| ![測試時間軸匯入 Final Cut Pro 後的畫面](docs/images/test-finalcut.jpg) | ![DaVinci Resolve 輸出的同一格畫面](docs/images/test-davinci.jpg) |

<sub>↑ 同一條測試時間軸，左邊是匯入 Final Cut Pro 的畫面，右邊是 DaVinci Resolve 輸出的影片，停在同一格。畫面是測試用的色塊，不是真的影片；上面的秒數和格數用來核對有沒有剪在對的位置。</sub>

## 🤝 負責任使用

- 只用在你自己的作品，或已取得授權的作品。
- 不冒充他人，不直接使用他人的影片素材。
- 別人的影片，skill 只做手法分析，不產出可以拿來仿製的風格指南。

詳見 [RESPONSIBLE_USE.md](RESPONSIBLE_USE.md)。

## 📄 授權

[MIT + Commons Clause](LICENSE.zh-TW.md)：免費公開，原始碼都看得到。

- ✅ **可以**：免費使用、修改內容、免費分享，但名字和原作者要保留。剪出來的影片是你的，拿去賺錢、幫客戶剪片都可以。也歡迎免費教學，請註明作者 Ya-Yun Tsai 並附上這個 GitHub 連結。
- ✉️ **先問我**：以這套工具為主的收費課程、一對一教學，或安裝、顧問這類收費服務。
- ❌ **不可以**：改名當成自己的工具發布，或拿去販售。修改過、包進付費產品再賣也不行。

完整說明看[中文版授權說明](LICENSE.zh-TW.md)；有出入時以 [LICENSE](LICENSE) 的英文原文為準，使用時請一併遵守 [負責任使用](RESPONSIBLE_USE.md)。`examples/` 裡的風格指南屬於原作者，僅供參考。

---

喜歡的話，歡迎到 [YouTube 頻道](https://www.youtube.com/channel/UCJhBl1woG8jm8R_uYbdmatA)看看我的旅遊 vlog
