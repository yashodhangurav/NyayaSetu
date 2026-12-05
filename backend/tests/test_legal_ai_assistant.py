"""Comprehensive test suite for Legal AI Assistant (RAG) and Admin Ingestion."""

from json import dumps

import pytest
from httpx import AsyncClient, Request, Response
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.modules.admin.models import AuditLog
from app.modules.legal_assistant.citation_validator import CitationValidator
from app.modules.legal_assistant.llm_provider import GroqLLMProvider
from app.modules.legal_knowledge.ingestion import LegalIngestionService
from app.modules.legal_knowledge.models import LegalSource
from app.modules.users.models import User


@pytest.fixture
def groq_completion(monkeypatch):
    """Serve queued model replies at the HTTP boundary and capture their actual prompts."""
    provider = GroqLLMProvider(api_key="test-key")
    monkeypatch.setattr("app.modules.legal_assistant.service.get_llm_provider", lambda: provider)
    prompts = []
    replies = []

    def complete(url, *, headers, json, timeout):
        prompts.append(json["messages"])
        assert replies, "A generation request was made without supporting evidence"
        return Response(200, request=Request("POST", url), json={
            "choices": [{"finish_reason": "stop", "message": {"content": dumps(replies.pop(0))}}],
            "usage": {"completion_tokens": 50},
        })

    monkeypatch.setattr("app.modules.legal_assistant.llm_provider.httpx.post", complete)

    def queue(answer, **fields):
        replies.append({
            "answer": answer, "cited_source_numbers": [1], "legal_points": [], "next_steps": [],
            "decision_badge": "Self-help first", "confidence_level": "HIGH", **fields,
        })
        return prompts

    return queue


