"""Transactional application intake, private documents and eligibility queries."""
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import re
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import undefer

from app.core.config import settings
from app.core.errors import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.modules.admin.models import AuditLog
from app.modules.users.models import User
from .checklist import BADGES, DOCUMENTS, FIELDS, checklist
from .models import AdvocateProfile, AdvocateVerificationApplication as Application
from .schemas import normalize_enrollment_number, validate_enrollment_format
from .workflow_models import AdvocateComplaint, ReviewDocument, ReviewFile


def now():
    return datetime.now(timezone.utc)


def demo_enabled():
    return settings.ADVOCATE_DEMO_ENABLED and settings.ENVIRONMENT.lower() in {"development", "demo"}


def eligible_profile_ids():
    return (select(AdvocateProfile.id).join(User, User.id == AdvocateProfile.user_id)
            .join(Application, Application.advocate_id == AdvocateProfile.id)
            .join(ReviewFile, ReviewFile.application_id == Application.id)
            .where(User.is_active.is_(True), User.role == "ADVOCATE",
                   AdvocateProfile.platform_verification_status == "VERIFIED",
                   ReviewFile.status == "APPROVED", ReviewFile.is_demo.is_(False),
                   ReviewFile.next_review_due > date.today()).correlate(None))


def assert_state(review, *allowed):
    if review.status not in allowed:
        raise ConflictException(message=f"This action is unavailable while the application is {review.status.lower()}.")


def audit(db, review, actor, action, before, after, reason="", **details):
    review.updated_at = now()
    db.add(AuditLog(actor_id=actor.id, entity_type="advocate_review_files", entity_id=str(review.application_id),
                    action=action, payload_snapshot={"previous": before, "new": after, "reason": reason, **details}))


async def own(db, user):
    profile = await db.scalar(select(AdvocateProfile).where(AdvocateProfile.user_id == user.id).with_for_update())
    if not profile or user.role != "ADVOCATE":
        raise ForbiddenException(message="An advocate account is required.")
    app = await db.scalar(select(Application).where(Application.advocate_id == profile.id))
    if not app:
        app = Application(advocate_id=profile.id, enrollment_number=profile.bar_council_id,
                          enrollment_number_normalized=normalize_enrollment_number(profile.bar_council_id),
                          enrollment_name=user.full_name, state_bar_council=profile.bar_council_name)
        db.add(app)
        await flush_unique(db)
    review = await db.get(ReviewFile, app.id, with_for_update=True)
    if not review:
        fields = {"full_name":app.enrollment_name, "email":user.email, "phone":user.phone,
                  "city":profile.city, "district":profile.district or "", "council":app.state_bar_council,
                  "enrolment":app.enrollment_number, "experience":str(profile.in_practice_years),
                  "primary_practice":profile.primary_practice, "languages":", ".join(profile.languages or []),
                  "courts":", ".join(profile.courts_of_practice or []),
                  "secondary_practice":", ".join(profile.secondary_practices or [])}
        review = ReviewFile(application_id=app.id, fields=fields, checks=checklist())
        db.add(review)
        await flush_unique(db)
    return review


async def flush_unique(db):
    try:
        await db.flush()
    except IntegrityError as exc:
        raise ConflictException(message="This application or enrolment number already exists. Reload to continue.") from exc


async def by_id(db, application_id):
    review = await db.get(ReviewFile, application_id, with_for_update=True)
    if review is None:
        raise NotFoundException(message="Application not found.")
    return review


def effective_status(review):
    if review.status == "APPROVED" and review.next_review_due and review.next_review_due <= date.today():
        return "RE_VERIFICATION_REQUIRED"
    return review.status


def badges(review):
    if review.is_demo or effective_status(review) in {"SUSPENDED", "REJECTED", "RE_VERIFICATION_REQUIRED", "ACTION_REQUIRED"}:
        return []
    result = []
    if signed := review.declaration.get("signed_at"):
        result.append({"label":"Documents submitted", "date":signed})
    for label, keys in BADGES.items():
        checks = [review.checks.get(k, {}) for k in keys]
        if all(c.get("status") == "COMPLETED" and c.get("reviewed_at") for c in checks):
            result.append({"label":label, "date":max(c["reviewed_at"] for c in checks)})
    return result


