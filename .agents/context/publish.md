Weekly Publishing Workflow
==========================

The end-to-end pipeline from raw feeds to a Substack draft ready for the user to
publish.

Phase 1 — Generate
------------------
```
uv run dev-digest run -d --no-ai --days 7 -wf
```
Writes `out/<YYYY-MM-DD>/dev_digest_newsletter_<YYYY_MM_DD>.md` + diagnostics.

Phase 2 — Curate
----------------
Walk the user through the markdown file section by section. Apply the rules in
`editorial.md` before suggesting any cuts or section moves. The output should
be:

- 2 strong top picks (Interesting Reads) with host diversity.
- RA classified by severity, regional / partner noise removed.
- Security: incident-driven only.
- Each thematic section trimmed to high-signal items.
- ML & AI: aggressively cut policy / consumer / PR noise.
- Misc: a place for high-signal items that overflow other sections.

When the user approves, edit the markdown directly. Do not write the curation
to a new file — overwrite the generated markdown in place.

**This is a hard stop, not a formality** (missed on 2026-10-26). Do not run
Phase 3 until the user has seen and approved the curation. Present: the two
top picks with the reason for any replacement, every section rebuilt by hand
and why, and the notable cuts. A clean run that reaches Substack without the
user having seen the editorial calls has skipped a gate, even though it stops
correctly at "Send to everyone now" — that rule guards the *send*, not the
*curation*.

Phase 3 — Convert
-----------------
```
uv run dev-digest publish out/<YYYY-MM-DD>/dev_digest_newsletter_<YYYY_MM_DD>.md
```
Writes `<same-dir>/<same-name>.html`. The converter:
- Maps `## Section` → `<h2>`, `### Subsection` → `<h3>`.
- Bold item bullets become `<li><a href="URL"><strong>Title</strong></a> — date: desc.</li>` (the trailing "Read: URL" is dropped).
- RA date bullets become `<li>date — <a href="URL">Title</a></li>`.
- Footer markdown links become `<a>` tags; the heart emoji is preserved.

Phase 4 — Publish to Substack (Playwright)
------------------------------------------
The full sequence below. Pre-condition: `.mcp.json` configures the Playwright
MCP server with `--user-data-dir /Users/ankitpatterson/.playwright-profiles/substack`
(absolute path — `$HOME` in argv does NOT expand, see README) so the Substack
session persists. If you're not logged in, the user must do it once manually in
the browser the MCP server launches.

**The session CAN expire** (first seen 2026-11-29, after a 10-week unbroken
streak from 2026-09-20). Symptom: both `/publish/home` and the new-post URL
redirect to `substack.com/sign-in?...&for_pub=weirdion` with "This page is
private". That is not a selector regression and nothing in the runbook
recovers it. **Stop and ask the user to sign in** in the browser window the
MCP server already has open, then re-run Step 2 — the draft id will be new.
Never touch the credentials or the login flow.

**ALWAYS stop before clicking "Send to everyone now"**. The user verifies and
publishes manually.

**Tool argument shape** (2026-10-11): `browser_click` / `browser_type` take
`target`, NOT `ref`. Passing `ref` fails with
`Invalid input: expected string, received undefined -> at target`. The
`X → selector` notation below means `target: "<selector>"`. If the call errors
on arguments, re-check the live schema with
`ToolSearch("select:mcp__playwright__browser_type,mcp__playwright__browser_click")`
rather than guessing — the MCP build's schema is the source of truth, not this
file.

### Step 1 — Navigate to dashboard
```
browser_navigate → https://weirdion.substack.com/publish/home
```

### Step 2 — Create new article

**Preferred (more reliable):** navigate directly to the new-post URL. Substack
creates a fresh draft and redirects to `/publish/post/<id>`:
```
browser_navigate → https://weirdion.substack.com/publish/post?type=newsletter
```

**Fallback:** click through the Create dropdown. Note: the dropdown sometimes
fails to render the "Article" menu item after `Create` is clicked (seen
2026-06-21). Use the direct URL above if this happens.
```
browser_click → text=Create
browser_click → text=Article
```

### Step 3 — Set section (DEFERRED to Step 7b)

