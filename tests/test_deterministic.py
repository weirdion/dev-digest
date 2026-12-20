from datetime import datetime, timezone, timedelta
from pathlib import Path

import json
import re

import pytest

from dev_digest.handler.DeterministicDigest import DeterministicDigest
from dev_digest.model import DigestCandidate, FeedEntry
from dev_digest.utility.scoring import (
    _matches_region_term,
    classify_recent_announcement,
    get_profile,
    infer_category,
    score_candidate,
)


def _mk_run_dir(tmp_path: Path, stamp: str = "2025-01-01_00-00-00") -> Path:
    p = tmp_path / stamp
    p.mkdir(parents=True, exist_ok=True)
    return p


def test_heuristic_score_signals():
    profile = get_profile("deterministic")
    pos_candidate = DigestCandidate(
        title="Generally available: performance improvements in Rust allocator",
        link="",
        canonical_url="",
        source="Cloudflare",
        summary="allocator performance",
        published=None,
    )
    neg_candidate = DigestCandidate(
        title="Webinar: unlocking next-generation cloud",
        link="",
        canonical_url="",
        source="Some Blog",
        summary="",
        published=None,
    )
    pos, _, _ = score_candidate(pos_candidate, profile)
    neg, _, _ = score_candidate(neg_candidate, profile)
    assert pos > neg
    assert pos > 20


def test_infer_category_mapping():
    assert infer_category("CVE-2024-1234 discovered", "") == "Security & Alerts"
    assert infer_category("Terraform v1.9 released", "") == "Infrastructure & Tooling"
    assert infer_category("Kubernetes tips", "") == "Kubernetes/Containers"
    assert infer_category("Python typing improvements", "") == "Dev Tools & Languages"
    assert infer_category("New CLI tool", "") == "Infrastructure & Tooling"
    assert infer_category("ML perf", "") == "ML & AI"
    assert infer_category("AWS feature", "") == "AWS & Cloud"


def test_classify_recent_announcement():
    critical = DigestCandidate(
        title="Security update fixes CVE-2025-0001",
        link="",
        canonical_url="",
        source="Recent Announcements",
        summary="",
        published=None,
    )
    high = DigestCandidate(
        title="Now generally available: AWS Widget",
        link="",
        canonical_url="",
        source="Recent Announcements",
        summary="",
        published=None,
    )
    medium = DigestCandidate(
        title="AWS Widget preview adds integration",
        link="",
        canonical_url="",
        source="Recent Announcements",
        summary="",
        published=None,
    )
    low = DigestCandidate(
        title="AWS Widget now available in us-east-1",
        link="",
        canonical_url="",
        source="Recent Announcements",
        summary="",
        published=None,
    )
    assert classify_recent_announcement(critical) == "critical"
    assert classify_recent_announcement(high) == "medium"
    assert classify_recent_announcement(medium) == "medium"
    assert classify_recent_announcement(low) == "low"


def test_short_summary_truncates():
    det = DeterministicDigest()
    long = " ".join(["w"] * 60)
    ss = det._short_summary(long, 30)
    assert len(ss.split()) == 30


def test_low_signal_recent_announcements_filtered(tmp_path):
    det = DeterministicDigest()
    run_dir = _mk_run_dir(tmp_path)
    items = [
        FeedEntry(
            title="Now available in us-east-1: service quotas update",
            link="https://aws.amazon.com/about-aws/whats-new/2025/xx",
            published=datetime(2025, 1, 1, tzinfo=timezone.utc),
            source="Recent Announcements",
            summary="",
        ),
        FeedEntry(
            title="Cloudflare postmortem of incident",
            link="https://blog.cloudflare.com/postmortem-xyz",
            published=datetime(2025, 1, 1, tzinfo=timezone.utc),
            source="Cloudflare Blog",
            summary="Postmortem details",
        ),
    ]
    md, diag = det.generate(items, run_dir)

    assert "## AWS Recent Announcements" in md
    assert "### Low Impact" in md
    assert "service quotas update" in md

    aws_cloud_section = next((section for section in md.split("## ") if section.startswith("AWS & Cloud")), "")
    assert "service quotas update" not in aws_cloud_section

    ra_diags = [d for d in diag if d.title.startswith("Now available in us-east-1")]
    assert any(d.reason == "aws_ra_section" and d.aws_severity == "low" for d in ra_diags if not d.included)
    assert any(d.included and d.section == "AWS Recent Announcements" and d.aws_severity == "low" for d in ra_diags)


