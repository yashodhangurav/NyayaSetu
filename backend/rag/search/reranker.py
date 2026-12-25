"""Cross-Encoder / Legal Reranker Module with Statutory Confidence Scoring."""

import re
from typing import List, Dict, Any, Optional, Tuple

from rag.search.legal_grounding import (
    JurisdictionContext,
    classify_authority_tier,
    extract_section_identifiers,
    is_national_jurisdiction,
    normalize_state_name,
    score_section_precision,
)


_GENERIC_LEGAL_STOPWORDS = {
    "india", "indian", "karnataka", "union", "central", "state", "states",
    "protection", "rights", "right", "court", "courts", "order", "orders",
    "section", "sections", "article", "articles", "women", "woman", "act",
    "acts", "code", "rules", "claim", "claims", "legal", "law", "laws",
    "person", "persons", "under", "other", "notice", "cases", "case",
    "period", "public", "private", "general", "procedure", "amendment",
    "special", "citizen", "citizens", "statutory", "provision", "provisions",
    "issue", "holding", "ratio", "landmark", "judgment", "supreme", "high",
    "what", "when", "where", "which", "should", "would", "could", "have",
    "with", "from", "that", "this", "their", "there", "about", "after",
    "before", "without", "against", "between", "under", "into", "over",
}


class LegalReranker:
    """Reranks retrieved candidate chunks based on statutory alignment, section precision,
    authority tier, jurisdiction fit, and recency."""

    @classmethod
    def score_candidate(
        cls,
        query: str,
        chunk: Dict[str, Any],
        initial_rank_score: float,
        *,
        original_query: Optional[str] = None,
        jurisdiction_ctx: Optional[JurisdictionContext] = None,
    ) -> float:
        """Scores candidate chunk based on exact section/case match, authority tier,
        jurisdiction alignment, recency, and query overlap."""
        exact_q = (original_query or query).lower()
        q_lower = query.lower()
        q_tokens = [
            w for w in re.findall(r"[a-z0-9]+", q_lower)
            if (len(w) > 2 or w.isdigit()) and w not in _GENERIC_LEGAL_STOPWORDS
        ]
        exact_tokens = {
            w for w in re.findall(r"[a-z0-9]+", exact_q)
            if (len(w) > 2 or w.isdigit()) and w not in _GENERIC_LEGAL_STOPWORDS
        }
        q_token_set = set(q_tokens)

        chunk_text = chunk["chunk_text"].lower()
        act = chunk["act"].lower()
        section = (chunk.get("section") or "").lower()
        heading = (chunk.get("clause_heading") or "").lower()

        # Base score from RRF retrieval rank (normalized)
        score = initial_rank_score * 0.42

        # 1. Strict section/article precision scored on the user's original query
        #    (treats Section 194, 194B, 194C, 194D as strictly distinct provisions)
        exact_sec_ids = extract_section_identifiers(exact_q)
        sec_adj = score_section_precision(exact_sec_ids, section, chunk.get("doc_type"))
        if sec_adj == 0.0 and not exact_sec_ids:
            exp_sec_ids = extract_section_identifiers(q_lower)
            exp_adj = score_section_precision(exp_sec_ids, section, chunk.get("doc_type"))
            if exp_adj > 0:
                sec_adj = 0.16
        score += sec_adj

        # 2. Exact Act / Case title or distinctive title token match
        short_code = (chunk.get("short_code") or "").lower()
        act_tokens = [
            w for w in re.findall(r"[a-z0-9]+", act)
            if len(w) > 3 and w not in _GENERIC_LEGAL_STOPWORDS
        ]
        if short_code and short_code not in {"proc", "case_law"} and re.search(rf"\b{re.escape(short_code)}\b", exact_q):
            score += 0.20
        elif act_tokens:
            matched_act = sum(1 for t in act_tokens if t in exact_tokens or t in q_token_set)
            if matched_act >= 2 or (chunk.get("doc_type") == "JUDGMENT" and matched_act >= 1 and act.split(" v.")[0] in exact_q):
                score += 0.24
            elif matched_act == 1:
                score += 0.10

        # 3. Heading keyword alignment (distinctive words only)
        heading_words = [
            w for w in re.findall(r"[a-z0-9]+", heading)
            if len(w) > 3 and w not in _GENERIC_LEGAL_STOPWORDS
        ]
        if heading_words and q_tokens:
            matched_heading = sum(
                1 for w in heading_words
                if w in q_token_set or any(qw.startswith(w[:4]) or w.startswith(qw[:4]) for qw in q_tokens if len(qw) >= 4)
            )
            score += 0.20 * (matched_heading / len(heading_words))

        # 4. Topic tags match: exact phrase boost vs distinctive token overlap
        tags = [str(tag).lower() for tag in chunk.get("topic_tags", [])]
        if any(tag in exact_q for tag in tags if len(tag) > 3):
            score += 0.22
        elif tags and q_token_set:
            tag_tokens = {
                tw for tag in tags
                for tw in re.findall(r"[a-z0-9]+", tag)
                if len(tw) > 3 and tw not in _GENERIC_LEGAL_STOPWORDS
            }
            if tag_tokens:
                tag_hits = len(tag_tokens & q_token_set)
                score += 0.14 * min(1.0, tag_hits / 2.0)

        # 5. Query distinctive term coverage in chunk text
        if q_tokens:
            matched_body = sum(
                1 for w in q_tokens
                if w in chunk_text or (len(w) >= 5 and w[:5] in chunk_text)
            )
            score += 0.14 * min(1.0, matched_body / max(2, len(q_tokens)))

        # 6. Authority tier, applicability (in_force & recency), and jurisdiction fit
        _, auth_weight = classify_authority_tier(chunk)
        score += (auth_weight - 0.56) * 0.18

        if chunk.get("in_force") is False:
            score -= 0.45

        eff_date = str(chunk.get("effective_date") or "")
        if eff_date >= "2023-01-01":
            score += 0.04
        elif eff_date >= "2019-01-01":
            score += 0.02

        if jurisdiction_ctx and jurisdiction_ctx.target_state:
            c_state = normalize_state_name(chunk.get("jurisdiction"))
            if c_state == jurisdiction_ctx.target_state:
                score += 0.08
            elif is_national_jurisdiction(chunk.get("jurisdiction")):
                score += 0.03

        return max(0.0, min(round(score, 4), 1.0))

    @classmethod
    def rerank(
        cls,
        query: str,
        candidates: List[Tuple[Dict[str, Any], float]],
        top_n: int = 6,
        *,
        original_query: Optional[str] = None,
        jurisdiction_ctx: Optional[JurisdictionContext] = None,
    ) -> List[Tuple[Dict[str, Any], float]]:
        """Reranks candidate list and returns top_n items sorted by score descending."""
        if not candidates:
            return []

        rescored = []
        for chunk, initial_score in candidates:
            final_score = cls.score_candidate(
                query,
                chunk,
                initial_score,
                original_query=original_query,
                jurisdiction_ctx=jurisdiction_ctx,
            )
            rescored.append((chunk, final_score))

        rescored.sort(key=lambda x: x[1], reverse=True)
        return rescored[:top_n]
