"""Tests for Cloud Firestore mirror integration and serialization."""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List

import pytest

from app.core.config import settings
from app.integrations.firebase_firestore import (
    FirestoreWriteOp,
    check_firestore_health,
    register_firestore_sync_listeners,
    reset_firestore_client,
    serialize_orm_instance,
    sync_pending_operations,
)
from app.modules.advocates.models import AdvocateProfile
from app.modules.auth.models import RefreshToken
from app.modules.cases.models import LegalCase
from app.modules.users.models import User


class _FakeBatch:
    def __init__(self, writes: List[Dict[str, Any]], deletes: List[str]):
        self._writes = writes
        self._deletes = deletes
        self.committed = False

    def set(self, doc_ref: str, data: Dict[str, Any], merge: bool = False):
        self._writes.append({"ref": doc_ref, "data": data, "merge": merge})

    def delete(self, doc_ref: str):
        self._deletes.append(doc_ref)

    def commit(self):
        self.committed = True


class _FakeCollection:
    def __init__(self, name: str):
        self.name = name

    def document(self, doc_id: str) -> str:
        return f"{self.name}/{doc_id}"


class _FakeFirestoreClient:
    def __init__(self):
        self.writes: List[Dict[str, Any]] = []
        self.deletes: List[str] = []
        self.batches: List[_FakeBatch] = []

    def collection(self, name: str) -> _FakeCollection:
        return _FakeCollection(name)

    def batch(self) -> _FakeBatch:
        batch = _FakeBatch(self.writes, self.deletes)
        self.batches.append(batch)
        return batch


def test_serialize_user_excludes_password_hash():
    """Sensitive password hashes must never be mirrored to Firestore."""
    user = User(
        id=uuid.uuid4(),
        email="citizen.mirror@nyayasetu.in",
        phone="+919876543210",
        password_hash="$argon2id$secret-hash-should-not-leak",
        full_name="Mirrored Citizen",
        role="CITIZEN",
        city="Pune",
        state="Maharashtra",
    )
    serialized = serialize_orm_instance(user)
    assert serialized is not None
    collection, doc_id, payload = serialized
    assert collection == "users"
    assert doc_id == str(user.id)
    assert payload["email"] == "citizen.mirror@nyayasetu.in"
    assert "password_hash" not in payload
    assert payload["_source_table"] == "users"


def test_serialize_advocate_and_case_converts_decimal_and_uuid():
    """UUIDs, Decimals, and excluded tables/fields behave safely."""
    adv_id = uuid.uuid4()
    user_id = uuid.uuid4()
    profile = AdvocateProfile(
        id=adv_id,
        user_id=user_id,
        bar_council_id="MAH/9999/2024",
        bar_council_name="Bar Council of Maharashtra & Goa",
        in_practice_years=5,
        primary_practice="Trials & Disputes",
        city="Mumbai",
        state="Maharashtra",
        fixed_consultation_fee_inr=Decimal("2500.50"),
    )
    serialized = serialize_orm_instance(profile)
    assert serialized is not None
    collection, doc_id, payload = serialized
    assert collection == "advocate_profiles"
    assert doc_id == str(adv_id)
    assert payload["user_id"] == str(user_id)
    assert payload["fixed_consultation_fee_inr"] == 2500.5
    assert "location" not in payload

    # Refresh tokens must never be mirrored
    token = RefreshToken(
        id=uuid.uuid4(),
        user_id=user_id,
        token_hash="secret-sha256",
        expires_at=datetime.now(timezone.utc),
    )
    assert serialize_orm_instance(token) is None


def test_sync_pending_operations_chunks_batches():
    """Batches respect Firestore's 500-write transaction cap."""
    client = _FakeFirestoreClient()
    ops = [
        FirestoreWriteOp(action="upsert", collection="legal_cases", document_id=f"case-{i}", payload={"n": i})
        for i in range(500)
    ]
    ops.append(FirestoreWriteOp(action="delete", collection="legal_cases", document_id="case-old"))

    synced = sync_pending_operations(ops, client=client)
    assert synced == 501
    assert len(client.batches) == 2
    assert all(b.committed for b in client.batches)
    assert len(client.writes) == 500
    assert client.deletes == ["legal_cases/case-old"]


