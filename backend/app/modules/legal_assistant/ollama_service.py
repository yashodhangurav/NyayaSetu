"""Local Ollama (Qwen 3.5 4B) Multimodal & Multilanguage Understanding Service.

Dedicated solely to:
1. Understanding uploaded images (notices, challans, agreements, screenshots, photos)
   and citizen problem statements using local vision-capable Qwen 3.5 4B.
2. Multilanguage detection, query normalization to English for statutory RAG retrieval,
   and natural localization of grounded legal guidance into Indian & global languages.

Other core workflows (statutory RAG retrieval, Groq/Gemini grounded synthesis,
citation validation, document vault, auth, triage, matching) remain untouched.
"""

from __future__ import annotations

import base64
import io
import json
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.errors import BadRequestException
from app.core.logging import logger


LANGUAGE_NAMES: Dict[str, str] = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "ta": "Tamil",
    "te": "Telugu",
    "mr": "Marathi",
    "bn": "Bengali",
    "ml": "Malayalam",
    "gu": "Gujarati",
    "pa": "Punjabi",
    "ur": "Urdu",
    "or": "Odia",
    "as": "Assamese",
}

_SCRIPT_DETECTORS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"[\u0C80-\u0CFF]"), "kn"),  # Kannada
    (re.compile(r"[\u0B80-\u0BFF]"), "ta"),  # Tamil
    (re.compile(r"[\u0C00-\u0C7F]"), "te"),  # Telugu
    (re.compile(r"[\u0D00-\u0D7F]"), "ml"),  # Malayalam
    (re.compile(r"[\u0980-\u09FF]"), "bn"),  # Bengali / Assamese
    (re.compile(r"[\u0A80-\u0AFF]"), "gu"),  # Gujarati
    (re.compile(r"[\u0A00-\u0A7F]"), "pa"),  # Gurmukhi (Punjabi)
    (re.compile(r"[\u0600-\u06FF]"), "ur"),  # Arabic / Urdu
    (re.compile(r"[\u0900-\u097F]"), "hi"),  # Devanagari (Hindi / Marathi)
]

_ROMANIZED_INDIC_HINTS = re.compile(
    r"\b(?:mera|meri|mere|mujhe|humko|hamara|nahi|nahin|nhi|kya|kaise|kyun|"
    r"wapas|vapas|paise|paisa|kiraya|makan|malik|chahiye|karna|karein|batao|bataiye|"
    r"nanna|nannage|mane|kodta|kodti|illa|hege|madbeku|yakke|duppu|"
    r"enna|epdi|pannanum|panradhu|kudukka|veedu|panam|"
    r"naku|emiti|cheyali|dabbulu|illu|ahe|kasa|karaycha|majha)\b",
    re.IGNORECASE,
)


class ExtractedEntities(BaseModel):
    """Structured factual entities extracted from uploaded images and user context."""

    parties: List[str] = Field(default_factory=list)
    dates: List[str] = Field(default_factory=list)
    amounts: List[str] = Field(default_factory=list)
    sections_mentioned: List[str] = Field(default_factory=list)
    location: Optional[str] = None


class MultimodalUnderstandingResult(BaseModel):
    """Structured output produced by Qwen 3.5 4B for image + problem understanding."""

    detected_language_code: str = "en"
    detected_language_name: str = "English"
    target_language_code: str = "en"
    target_language_name: str = "English"
    document_or_scene_type: str = "Citizen Inquiry"
    extracted_text: str = ""
    english_problem_summary: str = ""
    english_search_query: str = ""
    localized_understanding: str = ""
    legal_domain: str = "General Civil"
    urgency: str = "routine"
    key_entities: ExtractedEntities = Field(default_factory=ExtractedEntities)
    clarifying_questions: List[str] = Field(default_factory=list)


class MultilanguageQueryAnalysis(BaseModel):
    """Structured multilanguage detection and English query normalization."""

    detected_language_code: str = "en"
    detected_language_name: str = "English"
    target_language_code: str = "en"
    target_language_name: str = "English"
    english_query: str = ""
    understood_problem: str = ""


