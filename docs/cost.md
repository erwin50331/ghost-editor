# 費用參考 ｜ Cost reference

實際案例「二訪阿曼」的花費。 Real numbers from the Oman episode.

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

## 省錢

- 看畫面用 Batch API（半價），每支片先 `estimate` 再送。
- `ghost.json` 的 `budget_cap_usd` 是硬上限，超過就停。
- 舊片 3–8 支就夠，再多花得多、學到的少。

## English summary

Learning the style from six videos cost about **US$21** in API calls (mostly the batch frame analysis); inventorying 239 raw clips
for the new episode about **US$9**. Transcription and audio analysis run locally for free. The editing conversation itself
used about 880 million tokens (97% cached re-reads); on a pay-as-you-go API that would be roughly US$360-520, so a monthly
AI subscription is the practical way to edit long videos like this.