def test_per_section_cap_and_diagnostics(tmp_path):
    # Disable top picks to test only per-section capping behavior
    det = DeterministicDigest(per_section_cap=3, top_picks=0)
    run_dir = _mk_run_dir(tmp_path)
    base_time = datetime(2025, 1, 1, tzinfo=timezone.utc)
    # Use distinct tokens to avoid near-duplicate merging; ensures per-section cap applies
    tokens = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf"]
    items = [
        FeedEntry(
            title=f"Security bulletin {tok}",
            link=f"https://example.com/sec/{i}",
            published=base_time,
            source="Security Blog",
            summary="CVE-2025-0000",
        )
        for i, tok in enumerate(tokens)
    ]
    md, diag = det.generate(items, run_dir)
    # One item is featured as a top pick (even when top_picks=0),
    # so the section retains cap-1 included items.
    included_titles = [d.title for d in diag if d.included and d.section == "Security & Alerts"]
    assert len(included_titles) == 2
    # The rest should have per_section_cap reason
    reasons = [d.reason for d in diag if not d.included]
    assert "per_section_cap" in reasons


def test_ra_microcap_within_aws(tmp_path):
    det = DeterministicDigest(per_section_cap=10)
    run_dir = _mk_run_dir(tmp_path)
    now = datetime(2025, 1, 1, tzinfo=timezone.utc)
    # Mix of AWS RA and non-RA
    items = [
        FeedEntry(
            title="Big AWS blog post",
            link="https://aws.amazon.com/blogs/architecture/abc",
            published=now,
            source="AWS Architecture Blog",
            summary="deep",
        ),
    ]
    # 5 RA items
    for i in range(5):
        items.append(
            FeedEntry(
                title=f"Now available in eu-west-1 {i}",
                link=f"https://aws.amazon.com/about-aws/whats-new/{i}",
                published=now,
                source="Recent Announcements",
                summary="",
            )
        )
    md, diag = det.generate(items, run_dir)
    # In AWS & Cloud, at most 2 RA items remain due to micro-cap
    aws_included = [d for d in diag if d.included and d.section == "AWS & Cloud"]
    ra_included = [d for d in aws_included if (d.source or "").strip().lower() == "recent announcements"]
    assert len(ra_included) <= 2


def test_top_picks_selection_and_removal_from_sections(tmp_path):
    det = DeterministicDigest(top_picks=2)
    run_dir = _mk_run_dir(tmp_path)
    now = datetime(2025, 1, 1, tzinfo=timezone.utc)
    items = [
        FeedEntry(
            title="Cloudflare: deep postmortem",
            link="https://blog.cloudflare.com/postmortem-xyz",
            published=now,
            source="Cloudflare Blog",
            summary="postmortem",
        ),
        FeedEntry(
            title="Kubernetes v1.34 released",
            link="https://kubernetes.io/blog/1-34",
            published=now,
            source="Kubernetes Blog",
            summary="release notes",
        ),
        FeedEntry(
            title="Terraform v1.9 released",
            link="https://www.hashicorp.com/blog/terraform-v1-9",
            published=now,
            source="HashiCorp Blog",
            summary="release notes",
        ),
    ]
    md, diag = det.generate(items, run_dir)
    # Top picks section should exist
    assert "## Interesting Reads" in md
    # Kubernetes release should be excluded from top picks (release-like)
    assert not any(d.featured_top_pick and "Kubernetes" in d.title for d in diag)
    # Terraform release is IaC and allowed as a top pick
    assert any(d.featured_top_pick and "Terraform" in d.title for d in diag)
    # Featured items should not appear again in their sections
    feat_titles = {d.title for d in diag if d.featured_top_pick}
    repeated = [d for d in diag if d.included and not d.featured_top_pick and d.title in feat_titles]
    assert not repeated


def test_markdown_item_format(tmp_path):
    det = DeterministicDigest()
    run_dir = _mk_run_dir(tmp_path)
    now = datetime(2025, 1, 1, tzinfo=timezone.utc)
    items = [
        FeedEntry(
            title="GitHub CLI improvements",
            link="https://github.blog/cli-improvements",
            published=now,
            source="GitHub Engineering",
            summary="CLI",
        )
    ]
    md, _ = det.generate(items, run_dir)
    # Expect bold title and Read: URL pattern on a line
    line = next((l for l in md.splitlines() if l.startswith("- ")), "")
    assert "**GitHub CLI improvements" in line
    assert re.search(r"Read: https://", line)