class LocalizedLegalPayload(BaseModel):
    """Translated grounded legal response fields preserving citations."""

    answer: str
    legal_points: List[Dict[str, Optional[str]]] = Field(default_factory=list)
    suggested_next_steps: List[str] = Field(default_factory=list)
    documents_to_gather: List[str] = Field(default_factory=list)
    facts_to_confirm: List[str] = Field(default_factory=list)
    follow_up_suggestions: List[str] = Field(default_factory=list)
    confidence_note: Optional[str] = None


class DocumentVisionOCRResult(BaseModel):
    """Structured OCR transcription produced by Qwen 3.5 4B vision."""

    transcribed_text: str = ""
    confidence: float = 0.85
    legibility_note: str = ""


class DocumentStructuredExplanation(BaseModel):
    """Structured entity extraction and plain-language summary for Scan & Explain."""

    document_type: str = "Legal Document"
    summary: str = ""
    parties: List[str] = Field(default_factory=list)
    dates: List[Dict[str, str]] = Field(default_factory=list)
    amounts: List[Dict[str, str]] = Field(default_factory=list)
    obligations: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    cited_indices: List[int] = Field(default_factory=list)


def detect_script_language(text: str, preferred: str = "en") -> str:
    """Fast Unicode script language detector with fallback to preferred language."""
    if text:
        for pattern, code in _SCRIPT_DETECTORS:
            if pattern.search(text):
                # Preserve explicit Marathi preference when text uses Devanagari script.
                if code == "hi" and preferred == "mr":
                    return "mr"
                return code
    normalized_pref = (preferred or "en").strip().lower()
    if normalized_pref and normalized_pref != "auto":
        return normalized_pref
    return "en"


def language_display_name(code: str) -> str:
    """Return human-readable language name for an ISO-639-1 code."""
    clean = (code or "en").strip().lower()
    return LANGUAGE_NAMES.get(clean, clean.upper() if len(clean) <= 5 else clean.title())


def _extract_json_dict(raw_text: str) -> Dict[str, Any]:
    """Parse JSON from an Ollama chat completion, tolerating fences or wrapper prose."""
    text = (raw_text or "").strip()
    if not text:
        raise ValueError("Empty response from Ollama model")

    # Strip optional markdown code fences
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL | re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        parsed = json.loads(text[start : end + 1])
        if isinstance(parsed, dict):
            return parsed

    raise ValueError("Ollama response did not contain a valid JSON object")