async def create_user_and_token(
    async_client: AsyncClient,
    db_session: AsyncSession,
    role: str = "CITIZEN",
    email: str = "rag.test@example.com",
) -> tuple[str, str]:
    """Helper to register and login user with specified role."""
    password = "SecurePassword2026"
    user = User(
        full_name="Test User",
        email=email,
        phone="+919876543999" if role == "ADMIN" else "+919876543998",
        password_hash=hash_password(password),
        role=role,
        is_verified=True,
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()

    login_res = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200
    return str(user.id), login_res.json()["access_token"]


@pytest.mark.asyncio
async def test_legal_ask_cheque_bounce_retrieval(async_client: AsyncClient, db_session: AsyncSession, groq_completion):
    """Verify inquiry regarding cheque bounce retrieves Section 138 NI Act with verified citation and next steps."""
    # Ensure corpus seeded
    await LegalIngestionService.seed_curated_corpus(db_session)

    payload = {
        "query": "My business client gave me a cheque of Rs 5 Lakhs which bounced due to insufficient funds. What is the procedure under Section 138?",
        "preferred_language": "en",
        "max_sources": 3,
    }

    prompts = groq_completion(
        "Section 138 of the Negotiable Instruments Act addresses cheque dishonour.",
        next_steps=["Check the statutory notice period of 30 days."],
    )
    res = await async_client.post("/api/v1/legal/ask", json=payload)
    assert res.status_code == 200
    data = res.json()

    assert data["query"] == payload["query"]
    assert data["detected_language"] == "en"
    assert data["sources_found"] is True
    assert "Section 138" in data["answer"]
    assert "Negotiable Instruments Act" in data["answer"]
    assert data["retrieved_chunks_count"] >= 1
    assert data["retrieval_source"] == "DATABASE"
    assert payload["query"] in prompts[0][1]["content"]
    assert "insufficiency" in prompts[0][1]["content"].lower()

    # Verify Citations
    citations = data["citations"]
    assert len(citations) >= 1
    c0 = citations[0]
    assert "Negotiable Instruments Act" in c0["source_title"]
    assert "Section 138" in c0["section_or_paragraph"]
    assert c0["is_verified_in_corpus"] is True
    assert c0["official_source_url"] is not None
    assert "indiacode.nic.in" in c0["official_source_url"]
    assert c0["jurisdiction"] == "Union of India"
    assert c0["document_version"] and len(c0["relevant_text"]) > 20
    assert c0["content_checksum"] is not None

    # Verify Actionable Next Steps
    next_steps = " ".join(data["suggested_next_steps"])
    assert "notice" in next_steps.lower()
    assert "30 days" in next_steps.lower() or "15 days" in next_steps.lower()

    # Verify Mandatory Disclaimer
    assert "does not constitute formal legal advice" in data["disclaimer"]


@pytest.mark.asyncio
async def test_chat_excludes_pending_sources_from_evidence(async_client, db_session, groq_completion):
    await LegalIngestionService.seed_curated_corpus(db_session)
    await db_session.execute(update(LegalSource).values(verification_status="PENDING_VERIFICATION"))
    await db_session.commit()

    groq_completion("Section 138 concerns cheque dishonour.")
    response = await async_client.post(
        "/api/v1/legal/ask", json={"query": "What is cheque dishonour under Section 138?"}
    )
    assert response.status_code == 200
    result = response.json()
    assert result["retrieval_source"] == "BUNDLED_CORPUS"
    assert result["citations"] and result["citations"][0]["is_verified_in_corpus"]


@pytest.mark.asyncio
async def test_legal_ask_insufficient_sources_abstains(async_client: AsyncClient, groq_completion):
    """An unsupported question must not receive a statutory answer or invented next steps."""
    payload = {
        "query": "What is the maritime salvage protocol for an extraterrestrial spacecraft in international waters under Neptune Treaty?",
        "preferred_language": "en",
    }

    res = await async_client.post("/api/v1/legal/ask", json=payload)
    assert res.status_code == 200
    data = res.json()

    assert data["sources_found"] is False
    assert len(data["citations"]) == 0
    assert data["generation_status"] == "insufficient_evidence"
    assert data["answer"] and data["evidence_sufficient"] is False
    assert data["confidence_level"] == "LOW"
    assert not data["legal_points"]
    assert not data["deadline"]


@pytest.mark.asyncio
async def test_citation_validator_prunes_hallucinations():
    """Verify CitationValidator excludes cited sections that were never part of the retrieved chunks."""
    retrieved_chunks = [
        {
            "section_number": "Section 138",
            "source_title": "The Negotiable Instruments Act, 1881",
            "source_type": "BARE_ACT",
            "act_or_judgment_identifier": "Act No. 26 of 1881",
            "clause_heading": "Dishonour of cheque",
            "official_source_url": "https://indiacode.nic.in",
            "content_checksum": "abc123hash",
        }
    ]

    # LLM claimed both Section 138 (valid) and Section 420 IPC (hallucinated / not retrieved)
    claimed_references = [
        {
            "section_or_paragraph": "Section 138",
            "source_title": "The Negotiable Instruments Act, 1881",
        },
        {
            "section_or_paragraph": "Section 420",
            "source_title": "Indian Penal Code",
        },
    ]

    answer_text = "Under Section 138 of NI Act and also Section 420 of IPC, offences are punishable."

    verified, unverified = CitationValidator.validate_and_filter_citations(
        answer_text=answer_text,
        claimed_references=claimed_references,
        retrieved_chunks=retrieved_chunks,
    )

    # Section 138 is verified
    assert len(verified) == 1
    assert verified[0].section_or_paragraph == "Section 138"
    assert verified[0].is_verified_in_corpus is True

    # Section 420 IPC is flagged and pruned
    assert len(unverified) >= 1
    unverified_text = " ".join(unverified)
    assert "420" in unverified_text


def test_section_thirteen_does_not_match_section_138():
    _, unsupported = CitationValidator.validate_and_filter_citations(
        answer_text="Section 13 governs this question.",
        claimed_references=[],
        retrieved_chunks=[{"section_number": "Section 138", "source_title": "Negotiable Instruments Act"}],
    )
    assert any("Section 13 " in item for item in unsupported)


@pytest.mark.asyncio
async def test_database_retrieval_does_not_boost_a_different_section(db_session, monkeypatch):
    from app.core.config import settings
    from app.modules.legal_assistant.retrieval import LegalRetrievalEngine

    await LegalIngestionService.seed_curated_corpus(db_session)
    monkeypatch.setattr(settings, "RAG_SEMANTIC_WEIGHT", 0.0)
    monkeypatch.setattr(settings, "RAG_LEXICAL_WEIGHT", 1.0)
    matches = await LegalRetrievalEngine.retrieve(db_session, "Section 13", max_sources=10, relevance_threshold=0.35)
    assert all("Section 138" not in chunk["section_number"] for chunk in matches)


def test_citation_must_match_title_and_section_on_the_same_passage():
    verified, unsupported = CitationValidator.validate_and_filter_citations(
        answer_text="",
        claimed_references=[{"source_title": "Act A", "section_or_paragraph": "Section 12"}],
        retrieved_chunks=[
            {"source_title": "Act A", "section_number": "Section 14"},
            {"source_title": "Act B", "section_number": "Section 12"},
        ],
    )
    assert not verified
    assert any("Act A" in item and "Section 12" in item for item in unsupported)


def test_uncited_passage_cannot_validate_a_section_in_the_answer():
    passages = [
        {"source_title": "Act A", "source_type": "BARE_ACT", "section_number": "Section 12",
         "chunk_text": "A written notice is required."},
        {"source_title": "Act B", "source_type": "BARE_ACT", "section_number": "Section 14",
         "chunk_text": "A party may appeal."},
    ]
    _, unsupported = CitationValidator.validate_and_filter_citations(
        answer_text="Section 14 establishes a right to appeal.",
        claimed_references=[{"source_title": "Act A", "section_or_paragraph": "Section 12"}],
        retrieved_chunks=passages,
    )
    assert any("Section 14" in item for item in unsupported)


@pytest.mark.asyncio
async def test_language_detection_and_multi_language_support(async_client: AsyncClient, db_session: AsyncSession, groq_completion):
    """Verify Hindi and Kannada queries are detected and answered with correct language metadata."""
    await LegalIngestionService.seed_curated_corpus(db_session)

    # 1. Hindi Query in Devanagari Script
    hindi_answer = "यह प्रावधान चेक के अनादरण से संबंधित है।"
    prompts = groq_completion(hindi_answer)
    hindi_res = await async_client.post(
        "/api/v1/legal/ask",
        json={"query": "चेक बाउंस होने पर क्या कानूनी प्रक्रिया है?"},
    )
    assert hindi_res.status_code == 200
    hindi_data = hindi_res.json()
    assert hindi_data["detected_language"] == "hi"
    assert hindi_data["answer"] == hindi_answer
    assert "Hindi" in prompts[0][0]["content"]

    # 2. Kannada Query in Kannada Script
    kannada_answer = "ಗ್ರಾಹಕರ ದೂರು ಸಲ್ಲಿಸಲು ಈ ಪ್ರಕ್ರಿಯೆ ಅನ್ವಯಿಸುತ್ತದೆ."
    groq_completion(kannada_answer)
    kannada_res = await async_client.post(
        "/api/v1/legal/ask",
        json={"query": "ಗ್ರಾಹಕರ ರಕ್ಷಣಾ ಕಾಯ್ದೆಯಡಿ ದೂರು ದಾಖಲಿಸುವುದು ಹೇಗೆ?"},
    )
    assert kannada_res.status_code == 200
    kannada_data = kannada_res.json()
    assert kannada_data["detected_language"] == "kn"
    assert kannada_data["answer"] == kannada_answer
    assert "Kannada" in prompts[1][0]["content"]


@pytest.mark.asyncio
async def test_admin_source_ingestion_workflow(async_client: AsyncClient, db_session: AsyncSession):
    """Verify admin registers legal source, ingests statutory chunk, and lists verified sources."""
    admin_id, admin_token = await create_user_and_token(
        async_client,
        db_session,
        role="ADMIN",
        email="superadmin.rag@nyaysetu.in",
    )

    # 1. Admin creates new legal source
    source_payload = {
        "title": "The Arbitration and Conciliation Act, 1996",
        "source_type": "BARE_ACT",
        "short_code": "ACA_1996",
        "citation": "Act No. 26 of 1996",
        "act_or_judgment_identifier": "Act No. 26 of 1996",
        "jurisdiction": "Union of India",
        "document_version": "2026.1",
        "official_source_url": "https://www.indiacode.nic.in/handle/123456789/1978",
    }

    create_res = await async_client.post(
        "/api/v1/legal/admin/sources",
        json=source_payload,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert create_res.status_code == 201
    source_id = create_res.json()["id"]

    # 2. Admin ingests chunk
    chunk_payload = {
        "section_number": "Section 9",
        "clause_heading": "Interim measures, etc., by Court",
        "chunk_text": "A party may, before or during arbitral proceedings or at any time after the making of the arbitral award, apply to a court for interim measures of protection.",
    }

    chunk_res = await async_client.post(
        f"/api/v1/legal/admin/sources/{source_id}/chunks",
        json=chunk_payload,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert chunk_res.status_code == 201
    chunk_data = chunk_res.json()
    assert chunk_data["status"] == "embedded_and_stored"
    assert chunk_data["content_checksum"] is not None

    # 3. Admin lists sources
    list_res = await async_client.get(
        "/api/v1/legal/admin/sources",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert list_res.status_code == 200
    sources_list = list_res.json()
    assert any(s["id"] == source_id for s in sources_list)


@pytest.mark.asyncio
async def test_admin_ingestion_access_control(async_client: AsyncClient, db_session: AsyncSession):
    """Ensure citizens and unauthenticated users cannot access admin knowledge ingestion routes."""
    citizen_id, citizen_token = await create_user_and_token(
        async_client,
        db_session,
        role="CITIZEN",
        email="unauthorized.citizen@example.com",
    )

    # Citizen receives 403 Forbidden
    res_citizen = await async_client.post(
        "/api/v1/legal/admin/sources",
        json={"title": "Test Act", "source_type": "BARE_ACT", "jurisdiction": "Delhi"},
        headers={"Authorization": f"Bearer {citizen_token}"},
    )
    assert res_citizen.status_code == 403

    # Unauthenticated receives 401 Unauthorized
    res_unauth = await async_client.post(
        "/api/v1/legal/admin/sources",
        json={"title": "Test Act", "source_type": "BARE_ACT", "jurisdiction": "Delhi"},
    )
    assert res_unauth.status_code == 401


@pytest.mark.asyncio
async def test_audit_log_recorded_for_legal_ai_queries(async_client: AsyncClient, db_session: AsyncSession, groq_completion):
    """Verify that asking a legal question creates an immutable audit trail entry."""
    await LegalIngestionService.seed_curated_corpus(db_session)

    groq_completion("The retrieved passage concerns bail for an undertrial prisoner.")
    res = await async_client.post(
        "/api/v1/legal/ask",
        json={"query": "What are the rights of an undertrial prisoner regarding bail?"},
    )
    assert res.status_code == 200

    audit_res = await db_session.execute(
        select(AuditLog).where(
            AuditLog.entity_type == "legal_assistant_rag",
            AuditLog.action == "LEGAL_AI_QUERY_ANSWERED",
        )
    )
    audit = audit_res.scalar_one_or_none()
    assert audit is not None
    assert "undertrial" in audit.payload_snapshot["query"].lower()
    assert audit.payload_snapshot["sources_found"] is True


@pytest.mark.asyncio
async def test_groq_receives_bundled_statute_and_returns_its_citation(async_client, groq_completion):
    prompts = groq_completion(
        "Section 138 concerns cheque dishonour.",
        legal_points=[{"explanation": "Check the bank return memo.", "source_number": 1}],
        documents_to_gather=["Bank return memo"],
        facts_to_confirm=["When did you receive the memo?"],
        decision_badge="ADVOCATE_ADVISED",
    )
    response = await async_client.post(
        "/api/v1/legal/ask", json={
            "query": "My cheque bounced. What documents and facts should I discuss with an advocate under Section 138? Help me find an advocate."
        }
    )
    assert response.status_code == 200
    prompt = prompts[0][1]["content"]
    assert "Section 138" in prompt
    assert "dishonour" in prompt.lower() and len(prompt) > 300
    result = response.json()
    assert result["answer"] == "Section 138 concerns cheque dishonour."
    assert result["follow_up_suggestions"] == []
    assert result["decision_badge"] == "Advocate advised"
    assert "find_advocate" in result["available_actions"]
    assert result["legal_points"][0]["source_checksum"] == result["citations"][0]["content_checksum"]
    assert result["documents_to_gather"] == ["Bank return memo"]
    assert result["facts_to_confirm"] == ["When did you receive the memo?"]
    assert len(result["citations"]) == 1
    assert "Section 138" in result["citations"][0]["section_or_paragraph"]
    assert result["citations"][0]["relevant_text"]


@pytest.mark.asyncio
async def test_definition_has_evidence_without_case_workflow(async_client, groq_completion):
    groq_completion(
        "Section 138 concerns cheque dishonour.",
        next_steps=["Contact an advocate."],
        documents_to_gather=["Bank return memo"],
        facts_to_confirm=["When did you receive a notice?"],
        deadline={"title": "Respond to the notice", "days_remaining": 15},
        decision_badge="Advocate advised",
    )
    response = await async_client.post("/api/v1/legal/ask", json={
        "query": "What is cheque bounce under Section 138?",
    })
    assert response.status_code == 200
    result = response.json()
    assert "cheque dishonour" in result["answer"]
    assert "Section 138" in result["citations"][0]["section_or_paragraph"]
    assert result["suggested_next_steps"] == []
    assert result["documents_to_gather"] == []
    assert result["facts_to_confirm"] == []
    assert result["deadline"] is None
    assert "find_advocate" not in result["available_actions"]


@pytest.mark.asyncio
async def test_multipart_question_retrieves_both_topics_with_two_source_budget(async_client, groq_completion):
    query = "What is cheque bounce under Section 138? What is a consumer complaint?"
    prompts = groq_completion(
        "Cheque bounce concerns dishonour of a cheque. A consumer complaint raises a consumer dispute.",
        cited_source_numbers=[1, 2],
    )
    response = await async_client.post("/api/v1/legal/ask", json={"query": query, "max_sources": 2})
    assert response.status_code == 200
    context = prompts[0][1]["content"]
    assert "Negotiable Instruments Act" in context
    assert "Consumer Protection Act" in context
    result = response.json()
    assert result["retrieved_chunks_count"] == 2
    titles = [item["source_title"] for item in result["citations"]]
    assert any("Negotiable Instruments Act" in title for title in titles)
    assert any("Consumer Protection Act" in title for title in titles)


@pytest.mark.asyncio
@pytest.mark.parametrize("verified_quote", [True, False], ids=["exact_quote", "fabricated_quote"])
async def test_point_source_quote_must_come_from_its_passage(async_client, groq_completion, verified_quote):
    quote = (
        "dishonour of a cheque drawn for discharge of legally enforceable debt"
        if verified_quote else "A returned cheque automatically cancels every related debt."
    )
    explanation = "The provision concerns a dishonoured cheque." if verified_quote else quote
    groq_completion(
        explanation,
        legal_points=[{
            "heading": "Scope of the provision", "explanation": explanation,
            "source_number": 1, "source_quote": quote,
        }],
        cited_source_numbers=[],
    )
    response = await async_client.post("/api/v1/legal/ask", json={
        "query": "What is cheque bounce under Section 138?",
    })
    assert response.status_code == 200
    result = response.json()
    if verified_quote:
        point, = result["legal_points"]
        citation, = result["citations"]
        assert point["source_checksum"] == citation["content_checksum"]
        assert point["source_quote"] == quote
        assert point["heading"] == "Scope of the provision"
    else:
        assert not result["sources_found"]
        assert result["citations"] == [] and result["legal_points"] == []
        assert quote not in result["answer"]


@pytest.mark.asyncio
async def test_number_only_request_keeps_citations_and_omits_extra_sections(async_client, groq_completion):
    groq_completion(
        "15",
        legal_points=[{"explanation": "The drawer has fifteen days to pay.", "source_number": 1}],
        next_steps=["Check when you received the notice."],
        follow_ups=["Would you like to know about written notices?"],
    )
    response = await async_client.post("/api/v1/legal/ask", json={
        "query": "Under Section 138, how long does the drawer have to pay? Give the number of days only.",
    })
    result = response.json()
    assert result["answer"] == "15" and result["citations"]
    assert not result["legal_points"] and not result["suggested_next_steps"] and not result["follow_up_suggestions"]


@pytest.mark.asyncio
async def test_same_legal_question_generates_each_time(async_client, groq_completion):
    question = "What does section 138 of the Negotiable Instruments Act cover? Give only a definition."
    for answer in ("This section concerns dishonoured cheques.", "It covers cheque dishonour."):
        prompts = groq_completion(answer)
        response = await async_client.post("/api/v1/legal/ask", json={"query": question})
        assert response.status_code == 200
        result = response.json()
        assert result["answer"] == answer
        assert result["citations"] and result["citations"][0]["is_verified_in_corpus"]
        assert result["suggested_next_steps"] == []
        assert result["follow_up_suggestions"] == []
        assert result["documents_to_gather"] == []
        assert result["deadline"] is None

    assert len(prompts) == 2
    for _, citizen in prompts:
        assert question in citizen["content"]
        assert "dishonour" in citizen["content"].lower()


@pytest.mark.asyncio
@pytest.mark.parametrize("claimed_sources", [[55], [1, 55]])
async def test_unrecognised_source_cannot_authorise_answer(async_client, groq_completion, claimed_sources):
    unsupported = "The cheque is automatically void."
    groq_completion(
        unsupported,
        legal_points=[{"explanation": unsupported, "source_number": 55}],
        cited_source_numbers=claimed_sources,
    )
    response = await async_client.post("/api/v1/legal/ask", json={"query": "What is cheque bounce under Section 138?"})
    assert response.status_code == 200
    result = response.json()
    assert result["retrieved_chunks_count"] > 0
    assert result["generation_status"] in {"insufficient_evidence", "generation_error"}
    assert unsupported not in result["answer"]
    assert result["legal_points"] == [] and result["citations"] == []


@pytest.mark.asyncio
async def test_chat_greeting_does_not_require_retrieval(async_client, monkeypatch):
    async def unexpected_retrieval(*args, **kwargs):
        pytest.fail("A greeting should be answered before statutory retrieval")

    monkeypatch.setattr(
        "app.modules.legal_assistant.service.LegalRetrievalEngine.retrieve",
        unexpected_retrieval,
    )
    response = await async_client.post("/api/v1/legal/ask", json={"query": "  Hi!  "})

    assert response.status_code == 200
    result = response.json()
    assert result["kind"] == "greeting"
    assert result["answer"].startswith("Hello!")
    assert result["citations"] == []


@pytest.mark.asyncio
async def test_directory_request_needs_no_statutory_evidence(async_client, monkeypatch):
    async def unexpected_retrieval(*args, **kwargs):
        pytest.fail("Platform navigation should not trigger statutory retrieval")

    monkeypatch.setattr("app.modules.legal_assistant.service.LegalRetrievalEngine.retrieve", unexpected_retrieval)
    response = await async_client.post("/api/v1/legal/ask", json={"query": "How can I find an advocate?"})
    result = response.json()
    assert result["available_actions"] == ["find_advocate"]
    assert "directory" in result["answer"] and result["citations"] == []


@pytest.mark.asyncio
async def test_follow_up_retrieves_again_using_last_source_title(async_client, groq_completion):
    prompts = groq_completion("The notice period runs from receipt of the bank's information.")
    response = await async_client.post("/api/v1/legal/ask", json={
        "query": "What about the deadline?",
        "previous_source": "Negotiable Instruments Act, 1881, Section 138",
    })
    assert response.json()["sources_found"]
    assert "Negotiable Instruments Act" in response.json()["citations"][0]["source_title"]
    assert "Previous source topic" in prompts[0][1]["content"]
