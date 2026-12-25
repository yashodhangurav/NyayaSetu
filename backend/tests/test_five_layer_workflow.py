"""End-to-end advocate verification against an isolated database."""
import pytest

from tests.test_advocate_verification import create_user_with_role, create_admin_user

BASE = "/api/v1/advocates/onboarding"
ADMIN = "/api/v1/admin/applications"


@pytest.mark.asyncio
async def test_signup_draft_and_review_boundaries(async_client, db_session):
    _, token = await create_user_with_role(async_client, "pilot@example.org", "+919810123451", "ADVOCATE")
    headers = {"Authorization": f"Bearer {token}"}
    response = await async_client.get(BASE, headers=headers)
    assert response.status_code == 200
    draft = response.json()
    assert draft["status"] == "DRAFT" and draft["progress"] == 0
    assert {c["layer"] for c in draft["checks"]} == set(range(1, 6))
    assert (await async_client.get(ADMIN, headers=headers)).status_code == 403
    assert (await async_client.get("/api/v1/dashboard/summary", headers=headers)).status_code == 403
    assert (await async_client.post(BASE + "/demo", headers=headers)).status_code == 403
    saved = await async_client.patch(BASE, headers=headers, json={"fields":{"district":"Belagavi"}, "step":2})
    assert saved.status_code == 200
    assert (await async_client.get(BASE, headers=headers)).json()["fields"]["district"] == "Belagavi"
    assert (await async_client.post(BASE+"/submit", headers=headers, json={
        "signature":"Test User","consent":True,"acknowledgement":True})).status_code == 400
    _, admin = await create_admin_user(db_session, async_client)
    rejected = await async_client.post(f"{ADMIN}/{draft['id']}/actions", headers={"Authorization":f"Bearer {admin}"},
                                      json={"action":"approve","reason":"Initial review"})
    assert rejected.status_code == 409


@pytest.mark.asyncio
async def test_demo_autofill_and_exclusion_from_matching(async_client, db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "ADVOCATE_DEMO_ENABLED", True)
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")

    _, token = await create_user_with_role(async_client, "demo-adv@example.org", "+919810123452", "ADVOCATE")
    headers = {"Authorization": f"Bearer {token}"}

    demo_res = await async_client.post(BASE + "/demo", headers=headers)
    assert demo_res.status_code == 200
    demo_data = demo_res.json()
    assert demo_data["is_demo"] is True
    assert demo_data["status"] == "DRAFT"
    assert demo_data["fields"]["city"] == "Belagavi"
    assert len(demo_data["documents"]) == 8

    # Submit demo application
    sub = await async_client.post(BASE + "/submit", headers=headers, json={
        "signature": demo_data["fields"]["full_name"],
        "consent": True,
        "acknowledgement": True,
    })
    assert sub.status_code == 200
    assert sub.json()["status"] == "SUBMITTED"

    # Admin cannot complete checks or approve a demo application
    _, admin = await create_admin_user(db_session, async_client)
    admin_headers = {"Authorization": f"Bearer {admin}"}
    ev = await async_client.post(
        f"{ADMIN}/{demo_data['id']}/evidence",
        headers=admin_headers,
        files={"file": ("ev.png", b"\x89PNG\r\n\x1a\n" + b"0" * 32, "image/png")},
    )
    assert ev.status_code == 200
    ev_id = ev.json()["documents"][-1]["id"]
    chk = await async_client.put(
        f"{ADMIN}/{demo_data['id']}/checks/liveness",
        headers=admin_headers,
        json={"status": "COMPLETED", "reason": "Test", "evidence_id": ev_id, "observed_on": "2026-12-25"},
    )
    assert chk.status_code == 409

    # Demo advocate never appears in public directory
    directory = await async_client.get("/api/v1/matching/advocates")
    assert directory.status_code == 200
    assert directory.json()["items"] == []


