Editorial Rules
===============

The newsletter's voice: senior cloud engineer, signal over hype. If a senior
engineer wouldn't open the link, it shouldn't be in the digest.

Writing the blurbs
------------------
- **Never assert a link the sources do not make** (2026-12-20). The published
  2026-12-20 digest said of the NemesIIS item: "This is the same campaign
  behind the State Department shutdown above." The two Ars pieces say
  "amid active exploitation of a critical Windows flaw" and "the NemesIIS
  fallout is still very much in play" — suggestive, but neither states the
  connection. Caught by self-review *after* publishing and softened on the
  live post to "was reported amid the same wave of Windows exploitation".
  Grouping related stories is good editing; **asserting causation between them
  is reporting, and the feed has to support it.** When connecting two items in
  a hand-written blurb, either quote what the source says or hedge to what is
  observable (same week, same flaw, same wave).

High-signal content
-------------------
Always keep:
- GA / stable launches with concrete user impact (e.g., Aurora MySQL 8.4 GA).
- Deprecations and breaking changes (CDK / Terraform release notes, Kubernetes
  deprecations).
- Security incidents: real CVEs, active exploits, supply chain attacks,
  ransomware events.
- Deep technical postmortems and engineering deep dives (GitHub Issues
  performance, NetEase Games LLM cold starts).
- Performance / memory wins with quantified impact (e.g., DocumentDB Graviton4
  63% Sysbench improvement).
- IaC releases — Terraform, CDK, Pulumi.
- Infrastructure / observability deep dives.

Top picks (Interesting Reads, 2 items)
--------------------------------------
- Need host diversity (avoid 2 from same source).
- AVOID: AWS RA entries, AWS security bulletins, conference / event recaps,
  hype-y product announcements (even if they score well).
- AVOID: AWS DevOps Agent product blogs — they're a recurring offender
  (the model loves them; the reader does not). Cut every time, move to
  Infrastructure if the content is genuinely useful.
- **Prefer engineer-focused stories over security-blog picks** (user pref,
  2026-08-03). Real architecture / performance / release deep dives win;
  security news is fine but goes in Security & Alerts, not top picks, unless
  it's genuinely cross-industry (post-quantum crypto attack tier).
- **GitHub Blog engineering posts lead the section** (user pref, 2026-09-06).
  When a GitHub engineering post makes the cut, it goes first. They are
  consistently the strongest read of the week (CSS-in-JS migration, Issues
  performance work).
- **Always check GitHub Blog and the CNCF deep-dives by hand — the scorer will
  not surface them** (backtested 2026-11-22, six weeks). Both generated top picks
  were replaced in 3 of 6 weeks and one in the other 3 — 9 hand promotions
  out of 12 slots. Across 21 labelled picks, every item
  hand-promoted scored below every item rejected: rejected 39.1-53.8
  (mean 44.6), promoted 19.3-38.3 (mean 28.9), **81 of 81 pairs**. GitHub Blog
  appeared 5 times in 6 weeks, scored 23.5-30.5, and the scorer chose it
  **zero** times — its engineering posts score `heuristic = 6.0`, because a
  title like "Rebuilding star history" carries no CVE token, GA verb or
  performance keyword, while "Explore the Codex Security Plugin" earns 26.0
  for the word "security". Freshness (30% of combined) then compounds it:
  GitHub posts mid-week at 64-78 against a same-day vendor post at 100.
  **No filter blocks these items — they are eligible and simply outranked**,
  so the manual check is the whole defence.
- **Two picks from one source beats a bad lead** (2026-12-06). GitHub Blog
  returned 0 items for the second week running and the generated picks were a
  re:Invent announcement roundup (44.5) and a Real Python tutorial (41.2), so
  both CNCF deep-dives were promoted — knowingly breaking host diversity. The
  diversity rule exists to stop one vendor dominating the lead; it is not worth
  leading with a roundup or a tutorial to satisfy it. Say so explicitly when
  making this trade rather than quietly shipping two from one host.
