"""Hybrid Legal Search Engine combining BM25, Multilingual Vector, RRF, and Reranking."""

import json
import os
from typing import List, Dict, Any, Optional, Tuple

from rag.search.query_rewriter import LegalQueryRewriter, RewrittenQuery
from rag.index.bm25_index import LegalBM25Index
from rag.index.embeddings import MultilingualLegalEmbeddingEngine
from rag.search.legal_grounding import (
    analyze_grounding_and_conflicts,
    chunk_matches_jurisdiction,
    classify_authority_tier,
    detect_jurisdiction_context,
)
from rag.search.reranker import LegalReranker


class LegalHybridSearchEngine:
    """Production Hybrid Search Engine for NyaySetu RAG."""

    # Calibrated confidence threshold to admit grounded statutory matches
    CONFIDENCE_THRESHOLD = 0.38

    def __init__(self, corpus_path: Optional[str] = None):
        if corpus_path is None:
            # Resolve relative to backend
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            corpus_path = os.path.join(base_dir, "data", "processed", "canonical_corpus.json")

        self.corpus_path = corpus_path
        self.chunks: List[Dict[str, Any]] = []
        self._load_corpus()

        self.bm25_index = LegalBM25Index(self.chunks)
        self.vector_engine = MultilingualLegalEmbeddingEngine(self.chunks)

    def _load_corpus(self):
        """Loads canonical legal corpus from JSON."""
        if not os.path.exists(self.corpus_path):
            raise FileNotFoundError(f"Canonical corpus not found at {self.corpus_path}. Run corpus_builder first.")
        with open(self.corpus_path, "r", encoding="utf-8") as f:
            self.chunks = json.load(f)

    def search(
        self,
        query: str,
        filter_in_force_only: bool = True,
        jurisdiction: Optional[str] = None,
        doc_type: Optional[str] = None,
        top_k: int = 6,
    ) -> Dict[str, Any]:
        """Executes full hybrid search pipeline:
        Query Rewrite -> BM25 + Vector Retrieval -> RRF Fusion (top 30) ->
        Metadata Filter -> Rerank (top 6-8) -> Confidence Gating.
        """
        rewritten: RewrittenQuery = LegalQueryRewriter.rewrite(query)
        jurisdiction_ctx = detect_jurisdiction_context(query, jurisdiction)

        # Immediate out-of-scope gate
        if rewritten.is_out_of_scope:
            return {
                "query": query,
                "rewritten_query": rewritten.expanded_query,
                "detected_language": rewritten.detected_language,
                "legacy_concordance_detected": rewritten.legacy_concordance_detected,
                "total_results": 0,
                "confidence_score": 0.0,
                "confidence_level": "NO_MATCH",
                "results": [],
                "jurisdiction_context": {
                    "target_state": jurisdiction_ctx.target_state,
                    "needs_state_specific_rules": jurisdiction_ctx.needs_state_specific_rules,
                },
                "jurisdiction_notice": None,
                "conflict_warnings": [],
                "message": "Query is out of scope of Indian statutory and civil law.",
            }

        search_query = rewritten.expanded_query

        # 1. BM25 Retrieval (top 30)
        bm25_results = self.bm25_index.search(search_query, top_k=30)

        # 2. Vector Semantic Retrieval (top 30)
        vector_results = self.vector_engine.search(search_query, top_k=30)

        # 3. Reciprocal Rank Fusion (RRF with k=60)
        RRF_K = 60
        rrf_scores: Dict[str, float] = {}
        chunk_map: Dict[str, Dict[str, Any]] = {}

        for rank, (chunk, score) in enumerate(bm25_results):
            cid = chunk["chunk_id"]
            chunk_map[cid] = chunk
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (RRF_K + rank + 1))

        for rank, (chunk, score) in enumerate(vector_results):
            cid = chunk["chunk_id"]
            chunk_map[cid] = chunk
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (RRF_K + rank + 1))

        # 4. Apply Metadata Filters (in_force, jurisdiction, doc_type) and track outdated hits
        filtered_candidates: List[Tuple[Dict[str, Any], float]] = []
        outdated_candidates: List[Dict[str, Any]] = []
        for cid, score in rrf_scores.items():
            chunk = chunk_map[cid]

            if not chunk_matches_jurisdiction(chunk.get("jurisdiction"), jurisdiction_ctx):
                continue

            # 0% Repealed-law leakage filter: enforce in_force=True unless explicitly overridden
            if filter_in_force_only and not chunk.get("in_force", True):
                outdated_candidates.append(chunk)
                continue

            if doc_type and doc_type.upper() != chunk.get("doc_type", "").upper():
                continue

            filtered_candidates.append((chunk, score))

        # Sort by RRF score descending
        filtered_candidates.sort(key=lambda x: x[1], reverse=True)
        top_candidates = filtered_candidates[:30]

        # Normalize RRF scores so top candidates receive balanced initial weights
        max_rrf = top_candidates[0][1] if top_candidates else 1.0
        normalized_candidates = [(chunk, (score / max_rrf) if max_rrf > 0 else score) for chunk, score in top_candidates]

        # 5. Rerank top candidates using LegalReranker against original + expanded queries
        reranked = LegalReranker.rerank(
            search_query,
            normalized_candidates,
            top_n=top_k,
            original_query=query,
            jurisdiction_ctx=jurisdiction_ctx,
        )

        if not reranked:
            return {
                "query": query,
                "rewritten_query": rewritten.expanded_query,
                "detected_language": rewritten.detected_language,
                "legacy_concordance_detected": rewritten.legacy_concordance_detected,
                "total_results": 0,
                "confidence_score": 0.0,
                "confidence_level": "NO_MATCH",
                "results": [],
                "jurisdiction_context": {
                    "target_state": jurisdiction_ctx.target_state,
                    "needs_state_specific_rules": jurisdiction_ctx.needs_state_specific_rules,
                },
                "jurisdiction_notice": None,
                "conflict_warnings": [],
                "message": "No confident statutory match found.",
            }

        top_score = reranked[0][1]

        # 6. Confidence Gating
        if top_score < self.CONFIDENCE_THRESHOLD:
            return {
                "query": query,
                "rewritten_query": rewritten.expanded_query,
                "detected_language": rewritten.detected_language,
                "legacy_concordance_detected": rewritten.legacy_concordance_detected,
                "total_results": 0,
                "confidence_score": top_score,
                "confidence_level": "LOW_CONFIDENCE",
                "results": [],
                "jurisdiction_context": {
                    "target_state": jurisdiction_ctx.target_state,
                    "needs_state_specific_rules": jurisdiction_ctx.needs_state_specific_rules,
                },
                "jurisdiction_notice": None,
                "conflict_warnings": [],
                "message": "No confident statutory match found for your inquiry.",
            }

        confidence_level = "HIGH" if top_score >= 0.60 else ("MEDIUM" if top_score >= 0.40 else "LOW")

        results_payload = []
        for chunk, score in reranked:
            if score < 0.35:
                continue
            auth_level, _ = classify_authority_tier(chunk)
            results_payload.append({
                "chunk_id": chunk["chunk_id"],
                "source_id": chunk["source_id"],
                "doc_type": chunk["doc_type"],
                "act": chunk["act"],
                "section": chunk.get("section"),
                "clause_heading": chunk.get("clause_heading"),
                "chapter": chunk.get("chapter"),
                "jurisdiction": chunk.get("jurisdiction"),
                "language": chunk.get("language"),
                "in_force": chunk.get("in_force"),
                "effective_date": chunk.get("effective_date"),
                "repealed_by": chunk.get("repealed_by"),
                "authority_level": auth_level,
                "version": chunk.get("version"),
                "content_checksum": chunk.get("content_checksum"),
                "source_url": chunk.get("source_url"),
                "topic_tags": chunk.get("topic_tags", []),
                "chunk_text": chunk["chunk_text"],
                "relevance_score": score,
            })

        grounding_diag = analyze_grounding_and_conflicts(
            query=query,
            retrieved_chunks=results_payload,
            jurisdiction_ctx=jurisdiction_ctx,
            outdated_candidates=outdated_candidates,
            legacy_concordance_detected=rewritten.legacy_concordance_detected,
        )

        return {
            "query": query,
            "rewritten_query": rewritten.expanded_query,
            "detected_language": rewritten.detected_language,
            "legacy_concordance_detected": rewritten.legacy_concordance_detected,
            "total_results": len(results_payload),
            "confidence_score": top_score,
            "confidence_level": confidence_level,
            "results": results_payload,
            "jurisdiction_context": {
                "target_state": jurisdiction_ctx.target_state,
                "needs_state_specific_rules": jurisdiction_ctx.needs_state_specific_rules,
                "has_matching_state_chunk": grounding_diag["has_matching_state_chunk"],
            },
            "jurisdiction_notice": grounding_diag["jurisdiction_notice"],
            "conflict_warnings": grounding_diag["conflict_warnings"],
            "distinguishes_compounding": grounding_diag["distinguishes_compounding"],
        }
