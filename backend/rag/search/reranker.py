"""Cross-Encoder / Legal Reranker Module with Statutory Confidence Scoring."""

import re
from typing import List, Dict, Any, Tuple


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
    and cross-lingual relevance, outputting normalized confidence scores."""

    @classmethod
    def score_candidate(cls, query: str, chunk: Dict[str, Any], initial_rank_score: float) -> float:
        """Scores candidate chunk based on exact section/case match, statutory title match,
        distinctive topic tag alignment, and query overlap."""
        q_lower = query.lower()
        q_tokens = [
            w for w in re.findall(r"[a-z0-9]+", q_lower)
            if (len(w) > 2 or w.isdigit()) and w not in _GENERIC_LEGAL_STOPWORDS
        ]
        q_token_set = set(q_tokens)

        chunk_text = chunk["chunk_text"].lower()
        act = chunk["act"].lower()
        section = (chunk.get("section") or "").lower()
        heading = (chunk.get("clause_heading") or "").lower()

        # Base score from RRF retrieval rank (normalized)
        score = initial_rank_score * 0.45

        # 1. Exact section/article numbers mentioned in query (handles multi-section headers like "164 & 166")
        sec_numbers = re.findall(r"\b\d+[a-z]?\b", section)
        if sec_numbers and any(re.search(rf"\b{re.escape(num)}\b", q_lower) for num in sec_numbers):
            # Avoid boosting judgment year/SCC volume numbers like "(2020) 14 SCC 232" unless full citation is queried
            if chunk.get("doc_type") != "JUDGMENT" or section in q_lower:
                score += 0.30

        # 2. Exact Act / Case title or distinctive title token match
        short_code = (chunk.get("short_code") or "").lower()
        act_tokens = [
            w for w in re.findall(r"[a-z0-9]+", act)
            if len(w) > 3 and w not in _GENERIC_LEGAL_STOPWORDS
        ]
        if short_code and short_code not in {"proc", "case_law"} and re.search(rf"\b{re.escape(short_code)}\b", q_lower):
            score += 0.22
        elif act_tokens:
            matched_act = sum(1 for t in act_tokens if t in q_token_set or t in q_lower)
            if matched_act >= 2 or (chunk.get("doc_type") == "JUDGMENT" and matched_act >= 1 and act.split(" v.")[0] in q_lower):
                score += 0.28
            elif matched_act == 1:
                score += 0.12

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
            score += 0.22 * (matched_heading / len(heading_words))

        # 4. Topic tags match: full tag phrase boost vs distinctive token overlap
        tags = [str(tag).lower() for tag in chunk.get("topic_tags", [])]
        if any(tag in q_lower for tag in tags if len(tag) > 3):
            score += 0.24
        elif tags and q_token_set:
            tag_tokens = {
                tw for tag in tags
                for tw in re.findall(r"[a-z0-9]+", tag)
                if len(tw) > 3 and tw not in _GENERIC_LEGAL_STOPWORDS
            }
            if tag_tokens:
                tag_hits = len(tag_tokens & q_token_set)
                score += 0.18 * min(1.0, tag_hits / 2.0)

        # 5. Query distinctive term coverage in chunk text
        if q_tokens:
            matched_body = sum(
                1 for w in q_tokens
                if w in chunk_text or (len(w) >= 5 and w[:5] in chunk_text)
            )
            score += 0.16 * min(1.0, matched_body / max(2, len(q_tokens)))

        return min(round(score, 4), 1.0)

    @classmethod
    def rerank(
        cls,
        query: str,
        candidates: List[Tuple[Dict[str, Any], float]],
        top_n: int = 6,
    ) -> List[Tuple[Dict[str, Any], float]]:
        """Reranks candidate list and returns top_n items sorted by score descending."""
        if not candidates:
            return []

        rescored = []
        for chunk, initial_score in candidates:
            final_score = cls.score_candidate(query, chunk, initial_score)
            rescored.append((chunk, final_score))

        rescored.sort(key=lambda x: x[1], reverse=True)
        return rescored[:top_n]