async def public_details(db, profile_id):
    result = (await db.execute(select(AdvocateProfile, ReviewFile, User).join(User, User.id == AdvocateProfile.user_id)
              .join(Application, Application.advocate_id == AdvocateProfile.id)
              .join(ReviewFile, ReviewFile.application_id == Application.id)
              .where(AdvocateProfile.id == profile_id, AdvocateProfile.id.in_(eligible_profile_ids())))).first()
    if not result:
        raise NotFoundException(message="This advocate is unavailable.")
    p, r, user = result
    return dict(id=p.id, full_name=r.fields.get("full_name",user.full_name), bar_council_name=p.bar_council_name,
                enrolment=p.bar_council_id, enrolment_year=r.fields.get("year", ""),
                education=r.fields.get("education", ""), bio=p.bio or "",
                primary_practice=p.primary_practice, secondary_practice=p.secondary_practices or [],
                courts=p.courts_of_practice or [], languages=p.languages or [],
                city=p.city, district=p.district or r.fields.get("district", ""), state=p.state,
                office_address=r.fields.get("office_address", ""), membership=r.fields.get("membership", ""),
                in_practice_years=p.in_practice_years, modes=split(r.fields.get("modes", "")),
                availability=r.fields.get("availability", ""), fixed_consultation_fee_inr=p.fixed_consultation_fee_inr,
                is_verified=True, badges=badges(r))


def split(value):
    return [part.strip() for part in value.split(",") if part.strip()]


async def documents(db, review, admin=False):
    query = select(ReviewDocument).where(ReviewDocument.application_id == review.application_id, ReviewDocument.current.is_(True))
    if not admin:
        query = query.where(ReviewDocument.kind != "evidence")
    return list(await db.scalars(query.order_by(ReviewDocument.created_at, ReviewDocument.id)))


async def view(db, review, admin=False):
    await db.flush()
    await db.refresh(review)
    app = await db.get(Application, review.application_id)
    checks = list(review.checks.values())
    applicable = [c for c in checks if c["status"] != "NOT_APPLICABLE"]
    completed = sum(c["status"] == "COMPLETED" for c in applicable)
    public_keys = {"key","label","layer","mandatory","status","remark","reviewed_at"}
    data = dict(id=app.id, applicant_name=review.fields.get("full_name", app.enrollment_name),
                status=effective_status(review), fields=review.fields, step=review.step, is_demo=review.is_demo,
                demo_enabled=demo_enabled(), submitted_at=review.declaration.get("signed_at"), updated_at=review.updated_at,
                progress=review.initial_progress if review.initial_progress is not None else int(100*completed/max(1,len(applicable))),
                checks=checks if admin else [{k:v for k,v in c.items() if k in public_keys} for c in checks],
                documents=[dict(id=d.id,kind=d.kind,name=d.name,sample=d.sample) for d in await documents(db,review,admin)],
                badges=badges(review), remark=review.remark, next_review_due=review.next_review_due, last_verified_at=review.last_verified_at)
    if admin:
        logs = await db.scalars(select(AuditLog).where(AuditLog.entity_type=="advocate_review_files", AuditLog.entity_id==str(app.id)).order_by(AuditLog.created_at.desc(),AuditLog.id.desc()))
        complaints = await db.scalars(select(AdvocateComplaint).where(AdvocateComplaint.application_id==app.id))
        data.update(assigned_to=review.assigned_to, flagged=review.flagged, senior_review_by=review.senior_review_by,
                    declaration=review.declaration, complaints=[dict(id=c.id,reason=c.reason,status=c.status,resolution=c.resolution) for c in complaints],
                    audit=[dict(action=l.action,actor_id=l.actor_id,created_at=l.created_at,payload_snapshot=l.payload_snapshot) for l in logs])
    return data


