from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict
from urllib.parse import urlparse

from dev_digest.model import DigestCandidate
from dev_digest.utility.sections import resolve_section
from dev_digest.utility.constants import (
    AWS_REGION_TERMS,
    AWS_WHATS_NEW_LOW_SIGNAL,
    CLICKBAIT_TERMS,
    IAC_HIGH_SIGNAL_TERMS,
    LANGUAGE_FEATURE_TERMS,
    PERFORMANCE_TERMS,
    PRACTICAL_TERMS,
    PERFORMANCE_WIN_PATTERNS,
    SECURITY_IMPACT_PATTERNS,
    SECURITY_EXPLOIT_EXCLUDED_HOSTS,
    SECURITY_EXPLOIT_STATE_PATTERNS,
    SECURITY_INCIDENT_TERMS,
    SECURITY_SCALE_PATTERNS,
    PARTNER_PROGRAM_TERMS,
    AI_POLICY_TERMS,
    AI_POLICY_HOSTS,
    AI_FINANCE_TERMS,
    REALPYTHON_KEEP_PATTERNS,
    REALPYTHON_TUTORIAL_PATTERNS,
)

GA_TERMS = ("generally available", "general availability", "ga ", "ga:", "stable release", "v1.0")
PREVIEW_TERMS = ("preview", "public preview", "beta")
POSTMORTEM_TERMS = ("postmortem", "incident", "outage", "root cause")
SECURITY_TERMS = ("0-day", "security")
DEPRECATION_TERMS = ("deprecate", "breaking change", "removed", "end of support")
OPEN_SOURCE_TERMS = ("open source", "oss", "released", "announce")
BRANCH_TERMS = ("branch", "branching")
SDK_TERMS = ("sdk", "cli")
PART_TWO_TERMS = ("part 2",)
GOVERNMENT_TERMS = ("education", "schools", "policy", "partnership")
NEG_WEBINAR_TERMS = ("webinar", "podcast", "training", "certification", "partner", "regional", "kubecon", "co-located event", "community days", "summer of code")
NEG_TLS_TERMS = ("tls policy", "post-quantum")
RA_STRONG_TERMS = ("ga", "generally available", "security", "cve", "deprecat", "breaking")

_REALPYTHON_KEEP_RE = tuple(re.compile(p, re.IGNORECASE) for p in REALPYTHON_KEEP_PATTERNS)
_REALPYTHON_TUTORIAL_RE = tuple(re.compile(p, re.IGNORECASE) for p in REALPYTHON_TUTORIAL_PATTERNS)


def is_realpython_keeper(title: str) -> bool:
    """True for the Real Python shapes that are worth a top-pick slot.

    Version previews ("Python 3.15 Preview: Lazy Imports"), monthly news
    roundups and PEP coverage. Backtested over 70 stored weeks: Real Python
    took a top pick in 14 of them, and 7 of those were these shapes, so an
    unconditional host ban would have blocked as many keepers as tutorials.
    """
    return any(rx.search(title) for rx in _REALPYTHON_KEEP_RE)


def is_realpython_tutorial(title: str, host: str) -> bool:
    """True for Real Python's beginner/intermediate tutorial shapes.

    Keeper patterns (version previews, monthly news roundups, PEP coverage) take
    precedence: they score in the same band as the tutorials, so the only
    separable signal is title shape. Non-Real-Python hosts are never matched --
    "in python" is far too broad to apply generally.
    """
    if not host.endswith("realpython.com"):
        return False
    if any(rx.search(title) for rx in _REALPYTHON_KEEP_RE):
        return False
    return any(rx.search(title) for rx in _REALPYTHON_TUTORIAL_RE)


@dataclass(frozen=True)
class HeuristicConfig:
    ga: float
    preview: float
    postmortem: float
    security: float
    deprecation: float
    performance: float
    brand_keywords: tuple[str, ...]
    brand_weight: float
    open_source: float
    language_feature: float
    branch: float
    sdk: float
    part_two: float
    government: float
    iac_release: float
    practical_example: float
    policy_penalty: float
    finance_penalty: float
    negative_webinar: float
    negative_clickbait: float
    ra_penalty: float
    ra_low_signal_penalty: float
    region_penalty: float
    tls_penalty: float
    realpython_tutorial_penalty: float = 0.0
    security_scale: float = 0.0


