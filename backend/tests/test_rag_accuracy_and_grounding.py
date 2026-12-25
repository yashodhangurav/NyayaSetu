"""Regression tests for legal accuracy, section disambiguation, jurisdiction awareness,
conflict/outdated provision detection, and grounding verification."""

from json import dumps

import pytest
from httpx import AsyncClient, Request, Response

from app.core.config import settings
from app.modules.legal_assistant import llm_provider
from app.modules.legal_assistant.citation_validator import CitationValidator, _provisions
from app.modules.legal_assistant.llm_provider import GroqLLMProvider
from rag.search.hybrid_search import LegalHybridSearchEngine
from rag.search.legal_grounding import (
    classify_authority_tier,
    detect_jurisdiction_context,
    extract_official_portals,
    extract_section_identifiers,
    score_section_precision,
)


def test_distinct_section_matching_194_vs_194c_vs_194d():
    """Sections 194, 194B, 194C, and 194D must be treated as distinct provisions."""
    assert score_section_precision({"194d"}, "Section 194D") > 0
    assert score_section_precision({"194d"}, "Section 194C") < 0
    assert score_section_precision({"194d"}, "Section 194") < 0
    assert score_section_precision({"194c"}, "Section 194D") < 0
    assert score_section_precision({"194"}, "Section 194") > 0
    assert score_section_precision({"194"}, "Section 194D") < 0

    engine = LegalHybridSearchEngine()
    res_194d = engine.search("What is the penalty under Section 194D for riding without a helmet?", top_k=3)
    assert res_194d["results"]
    assert res_194d["results"][0]["section"] == "Section 194D"

    res_194c = engine.search("Penalty under Section 194C for triple riding pillion violation", top_k=3)
    assert res_194c["results"]
    assert res_194c["results"][0]["section"] == "Section 194C"

    res_194 = engine.search("Penalty under Section 194 Motor Vehicles Act for overloading excess weight", top_k=3)
    assert res_194["results"]
    assert res_194["results"][0]["section"] == "Section 194"


def test_jurisdiction_awareness_and_missing_state_notice():
    """State-specific Karnataka queries admit Karnataka sources; other states exclude Karnataka-only laws and report gap."""
    engine = LegalHybridSearchEngine()

    kar = engine.search("Land mutation Section 128 in Karnataka", top_k=4)
    assert kar["results"]
    assert any("Karnataka" in (r.get("jurisdiction") or "") for r in kar["results"])
    assert kar["jurisdiction_context"]["target_state"] == "Karnataka"

    mh = engine.search("What is the traffic compounding fine for riding without a helmet in Maharashtra?", top_k=4)
    assert mh["results"]
    assert all("Karnataka" not in (r.get("jurisdiction") or "") for r in mh["results"])
    assert mh["jurisdiction_context"]["target_state"] == "Maharashtra"
    assert mh["jurisdiction_notice"] is not None
    assert "Maharashtra" in mh["jurisdiction_notice"]


def test_reranking_prioritizes_authoritative_and_current_provisions():
    """Constitution / Supreme Court / Central Statutes outrank procedural/glossary chunks, and repealed laws are excluded."""
    _, w_const = classify_authority_tier({"short_code": "CONST", "doc_type": "STATUTE", "act": "Constitution of India, 1950"})
    _, w_sc = classify_authority_tier({"doc_type": "JUDGMENT", "chapter": "Supreme Court of India", "act": "Kesavananda Bharati"})
    _, w_stat = classify_authority_tier({"doc_type": "STATUTE", "act": "Motor Vehicles Act, 1988", "jurisdiction": "India (Central)"})
    _, w_proc = classify_authority_tier({"doc_type": "PROCEDURE", "short_code": "PROC", "act": "Filing an FIR"})
    _, w_gloss = classify_authority_tier({"doc_type": "PROCEDURE", "short_code": "PROC", "act": "Legal Term: Mutation", "topic_tags": ["glossary"]})

    assert w_const > w_sc > w_stat > w_proc > w_gloss

    engine = LegalHybridSearchEngine()
    res = engine.search("Section 420 IPC cheating punishment", filter_in_force_only=True, top_k=4)
    assert res["results"]
    assert all(r.get("in_force", True) is True for r in res["results"])
    assert any("Bharatiya Nyaya Sanhita" in r["act"] for r in res["results"])
    assert any("IPC" in w or "repealed" in w.lower() for w in res.get("conflict_warnings", []))


def test_statutory_penalty_vs_compounding_and_portal_extraction():
    """Hybrid search detects Section 200 compounding vs statutory fine distinction and extracts verified .gov.in/.nic.in portals."""
    engine = LegalHybridSearchEngine()
    res = engine.search(
        "What is the penalty under Section 194D and compounding fee under Section 200 for riding without a helmet?",
        top_k=5,
    )
    assert res["distinguishes_compounding"] is True
    assert any("compounding" in w.lower() for w in res["conflict_warnings"])
    portals = extract_official_portals(res["results"])
    assert any("indiacode.nic.in" in p or "parivahan.gov.in" in p for p in portals)


