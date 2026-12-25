"""Legal AI Assistant Orchestration Service."""

import asyncio
from datetime import datetime, timezone
from itertools import zip_longest
import re
from typing import Optional

from starlette.concurrency import run_in_threadpool
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import logger
from app.modules.admin.models import AuditLog
from app.modules.legal_assistant.citation_validator import CitationValidator
from app.modules.legal_assistant.llm_provider import (
    PROVIDER_UNAVAILABLE_MESSAGE,
    get_llm_provider,
    insufficient_evidence,
    structured_generation_error,
)
from app.modules.legal_assistant.retrieval import LegalRetrievalEngine
from app.modules.legal_assistant.schemas import LegalAskRequest, LegalAskResponse
from app.modules.users.models import User


from rag.search.hybrid_search import LegalHybridSearchEngine
from rag.search.legal_grounding import (
    analyze_grounding_and_conflicts,
    detect_jurisdiction_context,
    extract_official_portals,
)
from rag.search.query_rewriter import LegalQueryRewriter

# Global singleton hybrid search engine
_hybrid_engine: Optional[LegalHybridSearchEngine] = None

# Match explicit output instructions, such as "give the number of days only".
# This controls optional sections after generation and citation validation.
_SHORT_FORMAT = r"(?:the |a |an )?(?:short answer|answer|number(?: of \w+)?|amount|(?:\w+ )?period|time limit|date)"
_SHORT_ANSWER_REQUEST = re.compile(
    rf"(?:^|[.!?;,\n])\s*(?:please\s+)?"
    rf"(?:(?:only|just)\s+(?:(?:give|state|return|provide)\s+)?{_SHORT_FORMAT}"
    rf"|(?:give|state|return|provide|respond with|answer with)\s+(?:(?:only|just)\s+{_SHORT_FORMAT}|{_SHORT_FORMAT}\s+only))"
    r"\s*(?:[.!?;]|$)",
    re.IGNORECASE,
)

_QUESTION_BREAK = re.compile(
    r"(?:[?？]\s*|\s+and\s+)(?=(?:and\s+)?(?:what|when|where|which|why|who|how|can|does|do|is|are|क्या|कैसे|ಯಾವ|ಹೇಗೆ)\b)",
    re.IGNORECASE,
)
_GENERAL_INFORMATION = re.compile(
    r"\b(?:what (?:is|are|does)|define|explain|compare|difference between|definition|meaning)\b|क्या है|ಎಂದರೇನು", re.I
)
_PRACTICAL_QUESTION = re.compile(
    r"\b(?:i|my|we|our|steps?|procedure|process|how (?:to|can|do|should)|documents?|"
    r"checklist|what to do|how to file)\b|मेरे|कैसे कर|ನನ್ನ|ಹೇಗೆ ಮಾಡ", re.I
)
_REFERRAL = re.compile(
    r"\b(?:find|search for|connect (?:me )?(?:with|to)|speak (?:with|to)|talk to|"
    r"need|consult|hire)\s+(?:(?:me|an?|the|some|local|verified)\s+)*(?:advocates?|lawyers?)\b"
    r"|वकील चाहिए|वकील खोज|ವಕೀಲರು ಬೇಕು", re.I
)
_FOLLOW_UP = re.compile(
    r"^(?:(?:please )?(?:tell me more|explain further|go on|elaborate)|"
    r"(?:what about|are there|what are|when is|how long is) (?:the |any |its )?"
    r"(?:exceptions?|deadlines?|time limits?|penalt(?:y|ies)|next steps?)|"
    r"(?:how|when|why) does (?:it|this|that) (?:work|apply)|इसके बारे में और बताएं|ಇನ್ನಷ್ಟು ವಿವರಿಸಿ)[?!. ]*$", re.I
)


