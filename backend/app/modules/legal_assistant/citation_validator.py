"""Citation Validation Engine.

Strictly verifies that every cited legal section, Bare Act, or judgment
originates from authentic, retrieved records in the curated knowledge base.
Prunes or flags any attempted hallucinations.
"""

import re
from typing import Any, Dict, List, Optional, Set, Tuple

from app.core.logging import logger
from app.modules.legal_assistant.schemas import CitationItem
from rag.search.legal_grounding import classify_authority_tier, extract_section_identifiers


# Stop words are ignored only for the claim-support heuristic; they are never used
# to rewrite or weaken retrieved statutory text.
_CLAIM_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can", "could",
    "for", "from", "has", "have", "having", "he", "her", "here", "him", "his", "how",
    "in", "into", "is", "it", "its", "may", "might", "more", "must", "of", "on", "or",
    "our", "shall", "she", "should", "that", "the", "their", "them", "there", "these",
    "they", "this", "to", "under", "was", "we", "were", "what", "when", "where", "which",
    "who", "why", "will", "with", "would", "you", "your", "provides", "provides that",
    "law", "law provides", "section", "act", "acts", "legal", "provision", "provisions",
}

_META_CLAIM_MARKERS = (
    "no verified legal sources",
    "consult an empanelled advocate",
    "formal legal advice",
    "advocate-client relationship",
    "does not constitute",
    "high similarity score",
    "informational guidance",
    "provide additional matter facts",
    "please specify",
    "before i can explain",
    "हिंदी सारांश",
    "ಕನ್ನಡ ಸಾರಾಂಶ",
    " परामर्श करें",
    " ಸಂಪರ್ಕಿಸಿ",
)


def _provisions(text: str) -> Set[str]:
    mentions = set()
    cleaned = re.sub(r"\([^)]{1,45}\)", "", text.casefold())
    for kind, numbers in re.findall(
        r"\b(section(?:s)?|sec\.?|article(?:s)?|art\.?)\s+(\d+[a-z]?(?:\s*(?:,|&|and|to|-|–)\s*\d+[a-z]?)*)",
        cleaned,
    ):
        label = "article" if kind.startswith("art") else "section"
        mentions.update(f"{label} {n}" for n in re.findall(r"\d+[a-z]?", numbers))
    return mentions