def test_claim_support_and_hallucination_prevention():
    """Unsupported or fabricated claims and section suffix hallucinations are detected."""
    retrieved = [
        {
            "source_title": "Motor Vehicles Act, 1988",
            "source_type": "STATUTE",
            "section_number": "Section 194D",
            "clause_heading": "Penalty for not wearing protective headgear (helmet)",
            "chunk_text": (
                "Section 194D of the Motor Vehicles Act, 1988 prescribes that whoever drives a motor cycle "
                "without wearing protective headgear (helmet) shall be punishable with a statutory fine of "
                "one thousand rupees and three months licence disqualification."
            ),
            "effective_date": "2019-09-01",
            "official_source_url": "https://www.indiacode.nic.in/handle/123456789/1798",
            "content_checksum": "chk-194d",
        }
    ]

    # Hallucinated sibling section 194C must be flagged even when 194D is present
    _, unverified = CitationValidator.validate_and_filter_citations(
        answer_text="Section 194C and Section 194D both apply here.",
        claimed_references=[{"source_title": "Motor Vehicles Act, 1988", "section_or_paragraph": "Section 194D", "content_checksum": "chk-194d"}],
        retrieved_chunks=retrieved,
    )
    assert any("194c" in u.lower() for u in unverified)

    # Unsupported substantive claim yields 0 support ratio
    _, unsupported, stats = CitationValidator.verify_claim_support(
        "Astronauts travelling aboard orbital spacecraft owe maritime salvage fees.",
        retrieved,
    )
    assert stats["support_ratio"] == 0.0
    assert len(unsupported) == 1


@pytest.mark.asyncio
async def test_api_returns_full_citation_metadata_jurisdiction_notice_and_clarification(async_client: AsyncClient, monkeypatch):
    """End-to-end API response exposes effective_date, URL, passage, jurisdiction_notice, conflict_warnings, and clarification."""
    monkeypatch.setattr(settings, "AI_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(llm_provider, "_llm_provider_instance", None)

    def fake_groq(url, *, headers, json, timeout):
        payload = {
            "answer": (
                "Under Section 194D of the Motor Vehicles Act, 1988, riding a motorcycle without protective headgear "
                "(helmet) carries a statutory fine of one thousand rupees and three months licence disqualification. "
                "Compounding amounts under Section 200 vary by state notification."
            ),
            "decision_badge": "Self-help first",
            "legal_points": [
                {
                    "heading": "Central statutory penalty",
                    "explanation": "Section 194D prescribes a statutory fine of one thousand rupees and three months licence disqualification.",
                    "source_number": 1,
                }
            ],
            "next_steps": [
                "Check or pay an official e-challan on https://echallan.parivahan.gov.in/."
            ],
            "documents_to_gather": ["Driving Licence", "e-Challan receipt"],
            "facts_to_confirm": [],
            "deadline": None,
            "cited_source_numbers": [1, 2],
            "confidence_level": "HIGH",
            "confidence_note": None,
            "follow_ups": [],
        }
        return Response(
            200,
            request=Request("POST", url),
            json={"choices": [{"finish_reason": "stop", "message": {"content": dumps(payload)}}]},
        )

    monkeypatch.setattr("app.modules.legal_assistant.llm_provider.httpx.post", fake_groq)

    res = await async_client.post(
        "/api/v1/legal/ask",
        json={
            "query": "What is the helmet fine under Section 194D and compounding fee under Section 200 in Maharashtra?",
            "max_sources": 4,
        },
    )
    assert res.status_code == 200
    data = res.json()

    assert data["sources_found"] is True
    assert data["jurisdiction_notice"] and "Maharashtra" in data["jurisdiction_notice"]
    assert any("compounding" in w.lower() for w in data["conflict_warnings"])
    assert any("maharashtra" in f.lower() or "notification" in f.lower() for f in data["facts_to_confirm"])
    assert data["claim_support"]["support_ratio"] > 0.0

    c0 = data["citations"][0]
    assert c0["source_title"] == "Motor Vehicles Act, 1988"
    assert c0["section_or_paragraph"] in ("Section 194D", "Section 200")
    assert c0["effective_date"] == "2019-09-01"
    assert "indiacode.nic.in" in c0["official_source_url"]
    assert len(c0["relevant_text"]) > 40
    assert detect_jurisdiction_context(data["query"]).target_state == "Maharashtra"


def test_parenthetical_section_lists_and_karnataka_traffic_helmet_retrieval():
    """Parenthetical qualifiers inside section lists must not truncate downstream sections, and traffic helmet queries rank MVA provisions above FIR procedures."""
    sample_list = (
        "Offences under Sections 177, 178, 179, 184 (except first clause), 186, 194C, 194D "
        "may be compounded under Section 200."
    )
    parsed = _provisions(sample_list)
    assert {"section 177", "section 184", "section 194c", "section 194d", "section 200"}.issubset(parsed)
    assert {"177", "184", "194c", "194d", "200"}.issubset(extract_section_identifiers(sample_list))

    engine = LegalHybridSearchEngine()
    res = engine.search(
        "Traffic police in Karnataka are demanding ₹5,000 for riding without a helmet. What are my rights?",
        top_k=4,
    )
    assert res["results"]
    top_sections = [(r["act"], r["section"]) for r in res["results"][:2]]
    assert all(act == "Motor Vehicles Act, 1988" for act, _ in top_sections)
    assert any(sec == "Section 194D" for _, sec in top_sections)
    assert any(sec == "Section 200" for _, sec in top_sections)
    assert not any("Filing an FIR" in r["act"] for r in res["results"][:2])
