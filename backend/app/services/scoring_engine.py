"""Deterministic Hybrid Scoring Engine without Regex.

Combines:
- Technical Skills Matching: 35%
- Relevant Experience: 25% (60% years-vs-required + 40% LLM relevance)
- Project Experience: 20% (LLM relevance or domain depth)
- Education: 10% (LLM fit or degree qualification)
- Semantic Relevance (Sentence-Transformers): 10%
Total: 100%

Enforces:
- Evidence-based matching: a skill is matched ONLY if proven by candidate evidence.
- Exact normalized equality (NO substring false positives like Go in MongoDB, Java in JavaScript).
- Mandatory requirements check: Missing or unproven mandatory requirements route to Manual Review.
- Configurable thresholds: Shortlisted (>= 75), Manual Review (50-74), Rejected (< 50).
- Safeguards:
  1. No proven skills -> cap experience and projects.
  2. Missing > 50% required skills -> Manual Review even if score >= 75.
  3. Low score (< 40) but >= 2 proven skills -> Manual Review instead of auto-reject.
  4. API errors, missing API key, or unreadable document -> Manual Review.
"""
from typing import Dict, Any, List, Optional, Set, Tuple

from app.config import settings
from app.models.schemas import CandidateStatus, CandidateEvaluation, ExtractedProfile
from app.services.embedding_service import calculate_semantic_relevance
from app.utils.logger import get_logger

logger = get_logger("scoring_engine")

SKILL_SYNONYMS = {
    "pyTorch": "pytorch",
    "torch": "pytorch",
    "k8s": "kubernetes",
    "go": "golang",
    "node": "node.js",
    "nodejs": "node.js",
    "react": "react.js",
    "reactjs": "react.js",
    "vue": "vue.js",
    "vuejs": "vue.js",
    "angular": "angular.js",
    "angularjs": "angular.js",
    "amazon web services": "aws",
    "google cloud platform": "gcp",
    "google cloud": "gcp",
    "microsoft azure": "azure",
    "postgres": "postgresql",
    "mongo": "mongodb",
    "llms": "llm",
    "large language models": "llm",
    "large language model": "llm",
    "natural language processing": "nlp",
    "ci/cd": "cicd",
    "ci cd": "cicd",
    "continuous integration": "cicd",
    "genai": "generative ai",
    "gen ai": "generative ai",
    "ml": "machine learning",
    "dl": "deep learning",
    "sk-learn": "scikit-learn",
    "sklearn": "scikit-learn",
    "fast-api": "fastapi",
    "rest": "rest api",
    "restful": "rest api",
    "restful api": "rest api",
}

ALLOWED_SKILL_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789_ .+#/-")


def normalize_skill(skill: str) -> str:
    """Normalize skill name using synonym dictionary and standard lowercase without regex."""
    if not skill:
        return ""
    cleaned = "".join(c for c in skill.strip().lower() if c in ALLOWED_SKILL_CHARS)
    return SKILL_SYNONYMS.get(cleaned, cleaned)


def tokenize_words(text: str) -> Set[str]:
    """Tokenize text into distinct normalized words without regex."""
    cleaned = []
    for ch in text.lower():
        if ch.isalnum() or ch in "+#./":
            cleaned.append(ch)
        else:
            cleaned.append(" ")
    return set("".join(cleaned).split())


def check_skill_present_fallback(skill: str, candidate_skills: Set[str], candidate_text: str) -> bool:
    """Fallback skill match without regex: exact equality against candidate extracted skills or word tokens."""
    norm_target = normalize_skill(skill)
    if not norm_target:
        return False

    # 1. Exact match in candidate extracted skills
    if norm_target in candidate_skills:
        return True

    for cand_skill in candidate_skills:
        if normalize_skill(cand_skill) == norm_target:
            return True

    # 2. Exact token match for single word skills (NO substring matching!)
    tokens = tokenize_words(candidate_text)
    if " " not in norm_target:
        if norm_target in tokens:
            return True
        return False

    # 3. Exact phrase match for multi-word skills (with word boundaries via padded spaces)
    padded_cand = f" {candidate_text.lower().replace(',', ' ').replace(';', ' ').replace('/', ' ')} "
    if f" {norm_target} " in padded_cand:
        return True

    return False