class CitationValidator:
    """Post-generation statutory and judicial citation validator."""

    @classmethod
    def validate_and_filter_citations(
        cls,
        answer_text: str,
        claimed_references: List[Dict[str, Any]],
        retrieved_chunks: List[Dict[str, Any]],
    ) -> Tuple[List[CitationItem], List[str]]:
        """Cross-check all citations against actual retrieved source chunks.
        
        Returns:
            Tuple of (verified_citations, unverified_citations_detected)
        """
        authentic_sections: Set[str] = set()

        verified_citations: List[CitationItem] = []
        unverified_detected: List[str] = []
        seen_citations = set()

        # 2. Validate claimed references provided by LLM provider
        for ref in claimed_references:
            sec = (ref.get("section_or_paragraph") or "").strip()
            sec_lower = sec.lower()
            title = (ref.get("source_title") or "").strip()
            title_lower = title.lower()

            checksum = ref.get("content_checksum")
            matches = [
                chunk for chunk in retrieved_chunks
                if (title_lower or checksum)
                and (not title_lower or (chunk.get("source_title") or "").strip().lower() == title_lower)
                and (not sec_lower or (chunk.get("section_number") or "").strip().lower() == sec_lower)
                and (not checksum or chunk.get("content_checksum") == checksum)
            ]
            if len(matches) == 1:
                chunk = matches[0]
                key = chunk.get("content_checksum") or (title_lower, sec_lower)
                if key in seen_citations:
                    continue
                seen_citations.add(key)
                body = chunk.get("chunk_text") or ""
                provision = chunk.get("section_number") or ""
                if re.match(r"^\d", provision):
                    provision = f"Section {provision}"
                authentic_sections.update(_provisions(provision))
                authentic_sections.update(_provisions(body))
                snippet = chunk.get("relevant_text") or (body[:900] + "..." if len(body) > 900 else body)
                auth_level = chunk.get("authority_level")
                if not auth_level:
                    auth_level, _ = classify_authority_tier(chunk)
                verified_citations.append(CitationItem.model_validate({
                    **chunk,
                    "section_or_paragraph": chunk.get("section_number"),
                    "document_version": str(chunk.get("document_version") or chunk.get("version") or "1.0"),
                    "effective_date": chunk.get("effective_date"),
                    "authority_level": auth_level,
                    "relevant_text": snippet,
                    "is_verified_in_corpus": True,
                }))
            else:
                unverified_desc = f"{title} ({sec})" if sec else title
                unverified_detected.append(unverified_desc)
                logger.warning(f"Unverified citation detected and pruned: {unverified_desc}")

        # 3. Check for any hallucinated sections in answer text not present in retrieved context
        for mention in sorted(_provisions(answer_text) - authentic_sections):
            unverified_detected.append(f"{mention.capitalize()} (absent from cited passages)")

        return verified_citations, list(dict.fromkeys(unverified_detected))

    @classmethod
    def sanitize_answer_prose(cls, answer_text: str, unverified_citations: List[str]) -> str:
        """Sanitizes generated answer prose by neutralising any fabricated or unverified statutory mentions."""
        if not unverified_citations or not answer_text:
            return answer_text

        sanitized = answer_text
        for unverified in unverified_citations:
            match = re.search(r"Section\s+([0-9]+[a-z]?)", unverified, re.IGNORECASE)
            if match:
                sec_num = match.group(1)
                pattern = re.compile(rf"\b(section\s+{sec_num})\b", re.IGNORECASE)
                sanitized = pattern.sub(r"the relevant statutory provision", sanitized)

        return sanitized

    @staticmethod
    def split_claims(answer_text: str) -> List[str]:
        """Split generated prose into checkable claim-sized sentences."""
        if not answer_text:
            return []
        clean = re.sub(r"\*\*|__|`", "", answer_text)
        clean = re.sub(r"\s+", " ", clean)
        parts = re.split(r"(?<=[.!?।])\s+|\n+", clean)
        return [part.strip() for part in parts if part.strip()]

    @staticmethod
    def _content_tokens(text: str) -> Set[str]:
        tokens = re.findall(r"[\w]+", text.casefold(), flags=re.UNICODE)
        return {
            token for token in tokens
            if len(token) > 1
            and (token.isdigit() or token not in _CLAIM_STOP_WORDS)
        }

    @classmethod
    def verify_claim_support(
        cls,
        answer_text: str,
        retrieved_chunks: List[Dict[str, Any]],
        *,
        min_overlap: Optional[float] = None,
    ) -> Tuple[List[str], List[str], Dict[str, Any]]:
        """Check each substantive sentence against the retrieved source text.

        This is a conservative lexical support check, not legal reasoning. It is used
        to flag unsupported generation for review and to trigger abstention only when
        no verified citation exists. Retrieved text is always treated as data.
        """
        threshold = min_overlap if min_overlap is not None else 0.25
        claims = cls.split_claims(answer_text)
        if not claims:
            return [], [], {"claim_count": 0, "support_ratio": 1.0, "threshold": threshold}

        corpus_text = " ".join(
            " ".join(
                str(chunk.get(key) or "")
                for key in ("chunk_text", "relevant_text", "clause_heading", "source_title")
            )
            for chunk in retrieved_chunks
        )
        corpus_tokens = cls._content_tokens(corpus_text)
        corpus_stems = {tok[:5] for tok in corpus_tokens if len(tok) >= 5}
        supported: List[str] = []
        unsupported: List[str] = []
        for claim in claims:
            lowered = claim.casefold()
            if any(marker in lowered for marker in _META_CLAIM_MARKERS):
                continue
            tokens = cls._content_tokens(claim)
            if len(tokens) < 3:
                # Short transitions and citations carry no independent factual claim.
                continue
            matched = sum(
                1 for tok in tokens
                if tok in corpus_tokens or (len(tok) >= 5 and tok[:5] in corpus_stems)
            )
            overlap = matched / len(tokens)
            if overlap >= threshold:
                supported.append(claim)
            else:
                unsupported.append(claim)
                logger.warning("Unsupported generated claim flagged: %s", claim[:180])

        substantive = len(supported) + len(unsupported)
        ratio = len(supported) / substantive if substantive else 1.0
        return supported, unsupported, {
            "claim_count": substantive,
            "supported_claims": len(supported),
            "unsupported_claims": len(unsupported),
            "support_ratio": round(ratio, 4),
            "threshold": threshold,
        }
