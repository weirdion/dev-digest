Dev Digest Agent Context
========================

This directory is the durable state for the Dev Digest weekly publishing workflow.
A fresh agent in a new session should be able to read these files and resume the
work without losing institutional knowledge.

Files in this directory
-----------------------
- `system.md` — codebase architecture, CLI surface, configuration knobs (stable).
- `editorial.md` — editorial priorities, section routing rules, recurring patterns.
- `publish.md` — weekly publishing workflow + Substack Playwright runbook.
- `preferences-log.md` — chronological log of heuristic / editorial changes and
  hard-won learnings. Append-only.

Current state (as of 2026-12-20)
--------------------------------
The system is stable and the weekly cadence is:

1. **Generate** — `uv run dev-digest run -d --no-ai --days 7 -wf`
2. **Curate** — Walk the user through the markdown in `out/<date>/` section by
   section. Apply the rules in `editorial.md` before suggesting cuts/moves.
3. **Convert** — `uv run dev-digest publish out/<date>/<file>.md` writes
   `<same-dir>/<file>.html` for Substack.
4. **Publish** — Drive Substack via Playwright MCP using the runbook in
   `publish.md`. STOP at "Send to everyone now" — user verifies and publishes
   manually.

Recently verified (so a fresh session does not re-discover):

- **Playwright profile path in `.mcp.json`** — uses an absolute path
  (`/Users/ankitpatterson/.playwright-profiles/substack`). Verified working
  2026-09-20 and 2026-09-27 (session persisted, no re-login). The stray
  in-repo `./\$HOME/` dir has been deleted; the `.gitignore` entries
  (`$HOME/`, `\$HOME/`) stay as belt-and-suspenders. `$HOME` in argv does NOT
  expand — Playwright treats it as a literal directory name. Username in the
  path is not sensitive — already public in git commits.
- **New-post URL shortcut** (2026-06-21): `browser_navigate` to
  `https://weirdion.substack.com/publish/post?type=newsletter` creates a fresh
  draft and redirects to `/publish/post/<id>`. Preferred over the Create →
  Article dropdown which sometimes fails to render the menu item. See
  `publish.md` Step 2.
- **Substack DOM churn** (2026-07-26) — three selector changes now live in
  `publish.md`:
  - Continue button: `[data-testid="publish-button"]` (text-match no longer
    reliable).
  - Tags input: `[role="dialog"] input[role="combobox"]` (placeholder attribute
    was removed).
  - Tag click: per-tag filter loop. The dropdown no longer renders all 69+
    existing options after typing one tag — it filters aggressively. The batch
    scan returns 0. New approach iterates tags, sets combobox value via the
    native `HTMLInputElement.value` setter (so React sees the change), polls
    `[role="option"]`, clicks, then clears. Full loop in `publish.md` Step 7.
  - Cover image: click the first thumbnail in social preview; still needs an
    explicit click even though Substack picks one automatically.
- **Do NOT press Escape after the tag batch** — it closes the entire Publish
  dialog. Click the dialog heading or a neutral DOM element to dismiss the
  dropdown without losing the publish dialog state.
- **The standardized tag set** lives in `src/dev_digest/utility/constants.py` as
  `SUBSTACK_TAGS` (34 tags). The same list goes on every post.
- **AWS security bulletins date extraction** (2026-06-07): the feed's `pubDate`
  is the same for every entry, so the real date is parsed from the description
  body. If extraction fails, the bulletin is dropped. See
  `FeedHandler._extract_bulletin_date` and `preferences-log.md` entry for
  details.
- **Bad summaries in top picks** — some feeds (CNCF, Kubernetes Blog) produce
  descriptions like `"1."` or single-word content when the article's opening
  is a numbered list. Seen on `ingress-NGINX retirement` and `Kubernetes
  Dashboard → Headlamp`. If a top-pick item lands with a nonsense one-line
  summary, hand-write a better blurb before publishing.
- **Anthropic feed** — Anthropic does NOT publish RSS/Atom for news, research,
  or engineering (verified 2026-06-21: all common paths 404, no
  `<link rel="alternate">`, sitemap has no feed URLs). Options if the user
  asks: skip, use an RSS bridge like RSSHub, or write a custom scraper.
- **Runbook stability** — the eight-run clean streak (2026-08 → 2026-09-27)
  ENDED on 2026-10-11 with two breakages: the section selector moved out of
  the editor into the Publish dialog as a native `<select>`, and the Playwright
  MCP arg shape changed from `ref` to `target`. Both are documented in
  `publish.md` (Step 7b, Phase 4 preamble). 2026-10-18 and 2026-10-26 both
  ran clean on all selectors including the new Step 7b — two runs, so the
  fixes hold, but still short of the old eight-run streak. Keep verifying the
  Publish dialog visually rather than trusting selector success.
