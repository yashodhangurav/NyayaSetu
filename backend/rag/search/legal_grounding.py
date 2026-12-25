"""Architectural Grounding, Jurisdiction, Section Disambiguation & Conflict Detection.

Provides shared domain-general logic across retrieval, reranking, citation validation,
and answer synthesis without hardcoding responses for individual questions.
"""

from dataclasses import dataclass, field
import re
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple


# Authoritative Indian States & UTs + major city aliases -> canonical state name
STATE_ALIASES: Dict[str, str] = {
    "andhra pradesh": "Andhra Pradesh",
    "visakhapatnam": "Andhra Pradesh",
    "vijayawada": "Andhra Pradesh",
    "arunachal pradesh": "Arunachal Pradesh",
    "assam": "Assam",
    "guwahati": "Assam",
    "bihar": "Bihar",
    "patna": "Bihar",
    "chandigarh": "Chandigarh",
    "chhattisgarh": "Chhattisgarh",
    "raipur": "Chhattisgarh",
    "delhi": "Delhi",
    "new delhi": "Delhi",
    "nct of delhi": "Delhi",
    "goa": "Goa",
    "panaji": "Goa",
    "gujarat": "Gujarat",
    "ahmedabad": "Gujarat",
    "surat": "Gujarat",
    "vadodara": "Gujarat",
    "haryana": "Haryana",
    "gurugram": "Haryana",
    "gurgaon": "Haryana",
    "faridabad": "Haryana",
    "himachal pradesh": "Himachal Pradesh",
    "shimla": "Himachal Pradesh",
    "jammu and kashmir": "Jammu and Kashmir",
    "srinagar": "Jammu and Kashmir",
    "jharkhand": "Jharkhand",
    "ranchi": "Jharkhand",
    "karnataka": "Karnataka",
    "bengaluru": "Karnataka",
    "bangalore": "Karnataka",
    "mysuru": "Karnataka",
    "mysore": "Karnataka",
    "belagavi": "Karnataka",
    "mangaluru": "Karnataka",
    "hubballi": "Karnataka",
    "bbmp": "Karnataka",
    "bhoomi": "Karnataka",
    "kaveri": "Karnataka",
    "e-swathu": "Karnataka",
    "sakala": "Karnataka",
    "kerala": "Kerala",
    "kochi": "Kerala",
    "thiruvananthapuram": "Kerala",
    "madhya pradesh": "Madhya Pradesh",
    "bhopal": "Madhya Pradesh",
    "indore": "Madhya Pradesh",
    "maharashtra": "Maharashtra",
    "mumbai": "Maharashtra",
    "pune": "Maharashtra",
    "nagpur": "Maharashtra",
    "thane": "Maharashtra",
    "manipur": "Manipur",
    "meghalaya": "Meghalaya",
    "mizoram": "Mizoram",
    "nagaland": "Nagaland",
    "odisha": "Odisha",
    "bhubaneswar": "Odisha",
    "puducherry": "Puducherry",
    "punjab": "Punjab",
    "ludhiana": "Punjab",
    "amritsar": "Punjab",
    "rajasthan": "Rajasthan",
    "jaipur": "Rajasthan",
    "jodhpur": "Rajasthan",
    "sikkim": "Sikkim",
    "tamil nadu": "Tamil Nadu",
    "chennai": "Tamil Nadu",
    "coimbatore": "Tamil Nadu",
    "madurai": "Tamil Nadu",
    "telangana": "Telangana",
    "hyderabad": "Telangana",
    "tripura": "Tripura",
    "uttar pradesh": "Uttar Pradesh",
    "lucknow": "Uttar Pradesh",
    "noida": "Uttar Pradesh",
    "ghaziabad": "Uttar Pradesh",
    "varanasi": "Uttar Pradesh",
    "uttarakhand": "Uttarakhand",
    "dehradun": "Uttarakhand",
    "west bengal": "West Bengal",
    "kolkata": "West Bengal",
}

NATIONAL_JURISDICTION_MARKERS = (
    "india",
    "union of india",
    "central",
    "supreme court",
    "bharat",
)

STATE_DELEGATED_TOPIC_PATTERNS = (
    r"\bcompounding\b",
    r"\bstate\s+(?:notification|gazette|rule|rules|amendment|fine|fee)\b",
    r"\bstamp\s+duty\b",
    r"\bregistration\s+fee\b",
    r"\b(?:khata|pahani|rtc|phodi|durasti|mutation|patta|khasra|khatauni)\b",
    r"\b(?:rent\s+control|rent\s+act|municipal|panchayat|bylaws?)\b",
    r"\bcircle\s+rate\b|\bguidance\s+value\b",
)

