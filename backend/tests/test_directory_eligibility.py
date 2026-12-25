"""Directory and booking eligibility must come from a current review decision."""
from datetime import datetime, timedelta, timezone

import pytest

from tests.test_advocate_matching import create_advocate_profile, create_citizen


@pytest.mark.asyncio
async def test_legacy_verified_flag_cannot_publish_or_book(async_client, db_session):
    _, profile = await create_advocate_profile(
        db_session, "Legacy Advocate", "legacy@example.org", "+919111110002",
        "KAR/5511/2015", "Karnataka State Bar Council", "Property",
        [], ["Belagavi District Court"], ["kn"], "Belagavi", "Belagavi", "Karnataka",
        verification_status="PENDING",
    )
    profile.platform_verification_status = "VERIFIED"
    await db_session.commit()
    directory = await async_client.get("/api/v1/matching/advocates")
    assert directory.json()["items"] == []
    detail = await async_client.get(f"/api/v1/matching/advocates/{profile.id}")
    assert detail.status_code == 404
    _, token = await create_citizen(async_client)
    headers = {"Authorization": f"Bearer {token}"}
    request = await async_client.post("/api/v1/matching/consultation-requests",
        headers=headers, json={"targeted_advocate_id": str(profile.id)})
    assert request.status_code == 400
    start = datetime.now(timezone.utc) + timedelta(days=2)
    appointment = await async_client.post("/api/v1/appointments", headers=headers, json={
        "advocate_id": str(profile.id), "scheduled_start": start.isoformat(),
        "scheduled_end": (start + timedelta(minutes=30)).isoformat(),
    })
    assert appointment.status_code == 400