**Do not set the section here.** As of 2026-10-11 clicking "Choose a section"
in the editor opens the **File Settings sidebar**, not a section dropdown — the
old sequence below no longer works:
```
# BROKEN 2026-10-11, kept for recognition only:
#   browser_click → text=Choose a section      <- opens File Settings sidebar
#   browser_click → text=Developer Newsletter  <- never found
```
If you land in that sidebar, close it by clicking its `Done` button, then
carry on. The section is set in the Publish dialog instead — see Step 7b.

### Step 4 — Fill title and subtitle
```
browser_type → [data-testid="post-title"]
  text: "Dev Digest — Week of YYYY-MM-DD"

browser_type → [placeholder="Add a subtitle…"]
  text: "Aggregated tech stuff that happened this week without the marketing noise."
```

### Step 5 — Paste HTML body
Read the HTML file from disk, inline it into the JS template literal, and
write it to the clipboard as `text/html`:

```
browser_evaluate →
  const html = `<paste contents of the HTML file>`;
  const blob = new Blob([html], { type: 'text/html' });
  return navigator.clipboard.write([new ClipboardItem({ 'text/html': blob })]);

browser_click → [data-testid="editor"]
browser_press_key → Meta+v
browser_wait_for → time: 3
```

Verify the paste landed before moving on — cheaper than a snapshot and it
catches a silently-failed clipboard write:
```
browser_evaluate →
  () => {
    const e = document.querySelector('[data-testid="editor"]');
    return { h2: e.querySelectorAll('h2').length,
             h3: e.querySelectorAll('h3').length,
             li: e.querySelectorAll('li').length };
  }
```
Compare against the source HTML (`grep -c '<h2' file.html`, etc.).

Substack's ProseMirror editor parses `<h2>`, `<h3>`, `<ul>`, `<li>`,
`<strong>`, `<a href>` correctly. Plain-text markdown paste does NOT work.
Escape `&` to `&amp;` in section headings to avoid sniff edge cases (the
converter already produces raw `&` and it has worked, but be defensive).

### Step 6 — Open publish dialog

The Continue button no longer responds to a plain text-match click; use the
`data-testid`:
```
browser_click → [data-testid="publish-button"]
browser_wait_for → time: 2
```
This opens the "Publish" modal with Audience / Comments / Section / Tags /
Social preview / Delivery.

### Step 7 — Add tags
The standardized list is `SUBSTACK_TAGS` in
`src/dev_digest/utility/constants.py` (34 tags, applied to every post).

The tags input lost its `placeholder="Select or create tags"` attribute; the
current selector is `[role="dialog"] input[role="combobox"]`.

Type the first tag and submit:
```
browser_click → [role="dialog"] input[role="combobox"]
browser_type  → [role="dialog"] input[role="combobox"]
  text: "AWS"
  submit: true
```

**Add the remaining 33 by per-tag filter** (seen 2026-07-26 — the dropdown
now filters aggressively on input; the old approach of typing once and then
scanning `[role="option"]` for all 69+ existing tags returns 0 matches).

```
browser_evaluate →
  async () => {
    const combo = document.querySelector('[role="dialog"] input[role="combobox"]');
    const targets = ['DevOps', 'Kubernetes', 'Security', 'Python', 'IaC',
      'Containers', 'News', 'ML', 'MLOps', 'Agentic AI', 'AI', 'Bedrock', 'CDK',
      'CI/CD', 'CLI', 'Claude', 'Cloud Engineering', 'Data Engineering',
      'Data Pipeline', 'developers', 'Disaster Recovery', 'ETL', 'GenAI',
      'Gemini', 'Github', 'GPT', 'Infrastructure As Code', 'SageMaker',
      'Serverless', 'Software Engineering', 'software development', 'technology',
      'Terraform'];
    const clicked = [], missing = [];
    const sleep = ms => new Promise(r => setTimeout(r, ms));
    const setValue = (el, val) => {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
      setter.call(el, val);
      el.dispatchEvent(new Event('input', { bubbles: true }));
    };
    for (const t of targets) {
      combo.focus();
      setValue(combo, t);
      await sleep(120);
      const opt = [...document.querySelectorAll('[role="option"]')]
        .find(o => o.textContent.trim() === t);
      if (opt) { opt.click(); clicked.push(t); await sleep(50); }
      else { missing.push(t); }
      setValue(combo, '');
      await sleep(50);
    }
    return { clicked: clicked.length, missing };
  }
```