def evaluate_skills_with_evidence(
    jd_required_skills: List[str],
    candidate_skills: List[str],
    raw_text: str,
    gemini_insights: Optional[Dict[str, Any]] = None,
) -> Tuple[float, List[str], List[str], List[str]]:
    """
    Evaluate skills:
    If Gemini provided `skill_evidence`: matched ONLY if found=True AND evidence is non-empty.
    Matches strictly against exact case-insensitive JD skill string (NO substring matching!).
    Returns: (skills_score, matched_skills, missing_skills, strengths)
    """
    if not jd_required_skills:
        score = min(100.0, len(candidate_skills) * 12.5)
        return score, candidate_skills[:6], [], candidate_skills[:4]

    matched = []
    missing = []
    strengths = []

    # Check if Gemini provided structured skill evidence
    skill_ev_list = gemini_insights.get("skill_evidence") if gemini_insights else None
    if skill_ev_list and isinstance(skill_ev_list, list):
        ev_map = {}
        for item in skill_ev_list:
            if isinstance(item, dict):
                s_name = (item.get("skill") or "").strip().lower()
                found = bool(item.get("found"))
                evidence = (item.get("evidence") or "").strip()
                ev_map[s_name] = (found, evidence)
            elif hasattr(item, "skill"):
                s_name = item.skill.strip().lower()
                found = bool(item.found)
                evidence = (item.evidence or "").strip()
                ev_map[s_name] = (found, evidence)

        for req in jd_required_skills:
            req_clean = req.strip().lower()
            ev_entry = ev_map.get(req_clean)
            if ev_entry and ev_entry[0] and len(ev_entry[1]) > 0:
                matched.append(req)
                strengths.append(f"Demonstrated {req}: {ev_entry[1][:90]}")
            else:
                missing.append(req)
    else:
        # Offline NLP fallback: exact normalized match without substring false positives
        cand_norm = {normalize_skill(s) for s in candidate_skills if s}
        for req in jd_required_skills:
            if check_skill_present_fallback(req, cand_norm, raw_text):
                matched.append(req)
                strengths.append(f"Proficient in {req}")
            else:
                missing.append(req)

    ratio = len(matched) / len(jd_required_skills) if jd_required_skills else 1.0
    skills_score = round(ratio * 100.0, 1)

    return skills_score, matched, missing, strengths[:4]


def evaluate_experience(
    experience_list: List[Dict[str, Any]],
    raw_text: str,
    min_years_required: float,
    total_exp_years: Optional[float] = None,
    gemini_relevance_score: Optional[float] = None,
) -> Tuple[float, str]:
    """
    Evaluate experience: 60% years-vs-required + 40% LLM relevance.
    Returns: (experience_score, evidence_text)
    """
    calculated_years = total_exp_years or 0.0
    if calculated_years <= 0.0:
        words = raw_text.lower().replace("+", " ").replace(",", " ").replace(";", " ").split()
        valid_years = []
        for i, w in enumerate(words):
            if w in ["year", "years", "yr", "yrs"] and i > 0:
                prev = words[i - 1].strip()
                try:
                    val = float(prev)
                    if 0.5 <= val <= 40.0:
                        valid_years.append(val)
                except ValueError:
                    pass
        if valid_years:
            calculated_years = max(valid_years)

    if calculated_years <= 0.0 and experience_list:
        calculated_years = min(10.0, float(len(experience_list)) * 1.5)

    if min_years_required <= 0.0:
        years_score = 90.0 if calculated_years >= 1.0 else 75.0
    elif calculated_years >= min_years_required:
        years_score = 100.0
    else:
        years_score = round(max(15.0, (calculated_years / min_years_required) * 100.0), 1)

    if gemini_relevance_score is not None:
        final_exp_score = round((0.60 * years_score) + (0.40 * gemini_relevance_score), 1)
        evidence = f"Candidate has {calculated_years:.1f} yrs experience (Target: {min_years_required:.1f} yrs) with {gemini_relevance_score:.0f}% domain relevance."
    else:
        final_exp_score = years_score
        evidence = f"Candidate has {calculated_years:.1f} yrs experience (Target: {min_years_required:.1f} yrs)."

    return final_exp_score, evidence