- **Real Python tutorials are down-ranked in code** (2026-10-11, `201d0a7`) —
  `realpython_tutorial_penalty` in `scoring.py`. Lowers rank only; does not
  reduce item count. Manual trims still needed. See `editorial.md` for the
  rule and why a score floor was rejected. **The leaking title shapes change
  week to week** (3 of 8 caught on 2026-10-26; a different set leaked than on
  2026-10-18), so plan on manual RP cuts every week and do not add more
  regexes — see `editorial.md` for the host-level rule to switch to if it
  recurs.
- **Top picks now gate on `is_realpython_tutorial`** (2026-10-26) — the loop
  in `DeterministicDigest.py` previously used only an ad-hoc keyword list, and
  a "Part 3" Real Python tutorial led the 2026-10-26 digest. Covered by
  `test_tutorial_never_takes_a_top_pick_slot`.
- **The Security "cap failure" was misdiagnosed for two weeks — corrected
  2026-12-20.** `PER_SOURCE_SECTION_SHARE` works: simulated over the
  2026-10-26, 2026-11-09, 2026-12-13 and 2026-12-20 sections it caps bulletins
  at 5 every time and never silently returns the held slots. The cap was not
  burying the NemesIIS Windows story — **the scorer gave it `heuristic = 0.0`**
  because `SECURITY_INCIDENT_TERMS` names actors, not a flaw's exploitation
  state. Partly fixed by `SECURITY_EXPLOIT_STATE_PATTERNS` (71-week backtest:
  17 fires, changes the published section in 1 week, lifts 2026-12-13 from
  last to first, **not enough on 2026-12-20** against 19 bulletins). Same
  lesson as 2026-11-09 and 2026-11-22: **read the code path before naming a
  cause.** The weekly manual check of excluded Ars items is still required.
- **Caps drop the minority source in a mixed-source section** — `aws_ra_cap`
  on 2026-10-18, `PER_SECTION_CAP` on Security on 2026-10-26 and again on
  2026-11-09 (every Ars Technica incident cut in favour of AWS bulletins all
  three times). Always check `debug_ranking.json` exclusions before accepting
  a capped section — still required weekly.
- **Two mechanisms added 2026-11-09** after the cap failed a third time:
  `PER_SOURCE_SECTION_SHARE = 5` bounds one source inside a section cap
  (`_apply_section_cap`), and incident scoring
  (`SECURITY_INCIDENT_TERMS`, `SECURITY_SCALE_PATTERNS`, `security_scale=8`)
  lets a plain-English incident headline earn the security bonus without a
  literal CVE token. The cap was a symptom; the scorer was the cause — see
  `editorial.md` and the 2026-11-09 `preferences-log.md` entry. Round-robin-
  by-source was backtested and **rejected**; do not revive it.
- **Eighth consecutive clean runbook run** (2026-10-18 → 2026-12-20) on all
  selectors including Step 7b. This matches the old 2026-08 → 2026-09-27
  eight-run streak. Still verify the Publish dialog visually.
- **The RA cap selected by date, not score** — fixed 2026-11-22. A single
  `sort(key=published)` in `DeterministicDigest.py` chose both what survived
  the cap and the render order, so the cap kept the newest N per severity and
  dropped everything older regardless of score (Aurora MySQL 8.4.12 GA at 39.7
  cut for a 27.9 console refresh 22h newer). **Four weeks of log entries
  blamed the severity classifier and "service-family flooding" instead** —
  both wrong. Selection is now by score, display re-sorted by date.
  Lesson: read the code path before writing the pattern narrative.
- **`AWS_REGION_TERMS` contains the bare token `MO`** and was substring
  matched, so any title containing "mo" (mode, monitoring, DynamoDB, model,
  moves) was treated as a regional announcement — 10 RA items forced to low
  severity on 2026-11-22, and a 16-point `region_penalty` applied in `--ai`
  runs. Now word-boundary matched. **Check for other short tokens before
  adding to that list.**
- **Raising a cap is not how you reduce fluff** (2026-11-22) — 43 of 92 RA
  items scored identically (25.7), so extra slots buy one keeper per piece of
  noise. Fix ordering and classification instead.
- **Top-pick mis-ordering is real, measured, and deliberately NOT fixed in
  code** (backtested 2026-11-22 over six weeks). Every hand-promoted pick
  scored below every rejected one — 81 of 81 pairs — and GitHub Blog appeared
  5 times in 6 weeks without the scorer ever choosing it. But three candidate
  fixes were tested and all failed (source tier, announcement shape 11/21,
  quantified outcome 9/21), no token separates the classes, and on
  `heuristic_score` alone the bands overlap. 21 labelled examples cannot
  support a classifier. **The weekly manual check of GitHub Blog and the CNCF
  deep-dives is the fix** — see `editorial.md`. Do not re-propose a scoring
  change here without new evidence.
- **The tag loop's `clicked: N` over-reports; the chip list is the authority.**
  `combo.click()` fixed the closed-listbox failure (33/33 one pass on
  2026-12-06), but on 2026-12-13 the same clean-looking result hid 3 tags that
  never stuck. Verify every week. See `publish.md` Step 7.