async def _question_evidence(db: AsyncSession, payload: LegalAskRequest, query: str):
    # Reserve a first-ranked passage for each question before filling the remaining slots.
    questions = [query]
    if payload.max_sources > 1:
        questions = _QUESTION_BREAK.split(query, maxsplit=payload.max_sources - 1)
    database_available = True
    rankings = []
    search_diagnostics: list[dict] = []
    for question in questions:
        chunks = []
        if database_available:
            try:
                async with asyncio.timeout(3 if settings.is_development else None):
                    chunks = await LegalRetrievalEngine.retrieve(
                        db=db, query=question, jurisdiction=payload.jurisdiction, max_sources=payload.max_sources,
                    )
            except (OperationalError, TimeoutError):
                if not settings.is_development:
                    raise
                await db.rollback()
                database_available = False
                logger.warning("Legal database unavailable in development. Searching the bundled corpus.")
        source = "DATABASE"
        if not chunks:
            search = await run_in_threadpool(
                lambda q=question: get_hybrid_engine().search(
                    query=q, filter_in_force_only=True, jurisdiction=payload.jurisdiction, top_k=payload.max_sources,
                )
            )
            source = "BUNDLED_CORPUS"
            search_diagnostics.append(search)
            chunks = [{
                "source_title": c["act"], "source_type": c["doc_type"],
                "act_or_judgment_identifier": c["source_id"], "section_number": c.get("section"),
                "clause_heading": c.get("clause_heading"), "chunk_text": c["chunk_text"],
                "official_source_url": c.get("source_url"), "jurisdiction": c.get("jurisdiction"),
                "effective_date": c.get("effective_date"),
                "document_version": c.get("version") or "1.0",
                "authority_level": c.get("authority_level"),
                "content_checksum": c.get("content_checksum") or c["chunk_id"],
            } for c in search.get("results", [])]
        rankings.append([(source, chunk) for chunk in chunks])

    selected = {}
    sources = set()
    for row in zip_longest(*rankings):
        for item in row:
            if item and len(selected) < payload.max_sources:
                source, chunk = item
                key = chunk["content_checksum"]
                if key not in selected:
                    selected[key] = chunk
                    sources.add(source)
    origin = "MIXED" if len(sources) > 1 else next(iter(sources), "NONE")
    return list(selected.values()), origin, database_available, search_diagnostics


def get_hybrid_engine() -> LegalHybridSearchEngine:
    global _hybrid_engine
    if _hybrid_engine is None:
        _hybrid_engine = LegalHybridSearchEngine()
    return _hybrid_engine


