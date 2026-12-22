# 費用參考 ｜ Cost reference

實際案例「再訪阿曼」的花費。 Real numbers from "Oman Revisited".

## API（這次用 Anthropic 的 API；工具包本身可換成其他廠商或不用 API）

| 步驟 | US$ |
|---|---|
| 學風格：看畫面（6 支舊片，147 段，Batch API 半價） | 16.31 |
| 學風格：逐片分析 | 1.49 |
| 學風格：第一版指南 | 0.31 |
| 學風格：音樂分析 | 1.52 |
| 學風格：音效分析 | 0.96 |
| **學風格合計** | **20.58** |
| 剪輯：試跑 | 0.30 |
| 剪輯：239 支素材逐段看圖 | 8.69 |
| 剪輯：一段對白校正 | 0.50 |
| **剪輯合計** | **9.49** |

這些是從 Claude Max 每月附的 API 額度扣的，沒有另外刷卡。聽寫（Whisper）和音量分析都在自己電腦上跑，不花錢。

## 對話本身

剪一支 32 分鐘的片，從素材盤點到上架，對話用了約 8.8 億 token（97% 是 AI 每回一句都重讀前面對話的快取讀取）。
如果按 API 計費，粗估 US$360–520。想照這套流程剪長片，建議用 AI 的月費方案（這次用 Claude Max），不要用 API 按量付費。

## 該用哪個方案、看幾支舊片

各家的月費方案都不公布確切額度，而且常常調整，下面是依這次的用量粗估，請以自己帳號的用量頁為準。

**用量有多大**
- 學風格：AI 每看 1 分鐘成片，約 5–6 萬 token（大部分是畫面）。6 支、共約 150 分鐘，約 800 萬 token。
- 剪新片：用量大的是剪片本身的對話，32 分鐘的片約 8.8 億 token，其中 97% 是便宜的快取重讀。

**建議**

| 你有的 | 學風格（只做一次） | 剪新片 |
|---|---|---|
| 任一家的 API key（Anthropic、OpenAI、Gemini、OpenAI 相容服務） | 最省事：先 `estimate` 看價錢。這次用 Claude 批次半價，6 支約 US$20 | API 只用在看畫面；對話還是用月費方案比較划算 |
| 入門月費（約 US$20：ChatGPT Plus、Claude Pro、Google AI Pro） | 先挑 3 支最有代表性的，一天看 1 支 | **不建議剪長片**：只適合很短的影片，長片很快會把一週的額度用完 |
| 進階月費（約 US$100 以上：Claude Max、ChatGPT Pro 等） | 6–8 支，一兩天內看完 | 30 分鐘長片可行，這次就是用 Claude Max 剪完 |

這次用 Claude Max：學風格的 API 費用從方案附的 API 額度扣，剪片對話走月費額度，沒有另外付錢。

**要不要用 API？** 開始前 AI 會先問你，也會解釋 API 是什麼。

- 月費方案是給你聊天用的；API 是給程式用的，用多少算多少，帳單跟月費分開。
- 用 API：每一格畫面都看原尺寸，字卡和調色的細節最完整。要另外付費，也要自己申請一組金鑰。
- 讓 AI 助理自己看：不用另外付費，但會用掉方案的額度，大部分畫面看的是縮小的拼圖，只有字卡和調色另外開大圖。
- 有些方案每個月附 API 額度，要自己去領（2026 年 12 月查的官方說明）：Claude Max US$100、Ultra US$200；ChatGPT Pro 依級別 US$100–500；Google AI Pro US$10、Ultra US$100（Google Cloud 額度，要先綁付款方式）。Claude Pro 和 ChatGPT Plus 沒有。

**還想再省**
- 在 `phantom.json` 把 `frame_every_s` 從 2 改成 4，看畫面的用量大約減半，細節會少一點。
- Google 的 Gemini API 有免費額度（每天的請求數有限），可以拿來試看一兩支。但免費版的資料可能被拿去改進 Google 的產品，介意的話用付費版。
- 不用 API、讓 AI 助理自己看時，畫面會先拼成一張 12 格的總表，字卡、字幕和調色的細節再另外開原尺寸的圖看，這一步約是上面的四成（推算，未實測）。
- 先看 1 支，到自己帳號的用量頁看用了多少，再決定剩下的怎麼分天。

## 省錢

- 看畫面用 Batch API（半價），每支片先 `estimate` 再送。
- `phantom.json` 的 `budget_cap_usd` 是硬上限，超過就停。
- 舊片 3–8 支就夠，再多花得多、學到的少。

## English summary

**API or not?** The AI asks before it starts and explains what an API is. An API looks at every frame at full size, best for titles and
color, and is billed separately from your plan. Letting the assistant look costs nothing extra but uses your plan's limit and mostly
contact sheets. Some plans include monthly API credit that you have to claim (official pages, December 2026): Claude Max US$100, Ultra
US$200; ChatGPT Pro US$100-500 by tier; Google AI Pro US$10, Ultra US$100 as Google Cloud credit. Claude Pro and ChatGPT Plus have none.

**Which plan?** Learning reads about 50–60k tokens per minute of finished video (six videos, about 150 minutes: roughly 8M).
Editing a 30-minute episode is mostly conversation (about 880M tokens, 97% cheap cached re-reads). Rough guidance, since
no provider publishes exact limits: with any API key, run `estimate` first. On a US$20 plan (ChatGPT Plus, Claude Pro,
Google AI Pro), learn from about 3 videos, one a day, and edit short videos (under 10 minutes). On a US$100+ plan
(Claude Max, ChatGPT Pro), 6–8 videos and 30-minute episodes are practical. Setting `frame_every_s` to 4 halves the
learning cost. Without an API, the assistant reads contact sheets of 12 frames, plus a few full-size frames for titles, subtitles and color: about 40% of that for this step (calculated, not measured). Check your own usage page after the first video.


Learning the style from six videos cost about **US$21** in API calls (mostly the batch frame analysis); inventorying 239 raw clips
for the new episode about **US$9**. Transcription and audio analysis run locally for free. The editing conversation itself
used about 880 million tokens (97% cached re-reads); on a pay-as-you-go API that would be roughly US$360-520, so a monthly
AI subscription is the practical way to edit long videos like this.