def test_aws_recent_announcements_section(tmp_path):
    det = DeterministicDigest()
    run_dir = _mk_run_dir(tmp_path)
    now = datetime(2025, 1, 1, tzinfo=timezone.utc)
    items = [
        FeedEntry(
            title="Core blog story",
            link="https://example.com/post",
            published=now,
            source="AWS Architecture Blog",
            summary="Deep dive",
        ),
        FeedEntry(
            title="Security patch resolves vulnerability",
            link="https://aws.amazon.com/about-aws/whats-new/security-patch",
            published=now,
            source="Recent Announcements",
            summary="Security update",
        ),
        FeedEntry(
            title="AWS Widget now available in us-east-1",
            link="https://aws.amazon.com/about-aws/whats-new/us-east-1-widget",
            published=now,
            source="Recent Announcements",
            summary="",
        ),
    ]

    md, diag = det.generate(items, run_dir)
    assert "## AWS Recent Announcements" in md
    assert "### High Impact" in md or "### Critical Impact" in md
    assert "Security patch resolves vulnerability" in md
    assert "### Low Impact" in md
    assert "AWS Widget now available in us-east-1" in md

    sections = {section.split("\n", 1)[0]: section for section in md.split("## ") if section}
    assert "AWS Widget now available in us-east-1" not in sections.get("AWS & Cloud", "")
    assert "Security patch resolves vulnerability" not in sections.get("Security & Alerts", "")

    # Collect diagnostics for the low-severity announcement
    low_diag = [d for d in diag if d.title.startswith("AWS Widget")]
    assert any(d.reason == "aws_ra_section" and d.aws_severity == "low" for d in low_diag if not d.included)
    assert any(d.section == "AWS Recent Announcements" and d.included and d.aws_severity == "low" for d in low_diag)


def test_combined_score_prefers_recent_items(tmp_path):
    det = DeterministicDigest()
    run_dir = _mk_run_dir(tmp_path)
    run_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
    items = [
        FeedEntry(
            title="GA release for Widget",
            link="https://example.com/widget",
            published=run_date,
            source="AWS Architecture Blog",
            summary="GA release",
        ),
        FeedEntry(
            title="GA release for Gizmo",
            link="https://example.com/gizmo-old",
            published=run_date - timedelta(days=7),
            source="AWS Architecture Blog",
            summary="GA release",
        ),
    ]
    _, diag = det.generate(items, run_dir)
    included = {d.title: d for d in diag if d.included}
    assert included["GA release for Widget"].combined_score > included["GA release for Gizmo"].combined_score
    assert included["GA release for Widget"].model_score >= included["GA release for Gizmo"].model_score


def test_realpython_quiz_filtered(tmp_path):
    det = DeterministicDigest()
    run_dir = _mk_run_dir(tmp_path)
    now = datetime(2025, 1, 1, tzinfo=timezone.utc)
    items = [
        FeedEntry(
            title="Quiz: Python packaging essentials",
            link="https://realpython.com/quizzes/python-packaging/",
            published=now,
            source="Real Python",
            summary="Test your knowledge of packaging",
        ),
        FeedEntry(
            title="Python 3.14.0rc3 is go!",
            link="https://pythoninsider.blogspot.com/2025/09/python-3140rc3-is-go.html",
            published=now,
            source="Python Insider",
            summary="Release candidate details",
        ),
    ]
    md, diag = det.generate(items, run_dir)
    assert "Quiz: Python packaging essentials" not in md
    reasons = [d.reason for d in diag if d.title.startswith("Quiz:")]
    assert "path_filter" in reasons
    assert "Python 3.14.0rc3" in md


def test_infrastructure_release_handling(tmp_path):
    det = DeterministicDigest()
    run_dir = _mk_run_dir(tmp_path)
    now = datetime(2025, 1, 1, tzinfo=timezone.utc)
    items = [
        FeedEntry(
            title="Terraform release notes",
            link="https://github.com/hashicorp/terraform/releases/tag/v1.13.3",
            published=now,
            source="Release notes from terraform",
            summary="",
        ),
        FeedEntry(
            title="Terraform beta release",
            link="https://github.com/hashicorp/terraform/releases/tag/v1.14.0-beta1",
            published=now,
            source="Release notes from terraform",
            summary="",
        ),
        FeedEntry(
            title="AWS CDK release notes",
            link="https://github.com/aws/aws-cdk/releases/tag/v2.215.0",
            published=now,
            source="Release notes from aws-cdk",
            summary="",
        ),
    ]
    md, diag = det.generate(items, run_dir)
    assert "Terraform v1.13.3 (Release notes)" in md
    assert "AWS CDK v2.215.0 (Release notes)" in md
    assert "v1.14.0-beta1" not in md
    reasons = [d.reason for d in diag if "v1.14.0-beta1" in d.title]
    assert "release_prerelease" in reasons


