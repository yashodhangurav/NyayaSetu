"""Tests for Ollama Qwen 3.5 4B image/problem understanding and multilanguage layer."""

import io
import json
from PIL import Image, ImageDraw
import pytest
from httpx import AsyncClient, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.legal_assistant.llm_provider import GroqLLMProvider
from app.modules.legal_assistant.ollama_service import (
    OllamaUnderstandingService,
    detect_script_language,
)
from app.modules.legal_knowledge.ingestion import LegalIngestionService


def _make_sample_notice_png() -> bytes:
    img = Image.new("RGB", (640, 240), "white")
    draw = ImageDraw.Draw(img)
    draw.text(
        (20, 20),
        "LEGAL NOTICE\nCheque No. 123456 for Rs. 5,00,000 dishonoured.\nPay within 15 days.",
        fill="black",
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_detect_script_language_multilingual():
    assert detect_script_language("What is Section 138?", "en") == "en"
    assert detect_script_language("चेक बाउंस हो गया है", "en") == "hi"
    assert detect_script_language("माझ्या घराचा करार", "mr") == "mr"
    assert detect_script_language("ಚೆಕ್ ಬೌನ್ಸ್ ಆಗಿದೆ", "en") == "kn"
    assert detect_script_language("என் காசோலை திரும்பிவிட்டது", "en") == "ta"
    assert detect_script_language("నా చెక్కు బౌన్స్ అయింది", "en") == "te"
    assert detect_script_language("আমার চেক বাউন্স হয়েছে", "en") == "bn"
    assert detect_script_language("എന്റെ ചെക്ക് ബൗൺസ് ആയി", "en") == "ml"
    assert detect_script_language("મારો ચેક બાઉન્સ થયો છે", "en") == "gu"
    assert detect_script_language("ਮੇਰਾ ਚੈੱਕ ਬਾਊਂਸ ਹੋ ਗਿਆ", "en") == "pa"
    assert detect_script_language("میرا چیک باؤنس ہو گیا", "en") == "ur"


def test_needs_multilanguage_processing_selective(monkeypatch):
    monkeypatch.setattr(settings, "OLLAMA_ENABLED", True)
    monkeypatch.setattr(settings, "OLLAMA_MULTILANG_ENABLED", True)

    assert OllamaUnderstandingService.needs_multilanguage_processing("What is Section 138 NI Act?", "en") is False
    assert OllamaUnderstandingService.needs_multilanguage_processing("What is Section 138 NI Act?", "auto") is False
    assert OllamaUnderstandingService.needs_multilanguage_processing("Mera landlord deposit wapas nahi kar raha", "auto") is True
    assert OllamaUnderstandingService.needs_multilanguage_processing("என் காசோலை திரும்பிவிட்டது", "auto") is True
    assert OllamaUnderstandingService.needs_multilanguage_processing("Cheque bounce notice", "ta") is True


@pytest.mark.asyncio
async def test_understand_endpoint_with_image_and_rag_enrichment(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
):
    await LegalIngestionService.seed_curated_corpus(db_session)

    # Wire mocked Groq LLM for the downstream RAG synthesis
    provider = GroqLLMProvider(api_key="test-key")
    monkeypatch.setattr("app.modules.legal_assistant.service.get_llm_provider", lambda: provider)

    def fake_httpx_post(url, **kwargs):
        if "api.groq.com" in str(url):
            payload = {
                "answer": "Section 138 of the Negotiable Instruments Act governs dishonour of cheques.",
                "cited_source_numbers": [1],
                "legal_points": [],
                "next_steps": ["Send a written demand notice within 30 days of the bank return memo."],
                "decision_badge": "Time-sensitive",
                "confidence_level": "HIGH",
            }
            return Response(
                200,
                request=Request("POST", url),
                json={"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(payload)}}]},
            )

        body = kwargs["json"]
        captured_ollama_payloads.append(body)
        # First call: multimodal image + problem understanding
        if len(captured_ollama_payloads) == 1:
            content = {
                "detected_language_code": "hi",
                "detected_language_name": "Hindi",
                "target_language_code": "hi",
                "target_language_name": "Hindi",
                "document_or_scene_type": "Cheque Dishonour Notice",
                "extracted_text": "LEGAL NOTICE: Cheque No. 123456 for Rs. 5,00,000 dishonoured. Pay within 15 days.",
                "english_problem_summary": "The user received or is issuing a Rs. 5,00,000 cheque dishonour notice with a 15-day payment demand.",
                "english_search_query": "cheque bounce dishonour Section 138 Negotiable Instruments Act 15 days notice",
                "localized_understanding": "यह तस्वीर ₹5,00,000 के चेक बाउंस से जुड़े कानूनी नोटिस को दर्शाती है, जिसमें 15 दिनों के भीतर भुगतान की मांग की गई है।",
                "legal_domain": "Negotiable Instruments / Cheque Bounce",
                "urgency": "time-bound",
                "key_entities": {
                    "parties": ["Drawer", "Payee"],
                    "dates": ["15 days from notice"],
                    "amounts": ["Rs. 5,00,000"],
                    "sections_mentioned": ["Section 138 NI Act"],
                    "location": None,
                },
                "clarifying_questions": ["बैंक रिटर्न मेमो की तारीख क्या है?"],
            }
        else:
            # Second call: localization of RAG response back to Hindi
            content = {
                "answer": "निगोशिएबल इंस्ट्रूमेंट्स एक्ट की धारा 138 चेक अनादरण से संबंधित है।",
                "legal_points": [],
                "suggested_next_steps": ["बैंक रिटर्न मेमो के 30 दिनों के भीतर लिखित मांग नोटिस भेजें।"],
                "documents_to_gather": [],
                "facts_to_confirm": [],
                "follow_up_suggestions": [],
                "confidence_note": None,
            }
        return Response(
            200,
            request=Request("POST", url),
            json={"message": {"role": "assistant", "content": json.dumps(content)}},
        )

    captured_ollama_payloads = []
    monkeypatch.setattr("httpx.post", fake_httpx_post)

    png_bytes = _make_sample_notice_png()
    res = await async_client.post(
        "/api/v1/legal/understand",
        data={
            "query": "इस नोटिस का मतलब समझाइए",
            "preferred_language": "auto",
        },
        files=[("images", ("notice.png", png_bytes, "image/png"))],
    )
    assert res.status_code == 200
    body = res.json()

    assert body["images_processed"] == 1
    assert body["detected_language"] == "hi"
    assert body["target_language"] == "hi"
    assert body["model_used"] == settings.OLLAMA_MODEL
    assert "5,00,000" in body["understanding"]
    assert body["key_entities"]["amounts"] == ["Rs. 5,00,000"]
    assert body["rag_answer"] is not None
    assert body["rag_answer"]["sources_found"] is True
    assert len(body["rag_answer"]["citations"]) >= 1
    assert "images" in captured_ollama_payloads[0]["messages"][1]
    assert captured_ollama_payloads[0]["think"] is False


@pytest.mark.asyncio
async def test_understand_endpoint_validation_errors(async_client: AsyncClient):
    # Empty submission
    empty_res = await async_client.post("/api/v1/legal/understand", data={"preferred_language": "auto"})
    assert empty_res.status_code == 400

    # Non-image file rejected
    bad_type_res = await async_client.post(
        "/api/v1/legal/understand",
        data={"preferred_language": "en"},
        files=[("images", ("doc.txt", b"hello", "text/plain"))],
    )
    assert bad_type_res.status_code == 400

    # Over image count limit
    png_bytes = _make_sample_notice_png()
    too_many_res = await async_client.post(
        "/api/v1/legal/understand",
        data={"preferred_language": "en"},
        files=[
            ("images", (f"img{i}.png", png_bytes, "image/png"))
            for i in range(4)
        ],
    )
    assert too_many_res.status_code == 400


@pytest.mark.asyncio
async def test_multilanguage_ask_flow_with_ollama_preprocessing_and_localization(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
):
    await LegalIngestionService.seed_curated_corpus(db_session)
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "OLLAMA_ENABLED", True)
    monkeypatch.setattr(settings, "OLLAMA_MULTILANG_ENABLED", True)

    provider = GroqLLMProvider(api_key="test-key")
    monkeypatch.setattr("app.modules.legal_assistant.service.get_llm_provider", lambda: provider)

    ollama_calls = []

    def fake_httpx_post(url, **kwargs):
        if "api.groq.com" in str(url):
            payload = {
                "answer": "Section 138 of the Negotiable Instruments Act governs dishonour of cheques.",
                "cited_source_numbers": [1],
                "legal_points": [],
                "next_steps": ["Send a written demand notice within 30 days."],
                "decision_badge": "Time-sensitive",
                "confidence_level": "HIGH",
            }
            return Response(
                200,
                request=Request("POST", url),
                json={"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(payload)}}]},
            )

        ollama_calls.append(kwargs["json"])
        if len(ollama_calls) == 1:
            content = {
                "detected_language_code": "ta",
                "detected_language_name": "Tamil",
                "target_language_code": "ta",
                "target_language_name": "Tamil",
                "english_query": "What is the legal procedure for cheque bounce under Section 138 Negotiable Instruments Act?",
                "understood_problem": "User is asking about the legal procedure for a bounced cheque.",
            }
        else:
            content = {
                "answer": "நெகோஷியபிள் இன்ஸ்ட்ரூமென்ட்ஸ் சட்டத்தின் பிரிவு 138 காசோலை அவமதிப்பு தொடர்பானது.",
                "legal_points": [],
                "suggested_next_steps": ["30 நாட்களுக்குள் எழுத்துப்பூர்வ சட்ட அறிவிப்பு அனுப்பவும்."],
                "documents_to_gather": [],
                "facts_to_confirm": [],
                "follow_up_suggestions": [],
                "confidence_note": None,
            }
        return Response(
            200,
            request=Request("POST", url),
            json={"message": {"role": "assistant", "content": json.dumps(content)}},
        )

    monkeypatch.setattr("httpx.post", fake_httpx_post)

    res = await async_client.post(
        "/api/v1/legal/ask",
        json={"query": "என் காசோலை திரும்பிவிட்டது, அடுத்த நடவடிக்கை என்ன?", "preferred_language": "auto"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["detected_language"] == "ta"
    assert data["multilanguage_model"] == settings.OLLAMA_MODEL
    assert data["sources_found"] is True
    assert "பிரிவு 138" in data["answer"]
    assert len(data["citations"]) >= 1


@pytest.mark.asyncio
async def test_documents_scan_explain_stateless_with_ollama_vision(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch,
):
    await LegalIngestionService.seed_curated_corpus(db_session)
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "OLLAMA_ENABLED", True)
    monkeypatch.setattr(settings, "OLLAMA_VISION_ENABLED", True)

    ollama_calls = []

    def fake_ollama_post(url, **kwargs):
        ollama_calls.append(kwargs["json"])
        if len(ollama_calls) == 1:
            content = {
                "transcribed_text": (
                    "STATUTORY LEGAL NOTICE\n"
                    "To: Mr. S. Rao\n"
                    "Cheque No. 123456 for Rs. 5,00,000 dishonoured.\n"
                    "Pay within 15 days under Section 138 NI Act.\n"
                    "Date: 02 October 2026"
                ),
                "confidence": 0.94,
                "legibility_note": "clear",
            }
        else:
            content = {
                "document_type": "Statutory Demand Notice (Section 138 NI Act)",
                "summary": "This is a Section 138 Negotiable Instruments Act demand notice requiring payment of Rs. 5,00,000 within 15 days for a dishonoured cheque.",
                "parties": ["Mr. S. Rao (Recipient)"],
                "dates": [
                    {"label": "Notice date", "value": "02 October 2026"},
                    {"label": "Reply window", "value": "15 days"},
                ],
                "amounts": [{"label": "Cheque amount", "value": "Rs. 5,00,000"}],
                "obligations": ["Pay Rs. 5,00,000 or send a formal legal reply within 15 days."],
                "risks": ["Criminal complaint under Section 138 NI Act may be filed if unpaid."],
                "cited_indices": [1],
            }
        return Response(
            200,
            request=Request("POST", url),
            json={"message": {"role": "assistant", "content": json.dumps(content)}},
        )

    monkeypatch.setattr("httpx.post", fake_ollama_post)

    png_bytes = _make_sample_notice_png()
    res = await async_client.post(
        "/api/v1/documents/scan-explain",
        data={"preferred_language": "en"},
        files={"file": ("sample-legal-notice.png", png_bytes, "image/png")},
    )
    assert res.status_code == 200
    body = res.json()

    assert body["scan"]["status"] == "completed"
    assert body["scan"]["ocr_engine"] == "ollama_qwen3.5_vision"
    assert body["scan"]["confidence"] == 0.94
    assert "5,00,000" in body["scan"]["text"]
    assert body["explanation"] is not None
    assert "Section 138" in body["explanation"]["document_type"]
    assert body["explanation"]["parties"] == ["Mr. S. Rao (Recipient)"]
    assert body["explanation"]["amounts"] == [{"label": "Cheque amount", "value": "Rs. 5,00,000"}]
    assert body["explanation"]["sources_found"] is True
    assert len(body["explanation"]["citations"]) >= 1
    assert len(ollama_calls) == 2