`setValue` uses the native descriptor setter so React sees the change; a plain
`input.value = ''` gets ignored.

**Re-open the listbox before every tag** (2026-11-29). This is the fix; the
2026-11-22 "poll instead of a fixed wait" note below it was **a wrong
diagnosis** and is kept only so it is not re-derived.

The listbox **closes after the first few selections** and then renders **0
options**, so every later lookup fails no matter how long it waits. On
2026-11-29 the documented loop set **4 of 33**, and adding the poll changed
nothing. Probing the closed state showed `optionCount: 0`; a single
`combo.click()` restored **72 options**, and typing then filtered to the exact
tag in ~1s. Add the click (and clear the value *before* it, not only after):

```
      setValue(combo, '');
      combo.focus();
      combo.click();                 // re-open the listbox — REQUIRED
      await sleep(150);
      setValue(combo, t);
      let opt = null;
      for (let i = 0; i < 25; i++) { // poll; harmless, not the fix
        await sleep(100);
        opt = [...document.querySelectorAll('[role="option"]')]
          .find(o => o.textContent.trim() === t);
        if (opt) break;
      }
```

**Confirmed on 2026-12-06**: 33/33 in a single pass, no retry, on a 150-item
re:Invent week. Last week the same list took three passes. The click is the fix
**for the closed-listbox failure** — it is not a guarantee the loop succeeded.

**Corrected 2026-12-13: the click did not make `clicked: N` trustworthy.** That
week the loop again returned `clicked: 33, missing: []` and the chip list showed
**31 set, 3 missing** (`MLOps`, `Cloud Engineering`, `Data Engineering`).
Retrying only those three with longer waits (400ms after the click, 150ms poll)
reached 34/34 with no alert. So: the click fixes the listbox, the chip-list read
is still the only authority, and **a one-pass run is normal but must still be
verified**. Two distinct weeks have now seen the counter over-report.

**Superseded (2026-11-22, wrong):** "the dropdown gets slower as it goes" —
latency was never the cause. That week's retry succeeded because retrying
re-opened the dropdown as a side effect, not because it waited longer.

**Verify against the chip list, never `dialog.innerText`.** A substring test
over the whole dialog is **not a verification** — it silently passes. On
2026-11-29 `innerText.includes(tag)` matched "AI" inside "Scan for AI text"
and "ML" elsewhere, so a retry loop reported all 30 tags `(present)` and
skipped every one. A length-growth check (`after.length > before.length`)
failed the same way for short tags that are substrings of longer ones already
added (`AI` in `Agentic AI`, `CDK`, `IaC`) — 7 false failures. Read the chip
lines bounded by the two labels and compare exactly:

```
browser_evaluate →
  () => {
    const all = [ ...the 34 tags... ];
    const d = document.querySelector('[role="dialog"]');
    const lab = [...d.querySelectorAll('*')].find(e =>
      e.children.length === 0 && e.textContent.trim() === 'Add tags');
    let r = lab;
    for (let i = 0; i < 6 && r; i++) r = r.parentElement;
    const lines = (r ? r.innerText : '').split('\n').map(s => s.trim());
    const s = lines.indexOf('Add tags'), e = lines.indexOf('Social preview');
    const chips = s >= 0 && e > s ? lines.slice(s + 1, e) : [];
    return { setCount: chips.length,
             missing: all.filter(t => !chips.includes(t)),
             extra: chips.filter(t => !all.includes(t)) };
  }
```
Expect `{ setCount: 34, missing: [], extra: [] }`.

**Do NOT trust the loop's own `clicked: N`.** On 2026-11-29 it counted a
`Python` click that never registered, and counted `Bedrock` as added when it
had not stuck. On 2026-12-13 it reported `33, missing: []` when 3 had not
stuck. The chip-list read above is the only reliable source — run it every
week, including after an apparently clean pass.