# Authority tiers from highest to lowest legal precedence
AUTHORITY_TIER_WEIGHTS: Dict[str, Tuple[str, float]] = {
    "CONSTITUTION": ("CONSTITUTION", 1.00),
    "SUPREME_COURT": ("SUPREME_COURT", 0.94),
    "HIGH_COURT": ("HIGH_COURT", 0.88),
    "CENTRAL_STATUTE": ("CENTRAL_STATUTE", 0.86),
    "STATE_STATUTE": ("STATE_STATUTE", 0.82),
    "NOTIFICATION": ("NOTIFICATION", 0.80),
    "RULE": ("RULE", 0.78),
    "PROCEDURE": ("PROCEDURE", 0.68),
    "GLOSSARY": ("GLOSSARY", 0.56),
}


@dataclass
class JurisdictionContext:
    """Resolved jurisdiction intent for a legal query."""

    target_state: Optional[str] = None
    explicit_jurisdiction: Optional[str] = None
    needs_state_specific_rules: bool = False
    is_central_only_request: bool = False


def normalize_state_name(value: Optional[str]) -> Optional[str]:
    """Normalize a state/city/jurisdiction string to a canonical Indian state name when applicable."""
    if not value:
        return None
    cleaned = value.strip().lower()
    if not cleaned or any(m == cleaned for m in ("india", "union of india", "central", "india (central)")):
        return None
    # Strip trailing qualifiers like "(state)"
    cleaned_core = re.sub(r"\s*\([^)]*\)\s*", " ", cleaned).strip()
    if cleaned_core in STATE_ALIASES:
        return STATE_ALIASES[cleaned_core]
    for alias, canonical in STATE_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", cleaned):
            return canonical
    return None


def detect_jurisdiction_context(
    query: str,
    explicit_jurisdiction: Optional[str] = None,
) -> JurisdictionContext:
    """Detect target Indian state/UT and whether the query relies on state-delegated rules."""
    q_lower = query.lower()
    explicit_clean = (explicit_jurisdiction or "").strip()
    target_state = normalize_state_name(explicit_clean)
    is_central_only = explicit_clean.lower() in {"india", "union of india", "central", "india (central)"}

    if not target_state:
        # Scan longest aliases first (e.g., "andhra pradesh" before "pradesh", "new delhi" before "delhi")
        for alias in sorted(STATE_ALIASES.keys(), key=len, reverse=True):
            if re.search(rf"\b{re.escape(alias)}\b", q_lower):
                target_state = STATE_ALIASES[alias]
                break

    needs_state = bool(target_state) or any(
        re.search(pat, q_lower) for pat in STATE_DELEGATED_TOPIC_PATTERNS
    )
    return JurisdictionContext(
        target_state=target_state,
        explicit_jurisdiction=explicit_clean or None,
        needs_state_specific_rules=needs_state,
        is_central_only_request=is_central_only and not target_state,
    )


def is_national_jurisdiction(chunk_jurisdiction: Optional[str]) -> bool:
    """Return True if a chunk applies across India (Central law / Constitution / SC precedent)."""
    j = (chunk_jurisdiction or "").strip().lower()
    if not j:
        return True
    if normalize_state_name(j):
        return False
    return any(marker in j for marker in NATIONAL_JURISDICTION_MARKERS)


def chunk_matches_jurisdiction(chunk_jurisdiction: Optional[str], ctx: JurisdictionContext) -> bool:
    """Determine whether a chunk is legally eligible under the resolved jurisdiction context.

    Prevents leaking State A's statutes/procedures into queries targeting State B,
    and excludes state-only statutes when Central-only law is explicitly requested.
    """
    chunk_state = normalize_state_name(chunk_jurisdiction)
    if ctx.target_state:
        if chunk_state:
            return chunk_state == ctx.target_state
        return is_national_jurisdiction(chunk_jurisdiction)

    if ctx.is_central_only_request:
        return is_national_jurisdiction(chunk_jurisdiction)

    # No state specified by user -> admit both Central laws and available state docs
    return True


def extract_section_identifiers(text: Optional[str]) -> Set[str]:
    """Extract normalized section/article/order identifiers keeping alphanumeric suffixes distinct.

    Examples:
        "Section 194, 194C & 194D" -> {"194", "194c", "194d"}
        "Section 13B(2)" -> {"13b"}
        "Sections 184 (except first clause), 194D" -> {"184", "194d"}
        "Article 21" -> {"21"}
    """
    if not text:
        return set()
    lowered = re.sub(r"\([^)]{1,45}\)", "", text.lower())
    ids: Set[str] = set()

    # Match explicit "Section(s) X, Y & Z" or "Sec. X" or "Article(s) X"
    for group in re.findall(
        r"\b(?:sections?|secs?\.?|articles?|arts?\.?)\s+([0-9]+[a-z]?(?:\s*(?:,|&|and|/|to|-|–)\s*[0-9]+[a-z]?)*)",
        lowered,
    ):
        for tok in re.findall(r"\b([0-9]+[a-z]?)\b", group):
            ids.add(tok)

    # Also handle standalone section headers like "194D" or "138 & 142"
    if re.fullmatch(r"[\s0-9a-z,&/\-–]+", lowered.strip()):
        for tok in re.findall(r"\b([0-9]+[a-z]?)\b", lowered):
            ids.add(tok)

    return ids


