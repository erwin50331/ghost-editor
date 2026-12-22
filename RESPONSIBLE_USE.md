# Responsible use ｜ 負責任使用

Phantom Cut helps creators continue **their own** style. It is not a tool for copying someone else.

Phantom Cut 是讓創作者延續**自己的**風格，不是拿來複製別人。

## You agree to ｜ 使用者同意

1. **Use it only on your own work, or work whose owner has given you permission.**
   只用在自己的作品，或已取得原作者授權的作品。
2. **Do not impersonate anyone.** Do not present the result as another creator's work or make viewers believe it comes from them.
   不冒充他人：不把成品說成別人的作品，也不讓觀眾誤以為是對方出品。
3. **Do not use other people's footage** (or music you have no licence for) in what you make.
   不直接使用他人的影片素材，也不使用沒有授權的音樂。

## How the skills support this ｜ skill 的設計

- `phantom-cut-learn` asks first whether the videos are yours or licensed. If not, it only writes general technique
  notes for learning, never a style guide or an imitation prompt, and nothing is passed to `phantom-cut-edit`.
  開工先問影片是不是你的；不是的話只做一般性的手法筆記，不產出風格指南或仿製用提示詞。
- Learning a style requires your own editing project files. Someone else's YouTube links give only surface observations.
  學風格一定要有你自己的剪輯專案檔；只有別人的 YouTube 連結，學到的只是表面。
- `phantom-cut-edit` only starts from the creator's own style guide.
  剪輯 skill 只從創作者自己的風格指南開始。

None of this can stop someone determined to misuse open files. It makes the intended use clear and puts responsibility
where it belongs. Learning techniques from others is normal and fine; style in general is not protected, but footage, music and identity are.

開源的檔案擋不住存心濫用的人。這些設計是讓正當用途清楚、責任寫明。向別人學手法很正常；風格本身通常不受保護，但影片、音樂和身分受保護。

## Privacy ｜ 隱私

- Original footage, songs and project files are only read, never changed, moved or deleted.
- Keep friends', bystanders' and children's faces, documents and real names out of what you publish. The skills flag them during inventory.
- `tools/privacy_scan.py` checks a repository or folder for local paths, emails, keys and your own private words before you publish.