class TestRealPythonTutorialPenalty:
    """Real Python down-ranking (2026-10-11).

    The keeper shapes score in the same band as the tutorials, so title shape is
    the only separable signal. These tests pin the precedence and host scoping.
    """

    def test_tutorial_shapes_are_penalized(self):
        from dev_digest.utility.scoring import is_realpython_tutorial

        for title in (
            "What Can I Do With Python?",
            "How to Flatten a List of Lists in Python",
            "Namespaces in Python",
            "Python for Loops: The Pythonic Way",
            "Modern Web Automation With Python and Selenium",
            "Functional Programming in Python: When and How to Use It",
            "Cursor vs Copilot: Which AI Editor Is Better for Python?",
            "Claude Fable 5.1 Draws a Python Reading a Book",
            "Python's deque: Implement Efficient Queues and Stacks",
        ):
            assert is_realpython_tutorial(title, "realpython.com"), title

    def test_keeper_shapes_survive(self):
        """Version previews, monthly roundups and PEP coverage must not be hit."""
        from dev_digest.utility.scoring import is_realpython_tutorial

        for title in (
            "Python 3.15 Preview: frozendict",
            "Python 3.15 Preview: Lazy Imports",
            "Python 3.14: Cool New Features for You to Try",
            "MCP Gets Its Biggest Rewrite and Other Python News for August 2026",
            "pandas 3.0 Lands Breaking Changes and Other Python News for February 2026",
            "Python's JIT Faces Some Challenges and Other News for July 2026",
            "Tool-Agnostic Python Lock Files With PEP 751 and pylock.toml",
        ):
            assert not is_realpython_tutorial(title, "realpython.com"), title

    def test_other_hosts_are_never_matched(self):
        """"in python" is far too broad to apply outside realpython.com."""
        from dev_digest.utility.scoring import is_realpython_tutorial

        assert not is_realpython_tutorial("How to scale Kubernetes in Python", "github.blog")
        assert not is_realpython_tutorial("Namespaces in Python", "blog.python.org")

    def test_penalty_lowers_score_but_keeper_is_unchanged(self):
        from dev_digest.model import DigestCandidate
        from dev_digest.utility.scoring import DETERMINISTIC_PROFILE, compute_heuristic_score

        def score(title):
            return compute_heuristic_score(
                DigestCandidate(
                    title=title,
                    link=f"https://realpython.com/{title[:10]}/",
                    canonical_url=f"https://realpython.com/{title[:10]}",
                    summary="",
                    source="Real Python",
                    published=None,
                ),
                DETERMINISTIC_PROFILE.heuristic,
            )

        tutorial = "Namespaces in Python"
        keeper = "Python 3.15 Preview: frozendict"
        # The keeper must outrank the tutorial once the penalty applies.
        assert score(keeper) > score(tutorial)

    def test_tutorial_never_takes_a_top_pick_slot(self, tmp_path):
        """The penalty only lowers rank, so a thin week can still float a
        tutorial to the top of the featured pool (seen 2026-10-26: "Python REST
        APIs With Flask, Connexion, and SQLAlchemy - Part 3" led the digest).
        The top-pick loop's keyword list misses shapes the classifier catches,
        so it gates on the classifier as well.
        """
        det = DeterministicDigest(top_picks=2)
        run_dir = _mk_run_dir(tmp_path)
        now = datetime(2025, 1, 1, tzinfo=timezone.utc)
        items = [
            FeedEntry(
                title="Namespaces in Python",
                link="https://realpython.com/python-namespaces/",
                published=now,
                source="Real Python",
                summary="A tutorial on namespaces.",
            ),
            FeedEntry(
                title="Cloudflare: deep postmortem",
                link="https://blog.cloudflare.com/postmortem-xyz",
                published=now,
                source="Cloudflare Blog",
                summary="postmortem",
            ),
        ]
        _md, diag = det.generate(items, run_dir)
        assert not any(d.featured_top_pick and d.source == "Real Python" for d in diag)

    def test_classifier_miss_still_blocked_by_host_backstop(self, tmp_path):
        """A tutorial the classifier MISSES must still not lead (2026-12-13).

        "Python pandas: Tricks & Features You May Not Know" leads with the word
        Python, so the tutorial patterns (which need "in/with/for python") do
        not fire -- is_realpython_tutorial returns False and the gate above
        passes it through. It took the second top-pick slot that week, the same
        failure as "Python Timer Functions" the week before. The host backstop
        is what blocks it, so this test must fail if the backstop is removed.
        """
        from dev_digest.utility.scoring import is_realpython_tutorial

        title = "Python pandas: Tricks & Features You May Not Know"
        # Guard the premise: if the classifier ever learns this shape, this
        # test stops exercising the backstop and should be revisited.
        assert not is_realpython_tutorial(title, "realpython.com")

        det = DeterministicDigest(top_picks=2)
        run_dir = _mk_run_dir(tmp_path)
        now = datetime(2025, 1, 1, tzinfo=timezone.utc)
        items = [
            FeedEntry(
                title=title,
                link="https://realpython.com/python-pandas-tricks/",
                published=now,
                source="Real Python",
                summary="Lesser-known pandas tricks.",
            ),
            FeedEntry(
                title="Cloudflare: deep postmortem",
                link="https://blog.cloudflare.com/postmortem-xyz",
                published=now,
                source="Cloudflare Blog",
                summary="postmortem",
            ),
        ]
        _md, diag = det.generate(items, run_dir)
        assert not any(d.featured_top_pick and d.source == "Real Python" for d in diag)

    def test_keeper_shapes_may_still_lead(self, tmp_path):
        """The backstop must not block the allow-listed keepers.

        Backtest over 70 stored weeks: Real Python took a top pick in 14, and 7
        were version previews or news roundups ("Python 3.15 Preview: Lazy
        Imports", "pandas 3.0 Lands Breaking Changes and Other Python News for
        February"). An unconditional host ban would have blocked more keepers
        than tutorials, which is why the ban is keeper-aware.
        """
        det = DeterministicDigest(top_picks=2)
        run_dir = _mk_run_dir(tmp_path)
        now = datetime(2025, 1, 1, tzinfo=timezone.utc)
        items = [
            FeedEntry(
                title="Python 3.15 Preview: Lazy Imports",
                link="https://realpython.com/python315-lazy-imports/",
                published=now,
                source="Real Python",
                summary="What lazy imports change.",
            ),
        ]
        _md, diag = det.generate(items, run_dir)
        assert any(d.featured_top_pick and d.source == "Real Python" for d in diag)