@dataclass(frozen=True)
class ScoreBlend:
    heuristic_weight: float
    model_weight: float
    fallback_to_heuristic: bool = False

    def effective_model_score(self, heuristic_score: float, model_score: float | None) -> float:
        if model_score is None:
            return heuristic_score if self.fallback_to_heuristic else 0.0
        return model_score

    def combine(self, heuristic_score: float, model_score: float | None) -> float:
        model = self.effective_model_score(heuristic_score, model_score)
        value = self.heuristic_weight * heuristic_score + self.model_weight * model
        return max(0.0, min(100.0, value))


@dataclass(frozen=True)
class ScoreProfile:
    name: str
    heuristic: HeuristicConfig
    blend: ScoreBlend


DETERMINISTIC_PROFILE = ScoreProfile(
    name="deterministic",
    heuristic=HeuristicConfig(
        ga=20,
        preview=16,
        postmortem=26,
        security=26,
        deprecation=24,
        performance=18,
        brand_keywords=("cloudflare", "github", "google", "microsoft"),
        brand_weight=6,
        open_source=10,
        language_feature=16,
        branch=8,
        sdk=6,
        part_two=6,
        government=8,
        iac_release=16,
        practical_example=8,
        policy_penalty=10,
        finance_penalty=8,
        negative_webinar=30,
        negative_clickbait=14,
        ra_penalty=0,
        ra_low_signal_penalty=0,
        region_penalty=0,
        tls_penalty=0,
        realpython_tutorial_penalty=22,
        security_scale=8,
    ),
    blend=ScoreBlend(heuristic_weight=0.7, model_weight=0.3, fallback_to_heuristic=False),
)

AI_PROFILE = ScoreProfile(
    name="ai",
    heuristic=HeuristicConfig(
        ga=8,
        preview=8,
        postmortem=12,
        security=10,
        deprecation=14,
        performance=12,
        brand_keywords=("aws", "cloudflare", "github", "google", "microsoft"),
        brand_weight=6,
        open_source=10,
        language_feature=16,
        branch=8,
        sdk=6,
        part_two=6,
        government=8,
        iac_release=8,
        practical_example=6,
        policy_penalty=8,
        finance_penalty=6,
        negative_webinar=30,
        negative_clickbait=14,
        ra_penalty=18,
        ra_low_signal_penalty=18,
        region_penalty=16,
        tls_penalty=10,
        realpython_tutorial_penalty=22,
    ),
    blend=ScoreBlend(heuristic_weight=0.4, model_weight=0.6, fallback_to_heuristic=False),
)

SCORING_PROFILES: Dict[str, ScoreProfile] = {
    DETERMINISTIC_PROFILE.name: DETERMINISTIC_PROFILE,
    AI_PROFILE.name: AI_PROFILE,
}


def get_profile(name: str) -> ScoreProfile:
    if name not in SCORING_PROFILES:
        raise KeyError(f"Unknown scoring profile: {name}")
    return SCORING_PROFILES[name]


def infer_category(title: str, source: str, link: str = "", summary: str = "") -> str:
    return resolve_section(title, source, link, summary).title


def _iac_release_bonus(title_lower: str, weight: float) -> float:
    if weight == 0:
        return 0.0
    if not any(term in title_lower for term in IAC_HIGH_SIGNAL_TERMS):
        return 0.0
    if re.search(r"\bv\d+\.\d+\b", title_lower) or "release" in title_lower or "changelog" in title_lower or "what's new" in title_lower:
        return weight
    return 0.0


_SECURITY_EXPLOIT_STATE_RE = tuple(
    re.compile(p, re.IGNORECASE) for p in SECURITY_EXPLOIT_STATE_PATTERNS
)