- **When those feeds are empty, the rule has nothing to offer — pick on merit
  from what exists** (2026-11-29). GitHub Blog returned 0 items and CNCF only
  a KubeCon recap, while a Real Python **AI-news roundup** led at 43.9. A
  roundup is an aggregator's link list leading an aggregator: cut it on sight
  in top picks, the same as a release-note or event item, even when the
  alternative scores far lower (the replacement scored 19.3). Real Python's
  monthly/weekly news posts stay fine *inside* a section; they do not lead.
- **Do not try to fix this with a rule** (three approaches tested and rejected,
  2026-11-22). A **source-tier prior** fails: 3 of 12 generated picks were
  already tier-1 sources and two were rejected anyway, while two keepers came
  from AWS blogs a tier would demote. **Announcement-shape detection** scores
  11/21, worse than chance, cutting "Announcing AWS Lambda Web Functions" and
  "AWS Continuum ... now generally available" (both keepers) while passing 7
  of 9 rejects. **Quantified-outcome detection** scores 9/21 — only 2 of 12
  keepers carry a number and so do 2 of 9 rejects. No token separates the
  classes either; the strongest candidates are RSS footer boilerplate (`post`,
  `blog`, `appeared`) and stopwords. On `heuristic_score` alone the bands
  **overlap** (7 of 12 keepers sit at or above the lowest reject), so the clean
  81/81 split is mostly freshness, not a scorer that rewards the wrong content.
  With 21 labelled examples any rule fits noise — the same trap as the Real
  Python regex list. **Two items a week is cheaper to curate than to model.**
- **AVOID CNCF event promos** — `event_promo_filter` does not catch every
  shape. "Security Slam 2026 – Fall edition" scored into top picks on
  2026-09-27. Any 30-day virtual event / KCD / KubeCon promo is a cut.
- **Fix bad `"1."` / single-fragment summaries before publishing** — some
  CNCF and Kubernetes Blog posts arrive with a description that's just `"1."`
  or a nav-crumb because the article's opening is a numbered list. Seen on
  `ingress-NGINX retirement` (2026-07-12) and `Kubernetes Dashboard to
  Headlamp` (2026-07-19). Rewrite the blurb by hand before pasting.

Section routing rules
---------------------
Sections are ordered (see `sections.py`); items route to the first match by
keyword + host rules. Recurring misroute patterns to fix manually each week:

- **AWS DevOps Agent posts → Security**: "incident response" in the body
  matches Security's `security_required_terms`. Move to Infrastructure.
- **Kubernetes posts → Dev Tools or ML&AI**: any K8s release / blog content
  belongs in `Kubernetes/Containers`.
- **Istio / service mesh posts**: belong in Kubernetes/Containers.
- **OpenAI / DeepMind posts with AWS keywords → AWS&Cloud**: bypass the
  `ml_ai_policy_filter` (which only covers `ml_ai`). Manual cut/move.
- **Ars Technica policy stories with cloud keywords → Infrastructure /
  AWS&Cloud**: same bypass — manual cut.
- **Rebuild Kubernetes/Containers from the cut list on a release week**
  (2026-12-20). The generated section had one item while the v1.38 release
  post, the volume file-ownership beta and the Istio PQC update all sat in the
  `per_section_cap` cut list or were misrouted to AWS & Cloud. A Kubernetes
  minor release reliably produces three or four section-worthy posts across
  kubernetes.io and CNCF in the same week — check for them explicitly rather
  than accepting a one-item section. This does not contradict the "one item
  does not carry a section" rule in the Security notes: the test is whether
  the items exist, not whether the generator put them in the right place.
- **CNCF event promos**: caught by `event_promo_filter` — should not appear.
  If one slips through, add the term to the filter.

Section caps and overflow
- Per-section cap is in `constants.PER_SECTION_CAP` (8).
- If a practical / engineering post exceeds the cap, it overflows to Misc
  rather than getting dropped.