class TestPerSourceSectionShare:
    """One verbose source must not take a whole capped section (2026-11-09).

    AWS Security Bulletins score 40-53 on boilerplate while plain-English
    incident headlines score 4-26, so a score-ordered slice rendered Security
    as 8/8 bulletins on 2026-10-26 and 7/8 on 2026-11-09, cutting every
    real-world incident in both runs.
    """

    def _bulletins_and_incidents(self, n_bulletins: int, n_incidents: int):
        now = datetime(2025, 1, 1, tzinfo=timezone.utc)
        items = []
        subjects = ["Redshift JDBC", "Babelfish", "GluonTS archive", "Iceberg SQL",
                    "APT package manager", "Firecracker memory", "the EKS policy agent",
                    "Amplify maplibre", "Athena query processing", "SAM CLI", "MQTT adapter"]
        targets = ["a crypto exchange", "UEFI firmware", "Tor exit nodes",
                   "an editor extension", "Android TV boxes", "federal personnel records"]
        for i in range(n_bulletins):
            items.append(
                FeedEntry(
                    title=f"CVE-2025-{1000 + i} - Privilege escalation in {subjects[i]}",
                    link=f"https://aws.amazon.com/security/security-bulletins/rss/{i}-aws/",
                    published=now,
                    source="Security Bulletins",
                    summary="Bulletin ID: AWS. Content Type: Important. CVE patch available.",
                )
            )
        for i in range(n_incidents):
            items.append(
                FeedEntry(
                    title=f"Hackers exploited a zero-day to breach {targets[i]}",
                    link=f"https://arstechnica.com/security/2025/01/breach-{i}/",
                    published=now,
                    source="Security - Ars Technica",
                    summary="An active exploit campaign against production systems.",
                )
            )
        return items

    def _security(self, diag):
        return [d for d in diag if d.included and d.section == "Security & Alerts"]

    def test_one_source_cannot_fill_a_capped_section(self, tmp_path):
        det = DeterministicDigest(per_section_cap=8, per_source_section_share=5)
        items = self._bulletins_and_incidents(n_bulletins=11, n_incidents=6)
        _md, diag = det.generate(items, _mk_run_dir(tmp_path))
        sec = self._security(diag)
        bulletins = [d for d in sec if d.source == "Security Bulletins"]
        incidents = [d for d in sec if d.source == "Security - Ars Technica"]
        assert len(bulletins) <= 5, f"bulletins took {len(bulletins)} slots"
        assert incidents, "every real-world incident was evicted"

    def test_dominant_source_still_fills_when_alone(self, tmp_path):
        """The share limit must not shorten a section that has only one source."""
        det = DeterministicDigest(per_section_cap=8, per_source_section_share=5)
        items = self._bulletins_and_incidents(n_bulletins=11, n_incidents=0)
        _md, diag = det.generate(items, _mk_run_dir(tmp_path))
        assert len(self._security(diag)) == 8