def has_security_exploit_state(title: str, url: str) -> bool:
    """True when a headline describes a flaw's exploitation state.

    SECURITY_INCIDENT_TERMS names the actor ("hackers", "malware"); this names
    what is happening to the vulnerability ("under mass exploitation",
    "emergency patches"). Without it, "Critical Windows vulnerability is under
    mass exploitation" scored 0.0 and was cut two weeks running while AWS
    bulletins at 40+ filled the section.

    Vendor hosts are excluded: their security marketing borrows the phrasing
    (OpenAI's "Patch the Planet") and editorial.md cuts those on sight.
    """
    try:
        host = (urlparse((url or "").strip()).netloc or "").lower()
    except Exception:
        host = ""
    # Match the host, not the whole URL: a substring test would exclude an
    # Ars story whose slug mentions a vendor ("...openai.com-breach...") and
    # a look-alike host like notopenai.com. Same defect class as the
    # AWS_REGION_TERMS "MO" substring bug fixed on 2026-11-22.
    if any(
        host == vendor or host.endswith("." + vendor)
        for vendor in SECURITY_EXPLOIT_EXCLUDED_HOSTS
    ):
        return False
    return any(rx.search(title or "") for rx in _SECURITY_EXPLOIT_STATE_RE)


def compute_heuristic_score(candidate: DigestCandidate, config: HeuristicConfig) -> float:
    title_lower = (candidate.title or "").lower()
    summary_lower = (candidate.summary or "").lower()
    source_lower = (candidate.source or "").lower()

    score = 0.0
    if any(term in title_lower for term in GA_TERMS):
        score += config.ga
    if any(term in title_lower for term in PREVIEW_TERMS):
        score += config.preview
    if any(term in title_lower for term in POSTMORTEM_TERMS):
        score += config.postmortem
    # A vendor bulletin always carries a "CVE-" token; a real-world incident
    # headline usually carries none, so it needs its own route to the bonus or
    # it scores near zero against bulletin boilerplate (see 2026-11-09).
    text = f"{title_lower} {summary_lower}"
    is_cve = "cve-" in title_lower or "cve-" in summary_lower
    is_incident = any(term in text for term in SECURITY_INCIDENT_TERMS) or (
        has_security_exploit_state(candidate.title, candidate.canonical_url)
    )
    if is_cve or is_incident or any(term in title_lower for term in SECURITY_TERMS):
        score += config.security
        # Quantified impact (downloads, victims, active exploitation). Applies
        # to incidents too, not just CVEs -- it used to sit inside the CVE gate.
        if any(re.search(pattern, text, re.IGNORECASE) for pattern in SECURITY_IMPACT_PATTERNS):
            score += 3
        # Scale is the clearest signal a reader cares, and it is what these
        # headlines lead with ("$6.3 billion", "1.3 million devices").
        if is_incident and any(re.search(p, text, re.IGNORECASE) for p in SECURITY_SCALE_PATTERNS):
            score += config.security_scale
    if any(term in title_lower for term in DEPRECATION_TERMS):
        score += config.deprecation
    if any(term in title_lower for term in PERFORMANCE_TERMS):
        score += config.performance
    if any(term in source_lower for term in config.brand_keywords):
        score += config.brand_weight
    if any(term in title_lower for term in OPEN_SOURCE_TERMS):
        score += config.open_source
    if any(term in title_lower for term in LANGUAGE_FEATURE_TERMS):
        score += config.language_feature
    if any(term in title_lower for term in BRANCH_TERMS):
        score += config.branch
    if any(term in title_lower for term in SDK_TERMS):
        score += config.sdk
    if any(term in title_lower for term in PART_TWO_TERMS):
        score += config.part_two
    if any(term in title_lower for term in GOVERNMENT_TERMS):
        score += config.government
    score += _iac_release_bonus(title_lower, config.iac_release)
    if any(term in title_lower for term in PRACTICAL_TERMS) or any(term in summary_lower for term in PRACTICAL_TERMS):
        score += config.practical_example

    host_lower = ""
    try:
        parsed = urlparse((getattr(candidate, "canonical_url", "") or candidate.link or "").strip())
        host_lower = (parsed.netloc or "").lower()
    except Exception:
        host_lower = ""
    if host_lower:
        if any(host_lower.endswith(policy_host) for policy_host in AI_POLICY_HOSTS):
            if any(term in title_lower for term in AI_POLICY_TERMS) or any(term in summary_lower for term in AI_POLICY_TERMS):
                score -= config.policy_penalty
            if any(term in title_lower for term in AI_FINANCE_TERMS) or any(term in summary_lower for term in AI_FINANCE_TERMS):
                score -= config.finance_penalty
        if config.realpython_tutorial_penalty and is_realpython_tutorial(candidate.title or "", host_lower):
            score -= config.realpython_tutorial_penalty

    if any(term in title_lower for term in ("ec2", "instance", "compute")):
        score += 6

    canonical = (getattr(candidate, "canonical_url", "") or "").lower()
    if "github.com/hashicorp/terraform/releases/tag/" in canonical:
        score += 12
    if "github.com/aws/aws-cdk/releases/tag/" in canonical:
        score += 12

    if any(term in title_lower for term in NEG_WEBINAR_TERMS):
        score -= config.negative_webinar
    if any(term in title_lower for term in CLICKBAIT_TERMS):
        score -= config.negative_clickbait

    is_recent_announcement = source_lower == "recent announcements"
    if is_recent_announcement and config.ra_penalty:
        if not any(term in title_lower for term in RA_STRONG_TERMS):
            score -= config.ra_penalty
    if is_recent_announcement and config.ra_low_signal_penalty:
        if any(term in title_lower for term in AWS_WHATS_NEW_LOW_SIGNAL):
            score -= config.ra_low_signal_penalty
    if config.region_penalty and _matches_region_term(title_lower):
        score -= config.region_penalty
    if is_recent_announcement and config.tls_penalty:
        if any(term in title_lower for term in NEG_TLS_TERMS):
            score -= config.tls_penalty

    return max(0.0, min(100.0, score))


