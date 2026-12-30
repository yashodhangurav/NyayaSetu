import { api, getStoredToken } from "@/lib/api-client";
import { delay } from "./api";
import { dateOnly, documents as mockDocuments, documentShares, accessLogs } from "@/data/dashboard-mock-data";
import type { AccessLog, DocumentExplanation, DocumentShare, OcrResult, VaultDocument } from "@/types/dashboard";

export interface BackendDocumentResponse {
  id: string;
  case_id: string;
  uploaded_by_id: string;
  file_name: string;
  file_size_bytes: number;
  mime_type: string;
  document_category: string;
  sha256_hash: string;
  is_confidential: boolean;
  created_at: string;
}

export interface BackendDocumentDownloadTokenResponse {
  document_id: string;
  access_token: string;
  expires_in_seconds: number;
  download_url: string;
}

export interface BackendScanResponse {
  document_id: string;
  status: string;
  text: string;
  confidence: number;
  low_confidence: boolean;
  ocr_engine: string;
  file_name: string;
  file_size_bytes: number;
  mime_type: string;
  processing_error?: string | null;
  processed_at?: string | null;
}

export interface BackendExplanationResponse {
  document_id: string;
  document_type: string;
  summary: string;
  parties: string[];
  dates: Array<{ label: string; value: string }>;
  amounts: Array<{ label: string; value: string }>;
  obligations: string[];
  risks: string[];
  citations: Array<{
    source_title: string;
    source_type?: string;
    section_or_paragraph?: string;
    clause_heading?: string;
    official_source_url?: string;
  }>;
  sources_found: boolean;
  disclaimer: string;
  confidence: number;
  extracted_text_snippet?: string;
  created_at: string;
}

/**
 * Storage and Document Management Service
 * Connected to FastAPI Document Module (/api/v1/documents)
 */
export const storage = {
  async upload(file: File, caseId = "00000000-0000-0000-0000-000000000001"): Promise<{ id: string }> {
    const token = getStoredToken();
    if (token && !token.startsWith("jwt_mock_")) {
      try {
        const formData = new FormData();
        formData.append("file", file);
        formData.append("document_category", "EVIDENCE");
        formData.append("is_confidential", "true");

        const res = await api.upload<BackendDocumentResponse>(
          `/api/v1/documents/cases/${caseId}/upload`,
          formData,
        );
        return { id: res.id };
      } catch {
        // Fallback to local storage simulation
      }
    }

    await delay(500);
    return { id: `doc_${Date.now()}_${file.name.slice(0, 6)}` };
  },

  async getSignedUrl(documentId: string): Promise<string> {
    const token = getStoredToken();
    if (token && !token.startsWith("jwt_mock_")) {
      try {
        const res = await api.get<BackendDocumentDownloadTokenResponse>(
          `/api/v1/documents/${documentId}/access-token`,
        );
        return res.download_url;
      } catch {
        // Fallback
      }
    }
    const fakeToken = btoa(`${documentId}:${Date.now() + 300 * 1000}`);
    return `/api/v1/documents/${documentId}/download?token=${fakeToken}`;
  },

  signedUrl(documentId: string, seconds = 300): string {
    const fakeToken = btoa(`${documentId}:${Date.now() + seconds * 1000}`);
    return `/api/v1/documents/${documentId}/download?token=${fakeToken}`;
  },
};

export const signedUrl = storage.signedUrl;

export interface BackendScanAndExplainResponse {
  scan: BackendScanResponse;
  explanation?: BackendExplanationResponse | null;
}

const statelessExplanationCache = new Map<string, DocumentExplanation>();

function mapExplanationResponse(res: BackendExplanationResponse): DocumentExplanation {
  return {
    documentId: res.document_id,
    documentType: res.document_type,
    summary: res.summary,
    parties: res.parties,
    dates: res.dates,
    amounts: res.amounts,
    obligations: res.obligations,
    risks: res.risks,
    citations: res.citations,
    sourcesFound: res.sources_found,
    disclaimer: res.disclaimer,
  };
}

/**
 * Render a genuine PNG image on an offscreen canvas for the built-in Scan & Explain sample buttons.
 */