class TestSecurityIncidentScoring:
    """Real-world incidents must score comparably to vendor bulletins.

    Every AWS bulletin title carries a "CVE-" token and so always earned the
    security bonus, while a plain-English incident headline earned nothing:
    on 2026-11-09 the $6.3bn Binance heist scored 8.6 and a UEFI bootkit
    defeating fully-patched Windows scored 17.1, against bulletins at 40-53.
    """

    def _score(self, title, summary=""):
        from dev_digest.model import DigestCandidate
        from dev_digest.utility.scoring import DETERMINISTIC_PROFILE, compute_heuristic_score

        return compute_heuristic_score(
            DigestCandidate(
                title=title,
                link="https://arstechnica.com/security/2026/11/x/",
                canonical_url="https://arstechnica.com/security/2026/11/x",
                summary=summary,
                source="Security - Ars Technica",
                published=None,
            ),
            DETERMINISTIC_PROFILE.heuristic,
        )

    def _bulletin(self, title):
        from dev_digest.model import DigestCandidate
        from dev_digest.utility.scoring import DETERMINISTIC_PROFILE, compute_heuristic_score

        return compute_heuristic_score(
            DigestCandidate(
                title=title,
                link="https://aws.amazon.com/security/security-bulletins/rss/1-aws/",
                canonical_url="https://aws.amazon.com/security/security-bulletins/rss/1-aws",
                summary="Bulletin ID: AWS. Content Type: Important.",
                source="Security Bulletins",
                published=None,
            ),
            DETERMINISTIC_PROFILE.heuristic,
        )

    def test_incident_headline_without_cve_scores(self):
        """The headline shapes that scored near-zero before the 2026-11-09 fix."""
        for title in (
            "Hackers steal $6.3 billion from Binance in record crypto heist",
            "UEFI bootkit infected fully patched Windows machines",
            "Google dismantles botnet secretly running on 1.3 million Android TV boxes",
            "Massive leak exposes 41,000 DHS workers and undercover ICE agents",
            "Anthropic VS code extension on Cursor backdoored for nearly 12 hours",
        ):
            assert self._score(title) > 0, title

    def test_incident_is_competitive_with_routine_bulletin(self):
        incident = self._score("Hackers steal $6.3 billion from Binance in record crypto heist")
        bulletin = self._bulletin("CVE-2026-121652 - Stored cross-site scripting (XSS) in AWS Amplify")
        # A record-breaking theft need not outrank every bulletin, but it must
        # not be an order of magnitude below one routine XSS advisory.
        assert incident >= bulletin * 0.5, f"incident={incident} bulletin={bulletin}"

    def test_scale_bonus_requires_an_incident(self):
        """A number alone must not buy the bonus -- plenty of marketing copy has one."""
        plain = self._score("Our platform now serves 1.3 million customers")
        assert plain == 0, plain

    def test_exploitation_state_earns_the_bonus(self):
        """Headlines that name a flaw's exploitation state, not an actor.

        SECURITY_INCIDENT_TERMS covers "hackers"/"malware"/"stolen" but not
        what is happening to a vulnerability, so these scored exactly 0.0 and
        were cut from Security two weeks running (2026-12-13, 2026-12-20)
        while AWS bulletins at 40+ filled the section.
        """
        for title in (
            "Critical Windows vulnerability is under mass exploitation by a hacker free-for-all",
            "One of the most critical Windows vulnerabilities ever keeps getting hammered",
            "PHP warns it plans to release 2 emergency patches imminently",
            "Four groups caught using the same Chrome and Windows exploit kit",
        ):
            assert self._score(title) > 0, title

    def test_vendor_security_marketing_does_not_earn_it(self):
        """The exploit-state patterns are scoped away from vendor hosts.

        Unscoped, they matched OpenAI's "Patch the Planet" and "Scaling a
        coordinated response to critical vulnerabilities" -- the vendor
        AI-security PR that editorial.md says to cut on sight.
        """
        from dev_digest.model import DigestCandidate
        from dev_digest.utility.scoring import DETERMINISTIC_PROFILE, compute_heuristic_score

        for title in (
            "Patch the Planet: global response coordination as agents uncover flaws",
            "Scaling a coordinated response to critical vulnerabilities",
        ):
            score = compute_heuristic_score(
                DigestCandidate(
                    title=title,
                    link="https://openai.com/index/x",
                    canonical_url="https://openai.com/index/x",
                    summary="",
                    source="OpenAI News",
                    published=None,
                ),
                DETERMINISTIC_PROFILE.heuristic,
            )
            assert score == 0, f"{title} scored {score}"

    def test_vendor_exclusion_matches_the_host_not_the_whole_url(self):
        """The exclusion must not fire on a vendor name in a path or query.

        A substring test over the URL would silently drop an Ars story whose
        slug mentions a vendor, and a look-alike host like notopenai.com.
        This is the same defect class as the AWS_REGION_TERMS "MO" substring
        bug fixed on 2026-11-22; found by self-review on 2026-12-20.
        """
        from dev_digest.utility.scoring import has_security_exploit_state

        title = "Critical Windows vulnerability is under mass exploitation"
        # Still a real incident -- must keep scoring.
        assert has_security_exploit_state(
            title, "https://arstechnica.com/security/2026/12/openai.com-breach/"
        )
        assert has_security_exploit_state(title, "https://notopenai.com/blog/x")
        assert has_security_exploit_state(title, "https://evil.com/?ref=openai.com")
        # Genuine vendor hosts, including a www. prefix, stay excluded.
        assert not has_security_exploit_state(title, "https://openai.com/index/x")
        assert not has_security_exploit_state(title, "https://www.openai.com/index/x")

    def test_exploit_state_needs_the_phrase_not_the_word(self):
        """"exploitation"/"vulnerability" alone must not fire -- too much copy."""
        for title in (
            "Reduce the exploitation of your cloud spend with Savings Plans",
            "Understanding vulnerability management in modern CI pipelines",
        ):
            assert self._score(title) == 0, title