**Never re-run the batch over tags that already succeeded** — that is what
triggers Substack's "Tag already set" alert flood, which jams the dialog state
and takes many `browser_handle_dialog` calls to drain. **Retrying only the
genuinely missing tags is safe and is the correct recovery** (2026-11-22: 18
retried, all 18 set; 2026-11-29: 29 retried in one pass, then `News` and
`Bedrock` individually → 34/34, no alert either week).

If the user wants to verify the chips, they can refresh the page and reopen
the Publish dialog — all 34 chips will render correctly from server state.

### Step 7b — Set section (moved here 2026-10-11)

The Publish dialog has a "This post belongs in…" field. It is a **native
`<select>`**, not a listbox — clicking the option text does nothing and fails
silently, leaving the post in no section. Set it via the native value setter,
the same React trick used for the tags combobox:

```
browser_evaluate →
  () => {
    const d = document.querySelector('[role="dialog"]');
    const sel = d.querySelector('select');
    const match = [...sel.options]
      .find(o => o.textContent.trim() === 'Developer Newsletter');
    if (!match) return { error: 'option missing',
                         opts: [...sel.options].map(o => o.textContent.trim()) };
    const setter = Object.getOwnPropertyDescriptor(
      HTMLSelectElement.prototype, 'value').set;
    setter.call(sel, match.value);
    sel.dispatchEvent(new Event('change', { bubbles: true }));
    return { set: match.value, label: match.textContent.trim() };
  }
```

Expect `{ set: "265611", label: "Developer Newsletter" }`. The section id has
been stable, but match on the label rather than hardcoding the id.

**Verify this one visually.** The dialog's radio-input state does not reflect
the select, so the only reliable confirmation that the section took is a
screenshot showing "Developer Newsletter" instead of "Choose a section...".
A run that skips this check can publish to the wrong section.

**Do not test for the section with a text match on the dialog** (2026-10-26):
`/Choose a section/.test(dialog.innerText)` returns true even on a correctly
set section, because it matches the collapsed `<select>`'s unselected
placeholder `<option value="-1">Choose a section...</option>`. That looks
exactly like the silent-failure symptom and will send you chasing a
non-existent bug. Check `sel.selectedIndex` and
`sel.options[sel.selectedIndex].textContent` instead, and if you do walk the
text, skip nodes whose `parentElement.closest('select')` is non-null.

### Step 8 — Set social preview cover image

**DO NOT press Escape** to close the tag dropdown — it closes the entire
Publish dialog and you'll have to click Continue again. Instead, click the
dialog heading (a neutral element) to dismiss the dropdown, then click the
Social preview button:

```
browser_evaluate →
  document.querySelector('[role="dialog"] h2')?.click();
  const dlg = document.querySelector('[role="dialog"]');
  const btns = [...dlg.querySelectorAll('button')];
  const social = btns.find(b =>
    b.textContent.includes('Dev Digest') &&
    b.textContent.includes('substack.com'));
  if (social) social.click();
```

A sub-dialog "Edit social preview" opens. Two image thumbnails appear at the
bottom; the first is the newsletter cover (developer at laptop). Click it:

```
browser_evaluate →
  const imgs = document.querySelectorAll('dialog img, [role="dialog"] img');
  const btn = imgs[0].closest('[role="button"],button,a');
  (btn || imgs[0]).click();
```

**The `src` tail is URL-encoded and truncates before the asset id** — slicing
the last 60 chars of `src.split('/').pop()` returns the same prefix for both
thumbnails and tells you nothing. Decode and match the id instead:
`decodeURIComponent(im.src).match(/public\/images\/([0-9a-f-]{8,})/i)`.
Observed stable across 2026-11-29 and 2026-12-06: cover `969f6fef`, avatar
`16a36796` — match on position-then-verify-by-id, do not hardcode.

Before clicking, list the images with their `naturalWidth/Height` and `src`
tail. Both thumbnails are 40x40 and only the `src` asset id distinguishes
them. After clicking, re-list: the selected cover appears as a 460x241
preview **sharing its asset id** with the clicked thumbnail, and the avatar
keeps its own id. That comparison is the reliable confirmation (verified
2026-10-11 and 2026-10-18).