def validate_fields(fields, complete=False):
    for key, value in fields.items():
        if key not in FIELDS or len(value)>FIELDS[key] or any(ord(c)<32 and c not in "\n\r\t" for c in value):
            raise BadRequestException(message=f"Invalid application field: {key}.")
    if not complete:
        return
    missing = [k for k in FIELDS if not fields.get(k) and k not in {"secondary_practice","membership"}]
    if missing:
        raise BadRequestException(message="Complete these fields: " + ", ".join(missing))
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",fields["email"]):
        raise BadRequestException(message="Enter a valid contact email.")
    for key in ("phone","office_phone"):
        if not re.fullmatch(r"\+?\d{10,15}",re.sub(r"[\s()-]","",fields[key])):
            raise BadRequestException(message=f"Enter a valid {key.replace('_',' ')}.")
    if not fields["year"].isdecimal() or not 1900 <= int(fields["year"]) <= date.today().year:
        raise BadRequestException(message="Enter a valid enrolment year.")
    if not fields["experience"].isdecimal() or int(fields["experience"]) > 90:
        raise BadRequestException(message="Enter valid years of experience.")
    try:
        fee = Decimal(fields["fees"])
        if not fee.is_finite() or fee<0 or fee>99999999 or fee.as_tuple().exponent < -2:
            raise ValueError
    except (ValueError, InvalidOperation):
        raise BadRequestException(message="Enter a nonnegative consultation fee in rupees, with up to two decimal places.")
    valid, message = validate_enrollment_format(fields["enrolment"],fields["council"])
    if not valid:
        raise BadRequestException(message=message)
    for key,limit in (("languages",32),("secondary_practice",64),("courts",128)):
        if any(len(v)>limit for v in split(fields[key] if key in fields else "")):
            raise BadRequestException(message=f"An entry in {key} is too long.")


async def save(db, review, user, fields, step):
    assert_state(review, "DRAFT","ACTION_REQUIRED")
    validate_fields(fields)
    review.fields = {**review.fields, **{k:v.strip() for k,v in fields.items()}}
    review.step = step
    return await view(db, review)