class TestRegionTermWordBoundary:
    """Region tokens must match as words, not substrings (2026-11-22).

    `AWS_REGION_TERMS` carries the bare token "MO" (Missouri). A substring
    test found it inside ordinary words, so "auto mode", "monitoring",
    "DynamoDB", "model", "modernization" and "moves" all read as regional
    announcements. On 2026-11-22 that forced 10 of the week's RA items to low
    severity on their spelling alone. It also gated `region_penalty`, which is
    0 under DETERMINISTIC_PROFILE but 16 under AI_PROFILE, so `--ai` runs
    docked 16 points from 33 of that week's 265 items.
    """

    @pytest.mark.parametrize("title", [
        "Amazon EKS Auto Mode now supports security groups for Pods",
        "Amazon CloudWatch EKS Container Insights now offers built-in monitoring",
        "Amazon DynamoDB vector search now supports new inline filter operators",
        "AWS Transform announces UI component modernization for Windows web apps",
        "Build more capable automations through chat with Flows",
        "Amazon CloudFront simplifies domain moves and onboarding",
        "Amazon SageMaker JumpStart now offers a model leaderboard",
    ])
    def test_ordinary_words_are_not_regions(self, title):
        assert not _matches_region_term(title.lower()), title

    @pytest.mark.parametrize("title", [
        "Now available in us-east-1 and eu-west-2",
        "Amazon Keyspaces is now available in the Asia Pacific (Tokyo) Region",
        "Expansion to the Ohio Region",
        "Amazon Connect launches in Kansas City",
        "Service now available in Missouri",
    ])
    def test_real_regions_still_match(self, title):
        assert _matches_region_term(title.lower()), title


class TestRecentAnnouncementSeverity:
    """Severity fixes for the misclassifications logged 2026-10-18 .. 2026-11-22."""

    def _sev(self, title: str, summary: str = "") -> str:
        return classify_recent_announcement(
            DigestCandidate(
                title=title,
                link="https://aws.amazon.com/about-aws/whats-new/2026/11/x/",
                published=datetime(2026, 11, 20, tzinfo=timezone.utc),
                source="Recent Announcements",
                summary=summary,
                canonical_url="https://aws.amazon.com/about-aws/whats-new/2026/11/x/",
            )
        )

    def test_runtime_support_is_not_low(self):
        """"adds support" is AWS house style for launches, not a low-signal marker."""
        assert self._sev("AWS Lambda adds support for Python 3.15") != "low"
        assert self._sev("AWS Lambda adds support for Node.js 26") != "low"

    def test_security_capability_is_not_low(self):
        """The highest-scoring RA item cut on 2026-11-15 (39.6) was marked low."""
        assert self._sev("Amazon EKS Auto Mode now supports security groups for Pods") == "high"

    def test_quota_bump_is_not_high(self):
        """"cloudformation" matched the IaC rule before anything saw "quota"."""
        assert self._sev(
            "AWS CloudFormation increases the default stacks per account quota to 300,000"
        ) == "low"

    def test_capability_ceiling_is_not_a_quota_bump(self):
        """Raising what a feature can do is a launch; raising an account limit is not."""
        assert self._sev(
            "Amazon S3 Vectors raises the filterable metadata limit to 40 KB per vector"
        ) == "medium"

    def test_local_zone_is_low(self):
        """AWS_REGION_TERMS misses "Local Zone", so GA_TERMS promoted it to medium."""
        assert self._sev(
            "Announcing the general availability of a new AWS Local Zone in Bogota, Colombia"
        ) == "low"

    @pytest.mark.parametrize("title", [
        "AWS Quick now supports Japanese, German, Vietnamese, and Chinese",
        "AWS Quick now supports plugins to bundle agents, skills, connectors and flows",
        "Amazon RDS for Db2 now supports new Canadian time zones",
        "Amazon RDS for Oracle now supports Primary Endpoint",
        "Amazon Cognito extends multi-Region replication to additional AWS Regions",
    ])
    def test_feature_increments_stay_low(self, title):
        """The launch-phrase carve-out must not promote ordinary increments."""
        assert self._sev(title) == "low"

    @pytest.mark.parametrize("title,expected", [
        ("Amazon Aurora MySQL 8.4.12 is now generally available", "medium"),
        ("Introducing Amazon EC2 T9g instances based on Graviton5", "low"),
        ("AWS Network Firewall introduces automated Internet firewall in public preview", "high"),
        ("CVE-2026-132607 - GCM authentication tag length downgrade", "critical"),
    ])
    def test_unchanged_classifications(self, title, expected):
        assert self._sev(title) == expected


