import re
import uuid
from typing import Dict, List, Optional, Tuple

from app.schemas.common import (
    ConfidenceLevel,
    NormalizedEvidence,
    RiskLevel,
    SourceType,
)
from app.schemas.report import (
    EvidenceSourceResponse,
    FindingItem,
    PositiveIndicatorItem,
    VerificationReportResponse,
)
from app.utils.security import extract_domain


# Pattern definitions for suspicious indicators
SUSPICIOUS_RULES = [
    {
        "indicator_id": "upfront_registration_fee",
        "title": "Upfront Registration Fee Requested",
        "severity": "critical",
        "weight": 25,
        "patterns": [
            r"\bregistration\s+fee\b",
            r"\bapplication\s+fee\b",
            r"\bprocessing\s+fee\b",
            r"\bpay\s+to\s+apply\b",
            r"\brefundable\s+registration\b",
            r"\bnominal\s+fee\b",
        ],
        "description": "The listing or related sources mention an upfront registration, application, or processing fee. Legitimate employers do not charge candidates to apply.",
    },
    {
        "indicator_id": "training_onboarding_fee",
        "title": "Training or Onboarding Fee Mentioned",
        "severity": "critical",
        "weight": 22,
        "patterns": [
            r"\btraining\s+fee\b",
            r"\bonboarding\s+fee\b",
            r"\bcertification\s+fee\b",
            r"\bpay\s+for\s+training\b",
            r"\bmandatory\s+paid\s+course\b",
            r"\bkit\s+fee\b",
        ],
        "description": "Candidates are asked to pay for training, onboarding, certification, or starter equipment.",
    },
    {
        "indicator_id": "security_deposit",
        "title": "Security Deposit Requested",
        "severity": "critical",
        "weight": 24,
        "patterns": [
            r"\bsecurity\s+deposit\b",
            r"\brefundable\s+deposit\b",
            r"\blaptop\s+deposit\b",
            r"\bcaution\s+money\b",
            r"\bbond\s+amount\b",
        ],
        "description": "A security or equipment deposit is requested from the candidate, which is a common advance-fee recruitment scam pattern.",
    },
    {
        "indicator_id": "unrealistic_salary",
        "title": "Unrealistically High Compensation Claims",
        "severity": "high",
        "weight": 14,
        "patterns": [
            r"\bearn\s+\$?\d{3,},?\d*\s*(per\s+week|weekly|daily|a\s+day)\b",
            r"\bguaranteed\s+income\b",
            r"\bno\s+experience\s+needed.*(\$|\bINR\b|\bUSD\b)\s*\d{2,}",
            r"\bmake\s+money\s+fast\b",
            r"\b\$[5-9]\d{2,}/hr\b",
        ],
        "description": "Compensation promises appear unusually high relative to stated experience requirements or use guaranteed-income phrasing.",
    },
    {
        "indicator_id": "suspicious_recruiter_email",
        "title": "Free or Unofficial Recruiter Contact Domain",
        "severity": "high",
        "weight": 14,
        "patterns": [
            r"[a-z0-9._%+-]+@(gmail\.com|yahoo\.com|hotmail\.com|outlook\.com|proton\.me|protonmail\.com)\b",
        ],
        "description": "Recruiter contact uses a free consumer webmail domain instead of an official corporate domain.",
    },
    {
        "indicator_id": "fake_or_misleading_website",
        "title": "Potentially Misleading or Impersonated Domain",
        "severity": "high",
        "weight": 16,
        "patterns": [
            r"\bfake\s+website\b",
            r"\bimpersonat(ing|ion)\b",
            r"\blookalike\s+domain\b",
            r"\bspoofed\s+domain\b",
            r"\bphishing\b",
        ],
        "description": "Evidence suggests the website or domain may be impersonating an established organization or shows domain-mismatch signals.",
    },
    {
        "indicator_id": "sensitive_document_request",
        "title": "Early Request for Sensitive Personal Documents",
        "severity": "critical",
        "weight": 20,
        "patterns": [
            r"\b(ssn|social\s+security\s+number)\b",
            r"\b(bank\s+account\s+details|routing\s+number|credit\s+card)\b",
            r"\b(aadhaar|pan\s+card|passport\s+copy)\s+(required|upfront|before\s+interview)\b",
            r"\bsend\s+your\s+(id|passport|bank)\b",
        ],
        "description": "Sensitive identity or financial documents are requested before a verified formal offer or onboarding stage.",
    },
    {
        "indicator_id": "suspicious_interview_process",
        "title": "Suspicious Interview or Selection Process",
        "severity": "high",
        "weight": 15,
        "patterns": [
            r"\b(telegram|whatsapp)\s+(interview|hr|recruiter|only)\b",
            r"\binstant\s+offer\b",
            r"\bno\s+interview\s+(required|needed)\b",
            r"\bdirect\s+selection\b",
            r"\btext-only\s+interview\b",
        ],
        "description": "The hiring process relies on informal messaging apps (Telegram/WhatsApp) or promises instant selection without a standard interview.",
    },
    {
        "indicator_id": "credible_fraud_reports",
        "title": "Online Reports or Complaints of Recruitment Fraud",
        "severity": "critical",
        "weight": 20,
        "patterns": [
            r"\b(job\s+scam|recruitment\s+scam|fake\s+internship|scam\s+alert|fraudulent\s+offer)\b",
            r"\bwarn(ing|ed)\s+about\s+.*scam\b",
            r"\bbeware\s+of\s+.*offer\b",
        ],
        "description": "External search or research sources contain complaints or warnings associating this listing, company, or recruitment pattern with fraud.",
    },
]