def score_candidate(candidate: DigestCandidate, profile: ScoreProfile, model_score: float | None = None) -> tuple[float, float, float]:
    heuristic = compute_heuristic_score(candidate, profile.heuristic)
    model = profile.blend.effective_model_score(heuristic, model_score)
    combined = profile.blend.combine(heuristic, model_score)
    return round(heuristic, 3), round(model, 3), round(combined, 3)


__all__ = [
    "ScoreBlend",
    "ScoreProfile",
    "SCORING_PROFILES",
    "get_profile",
    "infer_category",
    "score_candidate",
    "classify_recent_announcement",
]


_REGION_TERM_PATTERN = re.compile(
    r"(?<![0-9a-z])(?:" + "|".join(re.escape(t.lower()) for t in AWS_REGION_TERMS) + r")(?![0-9a-z])"
)


def _matches_region_term(title_lower: str) -> bool:
    """Word-boundary match for AWS_REGION_TERMS.

    A plain substring test treated the bare region token "MO" (Missouri) as a
    hit inside ordinary words, so "auto mode", "monitoring", "DynamoDB",
    "model", "modernization" and "moves" all read as regional announcements.
    On 2026-11-22 that forced 10 RA items to low severity on their spelling
    alone -- including EKS Container Insights (34.9). The same token also gated
    `region_penalty` in the scorer: harmless under DETERMINISTIC_PROFILE, which
    sets it to 0, but AI_PROFILE sets it to 16, so `--ai` runs were docking 16
    points from every "mode" / "monitoring" / "DynamoDB" / "model" title -- 33
    of 265 items on 2026-11-22. Hyphenated region ids such as "us-east-1" still
    match: the guards exclude alphanumerics, not hyphens.
    """
    return bool(_REGION_TERM_PATTERN.search(title_lower))