class TestRecentAnnouncementCapSelectsOnScore:
    """The RA cap must keep the best items, not merely the newest (2026-11-22).

    `items.sort(key=published, reverse=True)` did double duty: it chose what
    survived the cap AND the render order. So the cap kept the N most recent
    items per severity and dropped everything older regardless of score --
    Aurora MySQL 8.4.12 GA (39.7) was cut for an AWS Quick console refresh
    (27.9) published 22 hours later. Four consecutive weeks showed the same
    inversion and the log blamed the severity classifier instead.
    """

    def _ra_items(self):
        base = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
        # Older but high-value, vs newer but trivial. Same severity band.
        keepers = [
            "Amazon Aurora MySQL 8.4.12 is now generally available",
            "Amazon Aurora DSQL now delivers up to 50% higher write throughput",
        ]
        # Must exceed ra_section_caps["medium"] (6) so the cap actually bites;
        # all of these classify medium, like the keepers.
        filler = [
            "Amazon Connect Customer expands how teams track service level agreements",
            "AWS Pricing Calculator now estimates workload costs through a new API",
            "Amazon EventBridge Scheduler adds 589 new API actions",
            "Announcing Test Insights for AWS Device Farm",
            "Amazon Connect launches Resolutions for high-volume operational work",
            "AWS Transform combines migration assessment and planning in one experience",
            "Amazon Textract Core announces a new skill for AI agents",
            "Amazon CloudFront adds IP based routing to SaaS Manager",
        ]
        items = []
        for i, t in enumerate(keepers):
            items.append(FeedEntry(
                title=t,
                link=f"https://aws.amazon.com/about-aws/whats-new/2026/11/keep-{i}/",
                published=base - timedelta(days=2),
                source="Recent Announcements",
                summary="Generally available with a measured performance improvement.",
            ))
        for i, t in enumerate(filler):
            items.append(FeedEntry(
                title=t,
                link=f"https://aws.amazon.com/about-aws/whats-new/2026/11/filler-{i}/",
                published=base + timedelta(hours=i),
                source="Recent Announcements",
                summary="Now available in the console.",
            ))
        return items

    def test_high_value_older_item_survives_the_cap(self, tmp_path):
        det = DeterministicDigest()
        _md, diag = det.generate(self._ra_items(), _mk_run_dir(tmp_path))
        included = {d.title for d in diag if d.included}
        assert "Amazon Aurora MySQL 8.4.12 is now generally available" in included, \
            "the week's GA launch was evicted by newer, lower-scoring items"

    def test_render_order_stays_reverse_chronological(self, tmp_path):
        """Selection moved to score; display must still read newest-first.

        Order holds within a severity heading, not across them -- each `###`
        block restarts at its own newest item.
        """
        det = DeterministicDigest()
        md, _diag = det.generate(self._ra_items(), _mk_run_dir(tmp_path))
        blocks = re.findall(
            r"^### .*?Impact\n((?:- \d{4}-\d{2}-\d{2} —.*\n)+)", md, re.M
        )
        assert blocks, "no RA severity blocks rendered"
        for block in blocks:
            dates = re.findall(r"^- (\d{4}-\d{2}-\d{2}) —", block, re.M)
            assert dates == sorted(dates, reverse=True), dates