@pytest.mark.asyncio
async def test_session_commit_mirrors_and_rollback_does_not(db_session, monkeypatch):
    """Only committed SQLAlchemy transactions dispatch writes to Firestore."""
    fake_client = _FakeFirestoreClient()
    register_firestore_sync_listeners()

    monkeypatch.setattr(settings, "FIRESTORE_ENABLED", True)
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(
        "app.integrations.firebase_firestore._dispatch_background_sync",
        lambda ops: sync_pending_operations(ops, client=fake_client),
    )

    # 1. Rolled-back transaction must never reach Firestore
    rolled_back_case = LegalCase(
        case_reference="NYA-2026-RB-0001",
        client_id=uuid.uuid4(),
        title="Rolled Back Matter",
    )
    db_session.add(rolled_back_case)
    await db_session.flush()
    await db_session.rollback()
    assert len(fake_client.writes) == 0

    # 2. Committed citizen mirrors cleanly to both `users` and `citizens` without password_hash
    committed_user = User(
        id=uuid.uuid4(),
        email="committed.mirror@nyayasetu.in",
        phone="+919876543299",
        password_hash="hidden-hash",
        full_name="Committed User",
        role="CITIZEN",
    )
    db_session.add(committed_user)
    await db_session.commit()

    refs = {w["ref"]: w["data"] for w in fake_client.writes}
    assert f"users/{committed_user.id}" in refs
    assert f"citizens/{committed_user.id}" in refs
    assert f"advocates/{committed_user.id}" not in refs
    for data in refs.values():
        assert "password_hash" not in data


@pytest.mark.asyncio
async def test_advocate_registration_mirrors_separately_to_advocates_collection(db_session, monkeypatch):
    """Advocates mirror to `advocates` (merged with Bar Council credentials) and never `citizens`."""
    fake_client = _FakeFirestoreClient()
    register_firestore_sync_listeners()

    monkeypatch.setattr(settings, "FIRESTORE_ENABLED", True)
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(
        "app.integrations.firebase_firestore._dispatch_background_sync",
        lambda ops: sync_pending_operations(ops, client=fake_client),
    )

    adv_user = User(
        id=uuid.uuid4(),
        email="adv.mirror@nyayasetu.in",
        phone="+919876540001",
        password_hash="hidden-advocate-hash",
        full_name="Adv. Meera Nair",
        role="ADVOCATE",
        city="Kochi",
        state="Kerala",
    )
    db_session.add(adv_user)
    await db_session.flush()

    adv_profile = AdvocateProfile(
        id=uuid.uuid4(),
        user_id=adv_user.id,
        bar_council_id="KL/1024/2018",
        bar_council_name="Bar Council of Kerala",
        in_practice_years=8,
        primary_practice="Civil & Property",
        city="Kochi",
        state="Kerala",
    )
    db_session.add(adv_profile)
    await db_session.commit()

    refs = {w["ref"]: w["data"] for w in fake_client.writes}
    assert f"users/{adv_user.id}" in refs
    assert f"advocates/{adv_user.id}" in refs
    assert f"advocate_profiles/{adv_profile.id}" in refs
    assert f"citizens/{adv_user.id}" not in refs

    adv_doc = refs[f"advocates/{adv_user.id}"]
    assert adv_doc["email"] == "adv.mirror@nyayasetu.in"
    assert adv_doc["bar_council_id"] == "KL/1024/2018"
    assert adv_doc["bar_council_name"] == "Bar Council of Kerala"
    assert adv_doc["account_category"] == "advocate"
    assert "password_hash" not in adv_doc


def test_check_firestore_health_when_disabled_or_missing_creds(monkeypatch):
    """Missing credentials degrade gracefully without crashing."""
    reset_firestore_client()
    monkeypatch.setattr(settings, "FIRESTORE_ENABLED", False)
    assert check_firestore_health() == {"enabled": False, "status": "disabled"}

    monkeypatch.setattr(settings, "FIRESTORE_ENABLED", True)
    monkeypatch.setattr(settings, "FIREBASE_PROJECT_ID", "nyayasetu-15060")
    monkeypatch.setattr(settings, "FIREBASE_SERVICE_ACCOUNT_PATH", None)
    monkeypatch.setattr(settings, "FIREBASE_SERVICE_ACCOUNT_JSON", None)
    monkeypatch.setattr(
        "app.integrations.firebase_firestore._resolve_credentials_and_project",
        lambda: (None, "nyayasetu-15060"),
    )
    status = check_firestore_health()
    assert status["status"] == "credentials_missing"
    assert status["database_id"] == settings.FIRESTORE_DATABASE_ID


def test_relative_service_account_path_uses_base_dir(monkeypatch):
    """Relative FIREBASE_SERVICE_ACCOUNT_PATH safely resolves against settings.BASE_DIR without crashing."""
    reset_firestore_client()
    monkeypatch.setattr(settings, "FIRESTORE_ENABLED", True)
    monkeypatch.setattr(settings, "FIREBASE_PROJECT_ID", "nyayasetu-15060")
    monkeypatch.setattr(settings, "FIREBASE_SERVICE_ACCOUNT_PATH", "./nonexistent-sa-key.json")
    monkeypatch.setattr(settings, "FIREBASE_SERVICE_ACCOUNT_JSON", None)
    status = check_firestore_health()
    assert status["enabled"] is True
    assert status["project_id"] == "nyayasetu-15060"
    assert status["status"] in ("credentials_missing", "connected")