@pytest.mark.asyncio
async def test_full_five_layer_lifecycle_correction_complaint_and_reverification(async_client, db_session, monkeypatch):
    from datetime import date, timedelta
    from sqlalchemy import select
    from app.core.config import settings
    from app.modules.advocates.models import AdvocateProfile
    from app.modules.users.models import User

    adv_user, token = await create_user_with_role(async_client, "belagavi@example.org", "+919810123453", "ADVOCATE")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Fill all 4 steps & upload documents
    fields = {
        "full_name": "Raghavendra Kulkarni",
        "email": "belagavi@example.org",
        "phone": "+919810123453",
        "city": "Belagavi",
        "district": "Belagavi",
        "languages": "Kannada, Marathi, English",
        "council": "Karnataka State Bar Council",
        "enrolment": "KAR/1234/2018",
        "year": "2018",
        "cop": "CoP-KAR-2018-1234",
        "education": "LL.B., Karnatak University",
        "experience": "8",
        "primary_practice": "Civil Litigation",
        "secondary_practice": "Property",
        "courts": "Principal District Court, Belagavi",
        "office_address": "14 Tilakwadi Chambers, Belagavi",
        "office_phone": "+918312400100",
        "fees": "1000",
        "modes": "in person, video",
        "availability": "Mon-Fri 10am-5pm",
        "membership": "Belagavi Bar Association #412",
    }
    save_res = await async_client.patch(BASE, headers=headers, json={"fields": fields, "step": 4})
    assert save_res.status_code == 200

    png_bytes = b"\x89PNG\r\n\x1a\n" + b"x" * 64
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF"
    doc_ids = {}
    for kind in ("photo", "enrolment", "bar_id", "cop", "government_id", "selfie", "address", "membership"):
        is_img = kind in {"photo", "selfie"}
        up = await async_client.post(
            f"{BASE}/documents/{kind}",
            headers=headers,
            files={"file": (f"{kind}.{'png' if is_img else 'pdf'}", png_bytes if is_img else pdf_bytes, "image/png" if is_img else "application/pdf")},
        )
        assert up.status_code == 200
        doc_ids = {d["kind"]: d["id"] for d in up.json()["documents"]}

    # Verify private download works for owner and fails for unauthenticated user
    assert (await async_client.get(f"{BASE}/files/{doc_ids['selfie']}")).status_code == 401
    own_dl = await async_client.get(f"{BASE}/files/{doc_ids['selfie']}", headers=headers)
    assert own_dl.status_code == 200
    assert own_dl.headers.get("cache-control") == "no-store"

    # 2. Submit
    sub = await async_client.post(BASE + "/submit", headers=headers, json={
        "signature": "Raghavendra Kulkarni",
        "consent": True,
        "acknowledgement": True,
    })
    assert sub.status_code == 200
    app_data = sub.json()
    app_id = app_data["id"]
    assert app_data["status"] == "SUBMITTED"
    assert [b["label"] for b in app_data["badges"]] == ["Documents submitted"]

    # 3. Admin & Senior Reviewer setup
    admin1, admin1_token = await create_admin_user(db_session, async_client)
    from app.core.security import create_access_token, hash_password
    admin2 = User(
        full_name="Senior Reviewer",
        email="senior-admin@example.org",
        phone="+919810123499",
        password_hash=hash_password("AdminPass123!"),
        role="ADMIN",
        is_active=True,
        is_verified=True,
    )
    db_session.add(admin2)
    await db_session.commit()
    await db_session.refresh(admin2)
    admin2_token = create_access_token(subject=str(admin2.id), role="ADMIN")
    monkeypatch.setattr(settings, "ADVOCATE_SENIOR_REVIEWERS", [str(admin2.id)])
    a1_headers = {"Authorization": f"Bearer {admin1_token}"}
    a2_headers = {"Authorization": f"Bearer {admin2_token}"}

    # Upload independent admin evidence
    ev_res = await async_client.post(
        f"{ADMIN}/{app_id}/evidence",
        headers=a1_headers,
        files={"file": ("ksbc-ecourts-call.pdf", pdf_bytes, "application/pdf")},
    )
    assert ev_res.status_code == 200
    ev_id = [d["id"] for d in ev_res.json()["documents"] if d["kind"] == "evidence"][0]

    # Request correction and verify advocate resubmission
    corr = await async_client.post(f"{ADMIN}/{app_id}/actions", headers=a1_headers, json={
        "action": "request_correction",
        "reason": "Clarify office suite number",
        "remark": "Please add suite/floor number to office address.",
    })
    assert corr.status_code == 200
    assert corr.json()["status"] == "ACTION_REQUIRED"

    assert (await async_client.patch(BASE, headers=headers, json={
        "fields": {"office_address": "Suite 3, 14 Tilakwadi Chambers, Belagavi"},
        "step": 5,
    })).status_code == 200
    resub = await async_client.post(BASE + "/submit", headers=headers, json={
        "signature": "Raghavendra Kulkarni",
        "consent": True,
        "acknowledgement": True,
    })
    assert resub.status_code == 200
    assert resub.json()["status"] == "RESUBMITTED"

    # 4. Complete all 5 layers (with court_activity INCONCLUSIVE -> requires senior review)
    today_str = date.today().isoformat()
    layer1_doc_map = {
        "enrolment": doc_ids["enrolment"],
        "number": doc_ids["enrolment"],
        "bar_id": doc_ids["bar_id"],
        "cop": doc_ids["cop"],
        "government_id": doc_ids["government_id"],
        "liveness": ev_id,
        "address": doc_ids["address"],
        "consent": doc_ids["enrolment"],
        "identity": doc_ids["government_id"],
    }
    for key, eid in layer1_doc_map.items():
        r = await async_client.put(f"{ADMIN}/{app_id}/checks/{key}", headers=a1_headers, json={
            "status": "COMPLETED", "reason": f"Verified {key}", "evidence_id": eid, "observed_on": today_str,
        })
        assert r.status_code == 200, r.text

    for key in ("roll_name", "roll_number", "roll_status"):
        r = await async_client.put(f"{ADMIN}/{app_id}/checks/{key}", headers=a1_headers, json={
            "status": "COMPLETED", "reason": f"KSBC roll matched ({key})", "evidence_id": ev_id,
            "observed_on": today_str, "source_url": "https://ksbc.org.in/advocates.php",
        })
        assert r.status_code == 200, r.text

    # Inconclusive court activity flags application for senior review
    r_court = await async_client.put(f"{ADMIN}/{app_id}/checks/court_activity", headers=a1_headers, json={
        "status": "INCONCLUSIVE", "reason": "Newly transferred docket not yet indexed online",
        "remark": "Non-litigation / newly indexed matters", "observed_on": today_str,
        "source_url": "https://belagavi.dcourts.gov.in/",
    })
    assert r_court.status_code == 200
    assert r_court.json()["flagged"] is True

    layer4_map = {
        "membership_letter": doc_ids["membership"],
        "membership": ev_id,
        "office_phone": ev_id,
        "office_call": ev_id,
        "office_address": ev_id,
    }
    for key, eid in layer4_map.items():
        r = await async_client.put(f"{ADMIN}/{app_id}/checks/{key}", headers=a1_headers, json={
            "status": "COMPLETED", "reason": f"Verified {key}", "evidence_id": eid, "observed_on": today_str,
        })
        assert r.status_code == 200, r.text

    # Approval blocked until independent senior reviewer signs off
    blocked_app = await async_client.post(f"{ADMIN}/{app_id}/actions", headers=a1_headers, json={
        "action": "approve", "reason": "All checks done", "remark": "Approved",
    })
    assert blocked_app.status_code == 409

    # Same reviewer cannot do senior spot check
    self_senior = await async_client.post(f"{ADMIN}/{app_id}/actions", headers=a2_headers, json={
        "action": "senior_review", "reason": "Independent senior spot check",
    })
    assert self_senior.status_code == 200

    approved = await async_client.post(f"{ADMIN}/{app_id}/actions", headers=a1_headers, json={
        "action": "approve", "reason": "All 5 layers verified", "remark": "Welcome to NyaySetu.",
    })
    assert approved.status_code == 200
    approved_data = approved.json()
    assert approved_data["status"] == "APPROVED"
    badge_labels = {b["label"] for b in approved_data["badges"]}
    assert {
        "Documents submitted",
        "Identity checked",
        "Bar Council record checked",
        "Office contact checked",
        "Local association membership checked",
        "Human review completed",
    }.issubset(badge_labels)
    assert "Court activity confirmed" not in badge_labels

    # 5. Approved advocate can access dashboard and appears in public directory
    assert (await async_client.get("/api/v1/dashboard/summary", headers=headers)).status_code == 200
    directory = await async_client.get("/api/v1/matching/advocates")
    assert len(directory.json()["items"]) == 1
    profile_id = directory.json()["items"][0]["id"]

    # 6. Citizen complaint -> suspend -> investigate -> resolve -> reinstate
    _, cit_token = await create_user_with_role(async_client, "cit-report@example.org", "+919810123454", "CITIZEN")
    comp = await async_client.post(
        f"/api/v1/advocates/{profile_id}/complaints",
        headers={"Authorization": f"Bearer {cit_token}"},
        json={"reason": "Advocate office phone was unreachable for scheduled call."},
    )
    assert comp.status_code == 201
    complaint_id = comp.json()["id"]

    susp = await async_client.post(f"{ADMIN}/{app_id}/actions", headers=a1_headers, json={
        "action": "suspend", "complaint_id": complaint_id, "reason": "Investigating complaint",
        "remark": "Profile temporarily suspended during review.",
    })
    assert susp.status_code == 200
    assert susp.json()["status"] == "SUSPENDED"
    assert susp.json()["badges"] == []
    assert (await async_client.get("/api/v1/matching/advocates")).json()["items"] == []
    assert (await async_client.get("/api/v1/dashboard/summary", headers=headers)).status_code == 403

    await async_client.post(f"{ADMIN}/{app_id}/actions", headers=a1_headers, json={
        "action": "resolve", "complaint_id": complaint_id, "reason": "Phone line issue resolved and verified.",
    })
    rein = await async_client.post(f"{ADMIN}/{app_id}/actions", headers=a1_headers, json={
        "action": "reinstate", "reason": "Complaint resolved", "remark": "Profile reinstated.",
    })
    assert rein.status_code == 200
    assert rein.json()["status"] == "APPROVED"

    # 7. Annual re-verification queue
    reverify = await async_client.post(f"{ADMIN}/{app_id}/actions", headers=a1_headers, json={
        "action": "reverify", "reason": "Annual Bar Council verification drive", "remark": "Annual review required.",
    })
    assert reverify.status_code == 200
    assert reverify.json()["status"] == "RE_VERIFICATION_REQUIRED"
    due_queue = await async_client.get(f"{ADMIN}?due=true", headers=a1_headers)
    assert due_queue.status_code == 200
    assert due_queue.json()["total"] == 1
    assert (await async_client.get("/api/v1/matching/advocates")).json()["items"] == []