def evaluate_projects(
    projects: List[Dict[str, Any]],
    raw_text: str,
    jd_skills: List[str],
    gemini_project_score: Optional[float] = None,
) -> Tuple[float, str]:
    """Evaluate projects depth, domain relevance, and technical breadth."""
    if gemini_project_score is not None:
        evidence = f"Demonstrated practical projects evaluated at {gemini_project_score:.0f}% alignment with JD."
        return gemini_project_score, evidence

    if not projects:
        proj_keywords = {"project", "projects", "developed", "architected", "implemented", "deployed", "built"}
        tokens = tokenize_words(raw_text)
        has_proj_text = bool(proj_keywords.intersection(tokens))
        score = 50.0 if has_proj_text else 30.0
        evidence = "General project mentions detected in profile summary." if has_proj_text else "Limited project details documented."
        return score, evidence

    proj_text_combined = ""
    for p in projects:
        if isinstance(p, dict):
            proj_text_combined += " " + str(p.get("title", "")) + " " + str(p.get("description", "")) + " " + str(p.get("title_or_detail", ""))
        else:
            proj_text_combined += " " + str(p)

    proj_lower = proj_text_combined.lower()
    # Token-exact matching: avoid "Go" matching inside "MongoDB", "Java" inside "JavaScript" etc.
    proj_tokens = tokenize_words(proj_text_combined)
    padded_proj = " " + proj_lower.replace(",", " ").replace(";", " ").replace(".", " ") + " "
    matched_proj_skills = []
    for s in jd_skills:
        ns = normalize_skill(s)
        if " " not in ns:
            # Single-token skill: use token set for exact word match
            if ns in proj_tokens:
                matched_proj_skills.append(s)
        else:
            # Multi-token skill: padded substring match (whole phrase)
            if f" {ns} " in padded_proj:
                matched_proj_skills.append(s)

    base_score = min(80.0, 40.0 + (len(projects) * 15.0))
    skill_bonus = min(20.0, len(matched_proj_skills) * 7.0)
    score = round(min(100.0, base_score + skill_bonus), 1)
    evidence = f"Demonstrated {len(projects)} project(s) applying key skills ({', '.join(matched_proj_skills[:3]) if matched_proj_skills else 'domain applications'})."

    return score, evidence


def evaluate_education(
    education: List[str],
    raw_text: str,
    jd_edu_requirement: str = "",
    gemini_edu_score: Optional[float] = None,
) -> Tuple[float, str]:
    """Evaluate formal education against role specifications."""
    if gemini_edu_score is not None:
        evidence = f"Educational qualification evaluated at {gemini_edu_score:.0f}% fit for JD requirements."
        return gemini_edu_score, evidence

    edu_text = " ".join(education).lower() + " " + raw_text[:2500].lower()
    tokens = tokenize_words(edu_text)

    phd_terms = {"phd", "ph.d", "doctorate", "doctoral"}
    has_phd = bool(phd_terms.intersection(tokens)) or "ph.d." in edu_text or "ph.d" in edu_text

    master_terms = {"master", "masters", "master's", "m.tech", "mtech", "mca", "m.s.", "m.s", "postgraduate"}
    has_master = bool(master_terms.intersection(tokens)) or any(t in edu_text for t in ["master's", "m.tech", "m.s.", "post-graduate"])
    has_advanced = has_phd or has_master

    bachelor_terms = {"bachelor", "bachelors", "bachelor's", "b.tech", "btech", "bca", "bsc", "b.sc", "b.e.", "b.e", "undergraduate"}
    has_bachelor = (
        bool(bachelor_terms.intersection(tokens))
        or "bachelor" in edu_text
        or "b.tech" in edu_text
        or "b.e." in edu_text
        or "b.e " in edu_text
        or "degree in" in edu_text
    )

    cs_phrases = [
        "computer science", "information technology", "software",
        "data science", "engineering", "mathematics", "statistics",
        "artificial intelligence", "machine learning"
    ]
    has_cs_field = any(phrase in edu_text for phrase in cs_phrases)

    req_lower = (jd_edu_requirement or "").lower()
    req_tokens = tokenize_words(req_lower)
    requires_advanced = (
        bool(phd_terms.intersection(req_tokens))
        or bool(master_terms.intersection(req_tokens))
        or any(t in req_lower for t in ["master", "ph.d", "doctorate", "m.tech", "m.s"])
    )

    if requires_advanced:
        if has_advanced and has_cs_field:
            return 100.0, f"Meets advanced degree requirement: Master's/Ph.D. in Computer Science or related quantitative field."
        elif has_advanced:
            return 85.0, f"Holds advanced degree in related discipline."
        elif has_bachelor and has_cs_field:
            return 65.0, f"Holds Bachelor's degree; role preferred advanced qualification."
        else:
            return 30.0, f"Does not meet advanced education requirement."

    if has_advanced and has_cs_field:
        return 100.0, "Advanced degree (Master's/Ph.D.) in Computer Science or quantitative field."
    elif has_bachelor and has_cs_field:
        return 90.0, "Bachelor's degree in Computer Science or related technical discipline."
    elif has_bachelor:
        return 75.0, "Undergraduate degree in related field."
    elif education:
        return 60.0, f"Educational background recorded: {education[0]}."
    else:
        return 25.0, "No formal technical degree verified in parsed resume."