class LegalAssistantService:
    """End-to-end RAG orchestrator for grounded legal question answering."""

    @staticmethod
    def detect_language(query: str, preferred: str = "en") -> str:
        """Identify question language: English, Hindi, or Kannada."""
        # Devanagari Unicode block (0900-097F) -> Hindi / Marathi
        if re.search(r"[\u0900-\u097F]", query):
            return "hi"
        # Kannada Unicode block (0C80-0CFF) -> Kannada
        if re.search(r"[\u0C80-\u0CFF]", query):
            return "kn"
        if preferred in ["hi", "kn"]:
            return preferred
        return "en"

    @classmethod
    async def ask(
        cls,
        db: AsyncSession,
        payload: LegalAskRequest,
        current_user: Optional[User] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> LegalAskResponse:
        """Execute grounded legal question answering workflow."""
        detected_lang = cls.detect_language(payload.query, payload.preferred_language)
        greeting = re.sub(r"[.!?,]+$", "", payload.query.casefold()).strip()
        if greeting in {"hi", "hello", "hey", "namaste", "नमस्ते", "ನಮಸ್ಕಾರ"}:
            messages = {
                "en": "Hello! I can help you understand Indian laws and legal procedures. What would you like to ask?",
                "hi": "नमस्ते! मैं भारतीय कानूनों और कानूनी प्रक्रियाओं को समझने में आपकी मदद कर सकता हूँ। आप क्या पूछना चाहेंगे?",
                "kn": "ನಮಸ್ಕಾರ! ಭಾರತೀಯ ಕಾನೂನುಗಳು ಮತ್ತು ಕಾನೂನು ಪ್ರಕ್ರಿಯೆಗಳನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಲು ನಾನು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ. ನಿಮ್ಮ ಪ್ರಶ್ನೆ ಏನು?",
            }
            return LegalAskResponse(
                query=payload.query,
                kind="greeting",
                detected_language=detected_lang,
                answer=messages[detected_lang],
                sources_found=False,
                retrieved_chunks_count=0,
                assessed_at=datetime.now(timezone.utc),
            )
        referral_requested = bool(_REFERRAL.search(payload.query))
        referral_only = _REFERRAL.sub("", greeting).strip()
        if referral_requested and referral_only in {"", "please", "help me", "how can i", "where can i", "i", "i want to", "can you", "please help me"}:
            directory_messages = {
                "en": "Use NyaySetu’s advocate directory to search by practice area, location or language.",
                "hi": "न्यायसेतु की अधिवक्ता निर्देशिका में क्षेत्र, स्थान या भाषा के आधार पर वकील खोजें।",
                "kn": "ವಿಷಯ, ಸ್ಥಳ ಅಥವಾ ಭಾಷೆಯ ಆಧಾರದ ಮೇಲೆ ನ್ಯಾಯಸೇತುವಿನ ವಕೀಲರ ಪಟ್ಟಿಯಲ್ಲಿ ಹುಡುಕಿ.",
            }
            return LegalAskResponse(
                query=payload.query, detected_language=detected_lang, answer=directory_messages[detected_lang],
                sources_found=False, retrieved_chunks_count=0, available_actions=["find_advocate"],
                assessed_at=datetime.now(timezone.utc),
            )
        query = payload.query
        if payload.previous_source and _FOLLOW_UP.fullmatch(query):
            query = f"{query}\nPrevious source topic: {payload.previous_source}"
        retrieved_chunks, retrieval_source, database_available, search_diagnostics = await _question_evidence(
            db, payload, query
        )
        llm = get_llm_provider()
        if not retrieved_chunks:
            llm_output = insufficient_evidence(detected_lang)
        elif llm.is_mock:
            llm_output = structured_generation_error("provider_unavailable", PROVIDER_UNAVAILABLE_MESSAGE)
        else:
            llm_output = await run_in_threadpool(
                llm.generate_legal_answer,
                query=query,
                retrieved_chunks=retrieved_chunks,
                language=detected_lang,
            )

        generation_status = str(llm_output.get("generation_status") or "ok")
        generation_error = llm_output.get("generation_error")
        retry_after_seconds = llm_output.get("retry_after_seconds")
        is_retryable = bool(llm_output.get("is_retryable", False))
        provider_name = getattr(llm, "provider_name", llm.__class__.__name__)

        # Provider-transport failures are returned verbatim.
        # Do not duplicate the error string into confidence_note.
        if generation_status in {"rate_limited", "timeout", "provider_unavailable", "generation_error"}:
            safe_answer = str(llm_output.get("answer") or generation_error or generation_status)
            return LegalAskResponse(
                query=payload.query,
                detected_language=detected_lang,
                answer=safe_answer,
                sources_found=False,
                available_actions=["find_advocate"] if referral_requested else [],
                confidence_level="LOW",
                confidence_note=None,
                follow_up_suggestions=[],
                retrieved_chunks_count=len(retrieved_chunks),
                retrieval_source=retrieval_source,
                evidence_sufficient=False,
                generation_status=generation_status,
                generation_error=safe_answer,
                retry_after_seconds=retry_after_seconds,
                is_retryable=is_retryable,
                provider_name=provider_name,
                assessed_at=datetime.now(timezone.utc),
            )

        short_answer = bool(_SHORT_ANSWER_REQUEST.search(payload.query))
        informational = bool(_GENERAL_INFORMATION.search(payload.query) and not _PRACTICAL_QUESTION.search(payload.query))
        if short_answer or (informational and not referral_requested):
            for field in ("next_steps", "suggested_next_steps", "documents_to_gather",
                          "facts_to_confirm", "follow_up_suggestions", "deadline"):
                llm_output.pop(field, None)
            if short_answer:
                llm_output.pop("legal_points", None)
            if informational:
                llm_output["decision_badge"] = "Self-help first"

        refs = llm_output.get("cited_references", [])
        answer_checksums = llm_output.get("answer_source_checksums") or []
        answer_refs = [ref for ref in refs if ref.get("content_checksum") in answer_checksums] or refs
        _, unverified_pruned = CitationValidator.validate_and_filter_citations(
            llm_output["answer"], answer_refs, retrieved_chunks,
        )
        # Verify every legal_point is grounded against its specific cited passage
        chunk_by_checksum = {
            c.get("content_checksum"): c for c in retrieved_chunks if c.get("content_checksum")
        }
        same_script_chunks = [
            c for c in retrieved_chunks
            if (detected_lang == "en")
            or bool(re.search(r"[\u0900-\u097F\u0C80-\u0CFF]", c.get("chunk_text") or ""))
        ]
        for point in llm_output.get("legal_points", []):
            point_refs = [ref for ref in refs if ref.get("content_checksum") == point["source_checksum"]]
            _, unsupported = CitationValidator.validate_and_filter_citations(
                (point.get("heading") or "") + " " + point["explanation"], point_refs, retrieved_chunks,
            )
            unverified_pruned.extend(unsupported)
            point_chunk = chunk_by_checksum.get(point["source_checksum"])
            if point_chunk and (
                detected_lang == "en"
                or bool(re.search(r"[\u0900-\u097F\u0C80-\u0CFF]", point_chunk.get("chunk_text") or ""))
            ):
                _, pt_unsupported, pt_stats = CitationValidator.verify_claim_support(
                    point["explanation"], [point_chunk], min_overlap=0.20,
                )
                if pt_stats["claim_count"] > 0 and pt_stats["support_ratio"] == 0.0:
                    unverified_pruned.extend(
                        f"Unsupported claim for {point_chunk.get('source_title')}: {c[:80]}"
                        for c in pt_unsupported
                    )

        # Verify main answer prose against its cited passages (and check fallback support across retrieved chunks)
        answer_chunks = [
            chunk_by_checksum[cs] for cs in answer_checksums if cs in chunk_by_checksum
        ] or [
            chunk_by_checksum[ref["content_checksum"]]
            for ref in answer_refs
            if ref.get("content_checksum") in chunk_by_checksum
        ] or retrieved_chunks
        _, _, claim_support_stats = CitationValidator.verify_claim_support(
            llm_output["answer"], answer_chunks, min_overlap=0.25,
        )
        if same_script_chunks and claim_support_stats["claim_count"] > 0 and claim_support_stats["support_ratio"] == 0.0:
            _, _, corpus_support_stats = CitationValidator.verify_claim_support(
                llm_output["answer"], retrieved_chunks, min_overlap=0.20,
            )
            if corpus_support_stats["support_ratio"] == 0.0:
                unverified_pruned.append("Answer claims lack support in the retrieved legal passages.")

        details = []
        for field in ("next_steps", "suggested_next_steps", "documents_to_gather", "facts_to_confirm", "follow_up_suggestions"):
            details.extend(llm_output.get(field) or [])
        deadline = llm_output.get("deadline") or {}
        details.extend([deadline.get("title") or "", deadline.get("statutory_basis") or ""])
        verified_citations, invalid_details = CitationValidator.validate_and_filter_citations(
            "\n".join(details), refs, retrieved_chunks,
        )
        unverified_pruned.extend(invalid_details)
        sources_found = (
            generation_status == "ok" and bool(llm_output.get("sources_found") and verified_citations)
            and not unverified_pruned
        )
        if not sources_found:
            llm_output = insufficient_evidence(detected_lang)
            verified_citations = []
            generation_status = llm_output["generation_status"]

        # Grounding, jurisdiction gap, and conflict analysis across retrieved passages
        rewritten_meta = LegalQueryRewriter.rewrite(payload.query)
        jurisdiction_ctx = detect_jurisdiction_context(payload.query, payload.jurisdiction)
        grounding_diag = analyze_grounding_and_conflicts(
            query=payload.query,
            retrieved_chunks=retrieved_chunks,
            jurisdiction_ctx=jurisdiction_ctx,
            legacy_concordance_detected=rewritten_meta.legacy_concordance_detected,
        )
        conflict_warnings = list(grounding_diag["conflict_warnings"])
        for diag in search_diagnostics:
            for warn in diag.get("conflict_warnings") or []:
                if warn not in conflict_warnings:
                    conflict_warnings.append(warn)
        jurisdiction_notice = grounding_diag["jurisdiction_notice"]

        # Surface jurisdiction gap notice & official portals supported by retrieved evidence (when not short-format)
        next_steps = list(llm_output.get("next_steps") or llm_output.get("suggested_next_steps") or [])
        facts_to_confirm = list(llm_output.get("facts_to_confirm") or [])
        confidence_note = llm_output.get("confidence_note")
        if sources_found and not short_answer:
            if jurisdiction_notice and not confidence_note:
                confidence_note = jurisdiction_notice
            if jurisdiction_notice and not any(
                k in f.lower() for f in facts_to_confirm for k in ("state", "jurisdiction", "notification", "challan")
            ):
                if jurisdiction_ctx.target_state:
                    facts_to_confirm.append(
                        f"Do you have the official {jurisdiction_ctx.target_state} state Gazette notification or challan/order details?"
                    )
                else:
                    facts_to_confirm.append(
                        "Which State or Union Territory applies (to check state-notified rules or compounding amounts)?"
                    )
            if not (informational and not referral_requested):
                official_portals = extract_official_portals(retrieved_chunks)
                if official_portals and next_steps:
                    existing_steps_text = " ".join(next_steps).lower()
                    missing_portals = [u for u in official_portals[:2] if u.lower() not in existing_steps_text]
                    if missing_portals:
                        next_steps.append(f"Verify official procedures or filings on {', '.join(missing_portals)}.")

        # 6. Build DeadlineInfo if provided
        deadline_obj = None
        raw_dl = llm_output.get("deadline")
        if raw_dl and isinstance(raw_dl, dict) and raw_dl.get("title"):
            deadline_obj = {
                "title": raw_dl.get("title"),
                "days_remaining": raw_dl.get("days_remaining"),
                "target_date": raw_dl.get("target_date"),
                "statutory_basis": raw_dl.get("statutory_basis"),
                "action_label": "Add to Court Deadlines",
            }

        # 7. Audit Query & Response
        if database_available:
            audit = AuditLog(
                actor_id=current_user.id if current_user else None,
                action="LEGAL_AI_QUERY_ANSWERED",
                entity_type="legal_assistant_rag",
                entity_id=None,
                ip_address=ip_address,
                user_agent=user_agent,
                payload_snapshot={
                    "query": payload.query[:200],
                    "language": detected_lang,
                    "jurisdiction": payload.jurisdiction,
                    "retrieved_count": len(retrieved_chunks),
                    "citations_verified_count": len(verified_citations),
                    "unverified_detected": unverified_pruned,
                    "sources_found": sources_found,
                },
            )
            db.add(audit)
            try:
                await db.commit()
            except Exception:
                await db.rollback()

        return LegalAskResponse(
            query=payload.query,
            detected_language=detected_lang,
            answer=llm_output["answer"],
            decision_badge=llm_output.get("decision_badge", "Self-help first"),
            sources_found=sources_found,
            citations=verified_citations,
            answer_source_checksums=answer_checksums if sources_found else [],
            available_actions=["find_advocate"] if referral_requested or (
                sources_found and (deadline_obj or llm_output.get("decision_badge") in {"Advocate advised", "Urgent"})
            ) else [],
            unverified_citations_detected=unverified_pruned,
            legal_points=llm_output.get("legal_points", []),
            documents_to_gather=llm_output.get("documents_to_gather", []),
            facts_to_confirm=facts_to_confirm,
            suggested_next_steps=next_steps,
            deadline=deadline_obj,
            confidence_level=llm_output.get("confidence_level", "HIGH") if sources_found else "LOW",
            confidence_note=confidence_note,
            follow_up_suggestions=llm_output.get("follow_up_suggestions") or [],
            retrieved_chunks_count=len(retrieved_chunks),
            claim_support=claim_support_stats,
            jurisdiction_notice=jurisdiction_notice if sources_found else None,
            conflict_warnings=conflict_warnings if sources_found else [],
            evidence_sufficient=sources_found,
            retrieval_source=retrieval_source,
            generation_status=generation_status,
            generation_error=generation_error,
            retry_after_seconds=retry_after_seconds,
            is_retryable=is_retryable,
            provider_name=provider_name,
            assessed_at=datetime.now(timezone.utc),
        )