def split_section_root(sec_id: str) -> Tuple[str, str]:
    """Split '194d' into ('194', 'd') and '194' into ('194', '')."""
    m = re.match(r"^(\d+)([a-z]*)$", sec_id.lower().strip())
    if not m:
        return sec_id.lower().strip(), ""
    return m.group(1), m.group(2)


def score_section_precision(
    query_section_ids: Set[str],
    chunk_section_text: Optional[str],
    doc_type: Optional[str] = None,
) -> float:
    """Return a bounded score adjustment in [-0.28, +0.36] enforcing strict section distinction.

    Treats Section 194, Section 194B, Section 194C, and Section 194D as strictly distinct.
    """
    if not query_section_ids or not chunk_section_text:
        return 0.0
    if (doc_type or "").upper() == "JUDGMENT":
        # Judgment citations contain years/volume numbers like (2020) 14 SCC 232; do not confuse with statutory sections
        return 0.0

    chunk_ids = extract_section_identifiers(chunk_section_text)
    if not chunk_ids:
        return 0.0

    # Exact alphanumeric section match (e.g. "194d" == "194d" or "194" == "194")
    if query_section_ids & chunk_ids:
        return 0.36

    # Same numeric root with DIFFERENT letter suffix (e.g. query asks 194D, chunk is 194 or 194C)
    q_roots = {split_section_root(q)[0] for q in query_section_ids}
    c_roots = {split_section_root(c)[0] for c in chunk_ids}
    if q_roots & c_roots:
        return -0.28

    return 0.0


def classify_authority_tier(chunk: Dict[str, Any]) -> Tuple[str, float]:
    """Classify a retrieved chunk's legal authority tier and normalized precedence weight."""
    doc_type = (chunk.get("doc_type") or chunk.get("source_type") or "STATUTE").upper()
    act = (chunk.get("act") or chunk.get("source_title") or "").lower()
    short_code = (chunk.get("short_code") or "").upper()
    jurisdiction = (chunk.get("jurisdiction") or "").lower()
    clause = (chunk.get("clause_heading") or "").lower()

    if short_code == "CONST" or "constitution of india" in act:
        return AUTHORITY_TIER_WEIGHTS["CONSTITUTION"]
    if doc_type in ("JUDGMENT", "COURT_JUDGMENT") or "supreme court" in (chunk.get("chapter") or "").lower():
        if "high court" in (chunk.get("chapter") or "").lower():
            return AUTHORITY_TIER_WEIGHTS["HIGH_COURT"]
        return AUTHORITY_TIER_WEIGHTS["SUPREME_COURT"]
    if doc_type in ("NOTIFICATION", "GAZETTE_NOTIFICATION") or "notification" in clause:
        return AUTHORITY_TIER_WEIGHTS["NOTIFICATION"]
    if doc_type == "RULE" or "rules," in act or act.endswith("rules"):
        return AUTHORITY_TIER_WEIGHTS["RULE"]
    if doc_type == "PROCEDURE" or short_code == "PROC":
        if "legal term:" in act or "glossary" in (chunk.get("topic_tags") or []):
            return AUTHORITY_TIER_WEIGHTS["GLOSSARY"]
        return AUTHORITY_TIER_WEIGHTS["PROCEDURE"]
    if normalize_state_name(jurisdiction):
        return AUTHORITY_TIER_WEIGHTS["STATE_STATUTE"]
    return AUTHORITY_TIER_WEIGHTS["CENTRAL_STATUTE"]


