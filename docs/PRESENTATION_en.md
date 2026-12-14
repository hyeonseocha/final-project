# Presentation kit (2 minutes, demo included) — Lunch Brief

> **Core argument**: *"A summary alone is not a differentiator — so the app makes you check what you just read."*
> The summary is only the entrance; the difference is the **three devices that create motivation**.
> Slides 4 + 1 appendix · demo 50 s · numbers taken from actual runs (`PLAN.md` §13)

## 1. Files

| File | Use |
|---|---|
| `docs/presentation_en.pptx` | **PowerPoint, 16:9 landscape (33.87 × 19.05 cm / 13.333 × 7.5 in)** — editable text, press `F5` to present |
| `docs/presentation_en.pdf` | the same 5 slides as PDF (backup if PowerPoint misbehaves) |
| `docs/PRESENTATION_en.md` | this document = script + demo scenario |
| `docs/presentation.html` · `.pdf` | Korean version of the same deck |
| `docs/screenshots/` | 4 real app screens (2 of them are on the appendix slide) |
| `tools/build_slides_en.py` | regenerates the pptx (optional tool; needs `pip install python-pptx`, not in `requirements.txt`) |
| `docs/script_en.txt` | **the script alone**, as plain text (open in Notepad and read) |
| `docs/script_ko.txt` | the Korean script alone, as plain text |

> Note: the app UI itself is in Korean, so the appendix screenshots show the Korean interface.

## 2. Two-minute timeline (120 s)

| Time | What | Screen |
|---|---|---|
| **0:00–0:10** | Opening — "not a summary app, a **study** app" | S1 |
| **0:10–0:30** | Problem + turn — a summary is not a differentiator → **three devices** (a reason to open · to check · to come back) | S2 |
| **0:30–1:20** | **Demo, 50 s** — ①my topics ②a card ③**quiz graded** ④**the numbers at the bottom** | live app |
| **1:20–1:50** | What using it forced me to fix — **6 in round 1 / 2 in round 2**, plus three numbers | S3 |
| **1:50–2:00** | Closing — "a summary gets boring in three days" | S4 |

> Say only three things: ①a summary is not a differentiator ②the quiz makes you check ③so the numbers accumulate.

## 3. Demo scenario (50 s, click order fixed)

Start `streamlit run app.py` **before** the talk and zoom in once with `Ctrl` + `+`.

| Sec | Action | Line |
|---|---|---|
| 0–5 | point at the sidebar | "12 keywords to choose from, and stories you've already seen are skipped — **first device: a reason to open**." |
| 5–9 | click **오늘의 브리프 가져오기** (get today's brief) | "This pulls real news, right now." |
| 9–18 | while loading | "About 680 articles in, four cards out, in under 10 seconds." |
| 18–28 | read card #1 | "Three-line summary, the **terms**, and **why it matters to my wallet** — plus up to 3 original links." |
| 28–40 | open **📝 이 용어, 기억나요?** → pick an option → **정답 확인** | "**Reading a summary leaves nothing behind**, so the app checks the term from that very card — **second device: a reason to check**." |
| 40–47 | point at the explanation and the bottom bar | "This is the point: **day streak 1 · term accuracy 100% (1/1)** — **third device: a reason to come back**." |
| 47–50 | step back to the deck | "It's not a summary app — it's an app where studying accumulates." |

**If something breaks**: press `→` to the **appendix** slide (2 real screens) and you are back in 5 seconds.

## 4. Script you can read as-is

- **S1**: "Five money stories and five term quizzes in a 10-minute lunch break — not news you read, but financial vocabulary that piles up. This is Lunch Brief."
- **S2 (the turn)**: "At first I also built a news summarizer. But **a summary alone is no different from any other app** — you read it and nothing stays. So right after the summary I make you **check a term with a quiz**, and I let accuracy and a day streak **add up as numbers**. A reason to open, a reason to check, a reason to come back — those three are the app."
- **S3**: "This is the record of what **I fixed by actually using it**. Round one, six things: a 401 from a misread key, a 400 from a DeepSeek-only parameter, six links stuck on one card, 503s that produced no cards, a non-JSON reply, and a time-window bug that gave me **zero cards every afternoon**. Round two was quiz quality — I dropped 'which of these is NOT' wording and number memorization, and made it **meaning-first with positive phrasing**. Today it turns 683 articles into four cards in ten seconds, each with a quiz."
- **S4**: "A summary gets boring in three days. **When vocabulary accumulates, you have a reason to come back every day.** Thank you."

## 5. Source table behind S3

| # | Friction I hit | Cause | Fix | What changed |
|---|---|---|---|---|
| 1 | Pressed the button, no news | Naver Client Secret misread (401) | corrected `.env` | it ran at all |
| 2 | Gemini call returned 400 | `thinking` is DeepSeek-only | send it only for DeepSeek | models are swappable |
| 3 | 5–6 links on one card | prompt ignored | `MAX_LINKS = 3` + stricter instruction | cards are short enough to read |
| 4 | Some days produced no cards | model 503, single-model dependency | 2 retries + **model fallback** | "bad days" disappeared |
| 5 | Second run failed | occasional non-JSON reply | **one re-request** on parse failure | re-runs succeed |
| 6 | **After lunchtime: always 0 cards** | window ended at a fixed 11:00 | end of window → **"now"** | works whenever you click |
| 7 | Quizzes said "which is NOT", tested numbers | prompt too open | **positive phrasing, meaning first** | zero negative-form items |
| 8 | Couldn't tell if cards were opened | `st.expander` state is not observable server-side | metric → **quiz submissions** | it became measurable |

## 6. Three likely questions

| Question | Answer (one sentence) |
|---|---|
| How is this different from a summarizer? | The summary is the entrance; **quiz → accuracy → day streak** turns what you read into a **record**. |
| What if the quiz is wrong? | The quiz is generated from the article only and the parser validates **3 options and the answer index**; if they don't match, the quiz is dropped and the card still shows. |
| What did real users say? | Given the schedule I stopped at my own usage log (D6 skipped); instead, this table is the **eight things using it forced me to fix**. |

## 7. 60-second pre-flight check

- [ ] `streamlit run app.py` → **run it once in advance** (in case the network misbehaves)
- [ ] open `docs/presentation_en.pptx` → `F5` → walk through the 5 slides / keep `docs/presentation_en.pdf` as backup
- [ ] if the sidebar shows **학습 기록 지우기** (clear study log), press it so accuracy starts at 0 (with no log the button is hidden and accuracy is already 0)
- [ ] one timed rehearsal: **demo starts at 0:30, back to slides at 1:20**

## 8. What I deliberately did not do

| Item | Handling |
|---|---|
| D6 — five real users | **Skipped for the presentation schedule** (decided 2026-12-14); replaced by the eight "used it, fixed it" items |
| D7 | This kit: `presentation_en.pptx` / `.pdf` + this script (done) |