- **Substack tag loop: re-open the listbox before every tag** (2026-11-29) —
  the listbox closes after the first few selections and renders 0 options, so
  no amount of waiting helps. `combo.click()` restores 72 options. The
  2026-11-22 "needs polling, the dropdown gets slower" note was **a wrong
  diagnosis**; last week's retry worked because it re-opened the dropdown as a
  side effect. **Verify against the chip list, never `dialog.innerText`** — a
  substring test matches "AI" inside "Scan for AI text" and silently passes.
  Retrying only genuinely-missing tags is safe; re-adding successful ones
  triggers the alert flood. See `publish.md` Step 7.
- **The Substack session can expire** (first time 2026-11-29, after 10 weeks).
  Every URL redirects to sign-in; the user must log in manually. See the
  Phase 4 preamble in `publish.md`.
- **The RA cap has now run clean three weeks straight** (2026-12-06 at
  re:Invent volume, 2026-12-13 at normal volume, 2026-12-20 at 79 unique RA)
  with no inversion in any severity band. **Tie-breaking is still untested** —
  scores spread out all three weeks, so the 2026-11-22 tie-block scenario has
  not recurred and is not disproved. Three clean weeks is evidence the
  score-selection fix holds, not evidence that ties are handled.
- **re:Invent 2026 was the week of 2026-12-06** — 157 items, 79 unique RA.
  **The RA cap fix passed its real test**: no inversion in any severity band at
  full volume. The feared tie-break pileup did not recur (scores spread out,
  unlike the 43-at-25.7 cluster of 2026-11-22), so tie-breaking is untested
  rather than proven safe. The cap caveat is closed; tie-breaking stays open.
- **FIXED 2026-12-13: Real Python needs a keeper shape to take a top pick.**
  The gate was never miswired — `is_realpython_tutorial` returned false because
  its patterns need *Python* to follow a preposition, and the leaking titles
  lead with it. Catch rate went 5/10 → 9/11 between 2026-12-06 and 2026-12-13
  and **both weeks the misses were the top scorers**. `is_realpython_keeper()`
  now gates the host. **The ban is deliberately keeper-aware, not
  unconditional**: backtested over 70 weeks, RP took 14 top picks and 7 were
  version previews / news roundups, so a bare host check would have blocked
  as many keepers as tutorials. Do not simplify it. See `editorial.md`.
- **The Real Python keeper gate was confirmed live on 2026-12-20.** "pytest
  Tutorial: Effective Python Testing" scored 41.2 (h=16.0), the week's highest
  RP item and the same title shape that led the digest on 2026-12-06 and
  2026-12-13, and it did not take a top pick. The backtest predicted this and
  it held on unseen data — one week, but the right one.
- **`heuristic == 0.0` is NOT a Real Python separator — closed 2026-12-13.**
  The 2026-11-29 reading (4 of 7) was coincidence. On 2026-12-13 the split falls
  at h=2.0 and the two highest-scoring RP items carry h=16.0, the opposite of
  the hypothesis. Do not backtest this.
- **Screenshots are now confined to the repo / `.playwright-mcp/`**
  (2026-10-18) — `browser_take_screenshot` rejects absolute paths outside
  those roots, so the 2026-10-11 repo-root leak can no longer happen that
  way. Write to `.playwright-mcp/` (gitignored) and still check
  `git status --short` before finishing.
- **Paste verification** — after `Meta+v`, counting
  `h2`/`h3`/`li` inside `[data-testid="editor"]` confirms the paste landed
  before opening the publish dialog. Cheaper than a snapshot and catches a
  silently-failed clipboard write. See `publish.md` Step 5.
- **Tag chips now render fully** (2026-09-20, 2026-09-27) — all 34 chips
  appear after the batch loop, not just the first two. The old "only 2 chips
  visible" symptom appears to be gone. **The "trust `clicked: N`, never retry"
  rule that used to sit here was deleted on 2026-12-20** — it had been
  contradicted by the 2026-11-29 and 2026-12-13 findings for three weeks while
  still being stated as current in both this file and `publish.md` Step 9.
  Verify against the chip list; retry only genuinely missing tags.

When starting a new conversation
--------------------------------
- If the user says "new run" or "new week", jump to `publish.md` Step 1.
- If the user asks about routing or a specific recurring pattern, check
  `editorial.md` first, then `preferences-log.md` for chronology.
- If the user reports unexpected behavior on Substack, check the "Known
  symptoms" section of `publish.md` before assuming a regression.

When making changes
-------------------
- Heuristic / scoring code changes go in `src/dev_digest/utility/` and
  `src/dev_digest/handler/DeterministicDigest.py`. Always document the change
  in `preferences-log.md` with date and intent.
- Editorial rule changes go in `editorial.md`. Cross-link to a
  `preferences-log.md` entry that explains the why.
- New Substack quirks go in `publish.md` under "Known symptoms" + a
  `preferences-log.md` entry.