def analyze_grounding_and_conflicts(
    query: str,
    retrieved_chunks: List[Dict[str, Any]],
    jurisdiction_ctx: JurisdictionContext,
    outdated_candidates: Optional[List[Dict[str, Any]]] = None,
    legacy_concordance_detected: Optional[str] = None,
) -> Dict[str, Any]:
    """Analyze jurisdiction coverage, repealed/conflicting provisions, and penalty vs compounding distinction."""
    conflict_warnings: List[str] = []
    outdated_notices: List[str] = []

    if legacy_concordance_detected:
        outdated_notices.append(
            f"Legacy statutory reference detected ({legacy_concordance_detected}). "
            "New criminal laws (BNS/BNSS/BSA 2023) commenced on 1 July 2024; earlier IPC/CrPC/IEA provisions "
            "govern offences or proceedings instituted prior to that date under statutory savings clauses."
        )

    for out_chunk in outdated_candidates or []:
        if out_chunk.get("in_force") is False or out_chunk.get("repealed_by"):
            act_name = out_chunk.get("act") or out_chunk.get("source_title") or "Earlier provision"
            sec = out_chunk.get("section") or out_chunk.get("section_number") or ""
            rep = out_chunk.get("repealed_by") or "successor legislation"
            outdated_notices.append(
                f"{act_name} ({sec}) has been repealed/replaced by {rep}."
            )

    # Check if retrieved chunks for the same Act+Section conflict across effective dates or in_force flags
    seen_versions: Dict[str, Set[str]] = {}
    combined_text_parts: List[str] = []
    has_matching_state_chunk = False
    for chunk in retrieved_chunks:
        title = (chunk.get("source_title") or chunk.get("act") or "").strip()
        sec = (chunk.get("section_number") or chunk.get("section") or "").strip()
        eff = str(chunk.get("effective_date") or chunk.get("document_version") or "").strip()
        key = f"{title}::{sec}".lower()
        if eff:
            seen_versions.setdefault(key, set()).add(eff)
        combined_text_parts.append(
            f"{title} {sec} {chunk.get('clause_heading') or ''} {chunk.get('chunk_text') or ''}".lower()
        )
        chunk_state = normalize_state_name(chunk.get("jurisdiction"))
        if jurisdiction_ctx.target_state and chunk_state == jurisdiction_ctx.target_state:
            has_matching_state_chunk = True

    for key, versions in seen_versions.items():
        if len(versions) > 1:
            conflict_warnings.append(
                f"Multiple effective versions retrieved for {key} ({', '.join(sorted(versions))}); verify the applicable date."
            )

    combined_text = " ".join(combined_text_parts)
    has_statutory_penalty = bool(
        re.search(r"\b(?:statutory\s+fine|punishable\s+with|imprisonment|penalty\s+of|disqualified)\b", combined_text)
    )
    has_compounding_delegation = bool(
        re.search(r"\b(?:compound(?:ing|ed)?|section\s+200|state\s+government,\s+by\s+notification|official\s+gazette)\b", combined_text)
    )
    distinguishes_compounding = has_statutory_penalty and has_compounding_delegation
    if distinguishes_compounding:
        conflict_warnings.append(
            "Statutory penalty vs. State compounding fee: Central statute sets the maximum statutory fine/disqualification, "
            "while actual spot/e-challan compounding amounts are notified separately by each State Government."
        )

    # Jurisdiction gap notice when user needs state-specific info not present in KB
    jurisdiction_notice: Optional[str] = None
    if jurisdiction_ctx.target_state and not has_matching_state_chunk:
        jurisdiction_notice = (
            f"The knowledge base does not contain state-specific notifications, rules, or compounding fee schedules for "
            f"{jurisdiction_ctx.target_state}. Only applicable Central / national provisions are shown below; verify "
            f"{jurisdiction_ctx.target_state} state Gazette notifications before relying on local fees or procedures."
        )
    elif jurisdiction_ctx.needs_state_specific_rules and not jurisdiction_ctx.target_state:
        # User asked about compounding/state rules without specifying a state
        if distinguishes_compounding or any(
            re.search(pat, query.lower()) for pat in STATE_DELEGATED_TOPIC_PATTERNS
        ):
            jurisdiction_notice = (
                "Applicable rules or compounding amounts vary by State Government notification. "
                "Specify your state or union territory to check jurisdiction-specific applicability."
            )

    conflict_warnings = list(dict.fromkeys(outdated_notices + conflict_warnings))
    return {
        "jurisdiction_notice": jurisdiction_notice,
        "conflict_warnings": conflict_warnings,
        "outdated_notices": outdated_notices,
        "distinguishes_compounding": distinguishes_compounding,
        "has_matching_state_chunk": has_matching_state_chunk,
    }


def extract_official_portals(chunks: Iterable[Dict[str, Any]]) -> List[str]:
    """Extract verified official .gov.in / .nic.in portal URLs present in retrieved chunks."""
    urls: List[str] = []
    for chunk in chunks:
        src_url = (chunk.get("official_source_url") or chunk.get("source_url") or "").strip()
        if src_url and re.search(r"https?://[^\s)]*(?:\.gov\.in|\.nic\.in)", src_url, re.I):
            urls.append(src_url.rstrip(".,;)"))
        text = chunk.get("chunk_text") or ""
        for match in re.findall(r"https?://[^\s)]+(?:\.gov\.in|\.nic\.in)[^\s),]*", text, re.I):
            urls.append(match.rstrip(".,;)"))
        for bare in re.findall(r"\b(?:[a-z0-9-]+\.)+(?:gov|nic)\.in\b", text, re.I):
            candidate = f"https://{bare.lower()}"
            if not any(bare.lower() in existing.lower() for existing in urls):
                urls.append(candidate)
    return list(dict.fromkeys(urls))