- **A flat cap over a mixed-source section silently drops the minority
  source.** Three weeks, three caps, same failure: `aws_ra_cap` buried
  launch-grade RA items behind a noisy service family (2026-10-18),
  `PER_SECTION_CAP` cut *every* Ars Technica incident from Security
  (2026-10-26), and it did so again on 2026-11-09 (7/8 bulletins, 11 Ars
  incidents excluded). **Query `debug_ranking.json` for exclusions before
  accepting any capped section**, not just the RA one — this check is still
  required every week.
- **`PER_SOURCE_SECTION_SHARE` (5) now bounds one source inside a cap**
  (2026-11-09, `constants.py` + `_apply_section_cap`). Items are still taken
  in score order; one is deferred only when its source already holds 5 of the
  8 slots AND another source is waiting. Unclaimed slots are backfilled, so a
  section genuinely dominated by one source is unchanged. **It is a floor,
  not a fix** — it prevents an 8/8 wipeout, it does not choose well.
- **The cap was never the root cause — the scorer was** (2026-11-09).
  Hand-curated keeps that week spanned 4.3-25.7 while the one real cut scored
  25.7, tied highest: score and editorial value were uncorrelated for that
  source. A diversity rule only picks the best of a mis-sorted list. The
  scoring fix is under "Security section" below. **Round-robin-by-source was
  backtested and rejected** — it admitted a 0.0-scoring Istio post and a
  re:Invent attendee guide. Do not revive it.

Cut on sight (recurring noise patterns)
----------------------------------------
These have appeared week after week. Cut them every time unless they have a
concrete benchmark or architectural decision:

- **Beginner Real Python tutorials** (note-taking, Git basics, OOP intro, "How
  to flatten a list", plt.scatter, etc.) — not senior-engineer-worthy. The
  Real Python *monthly news* roundup IS worth keeping when it appears.
- **RealPython "AI model vibe check" posts** (2026-09 pattern: "GPT-6 Astra
  Draws a Python Reading a Book", "Claude Fable 5.1 Draws a Python Reading a
  Book"). Fun but not senior-engineer content. Cut every time. Real Python's
  Python 3.15 preview series and monthly news roundups ARE keeps.
- **Real Python is now partly handled in code** (2026-10-11, commit `201d0a7`):
  `realpython_tutorial_penalty` (-22) down-ranks tutorial-shaped titles via
  `is_realpython_tutorial` in `scoring.py`. Keeper shapes (version previews,
  monthly roundups, PEP coverage) are allow-listed and unaffected.
  **The penalty lowers rank; it does not remove items.** A section under
  `PER_SECTION_CAP` (8) evicts nothing, so Real Python tutorials will still
  appear in thin sections and STILL need manual cuts. Do not raise the
  number to try to make them disappear — a score floor was evaluated and
  rejected because the keeper band (28.3-49.4) overlaps the tutorial band.
  **Top-pick protection is enforced separately** (2026-10-26): the top-pick
  loop calls `is_realpython_tutorial` directly. Until then it relied on an
  ad-hoc keyword list and a "Part 3" tutorial led the 2026-10-26 digest, so
  the old claim that the penalty alone guaranteed this was wrong.
- **FIXED 2026-12-13: Real Python needs an allow-listed keeper shape to take a
  top pick.** The classifier gate is not a wiring bug and never was — it ran
  every week and `is_realpython_tutorial` simply returned false. Its patterns
  `\bin python\b` / `\bwith python\b` / `\bfor python\b` need *Python* to
  follow a preposition, so "**Python** Timer Functions" (2026-12-06) and
  "**Python** pandas: Tricks & Features" (2026-12-13) both led the digest. Catch
  rate moved 5/10 → 9/11 between those weeks and **the two it missed were still
  the top scorers**, which is the whole argument against another regex.
  `DeterministicDigest.py` now requires `is_realpython_keeper()` for any
  realpython.com top pick.
- **The ban is keeper-aware, and the backtest is why.** An *unconditional* host
  ban — which this file proposed for three weeks — was wrong. Over 70 stored
  weeks Real Python took a top pick 14 times and **7 were keepers**: the Python
  3.14/3.15 preview series and the monthly news roundups. The unconditional
  version would have blocked 7 keepers to stop 7 tutorials, removing exactly the
  posts that should lead a thin Python week to save a two-minute manual cut. **Do not "simplify" this to a bare
  host check.** Verified 14/14 against those weeks.
- **The classifier leaks a different set of title shapes every week** — 3 of
  8 RP titles were caught on 2026-10-26, and the five that leaked were not
  the three shapes logged on 2026-10-18. Expect to cut RP by hand every week
  regardless of what the patterns say. **Do not keep adding regexes**: if the
  leaks recur, switch to a host-level rule (RP ineligible for top picks, hard
  per-section cap unless a keeper pattern matches), which survives shape
  drift. See `preferences-log.md` 2026-10-26.
- **Vendor case studies using Bedrock / SageMaker / Nova** (Reco, Halliburton,
  Oldcastle, Synthesia, Aigen, Workhuman, NarrateAI for SMGS, etc.). KEEP only
  if there's a concrete benchmark (DocumentDB Graviton4 63% wins, HotelTrader
  95% / 49%, Motorway 1-in-8 → 1-in-50, Outpost VFX 8x, etc.).
- **Strands Agents / Bedrock AgentCore vendor case studies** — a recurring
  bucket by mid-2026 (KTern SAP, Cohere Health clinical, Jefferies trading,
  Stripe compliance, TReNDS RCA, Rocket Close, LendingTree mortgage,
  monday.com AI Teammates, Thrad.ai, Smartsheet MCP, Loka Nova 2 voice,
  Wood Mackenzie APEX, Reactiv, Trane, NarrateAI, Datacor, etc.).
  Cut unless there's a concrete number (see above). Do keep AgentCore
  *platform* posts (harness GA, runtime instances, temporal policies, the
  new runtime, prompt optimization).
  **A business metric is not a benchmark**: "80% less config time", "60x
  faster insights", "21% productivity" are marketing outcomes, not
  engineering numbers. Cut those. Keep throughput / latency / cost wins
  measured against a baseline (MoE RL on EKS +40%, DocumentDB Graviton4 63%).
- **AWS Nova ML tutorials** (video semantic search, text-to-SQL, hyper-
  personalized viewer, Stream Vision Agents). Marketing tutorials — cut.
- **Partner Revenue Measurement / Partner Central RA entries**. Partner
  program noise.
- **Regional-only RA entries** (new Local Zones, Keyspaces in Malaysia /
  Thailand, Redshift Serverless in N more regions). Cut from Low Impact per
  the README rule on regional updates.
- **Holdover from prior week**: items that scored well last week often re-
  appear (release notes with stable URLs). Age them out — verify the user has
  not already seen them.

Borderline (judgment calls)
---------------------------
- **OpenAI / DeepMind product launches**: keep if there's a technical angle
  (e.g., voice AI WebRTC deep dive, GPT-5.5 launch). Cut if it's a partnership /
  PR / press release (Malta partnership, Education for Countries, NVIDIA-Codex).
- **AWS RA Aurora / DynamoDB Global Tables / S3 Vectors blog posts**: keep if
  there's a concrete architecture or trade-off discussed; cut if it's a getting-
  started walkthrough.
- **Kubernetes release notes**: bundle all v1.X items under
  `Kubernetes/Containers`; sometimes the major release post belongs in
  Interesting Reads if the headline feature is significant (e.g.,
  User Namespaces GA).

ML & AI section — the noise bucket
-----------------------------------
This section attracts the most noise. Cut aggressively:

- Politics / policy stories (energy regulation, lawsuits, government contracts).
- Sensational consumer stories (deepfakes, dead-pilot voice clones).
- Corporate gossip (OpenAI / Apple drama, Anthropic settlement details).
- PR / partnership announcements.
- Pricing / tier announcements.

Keep:
- Major model launches with technical detail (Gemma 4 Apache 2.0, GPT-5.5).
- Research findings relevant to engineers (LLMs believe false statements,
  cognitive surrender research).
- AI infrastructure deep dives (better placed in Infra or Kubernetes when
  possible, e.g., OpenAI voice AI WebRTC stack).
- Engineering-relevant agent / Codex updates with substance.

Security section — incident-driven only
---------------------------------------
- Items MUST have an incident marker (CVE, exploit, attack, malware, breach,
  patch). Operational how-tos default back to AWS & Cloud.
- **Incident headlines now earn the security bonus on their own**
  (2026-11-09, `SECURITY_INCIDENT_TERMS` + `SECURITY_SCALE_PATTERNS` +
  `security_scale=8`). The +26 bonus previously required a literal
  `cve-`/`security`/`0-day` token, which every bulletin title carries and a
  plain-English headline ("Hackers steal $6.3 billion from Binance") does
  not. The existing quantified-impact bonus was also nested inside that CVE
  gate and unreachable for non-CVE items, so "actively exploited" earned
  nothing on its own. Both are fixed. Effect: Binance 8.6 -> 25.4, UEFI
  bootkit 17.1 -> 35.3, DHS leak 6.4 -> 30.2, vs bulletins at 41-53.
  Incidents are now competitive, not guaranteed — **keep checking the
  excluded Ars items by hand.**
- **One item does not carry a section** (2026-12-13). Only the Istio PQC update
  appeared this week, so it went to Kubernetes/Containers rather than keeping a
  Post-Quantum Crypto heading alive. The 2026-12-06 five-item cluster was the
  exception that justified the section, not a new standing one — rebuild the
  section when the cluster reappears, do not carry it week to week.
- **Group a cross-industry story into its own section when it spans feeds**
  (2026-12-06). Five post-quantum-crypto items (Chrome distrusting HTTPS certs,
  two NSA advisories, the Anthropic encryption paper, the OpenAI/Anthropic joint
  statement) were scattered across AWS & Cloud and ML & AI, and
  `per_section_cap` cut one of them outright. A dedicated "Post-Quantum Crypto"
  section read far better than the same five items dispersed. Same logic as
  placing the eMudhra bulletin beside the eMudhra stories.
- **Fifth occurrence 2026-12-13 — and this entry was wrong, corrected
  2026-12-20.** It said `per_section_cap` cut "Critical Windows vulnerability
  is under mass exploitation by a hacker free-for-all" (Ars, 25.7). It did
  not: the item was *inside* the generated top 8, in last place. Two other
  security items were genuinely misrouted to AWS & Cloud (the passport-data
  breach at 25.7, `gh secure` at 25.6). It also said
  `PER_SOURCE_SECTION_SHARE` "did not prevent it" — also wrong, see the note
  below. The real problem was the score: 25.7 with `heuristic = 0.0`.
- **`PER_SOURCE_SECTION_SHARE` works; stop blaming it** (verified 2026-12-20
  by simulating `_apply_section_cap` over the 2026-10-26, 2026-11-09,
  2026-12-13 and 2026-12-20 Security sections). It caps bulletins at 5 in
  every one, and the held-back slots are never silently returned — the
  backfill only fires when no other source wants them, which never happened.
  Two entries in this file previously claimed it failed. **The cap is not the
  bug in any of these weeks; the scorer is**, exactly as on 2026-11-09. Read
  `_apply_section_cap` before writing that sentence again.
- **Sixth occurrence 2026-12-20 — and it was the same story as the fifth.**
  "One of the most critical Windows vulnerabilities ever keeps getting
  hammered" (Ars, 19.3) was last of 23 Security candidates — 19 AWS bulletins
  against 2 Ars items — one week after the same NemesIIS campaign appeared as
  "Critical Windows vulnerability is under mass exploitation". **Restored by
  hand both weeks.** The cause is the scorer, not the cap: both headlines
  scored `heuristic = 0.0` because they name a flaw's *exploitation state*
  rather than an actor. **Partly fixed 2026-12-20** by
  `SECURITY_EXPLOIT_STATE_PATTERNS` — see the note under "Security section"
  below for what it does and does not fix.
  When the same incident is cut twice running, say so in the log rather than
  recording a sixth independent occurrence — it is one unresolved problem.
- **Exploitation-state headlines now earn the security bonus** (2026-12-20,
  `SECURITY_EXPLOIT_STATE_PATTERNS` + `SECURITY_EXPLOIT_EXCLUDED_HOSTS`).
  `SECURITY_INCIDENT_TERMS` names the actor ("hackers", "malware", "stolen");
  it had no pattern for what is happening to a vulnerability, so "under mass
  exploitation", "actively exploited" and "emergency patches" scored 0.0.
  Scoped away from vendor hosts, because unscoped it also promoted OpenAI's
  "Patch the Planet" — the AI-security PR this file cuts on sight.
  **Know what this does not do.** Backtested over 71 weeks it fires on 11
  unique articles (17 diagnostic rows before de-duplicating re-runs), makes 4
  cut items scoreable that nothing else reaches,
  and changes the published section in **one** week (2026-10-26, which gains
  the PHP emergency-patch story and drops "Patch the Planet"). On 2026-12-13
  it lifts the Windows item from last place to first — an ordering win, not a
  rescue, since it was already in. On **2026-12-20 it is not enough**: 19.3 →
  37.5 against an 8th-place score of 43.9, because 19 CVE-carrying bulletins
  still outrank it. A follow-up headline with no actor, no scale and no CVE
  cannot clear a bulletin wall on a 26-point bonus. **The weekly manual check
  of excluded Ars items is still required.**
- **Lowering `PER_SOURCE_SECTION_SHARE` to 4 was tested and rejected**
  (2026-12-20). It is far more *active* than the exploit-state rule — 17 swaps
  across 71 weeks against 1 — but the swaps are bad: it admits OpenAI vendor
  PR ("Dynamic Weird Machine Programming", "Scaling a coordinated response",
  "Third-party cyber evaluations") while dropping real CVEs such as the MQTT5
  type confusion at 45.97. A share cut cannot tell a vendor essay from an
  incident; it only knows the source is not Security Bulletins. **Do not
  revive this without a quality filter on what fills the freed slots** — and
  note that activity is not improvement, which is the trap the raw swap count
  sets.
- **Never let AWS bulletins crowd out real-world incidents.** On 2026-10-26
  the generated section was 8/8 AWS bulletins and the cap excluded all 8 Ars
  Technica items, among them the eMudhra CA compromise, PHP2Shell active
  exploitation and 333 hijacked Tor exit nodes. Check the excluded Ars items
  every week and rebuild the section by hand when an industry-wide incident
  was cut. Where a bulletin and an outside story share a root cause, place
  them together — the AWS eMudhra bulletin next to the two eMudhra stories
  reads far better than either alone.
- AWS DevOps Agent operational posts: cut on sight (recurring misroute).
- Long-form security architecture guides (cyber resilience reference, DR
  approaches): move to Infrastructure.
- **MCP-server + prompt-injection CVE clusters** — by mid-2026 AWS is
  publishing 5-8 real CVEs per week around Strands Agents, AgentCore harness,
  and MCP servers (DocumentDB, Transform, Amazon MQ, etc.). Keep all of them
  during heavy weeks; the pattern itself is useful signal to the reader.
- **Vendor "AI security" PR** (OpenAI Daybreak, Patch the Planet, Microsoft
  AI security tools launches) — cut, or downgrade to a top pick only if it
  covers a real disclosed incident (e.g., OpenAI/Hugging Face model eval
  incident writeup).

AWS Recent Announcements
------------------------
- **FIXED 2026-11-22: the RA cap selected by date, not score.** For five weeks
  this file blamed "one noisy service family" crowding out launches at the same
  severity. That was wrong. `items.sort(key=published, reverse=True)` in
  `DeterministicDigest.py` did double duty — choosing what survived the cap
  *and* the render order — so the cap kept the N most **recent** items per
  severity and discarded everything older regardless of score. Aurora MySQL
  8.4.12 GA (39.7) was cut for an AWS Quick console refresh (27.9) published 22
  hours later; the same inversion ran on 2026-10-18 (Lambda Durable Execution
  Go SDK 41.8 cut for a FedRAMP scope note at 25.7), 2026-11-09, and 2026-11-15
  (EKS Auto Mode security groups for Pods, 39.6, the highest-scoring cut item,
  which the log misattributed to the severity classifier). Selection is now by
  score; display is re-sorted by date afterwards. Covered by
  `TestRecentAnnouncementCapSelectsOnScore`.
- **This did not fix tie-breaking.** 43 of 92 RA items on 2026-11-22 scored
  exactly 25.7. Within a tie block the order is still arbitrary, so the cap
  still cannot choose well among same-scoring items — it merely no longer
  evicts a high scorer for a low one. **Keep checking `aws_ra_cap` /
  `aws_ra_section` exclusions every week**, and rebuild by hand when a
  launch-grade item was capped.
- **Raising the cap is not the fix** (evaluated 2026-11-22). The cap exists to
  reduce fluff; a bigger cap admits more of the tie block, buying one keeper
  per piece of noise. At ~100 RA items in a heavy week a cap generous
  enough to stop burying launches would be most of the feed. Fix the ordering
  and the classifier instead.
- **Validate anything transcribed from diagnostics.** Rebuilding the RA
  section by hand on 2026-10-18 produced an invented URL, a truncated title
  and seven wrong dates. Cross-check every URL and date against
  `debug_ranking.json` before converting to HTML.
- **Severity classifier defects fixed 2026-11-22** (all three had standing
  mis-effects, found by reading the code rather than from the symptom):
  - `AWS_REGION_TERMS` carries the bare token **`MO`** (Missouri) and was
    substring-matched, so "auto **mo**de", "**mo**nitoring", "Dyna**mo**DB",
    "**mo**del", "**mo**dernization" and "**mo**ves" all read as regional
    announcements — 10 of that week's RA items forced to low on spelling
    alone. Now word-boundary matched via `_matches_region_term`. The same
    token gated `region_penalty`, which is 0 under `DETERMINISTIC_PROFILE`
    but **16 under `AI_PROFILE`**, so `--ai` runs were docking 16 points from
    33 of 265 items.
  - `"now supports"` / `"adds support"` sat in `AWS_WHATS_NEW_LOW_SIGNAL`, but
    that is AWS's house style for most launches, so "Lambda adds support for
    Python 3.15" and "EKS Auto Mode now supports security groups for Pods"
    were forced to low. The phrase now only counts as low-signal when nothing
    else in the title carries weight.
  - `"cloudformation"` matched the IaC rule before anything checked for a
    quota, so "increases the default stacks per account quota to 300,000"
    came out **high**. Quota bumps are now low, matched as `\bquotas?\b` so a
    capability ceiling ("S3 Vectors raises the filterable metadata limit to
    40 KB") stays medium.
  Backtest: 6-18% of RA items reclassified per week across six stored weeks,
  nearly all `low -> medium` for real launches. Mean score of published RA on
  2026-11-22 rose 30.0 -> 36.0 at the same item count. **Caveat:** the
  `strong_launch_terms` allow-list is a new keyword list and will drift — the
  same hazard as the Real Python patterns, narrower only because AWS titles
  are formulaic.
- Classify by severity (Critical / High / Medium / Low) rather than cutting.
- Limit pure-regional updates (new Local Zones, region expansions) — Low or cut.
- Limit quota updates — Low.
- Niche Contact Center / Connect updates — Low or cut.
- Instance family / size / class launches and console UX tweaks — Low.