def classify_recent_announcement(candidate: DigestCandidate) -> str:
    title_lower = (candidate.title or "").lower()
    summary_lower = (candidate.summary or "").lower()
    instance_low_terms = (
        "instance type",
        "instance types",
        "instance family",
        "instance families",
        "instance size",
        "instance sizes",
        "instance class",
        "instance classes",
        "instances",
    )
    admin_low_terms = (
        "console",
        "dashboard",
        "screen recording",
        "terms of use",
        "privacy policy",
        "invoice",
        "billing",
        "view and connect",
        "view instances",
        "onboarding",
        "alerts via",
        "time-off",
        "time off",
        "schedule adherence",
        "analytics data lake",
    )

    # Check for partner/program announcements first (downgrade to low unless it's a security incident)
    has_partner_terms = any(term in title_lower for term in PARTNER_PROGRAM_TERMS)
    has_security_incident = any(term in title_lower for term in ("cve", "vulnerability", "exploit", "breach"))

    if has_partner_terms and not has_security_incident:
        return "low"

    if any(term in title_lower for term in ("cve", "cve-", "security bulletin", "security vulnerability", "privilege escalation", "vulnerability")):
        return "critical"
    if "vulnerability" in summary_lower or "zero-day" in title_lower:
        return "critical"

    # Quota bumps are low even when the service is an IaC one. Checked before
    # the keyword tiers below, where "cloudformation" otherwise lifted
    # "increases the default stacks per account quota to 300,000" to high
    # (2026-11-22). Deliberately narrow: raising a *capability* ceiling is not
    # a quota bump, so "S3 Vectors raises the filterable metadata limit to
    # 40 KB" must stay medium. "limits" already sits in
    # AWS_WHATS_NEW_LOW_SIGNAL, so it is not repeated here.
    if re.search(r"\bquotas?\b", title_lower):
        return "low"

    # Regional-only expansions are low per the editorial rule. AWS_REGION_TERMS
    # misses the "Local Zone" / "Wavelength Zone" phrasing, and GA_TERMS then
    # promoted "general availability of a new AWS Local Zone in Bogota" to
    # medium (2026-11-22).
    if any(term in title_lower for term in ("local zone", "local zones", "wavelength zone")):
        return "low"

    # "now supports" / "adds support" is AWS's house style for most launches,
    # not a low-signal marker, so matching it here forced real launches to low:
    # "AWS Lambda adds support for Python 3.15" and "Amazon EKS Auto Mode now
    # supports security groups for Pods" (39.6, the highest-scoring RA item cut
    # on 2026-11-15) both landed there. Only treat the phrase as low-signal
    # when nothing else in the title carries weight.
    launch_phrase_terms = ("now supports", "adds support", "is available", "available in")
    strong_launch_terms = (
        "python", "node.js", "nodejs", "java", "graviton", "security group",
        "kubernetes", "eks", "opentelemetry", "otel", "tracing", "encryption",
        "kms", "iam", "vpc", "tls", "mtls", "deprecat", "end of support",
    )
    low_signal_hits = [t for t in AWS_WHATS_NEW_LOW_SIGNAL if t in title_lower]
    if low_signal_hits:
        only_launch_phrasing = all(t in launch_phrase_terms for t in low_signal_hits)
        if not (only_launch_phrasing and any(t in title_lower for t in strong_launch_terms)):
            return "low"
    if _matches_region_term(title_lower):
        return "low"
    if any(term in title_lower for term in instance_low_terms):
        return "low"
    if any(term in title_lower for term in admin_low_terms):
        return "low"
    if "ec2" in title_lower and "instance" in title_lower:
        return "low"

    if any(term in title_lower for term in ("security", "firewall", "guardduty", "shield", "threat", "ddos", "protection", "iam", "policy")):
        return "high"
    if any(term in title_lower for term in ("terraform", "aws cdk", "cdk", "cloudformation")):
        return "high"
    if any(term in title_lower for term in DEPRECATION_TERMS):
        return "high"
    if any(term in title_lower for term in GA_TERMS):
        if any(term in title_lower for term in ("ec2", "redshift", "network firewall", "iac", "terraform", "cdk")):
            return "high"
        return "medium"
    if any(term in title_lower for term in PREVIEW_TERMS):
        return "medium"

    return "medium"
