# Asking the user: API, or let the assistant look?

You read this, not the user. Ask once, before `init_style.py`, and wait for the answer. Many creators have never heard of an API:
explain it in their language, in a few sentences, without jargon (say "one big picture with twelve small ones", not "contact sheet"). The choice is theirs; do not push either one.

## What to say

1. **What an API is** (skip it if they know): "Your monthly plan is for chatting with me. An API is the same kind of AI, but for programs:
   the program sends the pictures by itself, and you pay for what is used, on a separate bill from the monthly plan."
2. **The two ways:**

   | | Use an API | Let the assistant look (`assistant`) |
   |---|---|---|
   | Detail | every frame at full size | contact sheets for all frames, full size for a few (titles, subtitles, color) |
   | Best for | styles built on small details: typography, color, effects | trying it out, or having no API |
   | Cost | separate from the monthly plan. With Claude's batch price about US$0.14 per minute of video in one real case (6 videos, 150 min: about US$20) | no extra bill, but it uses up the plan's own limit |
   | Work for the user | make a key once (about 10 minutes), keep it secret | none |
   | Work for the assistant | almost none | a lot of reading; long videos may need several days on a small plan |

3. **Check their plan first: some plans include API credit every month.** Ask which plan they have. The table was checked on
   official pages in December 2026. Plans change, so look at the page again before you tell them.

   | Plan | Included API credit per month | Where to claim |
   |---|---|---|
   | Claude Max / Ultra | US$100 / US$200 (Pro: none) | claude.ai > Settings > Billing > API credits ([details](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers)) |
   | Claude Team | US$20 or 100 per seat, pooled, at most US$500 | Organization settings > Billing |
   | ChatGPT Pro | US$100, 200 or 500, depending on the tier (Plus and Go: none) | ChatGPT > Settings > Billing ([details](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions)) |
   | Google AI Pro / Ultra | US$10 / US$100 as Google Cloud credit; needs a Google Cloud billing account with a payment card and at least US$5 paid in first | Google AI Studio, credit notice in the left menu ([details](https://blog.google/innovation-and-ai/technology/developers-tools/google-cloud-credits-gdp-ai-studio/)) |

   Claude's and ChatGPT's credit must be claimed once, starts after 7 days on the plan and does not carry over to the next month.
4. **Recommend one, with the reason, and ask.** Plan with credit: the API, because the credit covers it. No credit and only
   curious: `assistant`, one video first. No credit but details matter: the API, after showing them the estimate.

## If they choose the API

- Walk them through it one step at a time: claim the credit if there is one, create a key on the provider's own site, then set it as an
  environment variable. **They must not paste the key into chat, a file or a screenshot.** Explain why: whoever has the key can spend their money.
- Suggest a spending limit on the provider's site, and set `budget_cap_usd` in `phantom.json` together.
- Run `batch_notes.py <style> estimate` and get a yes before anything is sent. Say that frames of their videos go to that provider.

## If they choose the assistant

Start with one video, ask them to look at their usage page, then plan the rest. They can switch to an API later: change
`provider` and `model` in `phantom.json`; notes already written are kept.
