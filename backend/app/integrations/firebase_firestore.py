"""Cloud Firestore Enterprise mirror integration for NyayaSetu SQLAlchemy models.

SQLAlchemy (PostgreSQL / SQLite dev fallback) remains the sole authoritative
relational store for NyayaSetu (preserving ACID transactions, PostGIS, pgvector,
and Alembic migrations). When ``FIRESTORE_ENABLED`` is true and Google/Firebase
credentials are available, committed SQL inserts, updates, and deletes are
mirrored into the configured Cloud Firestore database so collections and live
documents can be inspected directly in Firebase Console.
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import logger

# Tables mirrored to Firestore collections (auth refresh tokens & raw vector chunks omitted)
MIRRORED_TABLES: Dict[str, str] = {
    "users": "users",
    "user_consents": "user_consents",
    "advocate_profiles": "advocate_profiles",
    "advocate_verifications": "advocate_verifications",
    "advocate_verification_applications": "advocate_verification_applications",
    "legal_cases": "legal_cases",
    "case_messages": "case_messages",
    "conversations": "conversations",
    "messages": "messages",
    "reviews": "reviews",
    "consultation_requests": "consultation_requests",
    "appointments": "appointments",
    "documents": "documents",
    "deadlines": "deadlines",
    "legal_sources": "legal_sources",
    "audit_logs": "audit_logs",
}

# Separate role-specific Cloud Firestore collections for citizen vs advocate onboarding
USER_ROLE_COLLECTIONS: Dict[str, str] = {
    "CITIZEN": "citizens",
    "ADVOCATE": "advocates",
}

# Columns stripped before mirroring to protect credentials, secrets, and raw blobs
EXCLUDED_FIELDS_BY_TABLE: Dict[str, set[str]] = {
    "users": {"password_hash"},
    "advocate_profiles": {"location"},
    "documents": {"encryption_key_id"},
}

MAX_TEXT_FIELD_CHARS = 32000
MAX_BATCH_OPERATIONS = 450


@dataclass(frozen=True)
class FirestoreWriteOp:
    """Represents a single pending upsert or delete in Firestore."""

    action: str  # "upsert" | "delete"
    collection: str
    document_id: str
    payload: Optional[Dict[str, Any]] = None


_client_lock = threading.Lock()
_cached_client: Optional[Any] = None
_client_checked: bool = False
_missing_creds_warned: bool = False
_listeners_registered: bool = False
_sync_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="firestore-sync")


def reset_firestore_client() -> None:
    """Reset the cached Firestore client (useful in tests or after credential updates)."""
    global _cached_client, _client_checked, _missing_creds_warned
    with _client_lock:
        _cached_client = None
        _client_checked = False
        _missing_creds_warned = False


def _sanitize_value(value: Any) -> Any:
    """Convert Python/SQLAlchemy column values into Firestore-compatible types."""
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        if len(value) > MAX_TEXT_FIELD_CHARS:
            return value[:MAX_TEXT_FIELD_CHARS] + "...[truncated]"
        return value
    if isinstance(value, dict):
        return {str(k): _sanitize_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_sanitize_value(item) for item in value]
    if isinstance(value, (bytes, bytearray)):
        return None
    # Handle GeoAlchemy2 WKBElement or custom spatial wrapper without failing
    if type(value).__name__ in {"WKBElement", "WKTElement"}:
        return None
    return str(value)


def serialize_orm_instance(instance: Any) -> Optional[Tuple[str, str, Dict[str, Any]]]:
    """Serialize a mapped SQLAlchemy model into `(collection_name, doc_id, data_dict)`."""
    table_name = getattr(instance, "__tablename__", None)
    if not table_name or table_name not in MIRRORED_TABLES:
        return None

    doc_id_raw = getattr(instance, "id", None)
    if doc_id_raw is None:
        return None

    doc_id = str(doc_id_raw)
    excluded = EXCLUDED_FIELDS_BY_TABLE.get(table_name, set())
    mapper = instance.__mapper__
    payload: Dict[str, Any] = {}

    for col in mapper.columns:
        attr_name = col.key
        if attr_name in excluded:
            continue
        raw_val = getattr(instance, attr_name, None)
        sanitized = _sanitize_value(raw_val)
        if sanitized is not None or col.nullable:
            payload[attr_name] = sanitized

    payload["_source_table"] = table_name
    payload["_synced_at"] = datetime.now(timezone.utc)
    return MIRRORED_TABLES[table_name], doc_id, payload


def serialize_orm_entries(instance: Any) -> List[Tuple[str, str, Dict[str, Any]]]:
    """Return all Cloud Firestore ``(collection_name, doc_id, data_dict)`` targets for a model.

    In addition to ``users`` and ``advocate_profiles``, normal citizens mirror into the
    dedicated ``citizens`` collection and advocates mirror (merged with their Bar Council
    profile fields) into the dedicated ``advocates`` collection.
    """
    primary = serialize_orm_instance(instance)
    if primary is None:
        return []

    collection, doc_id, payload = primary
    entries: List[Tuple[str, str, Dict[str, Any]]] = [(collection, doc_id, payload)]
    table_name = getattr(instance, "__tablename__", None)

    if table_name == "users":
        role = str(payload.get("role") or "").upper().strip()
        role_collection = USER_ROLE_COLLECTIONS.get(role)
        if role_collection:
            entries.append(
                (
                    role_collection,
                    doc_id,
                    {**payload, "account_category": role.lower()},
                )
            )
    elif table_name == "advocate_profiles":
        user_id = payload.get("user_id")
        if user_id:
            profile_summary = {
                k: v
                for k, v in payload.items()
                if k not in {"id", "_source_table", "_synced_at"}
            }
            profile_summary["profile_id"] = doc_id
            profile_summary["account_category"] = "advocate"
            profile_summary["_source_table"] = "advocate_profiles"
            profile_summary["_synced_at"] = payload["_synced_at"]
            entries.append(("advocates", str(user_id), profile_summary))

    return entries


def _merge_pending_operations(operations: List[FirestoreWriteOp]) -> List[FirestoreWriteOp]:
    """Deduplicate per ``(collection, document_id)``, merging sequential upserts in one tx."""
    deduped: Dict[Tuple[str, str], FirestoreWriteOp] = {}
    for op in operations:
        key = (op.collection, op.document_id)
        existing = deduped.get(key)
        if (
            existing is not None
            and existing.action == "upsert"
            and op.action == "upsert"
            and existing.payload is not None
            and op.payload is not None
        ):
            deduped[key] = FirestoreWriteOp(
                action="upsert",
                collection=op.collection,
                document_id=op.document_id,
                payload={**existing.payload, **op.payload},
            )
        else:
            deduped[key] = op
    return list(deduped.values())


def _resolve_credentials_and_project() -> Tuple[Optional[Any], Optional[str]]:
    """Resolve Google credentials from env JSON, service account path, or ADC."""
    from google.auth import default as google_auth_default
    from google.auth.exceptions import DefaultCredentialsError
    from google.oauth2 import service_account

    project_id = (settings.FIREBASE_PROJECT_ID or "").strip() or None

    raw_json = (settings.FIREBASE_SERVICE_ACCOUNT_JSON or "").strip()
    if raw_json:
        info = json.loads(raw_json)
        creds = service_account.Credentials.from_service_account_info(info)
        return creds, project_id or info.get("project_id")

    sa_path_raw = (settings.FIREBASE_SERVICE_ACCOUNT_PATH or "").strip()
    if sa_path_raw:
        sa_path = Path(sa_path_raw)
        if not sa_path.is_absolute():
            sa_path = Path(settings.BASE_DIR) / sa_path
        if sa_path.exists() and sa_path.is_file():
            creds = service_account.Credentials.from_service_account_file(str(sa_path))
            return creds, project_id or getattr(creds, "project_id", None)

    env_gac = (os.environ.get("GOOGLE_APPLICATION_CREDENTIALS") or "").strip()
    if env_gac:
        if not Path(env_gac).exists():
            return None, project_id
        try:
            creds, adc_project = google_auth_default()
            return creds, project_id or adc_project
        except DefaultCredentialsError:
            return None, project_id

    gcloud_config_dir = (os.environ.get("CLOUDSDK_CONFIG") or "").strip()
    candidate_adc_paths = []
    if gcloud_config_dir:
        candidate_adc_paths.append(Path(gcloud_config_dir) / "application_default_credentials.json")
    candidate_adc_paths.append(Path.home() / ".config" / "gcloud" / "application_default_credentials.json")
    appdata = (os.environ.get("APPDATA") or "").strip()
    if appdata:
        candidate_adc_paths.append(Path(appdata) / "gcloud" / "application_default_credentials.json")

    has_adc_file = any(p.exists() and p.is_file() for p in candidate_adc_paths)
    in_gcp_runtime = any(
        os.environ.get(var)
        for var in (
            "K_SERVICE",
            "FUNCTION_TARGET",
            "GAE_SERVICE",
            "GCE_METADATA_HOST",
            "GOOGLE_CLOUD_RUN_JOB",
        )
    )

    if not has_adc_file and not in_gcp_runtime:
        return None, project_id

    try:
        creds, adc_project = google_auth_default()
        return creds, project_id or adc_project
    except DefaultCredentialsError:
        return None, project_id


def get_firestore_client() -> Optional[Any]:
    """Return a cached `google.cloud.firestore.Client` if enabled and authenticated."""
    global _cached_client, _client_checked, _missing_creds_warned

    if not settings.FIRESTORE_ENABLED or settings.is_testing:
        return None

    with _client_lock:
        if _client_checked:
            return _cached_client

        try:
            from google.cloud import firestore

            creds, project_id = _resolve_credentials_and_project()
            if creds is None or not project_id:
                _client_checked = True
                _cached_client = None
                if not _missing_creds_warned:
                    _missing_creds_warned = True
                    logger.warning(
                        "FIRESTORE_ENABLED=true but Google credentials or FIREBASE_PROJECT_ID are missing. "
                        "Place a service account key at FIREBASE_SERVICE_ACCOUNT_PATH or configure ADC."
                    )
                return None

            database_id = (settings.FIRESTORE_DATABASE_ID or "(default)").strip()
            _cached_client = firestore.Client(
                project=project_id,
                credentials=creds,
                database=database_id,
            )
            _client_checked = True
            logger.info(
                f"Connected Cloud Firestore client (project={project_id}, database={database_id})."
            )
            return _cached_client
        except Exception as exc:
            _client_checked = True
            _cached_client = None
            logger.warning(f"Cloud Firestore initialization failed: {exc}")
            return None


def sync_pending_operations(operations: List[FirestoreWriteOp], client: Optional[Any] = None) -> int:
    """Commit batched upserts/deletes to Firestore. Returns number of synced operations."""
    if not operations:
        return 0

    fs_client = client if client is not None else get_firestore_client()
    if fs_client is None:
        return 0

    synced = 0
    for start in range(0, len(operations), MAX_BATCH_OPERATIONS):
        chunk = operations[start : start + MAX_BATCH_OPERATIONS]
        batch = fs_client.batch()
        for op in chunk:
            doc_ref = fs_client.collection(op.collection).document(op.document_id)
            if op.action == "delete":
                batch.delete(doc_ref)
            elif op.payload is not None:
                batch.set(doc_ref, op.payload, merge=True)
        batch.commit()
        synced += len(chunk)
    return synced


def _dispatch_background_sync(operations: List[FirestoreWriteOp]) -> None:
    """Submit Firestore batch writes to a background executor without blocking SQL requests."""
    if not operations:
        return

    def _run() -> None:
        try:
            sync_pending_operations(operations)
        except Exception as exc:
            logger.warning(f"Firestore background mirror sync failed ({len(operations)} ops): {exc}")

    _sync_executor.submit(_run)


def register_firestore_sync_listeners() -> None:
    """Attach SQLAlchemy session hooks once to mirror committed writes to Firestore."""
    global _listeners_registered
    if _listeners_registered:
        return

    @event.listens_for(Session, "after_flush")
    def _collect_firestore_ops(session: Session, flush_context: Any) -> None:
        if not settings.FIRESTORE_ENABLED or settings.is_testing:
            return

        pending: List[FirestoreWriteOp] = session.info.setdefault("_firestore_pending", [])

        for obj in list(session.new) + list(session.dirty):
            if obj in session.deleted:
                continue
            for col_name, doc_id, payload in serialize_orm_entries(obj):
                pending.append(
                    FirestoreWriteOp(
                        action="upsert",
                        collection=col_name,
                        document_id=doc_id,
                        payload=payload,
                    )
                )

        for obj in list(session.deleted):
            table_name = getattr(obj, "__tablename__", None)
            doc_id_raw = getattr(obj, "id", None)
            if table_name in MIRRORED_TABLES and doc_id_raw is not None:
                pending.append(
                    FirestoreWriteOp(
                        action="delete",
                        collection=MIRRORED_TABLES[table_name],
                        document_id=str(doc_id_raw),
                    )
                )
                if table_name == "users":
                    role = str(getattr(obj, "role", "") or "").upper().strip()
                    role_collection = USER_ROLE_COLLECTIONS.get(role)
                    if role_collection:
                        pending.append(
                            FirestoreWriteOp(
                                action="delete",
                                collection=role_collection,
                                document_id=str(doc_id_raw),
                            )
                        )

    @event.listens_for(Session, "after_commit")
    def _commit_firestore_ops(session: Session) -> None:
        pending: List[FirestoreWriteOp] = session.info.pop("_firestore_pending", [])
        if pending and settings.FIRESTORE_ENABLED and not settings.is_testing:
            _dispatch_background_sync(_merge_pending_operations(pending))

    @event.listens_for(Session, "after_rollback")
    def _clear_firestore_ops(session: Session) -> None:
        session.info.pop("_firestore_pending", None)

    _listeners_registered = True


async def backfill_to_firestore(
    db: AsyncSession,
    tables: Optional[Iterable[str]] = None,
    client: Optional[Any] = None,
) -> Dict[str, int]:
    """Read existing records from SQLAlchemy and sync them into Cloud Firestore."""
    from app.core.models import Base

    fs_client = client if client is not None else get_firestore_client()
    if fs_client is None:
        raise RuntimeError(
            "Firestore client unavailable. Ensure FIRESTORE_ENABLED=true, FIREBASE_PROJECT_ID is set, "
            "and FIREBASE_SERVICE_ACCOUNT_PATH (or ADC) points to valid credentials."
        )

    target_tables = set(tables) if tables else set(MIRRORED_TABLES.keys())
    counts: Dict[str, int] = {}
    all_ops: List[FirestoreWriteOp] = []

    for mapper in Base.registry.mappers:
        model_cls = mapper.class_
        table_name = getattr(model_cls, "__tablename__", None)
        if not table_name or table_name not in target_tables or table_name not in MIRRORED_TABLES:
            continue

        result = await db.execute(select(model_cls))
        rows = result.scalars().all()
        for row in rows:
            for col_name, doc_id, payload in serialize_orm_entries(row):
                all_ops.append(
                    FirestoreWriteOp(
                        action="upsert",
                        collection=col_name,
                        document_id=doc_id,
                        payload=payload,
                    )
                )

    merged_ops = _merge_pending_operations(all_ops)
    for op in merged_ops:
        counts[op.collection] = counts.get(op.collection, 0) + 1

    sync_pending_operations(merged_ops, client=fs_client)
    return counts


def check_firestore_health() -> Dict[str, Any]:
    """Return lightweight Firestore configuration/connectivity diagnostics."""
    if not settings.FIRESTORE_ENABLED:
        return {"enabled": False, "status": "disabled"}

    creds, project_id = _resolve_credentials_and_project()
    if creds is None:
        return {
            "enabled": True,
            "project_id": project_id,
            "database_id": settings.FIRESTORE_DATABASE_ID,
            "status": "credentials_missing",
        }

    client = get_firestore_client()
    return {
        "enabled": True,
        "project_id": project_id,
        "database_id": settings.FIRESTORE_DATABASE_ID,
        "status": "connected" if client is not None else "unavailable",
    }