class OllamaUnderstandingService:
    """Client orchestrating local Ollama Qwen 3.5 4B for vision & multilanguage tasks."""

    MAX_IMAGES = 3
    MAX_IMAGE_BYTES = 10 * 1024 * 1024
    MAX_IMAGE_EDGE_PX = 1024

    @staticmethod
    def is_enabled() -> bool:
        return bool(settings.OLLAMA_ENABLED and (settings.OLLAMA_MODEL or "").strip())

    @classmethod
    def check_health(cls) -> Dict[str, Any]:
        """Probe local Ollama daemon and confirm configured model presence."""
        if not cls.is_enabled():
            return {"enabled": False, "reachable": False, "model": settings.OLLAMA_MODEL, "model_installed": False}

        url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags"
        try:
            resp = httpx.get(url, timeout=3.0)
            resp.raise_for_status()
            models = [m.get("name") or m.get("model") for m in resp.json().get("models", [])]
            target = settings.OLLAMA_MODEL.strip()
            installed = any(
                m == target or (m and m.split(":")[0] == target.split(":")[0] and target in m)
                for m in models
            )
            return {
                "enabled": True,
                "reachable": True,
                "model": target,
                "model_installed": installed or (target in models),
                "available_models": models,
            }
        except Exception as exc:
            return {
                "enabled": True,
                "reachable": False,
                "model": settings.OLLAMA_MODEL,
                "model_installed": False,
                "error": str(exc),
            }

    @classmethod
    def prepare_image_b64(
        cls,
        raw_bytes: bytes,
        file_name: str = "upload.png",
        max_edge_px: Optional[int] = None,
    ) -> Tuple[str, Dict[str, int]]:
        """Validate and normalize uploaded image bytes into base64 for Qwen 3.5 Vision."""
        if not raw_bytes:
            raise BadRequestException(message=f"Uploaded image '{file_name}' is empty.")
        if len(raw_bytes) > cls.MAX_IMAGE_BYTES:
            raise BadRequestException(message=f"Image '{file_name}' exceeds 10 MB limit.")

        limit_px = max_edge_px or cls.MAX_IMAGE_EDGE_PX
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img.verify()
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img = ImageOps.exif_transpose(img)
                if img.mode not in ("RGB", "L"):
                    img = img.convert("RGB")
                elif img.mode == "L":
                    img = img.convert("RGB")

                orig_w, orig_h = img.size
                if max(orig_w, orig_h) > limit_px:
                    img.thumbnail((limit_px, limit_px), Image.Resampling.LANCZOS)

                out = io.BytesIO()
                img.save(out, format="JPEG", quality=88, optimize=True)
                encoded = base64.b64encode(out.getvalue()).decode("ascii")
                return encoded, {"width": img.size[0], "height": img.size[1]}
        except BadRequestException:
            raise
        except Exception as exc:
            raise BadRequestException(message=f"Invalid or corrupted image '{file_name}': {exc}")

    @classmethod
    def _chat_json(
        cls,
        messages: List[Dict[str, Any]],
        timeout_seconds: Optional[float] = None,
        max_tokens: int = 800,
    ) -> Dict[str, Any]:
        """Execute a non-streaming Ollama /api/chat JSON call with thinking disabled for speed."""
        if not cls.is_enabled():
            raise RuntimeError("Local Ollama service is disabled in configuration.")

        endpoint = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat"
        timeout = float(timeout_seconds or settings.OLLAMA_TIMEOUT_SECONDS or 45.0)
        payload = {
            "model": settings.OLLAMA_MODEL,
            "stream": False,
            "think": False,
            "keep_alive": "15m",
            "format": "json",
            "options": {"temperature": 0.1, "num_predict": max_tokens},
            "messages": messages,
        }

        try:
            resp = httpx.post(endpoint, json=payload, timeout=timeout)
            resp.raise_for_status()
        except httpx.TimeoutException as exc:
            raise RuntimeError(
                f"Ollama model '{settings.OLLAMA_MODEL}' timed out after {timeout:.0f}s."
            ) from exc
        except httpx.HTTPError as exc:
            raise RuntimeError(
                f"Could not reach local Ollama service at {settings.OLLAMA_BASE_URL} "
                f"for model '{settings.OLLAMA_MODEL}'. Ensure Ollama is running."
            ) from exc

        data = resp.json()
        content = (data.get("message") or {}).get("content") or ""
        return _extract_json_dict(content)

    @classmethod
    def needs_multilanguage_processing(cls, query: str, preferred_language: str = "en") -> bool:
        """Determine whether a query requires Ollama multilanguage understanding/localization."""
        if not cls.is_enabled() or not settings.OLLAMA_MULTILANG_ENABLED:
            return False
        pref = (preferred_language or "en").strip().lower()
        if pref not in ("", "en", "auto"):
            return True
        if any(ord(ch) > 127 for ch in query):
            return True
        if _ROMANIZED_INDIC_HINTS.search(query):
            return True
        return False

    @classmethod
    def understand_multilanguage_query(
        cls,
        query: str,
        preferred_language: str = "auto",
    ) -> MultilanguageQueryAnalysis:
        """Detect input language (including Hinglish/regional scripts) and normalize to English for RAG."""
        script_guess = detect_script_language(query, preferred_language)
        pref_clean = (preferred_language or "auto").strip().lower()
        target_hint = script_guess if pref_clean in ("", "auto") else pref_clean

        system_prompt = (
            "You are NyaySetu's multilanguage understanding layer for Indian legal inquiries.\n"
            "Analyze the citizen's message in ANY language (including Hindi, Kannada, Tamil, Telugu, Marathi, "
            "Bengali, Malayalam, Gujarati, Punjabi, Urdu, Hinglish/romanized Indic languages, or English).\n"
            "Return ONLY a single valid JSON object with these exact keys:\n"
            "{\n"
            '  "detected_language_code": "ISO 639-1 code e.g. en, hi, kn, ta, te, mr, bn, ml, gu, pa, ur",\n'
            '  "detected_language_name": "Language name e.g. Hindi, Tamil, Hinglish, English",\n'
            '  "target_language_code": "Target response ISO code (use detected language unless user preference overrides)",\n'
            '  "target_language_name": "Target response language name",\n'
            '  "english_query": "Accurate, natural English legal query preserving all facts, amounts, dates, states, and section numbers for statutory search",\n'
            '  "understood_problem": "One clear sentence in English summarizing the user problem"\n'
            "}\n"
            "Never answer the legal question yourself; only understand and translate accurately."
        )
        user_prompt = (
            f"Preferred response language setting: {pref_clean} ({language_display_name(target_hint)}).\n"
            f"Citizen message: {query}"
        )

        raw = cls._chat_json(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            timeout_seconds=min(float(settings.OLLAMA_TIMEOUT_SECONDS), 25.0),
            max_tokens=320,
        )
        parsed = MultilanguageQueryAnalysis.model_validate(raw)
        if not parsed.english_query.strip():
            parsed.english_query = query
        if pref_clean not in ("", "auto"):
            parsed.target_language_code = pref_clean
            parsed.target_language_name = language_display_name(pref_clean)
        elif not parsed.target_language_code:
            parsed.target_language_code = parsed.detected_language_code or script_guess
            parsed.target_language_name = language_display_name(parsed.target_language_code)
        return parsed

    @classmethod
    def localize_legal_answer(
        cls,
        target_language_code: str,
        answer: str,
        legal_points: List[Dict[str, Any]],
        suggested_next_steps: List[str],
        documents_to_gather: List[str],
        facts_to_confirm: List[str],
        follow_up_suggestions: List[str],
        confidence_note: Optional[str] = None,
    ) -> LocalizedLegalPayload:
        """Translate verified English legal guidance into the user's target language via Qwen 3.5 4B."""
        target_name = language_display_name(target_language_code)
        source_payload = {
            "answer": answer,
            "legal_points": [
                {"heading": p.get("heading"), "explanation": p.get("explanation", "")}
                for p in legal_points
            ],
            "suggested_next_steps": suggested_next_steps,
            "documents_to_gather": documents_to_gather,
            "facts_to_confirm": facts_to_confirm,
            "follow_up_suggestions": follow_up_suggestions,
            "confidence_note": confidence_note,
        }

        system_prompt = (
            f"You are NyaySetu's legal translator. Translate the JSON fields accurately into natural, plain {target_name} "
            f"(native script for {target_name}).\n"
            "STRICT RULES:\n"
            "1. Keep exact JSON structure and array lengths unchanged.\n"
            "2. Preserve all Act names, section numbers (e.g., Section 138, Article 21), amounts, days, and official URLs accurately.\n"
            "3. Do NOT add new facts, legal claims, or advice not present in the input JSON.\n"
            "4. Return ONLY valid JSON matching the input keys."
        )

        raw = cls._chat_json(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(source_payload, ensure_ascii=False)},
            ],
            timeout_seconds=min(float(settings.OLLAMA_TIMEOUT_SECONDS), 35.0),
            max_tokens=700,
        )
        return LocalizedLegalPayload.model_validate(raw)

    @classmethod
    def understand_problem_and_images(
        cls,
        image_bytes_list: List[Tuple[bytes, str]],
        user_message: Optional[str] = None,
        preferred_language: str = "auto",
    ) -> MultimodalUnderstandingResult:
        """Use Qwen 3.5 4B vision + multilanguage to understand uploaded images and problem context."""
        if not settings.OLLAMA_VISION_ENABLED or not cls.is_enabled():
            raise RuntimeError("Ollama vision understanding is disabled.")

        encoded_images: List[str] = []
        for raw_bytes, file_name in image_bytes_list[: cls.MAX_IMAGES]:
            b64, _ = cls.prepare_image_b64(raw_bytes, file_name)
            encoded_images.append(b64)

        cleaned_msg = (user_message or "").strip()
        pref_clean = (preferred_language or "auto").strip().lower()
        script_guess = detect_script_language(cleaned_msg, pref_clean) if cleaned_msg else (
            pref_clean if pref_clean not in ("", "auto") else "auto"
        )

        target_directive = (
            "Respond in the same language as the citizen's message or document text (default to English if unclear)."
            if pref_clean in ("", "auto")
            else f"Write 'localized_understanding' and 'clarifying_questions' in {language_display_name(pref_clean)} ({pref_clean})."
        )

        system_prompt = (
            "You are NyaySetu's multimodal legal intake & problem-understanding assistant for India.\n"
            "Carefully inspect any uploaded image(s) (e.g., legal notices, court summons, traffic challans, "
            "agreements, receipts, chat screenshots, handwritten notes, or physical/property photos) AND the citizen's message.\n"
            "Your job is to accurately understand what happened, extract visible facts, detect the language, "
            "and prepare a clean English legal summary & search query for Indian statutory lookup.\n"
            f"{target_directive}\n"
            "Do NOT invent unseen text, dates, amounts, or statutory sections. If an image is blurry or non-legal, state that honestly.\n"
            "Return ONLY a single valid JSON object with these exact keys:\n"
            "{\n"
            '  "detected_language_code": "en|hi|kn|ta|te|mr|bn|ml|gu|pa|ur",\n'
            '  "detected_language_name": "e.g. English, Hindi, Tamil, Kannada",\n'
            '  "target_language_code": "ISO code used for localized_understanding",\n'
            '  "target_language_name": "Language name used for localized_understanding",\n'
            '  "document_or_scene_type": "Short label e.g. Legal Demand Notice, Traffic E-Challan, Rental Dispute Photo, WhatsApp Chat Screenshot",\n'
            '  "extracted_text": "Verbatim key text/labels visible in the image(s), or visual description if no text",\n'
            '  "english_problem_summary": "Clear 2-4 sentence summary in English of the problem and key facts",\n'
            '  "english_search_query": "Concise English legal search query (acts, dispute category, keywords) for Indian law RAG",\n'
            '  "localized_understanding": "Clear, plain-language explanation of the image and problem in target language",\n'
            '  "legal_domain": "e.g. Tenancy & Lease, Cheque Bounce, Consumer Protection, Traffic / Motor Vehicles, Property, Criminal Procedure, Cyber Fraud, Employment, Family Law, General Civil",\n'
            '  "urgency": "immediate|time-bound|routine",\n'
            '  "key_entities": {\n'
            '    "parties": ["..."],\n'
            '    "dates": ["..."],\n'
            '    "amounts": ["..."],\n'
            '    "sections_mentioned": ["..."],\n'
            '    "location": "City/State if visible else null"\n'
            "  },\n"
            '  "clarifying_questions": ["Up to 3 short factual questions in target language"]\n'
            "}"
        )

        prompt_parts = [f"Preferred output language: {pref_clean} (script hint: {script_guess})."]
        if cleaned_msg:
            prompt_parts.append(f"Citizen's message / voice transcript: {cleaned_msg}")
        else:
            prompt_parts.append("Citizen uploaded image(s) without additional text. Explain what the image shows and the legal problem.")
        prompt_parts.append(f"Attached images count: {len(encoded_images)}.")

        user_msg: Dict[str, Any] = {"role": "user", "content": "\n".join(prompt_parts)}
        if encoded_images:
            user_msg["images"] = encoded_images

        raw = cls._chat_json(
            messages=[
                {"role": "system", "content": system_prompt},
                user_msg,
            ],
            timeout_seconds=float(settings.OLLAMA_TIMEOUT_SECONDS),
            max_tokens=850,
        )
        result = MultimodalUnderstandingResult.model_validate(raw)
        if not result.english_search_query.strip():
            result.english_search_query = result.english_problem_summary or cleaned_msg or result.document_or_scene_type
        if not result.localized_understanding.strip():
            result.localized_understanding = result.english_problem_summary or cleaned_msg
        if pref_clean not in ("", "auto"):
            result.target_language_code = pref_clean
            result.target_language_name = language_display_name(pref_clean)
        elif not result.target_language_code:
            result.target_language_code = result.detected_language_code or "en"
            result.target_language_name = language_display_name(result.target_language_code)
        if result.urgency == "time-sensitive":
            result.urgency = "time-bound"
        elif result.urgency not in ("immediate", "time-bound", "routine"):
            result.urgency = "routine"
        return result

    @classmethod
    def extract_document_text_vision(
        cls,
        image_bytes: bytes,
        file_name: str = "document.png",
    ) -> Tuple[str, float]:
        """Use Qwen 3.5 4B vision to transcribe text accurately from a document photo or scan."""
        if not settings.OLLAMA_VISION_ENABLED or not cls.is_enabled():
            raise RuntimeError("Ollama vision OCR is disabled.")

        encoded, _ = cls.prepare_image_b64(image_bytes, file_name, max_edge_px=1400)
        system_prompt = (
            "You are a precise optical character recognition (OCR) transcriber for Indian legal documents.\n"
            "Transcribe ALL visible printed and handwritten text from this image accurately and verbatim.\n"
            "Preserve headings, names, dates, amounts, addresses, section numbers, and line breaks.\n"
            "Do NOT invent unreadable words; if the image is blurry, faint, or partially illegible, "
            "report a lower confidence score (e.g., 0.35 to 0.65) and transcribe only what is clearly visible.\n"
            "Return ONLY a single JSON object:\n"
            '{"transcribed_text": "...", "confidence": 0.92, "legibility_note": "clear|blurry|partial"}'
        )
        raw = cls._chat_json(
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Transcribe all visible text from '{file_name}' accurately.",
                    "images": [encoded],
                },
            ],
            timeout_seconds=float(settings.OLLAMA_TIMEOUT_SECONDS),
            max_tokens=1100,
        )
        parsed = DocumentVisionOCRResult.model_validate(raw)
        text = re.sub(r"\r\n|\r", "\n", parsed.transcribed_text or "").strip()
        conf = max(0.0, min(1.0, float(parsed.confidence)))
        if parsed.legibility_note.strip().lower() in ("blurry", "poor", "low", "illegible") and conf >= 0.7:
            conf = 0.58
        if not text:
            return "", 0.0
        return text, round(conf, 3)

    @classmethod
    def explain_document_text(
        cls,
        extracted_text: str,
        retrieved_chunks: List[Dict[str, Any]],
        file_name: str,
        language: str = "en",
    ) -> Dict[str, Any]:
        """Use Qwen 3.5 4B to extract entities and explain an uploaded legal document plainly."""
        if not cls.is_enabled():
            raise RuntimeError("Ollama service is disabled.")

        raw_text = (extracted_text or "").strip()
        target_lang = language if language and language != "auto" else detect_script_language(raw_text, "en")
        target_name = language_display_name(target_lang)

        context_lines = []
        for idx, chunk in enumerate(retrieved_chunks[:5], start=1):
            title = chunk.get("source_title", "Indian Statute")
            sec = chunk.get("section_number", "")
            snippet = (chunk.get("chunk_text") or "")[:500]
            context_lines.append(f"[{idx}] {title} {sec}: {snippet}")
        context_block = "\n".join(context_lines) if context_lines else "None retrieved."

        system_prompt = (
            "You are NyaySetu's legal document analyzer for India.\n"
            "Analyze the extracted document text and explain it clearly in plain language.\n"
            f"Write 'document_type', 'summary', 'obligations', 'risks', and date/amount labels in {target_name}.\n"
            "STRICT RULES:\n"
            "1. Extract ONLY parties, dates, and monetary amounts actually present in the document text.\n"
            "2. Do NOT invent statutory section numbers in the summary that are not in the document or RETRIEVED STATUTES.\n"
            "3. In 'cited_indices', list 1-based integers from RETRIEVED STATUTES that genuinely apply to this document (or [] if none match).\n"
            "4. Return ONLY one valid JSON object with these exact keys:\n"
            "{\n"
            '  "document_type": "e.g. Statutory Demand Notice (Section 138 NI Act) or Tenancy Notice",\n'
            '  "summary": "2-4 sentence plain-language summary of what this document says and means",\n'
            '  "parties": ["Party Name (Role)"],\n'
            '  "dates": [{"label": "Date description", "value": "DD MMM YYYY or window"}],\n'
            '  "amounts": [{"label": "Amount description", "value": "Rs. ..."}],\n'
            '  "obligations": ["Actionable obligation or deadline required of the recipient"],\n'
            '  "risks": ["Consequence or legal risk if ignored"],\n'
            '  "cited_indices": [1]\n'
            "}"
        )
        user_prompt = (
            f"FILE NAME: {file_name}\n\n"
            f"EXTRACTED DOCUMENT TEXT:\n{raw_text[:4500]}\n\n"
            f"RETRIEVED STATUTES:\n{context_block}"
        )

        raw = cls._chat_json(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            timeout_seconds=float(settings.OLLAMA_TIMEOUT_SECONDS),
            max_tokens=900,
        )
        parsed = DocumentStructuredExplanation.model_validate(raw)

        cited_references = []
        for idx in parsed.cited_indices:
            if 1 <= idx <= len(retrieved_chunks):
                chunk = retrieved_chunks[idx - 1]
                cited_references.append({
                    "source_title": chunk.get("source_title", "Indian Statute"),
                    "source_type": chunk.get("source_type", "BARE_ACT"),
                    "act_or_judgment_identifier": chunk.get("act_or_judgment_identifier") or chunk.get("citation"),
                    "section_or_paragraph": chunk.get("section_number"),
                    "clause_heading": chunk.get("clause_heading"),
                    "official_source_url": chunk.get("official_source_url"),
                    "content_checksum": chunk.get("content_checksum"),
                })

        if not cited_references and retrieved_chunks:
            for chunk in retrieved_chunks[:2]:
                cited_references.append({
                    "source_title": chunk.get("source_title", "Indian Statute"),
                    "source_type": chunk.get("source_type", "BARE_ACT"),
                    "act_or_judgment_identifier": chunk.get("act_or_judgment_identifier") or chunk.get("citation"),
                    "section_or_paragraph": chunk.get("section_number"),
                    "clause_heading": chunk.get("clause_heading"),
                    "official_source_url": chunk.get("official_source_url"),
                    "content_checksum": chunk.get("content_checksum"),
                })

        clean_dates = [
            {"label": str(d.get("label") or "Date").strip(), "value": str(d.get("value") or "").strip()}
            for d in parsed.dates
            if isinstance(d, dict) and str(d.get("value") or "").strip()
        ]
        clean_amounts = [
            {"label": str(a.get("label") or "Amount").strip(), "value": str(a.get("value") or "").strip()}
            for a in parsed.amounts
            if isinstance(a, dict) and str(a.get("value") or "").strip()
        ]

        return {
            "document_type": parsed.document_type or "Legal Document",
            "summary": parsed.summary or f"Extracted document analysis for {file_name}.",
            "parties": [str(p).strip() for p in parsed.parties if str(p).strip()][:6],
            "dates": clean_dates[:6],
            "amounts": clean_amounts[:6],
            "obligations": [str(o).strip() for o in parsed.obligations if str(o).strip()][:5],
            "risks": [str(r).strip() for r in parsed.risks if str(r).strip()][:5],
            "citations": cited_references,
            "sources_found": len(cited_references) > 0,
            "disclaimer": (
                "NyaySetu provides an AI-assisted preliminary legal assessment and document explanation "
                "using local Qwen 3.5 4B. It is not a law firm and does not provide legal advice."
            ),
            "confidence": 0.9 if cited_references else 0.8,
            "extracted_text_snippet": raw_text[:350],
        }