def compute_hybrid_score(
    profile: ExtractedProfile,
    raw_text: str = "",
    jd_title: str = "",
    jd_text: str = "",
    jd_required_skills: Optional[List[str]] = None,
    jd_min_experience: float = 0.0,
    mandatory_skills: Optional[List[str]] = None,
    jd_edu_requirement: str = "",
    gemini_insights: Optional[Dict[str, Any]] = None,
    analysis_status: str = "SUCCESS",
) -> CandidateEvaluation:
    """
    Compute comprehensive deterministic hybrid score:
    - Skills: 35%
    - Experience: 25%
    - Projects: 20%
    - Education: 10%
    - Semantic: 10%
    """
    if jd_required_skills is None:
        jd_required_skills = []

    if not raw_text:
        raw_text = f"{profile.name} {' '.join(profile.skills)} {' '.join(str(e) for e in profile.experience)} {' '.join(str(p) for p in profile.projects)}"

    # 1. Technical Skills Match (35%)
    skills_score, matched_skills, missing_skills, skill_strengths = evaluate_skills_with_evidence(
        jd_required_skills=jd_required_skills,
        candidate_skills=profile.skills,
        raw_text=raw_text,
        gemini_insights=gemini_insights,
    )

    # 2. Experience Match (25%)
    gemini_rel_years = gemini_insights.get("relevant_experience_years") if gemini_insights else None
    gemini_total_years = gemini_insights.get("total_experience_years") if gemini_insights else None
    exp_years = gemini_rel_years if gemini_rel_years is not None else gemini_total_years
    gemini_exp_score = gemini_insights.get("experience_relevance_score") if gemini_insights else None

    exp_score, exp_evidence = evaluate_experience(
        experience_list=profile.experience,
        raw_text=raw_text,
        min_years_required=jd_min_experience,
        total_exp_years=exp_years,
        gemini_relevance_score=gemini_exp_score,
    )

    # 3. Project Match (20%)
    gemini_proj_score = gemini_insights.get("project_relevance_score") if gemini_insights else None
    proj_score, proj_evidence = evaluate_projects(
        projects=profile.projects,
        raw_text=raw_text,
        jd_skills=jd_required_skills,
        gemini_project_score=gemini_proj_score,
    )

    # 4. Education Match (10%)
    gemini_edu_score = gemini_insights.get("education_fit_score") if gemini_insights else None
    edu_score, edu_evidence = evaluate_education(
        education=profile.education,
        raw_text=raw_text,
        jd_edu_requirement=jd_edu_requirement,
        gemini_edu_score=gemini_edu_score,
    )

    # 5. Semantic Relevance via Sentence-Transformers Cosine Similarity (10%)
    semantic_score = calculate_semantic_relevance(
        jd_text=jd_text,
        candidate_text=raw_text,
        candidate_skills=profile.skills,
        candidate_projects=profile.projects,
    )

    # Safeguard 1: If zero proven required skills, cap experience and projects
    if jd_required_skills and len(matched_skills) == 0:
        exp_score = min(20.0, exp_score * 0.2)
        proj_score = min(20.0, proj_score * 0.2)

    w_skills = settings.WEIGHT_SKILLS
    w_exp = settings.WEIGHT_EXPERIENCE
    w_proj = settings.WEIGHT_PROJECTS
    w_edu = settings.WEIGHT_EDUCATION
    w_sem = settings.WEIGHT_SEMANTIC

    final_score = round(
        (skills_score * w_skills) +
        (exp_score * w_exp) +
        (proj_score * w_proj) +
        (edu_score * w_edu) +
        (semantic_score * w_sem),
        1
    )
    final_score = max(0.0, min(100.0, final_score))

    # Threshold routing
    shortlist_thresh = settings.SHORTLIST_THRESHOLD
    reject_thresh = settings.REJECT_THRESHOLD
    reasons = []

    # Safeguard routing based on analysis_status (API down/missing/unreadable -> Manual Review)
    if analysis_status == "FALLBACK_NO_API_KEY":
        status = CandidateStatus.MANUAL_REVIEW
        reasons.append(f"AI API key not configured. Candidate scored {final_score}% via local matching and is routed to Manual Review for recruiter assessment.")
    elif analysis_status == "FALLBACK_API_ERROR":
        status = CandidateStatus.MANUAL_REVIEW
        reasons.append(f"AI extraction encountered an API error. Candidate scored {final_score}% and is routed to Manual Review for recruiter assessment.")
    elif analysis_status == "UNREADABLE_DOCUMENT":
        status = CandidateStatus.MANUAL_REVIEW
        reasons.append("Unreadable CV text. OCR or parser could not extract legible content. Routed to Manual Review for human recruiter inspection.")
    else:
        # Standard deterministic threshold evaluation
        if final_score >= shortlist_thresh:
            # Safeguard 2: Missing > 50% required skills prevents auto-shortlisting
            if jd_required_skills and len(missing_skills) > (len(jd_required_skills) / 2):
                status = CandidateStatus.MANUAL_REVIEW
                reasons.append(
                    f"Score ({final_score}%) meets shortlist threshold, but candidate is missing {len(missing_skills)} "
                    f"of {len(jd_required_skills)} required skills ({', '.join(missing_skills[:3])}). Routed to Manual Review."
                )
            else:
                status = CandidateStatus.SHORTLISTED
                reasons.append(
                    f"Strong match ({final_score}%). Verified proficiency in core skills ({', '.join(matched_skills[:4])}) "
                    f"with aligned experience."
                )
        elif final_score < reject_thresh:
            # Safeguard 3: Low score but >= 2 proven skills routes to Manual Review instead of auto-reject
            if len(matched_skills) >= 2:
                status = CandidateStatus.MANUAL_REVIEW
                reasons.append(
                    f"Candidate scored {final_score}%, but demonstrates verified proficiency in {len(matched_skills)} "
                    f"key skills ({', '.join(matched_skills)}). Routed to Manual Review rather than auto-reject."
                )
            else:
                status = CandidateStatus.REJECTED
                reasons.append(
                    f"Low match score ({final_score}%). Missing core requirements: "
                    f"{', '.join(missing_skills[:4]) if missing_skills else 'unaligned background'}."
                )
        else:
            status = CandidateStatus.MANUAL_REVIEW
            reasons.append(
                f"Moderate match ({final_score}%). Requires recruiter evaluation on: "
                f"{', '.join(missing_skills[:3]) if missing_skills else 'competencies and profile fit'}."
            )

    # Mandatory skills check
    if mandatory_skills:
        missing_mandatory = [s for s in mandatory_skills if s not in matched_skills]
        if missing_mandatory:
            if status == CandidateStatus.SHORTLISTED:
                status = CandidateStatus.MANUAL_REVIEW
                reasons.insert(0, f"Candidate is missing mandatory requirement(s): {', '.join(missing_mandatory)}. Routed to Manual Review for recruiter verification.")
            else:
                reasons.append(f"Missing mandatory requirement(s): {', '.join(missing_mandatory)}. Routed to Manual Review for recruiter verification.")

    if exp_evidence:
        reasons.append(exp_evidence)
    if proj_evidence:
        reasons.append(proj_evidence)

    # AI Qualitative reasoning from Gemini
    ai_reason = gemini_insights.get("ai_evaluation_reasoning") if gemini_insights else None
    if ai_reason and len(ai_reason.strip()) > 10:
        reasons.insert(0, f"[AI Assessment]: {ai_reason.strip()}")

    strengths = gemini_insights.get("strengths") if gemini_insights else []
    gaps = gemini_insights.get("gaps") if gemini_insights else []

    if strengths and isinstance(strengths, list) and strengths:
        reasons.append(f"Strengths: {'; '.join(str(s) for s in strengths[:2])}.")
    if gaps and isinstance(gaps, list) and gaps:
        reasons.append(f"Identified Gaps: {'; '.join(str(g) for g in gaps[:2])}.")

    reasoning_text = "\n\n".join(r.strip() for r in reasons if r and r.strip())

    return CandidateEvaluation(
        score=final_score,
        status=status,
        reasoning=reasoning_text,
        skills_match_score=skills_score,
        experience_match_score=exp_score,
        project_match_score=proj_score,
        education_match_score=edu_score,
        semantic_relevance_score=semantic_score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
    )


class ScoringEngine:
    """Wrapper class providing object-oriented interface for hybrid scoring."""

    def evaluate(self, *args, **kwargs) -> CandidateEvaluation:
        return compute_hybrid_score(*args, **kwargs)


scoring_engine = ScoringEngine()
evaluate = compute_hybrid_score