def _extract_snippet(text: str, match: re.Match, window: int = 120) -> str:
    start = max(0, match.start() - window // 2)
    end = min(len(text), match.end() + window // 2)
    snippet = text[start:end].replace("\n", " ").strip()
    return f"...{snippet}..." if start > 0 or end < len(text) else snippet


def _classify_risk_level(score: int) -> RiskLevel:
    if score <= 25:
        return RiskLevel.LOW
    if score <= 50:
        return RiskLevel.MODERATE
    if score <= 75:
        return RiskLevel.HIGH
    return RiskLevel.VERY_HIGH


def _guess_company_and_title(
    company_hint: Optional[str],
    title_hint: Optional[str],
    job_url: Optional[str],
    job_description: Optional[str],
    evidence: List[NormalizedEvidence],
) -> Tuple[str, str]:
    company = (company_hint or "").strip()
    job_title = (title_hint or "").strip()

    combined_text = (job_description or "") + "\n" + "\n".join(e.extracted_content[:1000] for e in evidence[:2])

    if not company:
        comp_match = re.search(r"(?:company|organization|employer)\s*[:\-]\s*([A-Z][A-Za-z0-9 &.,'-]{2,50})", combined_text)
        if comp_match:
            company = comp_match.group(1).strip()
        elif job_url:
            dom = extract_domain(job_url)
            if dom and dom not in {"linkedin.com", "indeed.com", "glassdoor.com", "internshala.com", "naukri.com", "greenhouse.io", "lever.co"}:
                company = dom.split(".")[0].capitalize()

    if not job_title:
        title_match = re.search(r"(?:role|position|job\s*title|title)\s*[:\-]\s*([A-Za-z0-9 /(),'-]{3,70})", combined_text)
        if title_match:
            job_title = title_match.group(1).strip()
        elif evidence and evidence[0].source_type == SourceType.JOB_LISTING and evidence[0].title:
            job_title = evidence[0].title[:80]

    return company or "Unknown Company", job_title or "Unspecified Role"


def evaluate_verification(
    job_id: str,
    session_id: Optional[str],
    job_url: Optional[str],
    job_description: Optional[str],
    evidence_items: List[NormalizedEvidence],
    research_markdown: str = "",
    company_hint: Optional[str] = None,
    title_hint: Optional[str] = None,
    recruiter_email: Optional[str] = None,
    api_warnings: Optional[List[str]] = None,
) -> VerificationReportResponse:
    """Run transparent, evidence-weighted verification analysis on collected evidence."""
    report_id = f"rep_{uuid.uuid4().hex[:12]}"
    api_warnings = api_warnings or []

    company, job_title = _guess_company_and_title(
        company_hint, title_hint, job_url, job_description, evidence_items
    )

    # Build separate corpora:
    # 1. direct_corpora: ONLY user-provided job_description, recruiter_email, and extracted JOB_LISTING.
    #    Direct offer red flags (fees, deposits, SSN/bank requests, WhatsApp interviews) must ONLY match here,
    #    never in external scam-education articles!
    # 2. external_corpora: WEB_SEARCH, SCAM_REPORT, DEEP_RESEARCH, COMPANY_WEBSITE, CAREERS_PAGE.
    direct_corpora: List[Tuple[str, str]] = []
    external_corpora: List[Tuple[str, str, Optional[NormalizedEvidence]]] = []

    if job_description:
        direct_corpora.append((job_description, job_url or "user-provided-description"))
    if recruiter_email:
        direct_corpora.append((f"Recruiter email: {recruiter_email}", "user-provided-recruiter"))

    for ev in evidence_items:
        text_block = f"{ev.title}\n{ev.evidence_summary}\n{ev.extracted_content}"
        if ev.source_type == SourceType.JOB_LISTING:
            direct_corpora.append((text_block, ev.url))
        else:
            external_corpora.append((text_block, ev.url, ev))

    if research_markdown:
        external_corpora.append((research_markdown, "you.com/research-synthesis", None))

    DIRECT_ONLY_INDICATORS = {
        "upfront_registration_fee",
        "training_onboarding_fee",
        "security_deposit",
        "unrealistic_salary",
        "suspicious_recruiter_email",
        "sensitive_document_request",
        "suspicious_interview_process",
    }

    SCAM_EDUCATION_DOMAINS = {
        "ftc.gov",
        "consumer.ftc.gov",
        "usa.gov",
        "ic3.gov",
        "linkedin.com",
        "indeed.com",
    }

    findings_map: Dict[str, FindingItem] = {}
    positives_map: Dict[str, PositiveIndicatorItem] = {}
    inconclusive_notes: List[str] = []

    # 1. Evaluate pattern-based suspicious rules (deduplicated by indicator_id)
    for rule in SUSPICIOUS_RULES:
        matched_urls: List[str] = []
        best_excerpt: Optional[str] = None

        if rule["indicator_id"] in DIRECT_ONLY_INDICATORS:
            search_space = [(txt, url, None) for txt, url in direct_corpora]
        else:
            search_space = external_corpora

        for text_block, src_url, ev in search_space:
            if not text_block:
                continue
            # Skip generic scam-education / official help pages when checking fraud reports
            if rule["indicator_id"] in ("credible_fraud_reports", "fake_or_misleading_website"):
                ev_domain = (ev.domain if ev else "") or extract_domain(src_url)
                if ev_domain in SCAM_EDUCATION_DOMAINS or "scam-awareness" in src_url.lower() or "security" in src_url.lower():
                    continue
            for pat in rule["patterns"]:
                m = re.search(pat, text_block, re.IGNORECASE)
                if m:
                    if src_url not in matched_urls:
                        matched_urls.append(src_url)
                    if best_excerpt is None:
                        best_excerpt = _extract_snippet(text_block, m)
                    break

        if matched_urls:
            findings_map[rule["indicator_id"]] = FindingItem(
                indicator_id=rule["indicator_id"],
                title=rule["title"],
                severity=rule["severity"],
                weight=rule["weight"],
                description=rule["description"],
                evidence_excerpt=best_excerpt,
                source_urls=matched_urls[:5],
            )

    # 2. Check domain & corporate vs. job listing consistency
    job_domain = extract_domain(job_url) if job_url else ""
    company_sites = [e for e in evidence_items if e.source_type == SourceType.COMPANY_WEBSITE and e.extracted_content]
    careers_pages = [e for e in evidence_items if e.source_type == SourceType.CAREERS_PAGE and e.extracted_content]
    research_sources = [e for e in evidence_items if e.source_type == SourceType.DEEP_RESEARCH]

    # Official company website exists
    if company_sites or any(company.lower().replace(" ", "") in (e.domain or "").lower() for e in evidence_items if company != "Unknown Company"):
        site_urls = [e.url for e in company_sites[:3]] or [e.url for e in evidence_items[:2]]
        positives_map["official_website_exists"] = PositiveIndicatorItem(
            indicator_id="official_website_exists",
            title="Official Company Presence Found",
            weight=10,
            description="Search and extraction located an active website or public business presence associated with the company.",
            source_urls=site_urls,
        )
    else:
        inconclusive_notes.append("Could not conclusively verify an official corporate website for the stated company.")

    # Official careers page listing
    if careers_pages:
        positives_map["official_careers_listing"] = PositiveIndicatorItem(
            indicator_id="official_careers_listing",
            title="Careers Page Evidence Found",
            weight=14,
            description="References to an official careers or jobs portal were found in the collected evidence.",
            source_urls=[e.url for e in careers_pages[:3]],
        )
    elif job_url and company != "Unknown Company" and company_sites:
        # Missing official listing when company site exists
        findings_map["missing_official_listing"] = FindingItem(
            indicator_id="missing_official_listing",
            title="No Matching Listing on Official Careers Page",
            severity="medium",
            weight=10,
            description="A company website was found, but the specific job listing could not be confirmed on an official careers page.",
            source_urls=[e.url for e in company_sites[:2]],
        )

    # Recruiter association check
    if recruiter_email and "@" in recruiter_email:
        rec_domain = recruiter_email.split("@", 1)[1].lower()
        if rec_domain not in {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "proton.me", "protonmail.com"}:
            positives_map["verifiable_recruiter"] = PositiveIndicatorItem(
                indicator_id="verifiable_recruiter",
                title="Corporate Recruiter Email Domain",
                weight=8,
                description=f"Recruiter email uses a custom domain ({rec_domain}) rather than free webmail.",
                source_urls=[],
            )
    else:
        if "suspicious_recruiter_email" not in findings_map:
            inconclusive_notes.append("No recruiter email or named recruiter profile was provided to verify recruiter identity.")

    # Conflicting company info / consistent company details
    if len(evidence_items) >= 3 and "fake_or_misleading_website" not in findings_map and "credible_fraud_reports" not in findings_map:
        positives_map["consistent_company_details"] = PositiveIndicatorItem(
            indicator_id="consistent_company_details",
            title="Consistent Cross-Source Details",
            weight=6,
            description="Multiple independent sources reference the organization without major factual contradictions.",
            source_urls=[e.url for e in evidence_items[:3]],
        )

    # Reasonable compensation check
    if "unrealistic_salary" not in findings_map and (job_description or any(e.source_type == SourceType.JOB_LISTING for e in evidence_items)):
        positives_map["reasonable_compensation"] = PositiveIndicatorItem(
            indicator_id="reasonable_compensation",
            title="No Unrealistic Compensation Claims Detected",
            weight=5,
            description="No guaranteed-income or abnormally inflated salary claims were detected in the analyzed text.",
            source_urls=[job_url] if job_url else [],
        )

    # Consistent contact info
    if company_sites and "suspicious_recruiter_email" not in findings_map:
        positives_map["consistent_contact_info"] = PositiveIndicatorItem(
            indicator_id="consistent_contact_info",
            title="No Free-Webmail Contact Red Flags",
            weight=5,
            description="No consumer webmail or messaging-only recruitment contact patterns were found.",
            source_urls=[e.url for e in company_sites[:2]],
        )

    # 3. Calculate evidence coverage (0-100) and confidence
    coverage_signals = 0
    if job_description or any(e.source_type == SourceType.JOB_LISTING and e.extracted_content for e in evidence_items):
        coverage_signals += 1
    if company_sites:
        coverage_signals += 1
    if careers_pages:
        coverage_signals += 1
    if any(e.source_type in (SourceType.WEB_SEARCH, SourceType.SCAM_REPORT) for e in evidence_items):
        coverage_signals += 1
    if research_sources or research_markdown:
        coverage_signals += 1

    evidence_coverage = int((coverage_signals / 5) * 100)
    if evidence_coverage >= 75:
        confidence = ConfidenceLevel.HIGH
    elif evidence_coverage >= 40:
        confidence = ConfidenceLevel.MEDIUM
    else:
        confidence = ConfidenceLevel.LOW
        inconclusive_notes.append(
            "Limited external evidence was retrieved; treat this assessment cautiously and verify directly via the company's official website."
        )

    # 4. Transparent weighted score calculation
    baseline = 25
    suspicious_total = sum(f.weight for f in findings_map.values())
    positive_total = sum(p.weight for p in positives_map.values())

    raw_score = baseline + suspicious_total - positive_total

    # Guardrail: do not label high/very-high risk solely because little info was found online
    if not findings_map and evidence_coverage < 40:
        raw_score = max(28, min(raw_score, 42))

    risk_score = max(0, min(100, raw_score))
    risk_level = _classify_risk_level(risk_score)

    findings_list = sorted(findings_map.values(), key=lambda x: x.weight, reverse=True)
    positives_list = sorted(positives_map.values(), key=lambda x: x.weight, reverse=True)

    score_explanation = (
        f"Score {risk_score}/100 ({risk_level.value}) calculated from a neutral baseline of {baseline}, "
        f"plus {suspicious_total} points across {len(findings_list)} unique warning sign(s), "
        f"minus {positive_total} points across {len(positives_list)} positive indicator(s). "
        f"Evidence coverage is {evidence_coverage}% ({confidence.value} confidence)."
    )

    if risk_level == RiskLevel.LOW:
        recommendation = (
            "This opportunity shows positive legitimacy signals and no major fraud indicators were detected. "
            "Still apply through the company's official careers portal and never share sensitive financial details before formal onboarding."
        )
    elif risk_level == RiskLevel.MODERATE:
        recommendation = (
            "Some details could not be independently verified or minor caution flags appeared. "
            "Verify the recruiter's corporate email domain and confirm the role exists on the official company website before sharing personal information."
        )
    elif risk_level == RiskLevel.HIGH:
        recommendation = (
            "Multiple significant warning signs were detected. Do NOT pay any fees, do NOT share sensitive identity/banking documents, "
            "and independently contact the company via their official website to confirm whether this role is real."
        )
    else:
        recommendation = (
            "Critical fraud indicators (such as upfront fees, sensitive document requests, or credible scam reports) were detected. "
            "Strongly advise against proceeding, paying any money, or sharing personal data."
        )

    summary = (
        f"Verification for {job_title} at {company}: {risk_level.value} ({risk_score}/100, {confidence.value} confidence). "
        f"Detected {len(findings_list)} warning sign(s) and {len(positives_list)} positive indicator(s) across {len(evidence_items)} source(s)."
    )

    # Convert NormalizedEvidence to persisted EvidenceSourceResponse objects
    persisted_sources: List[EvidenceSourceResponse] = []
    seen_urls = set()
    for ev in evidence_items:
        if ev.url in seen_urls:
            continue
        seen_urls.add(ev.url)
        persisted_sources.append(
            EvidenceSourceResponse(
                source_id=f"src_{uuid.uuid4().hex[:12]}",
                report_id=report_id,
                title=ev.title,
                url=ev.url,
                domain=ev.domain,
                source_type=ev.source_type,
                extracted_content=ev.extracted_content,
                evidence_summary=ev.evidence_summary,
                reliability=ev.reliability,
                retrieved_at=ev.retrieved_at,
            )
        )

    return VerificationReportResponse(
        report_id=report_id,
        job_id=job_id,
        session_id=session_id,
        company=company,
        job_title=job_title,
        job_url=job_url,
        risk_score=risk_score,
        risk_level=risk_level,
        confidence=confidence,
        evidence_coverage=evidence_coverage,
        summary=summary,
        score_explanation=score_explanation,
        findings=findings_list,
        positive_indicators=positives_list,
        inconclusive_notes=inconclusive_notes,
        recommendation=recommendation,
        sources=persisted_sources,
        api_warnings=api_warnings,
    )