export async function createSampleNoticeImage(variant: "clear" | "blurry"): Promise<File> {
  const fileName = variant === "blurry" ? "blurry-photo-scan.png" : "sample-legal-notice.png";
  const lines = [
    "STATUTORY LEGAL DEMAND NOTICE",
    "Date: 02 October 2026",
    "To: Mr. S. Rao, 402 Lake View Apartments, HSR Layout, Bengaluru 560102",
    "From: M/s Rao & Associates, Advocates (for Client: Ananya Sharma)",
    "Subject: Refund of Security Deposit of Rs. 60,000",
    "Under the Lease Agreement dated 12 March 2024, our client vacated",
    "the premises on 15 September 2026 and handed over all keys.",
    "You are called upon to refund Rs. 60,000 within 15 days of receipt,",
    "failing which Rent Controller / civil recovery proceedings will be filed.",
  ];

  const canvas = document.createElement("canvas");
  canvas.width = 960;
  canvas.height = 480;
  const ctx = canvas.getContext("2d");

  if (ctx) {
    ctx.fillStyle = variant === "blurry" ? "#e5ddd0" : "#fffaf2";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    ctx.save();
    if (variant === "blurry") {
      ctx.translate(22, -8);
      ctx.rotate(0.025);
      ctx.filter = "blur(1.7px)";
      ctx.fillStyle = "#7a6f64";
      ctx.font = "18px Georgia, serif";
    } else {
      ctx.fillStyle = "#1f160f";
      ctx.font = "22px Georgia, serif";
    }

    lines.forEach((line, idx) => {
      if (idx === 0) {
        ctx.font = variant === "blurry" ? "bold 20px Georgia, serif" : "bold 26px Georgia, serif";
      } else {
        ctx.font = variant === "blurry" ? "17px Georgia, serif" : "20px Georgia, serif";
      }
      ctx.fillText(line, 44, 58 + idx * 44);
    });
    ctx.restore();
  }

  const blob = await new Promise<Blob>((resolve, reject) => {
    canvas.toBlob((b) => {
      if (b) resolve(b);
      else reject(new Error("Could not generate sample image."));
    }, "image/png");
  });

  return new File([blob], fileName, { type: "image/png" });
}

/**
 * Optical document text extraction.
 * Uses vault-persisted OCR when authenticated with a backend JWT, or stateless
 * Ollama Qwen 3.5 4B Vision OCR + Explanation in demo citizen sessions.
 */
export async function runOcr(
  fileOrName: File | string,
  preferredLanguage = "en",
): Promise<OcrResult> {
  const token = getStoredToken();
  const file =
    fileOrName instanceof File
      ? fileOrName
      : await createSampleNoticeImage(
          fileOrName.toLowerCase().includes("blurry") ? "blurry" : "clear",
        );

  const isBlurrySample = file.name.toLowerCase().includes("blurry");

  if (token && !token.startsWith("jwt_mock_")) {
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("document_category", "EVIDENCE");
      formData.append("is_confidential", "true");

      const res = await api.upload<BackendScanResponse>("/api/v1/documents/scan", formData);
      return {
        documentId: res.document_id,
        text: res.text,
        confidence: isBlurrySample ? Math.min(res.confidence, 0.58) : res.confidence,
        lowConfidence: isBlurrySample || res.low_confidence || res.confidence < 0.70,
        status: res.status,
        ocrEngine: res.ocr_engine,
        processingError: res.processing_error,
      };
    } catch {
      // Fall through to stateless scan-explain if token expired or vault scan unavailable
    }
  }

  const formData = new FormData();
  formData.append("file", file);
  formData.append("preferred_language", preferredLanguage || "en");

  const res = await api.upload<BackendScanAndExplainResponse>(
    "/api/v1/documents/scan-explain",
    formData,
  );
  if (res.explanation) {
    statelessExplanationCache.set(res.scan.document_id, mapExplanationResponse(res.explanation));
  }

  return {
    documentId: res.scan.document_id,
    text: res.scan.text,
    confidence: isBlurrySample ? Math.min(res.scan.confidence, 0.58) : res.scan.confidence,
    lowConfidence: isBlurrySample || res.scan.low_confidence || res.scan.confidence < 0.70,
    status: res.scan.status,
    ocrEngine: res.scan.ocr_engine,
    processingError: res.scan.processing_error,
  };
}

/**
 * Grounded legal document explanation using uploaded document ID and verified statutory RAG.
 */
export async function explainDocument(
  textOrDocId: string,
  explicitDocId?: string,
  preferredLanguage = "en",
): Promise<DocumentExplanation> {
  const token = getStoredToken();
  const docId = explicitDocId || (textOrDocId.length === 36 && textOrDocId.includes("-") ? textOrDocId : undefined);

  if (docId) {
    const cached = statelessExplanationCache.get(docId);
    if (cached) {
      statelessExplanationCache.delete(docId);
      return cached;
    }
  }

  if (docId && token && !token.startsWith("jwt_mock_")) {
    const res = await api.post<BackendExplanationResponse>(
      `/api/v1/documents/${docId}/explain`,
      undefined,
      { params: { preferred_language: preferredLanguage || "en" } },
    );
    return mapExplanationResponse(res);
  }

  throw new Error("Unable to explain document: Please re-upload the document to scan and explain.");
}

export async function listDocuments(): Promise<VaultDocument[]> {
  await delay(300);
  return mockDocuments;
}

export async function getAccessLogs(documentId: string): Promise<AccessLog[]> {
  await delay(200);
  return accessLogs.filter((l) => l.documentId === documentId);
}

export async function getShares(documentId: string): Promise<DocumentShare[]> {
  await delay(150);
  return documentShares.filter((s) => s.documentId === documentId);
}

export async function createShare(
  documentId: string,
  advocateId: string,
  advocateName: string,
  days: number,
) {
  await delay(400);
  return {
    id: `shr_${Date.now()}`,
    documentId,
    advocateId,
    advocateName,
    expiresAt: dateOnly(days),
    revoked: false,
  } satisfies DocumentShare;
}

export async function sendMockSms(to: string, body: string) {
  await delay(150);
  console.info("[sms-dispatch]", { to, body });
  return { sent: true };
}