async def upload(db, review, user, kind, file, admin=False):
    if admin:
        if kind != "evidence":
            raise BadRequestException(message="Invalid evidence type.")
    else:
        assert_state(review, "DRAFT","ACTION_REQUIRED")
        if kind not in DOCUMENTS:
            raise BadRequestException(message="Unknown document kind.")
    data = await file.read(5*1024*1024+1)
    if not data or len(data)>5*1024*1024:
        raise BadRequestException(message="Choose a file of up to 5 MiB.")
    types = [(b"%PDF-", "application/pdf"), (b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png")]
    mime = next((m for sig,m in types if data.startswith(sig)),None)
    if not mime or kind in {"photo","selfie"} and not mime.startswith("image/"):
        raise BadRequestException(message="Choose a JPEG or PNG image, or PDF for a document.")
    if not admin:
        for d in await documents(db,review):
            if d.kind == kind:
                d.current = False
                if review.status=="DRAFT":
                    await db.delete(d)
    doc = ReviewDocument(application_id=review.application_id, kind=kind, name=(file.filename or kind).replace("\\","/").split("/")[-1][:200],
                         mime=mime, content=data)
    db.add(doc)
    await db.flush()
    audit(db,review,user,"DOCUMENT_ADDED",None,kind,evidence_id=str(doc.id))
    return await view(db,review,admin)


async def demo(db, review, user):
    assert_state(review,"DRAFT")
    if not demo_enabled():
        raise ForbiddenException(message="Demo autofill is disabled.")
    suffix = str(review.application_id.int % 999999)
    review.fields = dict(full_name="Ananya Kamat (Demo)",email="ananya@example.invalid",phone="+919000000000",
        city="Belagavi",district="Belagavi",languages="Kannada, Marathi, English",council="Karnataka State Bar Council",
        enrolment=f"KAR/{suffix}/2018",year="2018",cop="Sample CoP, demonstration only",education="LL.B.",
        experience="7",primary_practice="Civil Litigation",secondary_practice="Property",courts="District Court, Belagavi",
        office_address="12 Example Chambers, Belagavi (fictional)",office_phone="+918310000000",fees="900",
        modes="phone, video",availability="Weekdays by appointment",membership="Fictional membership")
    review.is_demo = True
    await db.execute(delete(ReviewDocument).where(ReviewDocument.application_id==review.application_id))
    for kind in sorted(DOCUMENTS):
        db.add(ReviewDocument(application_id=review.application_id,kind=kind,name=f"SAMPLE-{kind}.txt",
            mime="text/plain",content=f"SAMPLE ONLY — fictional {kind}. No identity or liveness verification.".encode(),sample=True))
    audit(db,review,user,"DEMO_AUTOFILL","DRAFT","DRAFT")
    return await view(db,review)


async def submit(db,review,user,req):
    assert_state(review,"DRAFT","ACTION_REQUIRED")
    f = review.fields
    validate_fields(f,True)
    if req.signature.strip().casefold()!=f["full_name"].casefold() or not (req.consent and req.acknowledgement):
        raise BadRequestException(message="Sign with your full legal name and confirm both declarations.")
    docs = await documents(db,review)
    missing = DOCUMENTS - {"membership"} - {d.kind for d in docs}
    if missing:
        raise BadRequestException(message="Supply the required documents: " + ", ".join(sorted(missing)))
    app = await db.get(Application,review.application_id)
    profile = await db.get(AdvocateProfile,app.advocate_id)
    number = normalize_enrollment_number(f["enrolment"])
    app.enrollment_number_normalized = number
    app.enrollment_number = profile.bar_council_id = number
    app.enrollment_name = f["full_name"]
    app.state_bar_council = profile.bar_council_name = f["council"]
    profile.city, profile.district = f["city"], f["district"]
    profile.in_practice_years, profile.primary_practice = int(f["experience"]),f["primary_practice"]
    profile.courts_of_practice,profile.languages = split(f["courts"]),split(f["languages"])
    profile.secondary_practices = split(f.get("secondary_practice",""))
    profile.fixed_consultation_fee_inr = Decimal(f["fees"])
    app.platform_verification_status = profile.platform_verification_status = "SUBMITTED"
    before=review.status
    review.status = "SUBMITTED" if before=="DRAFT" else "RESUBMITTED"
    review.declaration = {"version":"pilot-1","signature":req.signature.strip(),"consent":True,"acknowledgement":True,
                          "signed_at":now().isoformat(),"actor_id":str(user.id)}
    review.checks = checklist()
    review.senior_review_by = None
    review.step = 5
    app.submitted_at = now()
    await flush_unique(db)
    audit(db,review,user,"APPLICATION_SIGNED",before,review.status,declaration_version="pilot-1",
          consent=True,acknowledgement=True,documents=[str(d.id) for d in docs])
    return await view(db,review)


async def private_doc(db,doc_id,user):
    doc = await db.scalar(
        select(ReviewDocument).options(undefer(ReviewDocument.content)).where(ReviewDocument.id == doc_id)
    )
    if not doc:
        raise NotFoundException(message="Document not found.")
    app = await db.get(Application,doc.application_id)
    profile = await db.get(AdvocateProfile,app.advocate_id)
    if user.role != "ADMIN" and (user.id != profile.user_id or doc.kind=="evidence" or not doc.current):
        raise NotFoundException(message="Document not found.")
    return doc


async def remove_doc(db, review, user, doc_id):
    assert_state(review, "DRAFT", "ACTION_REQUIRED")
    doc = await db.get(ReviewDocument, doc_id)
    if not doc or doc.application_id != review.application_id or not doc.current or doc.kind == "evidence":
        raise NotFoundException(message="Document not found.")
    kind = doc.kind
    if review.status == "DRAFT":
        await db.delete(doc)
    else:
        doc.current = False
    await db.flush()
    audit(db, review, user, "DOCUMENT_REMOVED", kind, None, evidence_id=str(doc_id))
    return await view(db, review)


async def reapply(db, review, user):
    assert_state(review, "REJECTED")
    app = await db.get(Application, review.application_id)
    profile = await db.get(AdvocateProfile, app.advocate_id)
    review.status = "DRAFT"
    review.step = 1
    review.remark = None
    review.flagged = False
    review.senior_review_by = None
    review.declaration = {}
    review.checks = checklist()
    review.initial_progress = None
    app.platform_verification_status = profile.platform_verification_status = "PENDING"
    audit(db, review, user, "APPLICATION_REAPPLIED", "REJECTED", "DRAFT")
    return await view(db, review)


async def file_complaint(db, profile_id, reporter, reason):
    profile = await db.get(AdvocateProfile, profile_id)
    if not profile:
        raise NotFoundException(message="Advocate profile not found.")
    if profile.user_id == reporter.id:
        raise BadRequestException(message="You cannot file a complaint against your own profile.")
    app = await db.scalar(select(Application).where(Application.advocate_id == profile.id))
    if not app:
        raise NotFoundException(message="Advocate application not found.")
    review = await by_id(db, app.id)
    if review.is_demo or review.status not in {"APPROVED", "RE_VERIFICATION_REQUIRED", "SUSPENDED"}:
        raise NotFoundException(message="This advocate is unavailable.")
    complaint = AdvocateComplaint(application_id=app.id, reporter_id=reporter.id, reason=reason.strip())
    db.add(complaint)
    await db.flush()
    audit(db, review, reporter, "COMPLAINT_FILED", review.status, review.status, reason=reason.strip(), complaint_id=str(complaint.id))
    return {"id": complaint.id, "status": complaint.status}