Then save:
```
browser_click → text="Save"
```
(Use exact match. The button labeled "Saved" — the autosave status indicator —
will match a non-exact selector.)

### Step 9 — STOP

**Read audience and comments from the radio inputs, not from label text**
(2026-12-06). A check written against guessed strings ("Who can read this?")
returned `null` for both fields — the real headings are "Who can see your full
post" and "Who can comment". It failed visibly rather than passing falsely, but
it is the same habit as the 2026-11-29 substring bug: asserting against text
never observed. Read the state instead:

```
browser_evaluate →
  () => {
    const d = document.querySelector('[role="dialog"]');
    const radios = [...d.querySelectorAll('input[type="radio"]')];
    return radios.filter(r => r.checked)
                 .map(r => ({ name: r.name, value: r.value }));
  }
```
Expect `[{name:'audience',value:'everyone'}, {name:'commentLevel',value:'everyone'}]`.

Take a screenshot to confirm everything is set:
- ✅ Section: reads "Developer Newsletter", NOT "Choose a section..."
      (the one field that fails silently — see Step 7b)
- ✅ Audience: `audience=everyone` (radio state, per above)
- ✅ Comments: `commentLevel=everyone` (radio state, per above)
- ✅ Tags: **run the chip-list read in Step 7 and expect
      `{setCount: 34, missing: [], extra: []}`.** Do not accept the loop's own
      `clicked: N` in its place — it has over-reported on 2026-11-29,
      2026-12-13 and looked identical on a genuinely clean 2026-12-20 run.
      Retry only the genuinely missing tags, never the ones that succeeded.
- ✅ Social preview shows correct title + subtitle + cover image
- ✅ "Send to everyone now" button is present and enabled

Hand off to the user. Do NOT click "Send to everyone now".

**Clean up screenshots before ending the session.** As of 2026-10-18 the MCP
build restricts screenshot output to the repo and `.playwright-mcp/` — an
absolute path elsewhere fails with `File access denied ... outside allowed
roots`. Pass an explicit `.playwright-mcp/<name>.png` (that directory IS
gitignored). On 2026-10-11 a bare `filename` landed in the **repo root**,
which the gitignore does NOT cover, so still `rm -f` what you wrote and
confirm with `git status --short` before finishing — this is a public repo.

Known symptoms and how to interpret them
----------------------------------------
- **Only 2 tag chips visible after batch-click** — expected. Tags are saved
  server-side. Refresh + reopen Publish dialog to verify chip rendering.
- **Tag loop sets only the first few tags** (4 of 33 on 2026-11-29) — the
  listbox closed and is rendering 0 options. Not latency. Re-open it with
  `combo.click()` before each tag; see Step 7.
- **Every page redirects to `substack.com/sign-in`** — the persistent profile's
  session expired. Ask the user to sign in; see the Phase 4 preamble.
- **"Tag already set" alert appears** — you retried a tag that the previous
  batch already added. Stop, do not click any more options, dismiss the alert
  with `browser_handle_dialog`, and trust the original batch's result.
- **Continue button can't be found after Escape** — Escape closed the Publish
  dialog. Re-click Continue.
- **Tags dropdown won't open by clicking the combobox alone** — type one tag
  first (`AWS` + Enter). This both adds the tag and forces the listbox open
  with all 69+ options for the subsequent batch click.
- **Cover image not auto-selected** — Substack picks one of the two
  thumbnails on first publish; you have to explicitly click the first
  thumbnail to set the developer-at-laptop cover for the newsletter brand.
  The thumbnails are both 40x40, and the SECOND one is the author avatar —
  do not pick it. Confirm by asset id: the large 460x241 preview image shares
  its id with whichever thumbnail is selected (e.g. both `...l5Zs!...`), so
  compare the `src` fragments rather than trusting position alone.
- **Section silently not set** — the Publish dialog's "This post belongs in…"
  is a native `<select>`; clicking the option text does nothing. See Step 7b.
  Symptom: the field still reads "Choose a section..." in the screenshot.
