"""Manual review decisions and monitoring. All mutations lock the same application row."""
from datetime import date, timedelta
from urllib.parse import urlsplit

from sqlalchemy import delete, func, or_, select

from app.core.config import settings
from app.core.errors import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.modules.users.models import User
from .checklist import DOC_CHECKS, WAIVABLE, checklist
from .models import AdvocateProfile, AdvocateVerificationApplication as Application
from .workflow import assert_state, audit, by_id, effective_status, now, view
from .workflow_models import AdvocateComplaint, ReviewDocument, ReviewFile

REVIEWABLE = ("SUBMITTED","UNDER_REVIEW","RESUBMITTED","RE_VERIFICATION_REQUIRED")


async def review_file(db, app_id, admin):
    review = await by_id(db,app_id)
    app = await db.get(Application,app_id)
    profile = await db.get(AdvocateProfile,app.advocate_id)
    if admin.role != "ADMIN" or profile.user_id == admin.id:
        raise ForbiddenException(message="An independent administrator must review this application.")
    return review,app,profile


async def evidence(db,review,evidence_id):
    if not evidence_id:
        return None
    doc = await db.get(ReviewDocument,evidence_id)
    if not doc or doc.application_id!=review.application_id or not doc.current or doc.sample:
        raise BadRequestException(message="Choose current, genuine supporting evidence from this application.")
    return doc


def synchronize(review,app,profile):
    legacy = {"DRAFT":"PENDING","SUBMITTED":"SUBMITTED","RESUBMITTED":"SUBMITTED","APPROVED":"VERIFIED",
              "REJECTED":"REJECTED","ACTION_REQUIRED":"NEEDS_MORE_INFORMATION"}.get(review.status,"UNDER_REVIEW")
    app.platform_verification_status = profile.platform_verification_status = legacy


async def record_check(db,app_id,key,admin,req):
    r,app,p = await review_file(db,app_id,admin)
    assert_state(r,*REVIEWABLE)
    if key not in r.checks or key=="final":
        raise BadRequestException(message="Select an individual check. Record final review through the decision controls.")
    if r.assigned_to and r.assigned_to!=admin.id:
        raise ForbiddenException(message="This review is assigned to another administrator.")
    old = r.checks[key]
    status = req.status
    doc = await evidence(db,r,req.evidence_id)
    source = str(req.source_url or "")
    if status in {"COMPLETED","NOT_APPLICABLE"}:
        if r.is_demo:
            raise ConflictException(message="Synthetic applications cannot receive verification results.")
        if not req.observed_on or req.observed_on>date.today():
            raise BadRequestException(message="Provide the date the evidence was checked.")
        if not doc:
            raise BadRequestException(message="Attach supporting evidence before completing a check.")
        if status=="NOT_APPLICABLE" and key not in WAIVABLE:
            raise BadRequestException(message="This mandatory identity or eligibility check cannot be waived.")
        if status=="COMPLETED":
            expected = DOC_CHECKS.get(key)
            if expected and doc.kind!=expected:
                raise BadRequestException(message=f"Review the current {expected} document.")
            if old["layer"] in (2,3) or key in {"liveness","office_call","membership"}:
                if doc.kind!="evidence":
                    raise BadRequestException(message="Attach an independent verification record.")
            if old["layer"] in (2,3):
                host = (urlsplit(source).hostname or "").lower()
                karnataka = "karnataka" in app.state_bar_council.lower() or app.enrollment_number_normalized.startswith("KAR/")
                domains = ("ksbc.org.in",) if old["layer"]==2 and karnataka else ()
                if old["layer"]==3:
                    domains=("ecourts.gov.in","dcourts.gov.in","judiciary.gov.in","karnatakajudiciary.kar.nic.in")
                if not host or domains and not any(host==d or host.endswith("."+d) for d in domains):
                    raise BadRequestException(message="Record the official source URL for this check.")
            if key=="court_activity" and not (req.court and req.case_reference and req.appearance):
                raise BadRequestException(message="Record court, case reference and available appearance details.")
    if status=="ACTION_REQUIRED" and not req.remark:
        raise BadRequestException(message="Explain the requested correction to the applicant.")
    previous=r.status
    if status in {"ACTION_REQUIRED","FAILED"} and old["layer"]==1 or status=="ACTION_REQUIRED":
        if not req.remark:
            raise BadRequestException(message="Explain the discrepancy and required document to the applicant.")
        r.status="ACTION_REQUIRED"
        r.remark=req.remark
    elif r.status!="RE_VERIFICATION_REQUIRED":
        r.status="UNDER_REVIEW"
    if status in {"INCONCLUSIVE","FAILED"}:
        r.flagged=True
    r.senior_review_by=None
    changes = dict(status=status,notes=req.reason,remark=req.remark,reviewer_id=str(admin.id),
                   reviewed_at=now().isoformat(),observed_on=req.observed_on.isoformat() if req.observed_on else None,
                   evidence_id=str(doc.id) if doc else None,source_url=source,court=req.court,
                   case_reference=req.case_reference,appearance=req.appearance)
    r.checks={**r.checks,key:{**old,**changes}}
    audit(db,r,admin,"CHECK_REVIEWED",old["status"],status,req.reason,check=key,
          evidence_id=changes["evidence_id"],record=changes,application_previous=previous,application_new=r.status)
    synchronize(r,app,p)
    return await view(db,r,True)


def require_ready(r):
    for c in r.checks.values():
        if c["key"]=="final":
            continue
        if c["status"] in {"COMPLETED","NOT_APPLICABLE"}:
            continue
        if not c["mandatory"] and c["status"]=="INCONCLUSIVE" and r.senior_review_by:
            continue
        raise ConflictException(message="Resolve the outstanding check: "+c["label"])
    if r.flagged and not r.senior_review_by:
        raise ConflictException(message="A designated senior reviewer must sign off.")


async def action(db,app_id,admin,req):
    r,app,p = await review_file(db,app_id,admin)
    previous = r.status
    kind=req.action
    doc = await evidence(db,r,req.evidence_id)
    complaint=None
    if req.complaint_id:
        complaint=await db.get(AdvocateComplaint,req.complaint_id,with_for_update=True)
        if not complaint or complaint.application_id!=app_id:
            raise NotFoundException(message="Complaint not found.")
    if kind in {"investigate","resolve","suspend"} and (not complaint or complaint.status=="RESOLVED"):
        raise ConflictException(message="Select an open complaint for this application.")
    if kind=="assign":
        reviewer=await db.get(User,req.reviewer_id) if req.reviewer_id else admin
        if not reviewer or not reviewer.is_active or reviewer.role!="ADMIN" or reviewer.id==p.user_id:
            raise BadRequestException(message="Choose an active, independent administrator.")
        r.assigned_to=reviewer.id
    elif kind=="flag":
        assert_state(r,*REVIEWABLE)
        r.flagged=True
        r.senior_review_by=None
    elif kind=="senior_review":
        assert_state(r,*REVIEWABLE)
        if str(admin.id) not in settings.ADVOCATE_SENIOR_REVIEWERS:
            raise ForbiddenException(message="Senior reviewer authorisation is required.")
        if any(c.get("reviewer_id")==str(admin.id) for c in r.checks.values()):
            raise ForbiddenException(message="A second reviewer must perform the senior review.")
        r.senior_review_by=admin.id
    elif kind in {"approve","reject","request_correction"}:
        assert_state(r,*REVIEWABLE)
        if r.assigned_to and r.assigned_to!=admin.id:
            raise ForbiddenException(message="This application is assigned to another reviewer.")
        if kind!="request_correction" and r.flagged and not r.senior_review_by:
            raise ConflictException(message="Flagged applications require independent senior review.")
        if kind=="approve":
            require_ready(r)
            if r.is_demo:
                raise ConflictException(message="Demo applications cannot be approved.")
            r.status="APPROVED"
            timestamp=now()
            r.last_verified_at=timestamp
            try:
                r.next_review_due=timestamp.date().replace(year=timestamp.year+1)
            except ValueError:
                r.next_review_due=date(timestamp.year+1,2,28)
            r.checks={**r.checks,"final":{**r.checks["final"],"status":"COMPLETED","reviewer_id":str(admin.id),
                       "reviewed_at":timestamp.isoformat(),"remark":req.remark,"notes":req.reason}}
            if r.initial_progress is None:
                applicable=[c for c in r.checks.values() if c["status"]!="NOT_APPLICABLE"]
                r.initial_progress=int(100*sum(c["status"]=="COMPLETED" for c in applicable)/len(applicable))
        else:
            if not req.remark:
                raise BadRequestException(message="Provide applicant-visible reasons or correction instructions.")
            r.status="REJECTED" if kind=="reject" else "ACTION_REQUIRED"
            if kind=="reject":
                r.checks={**r.checks,"final":{**r.checks["final"],"status":"FAILED","reviewer_id":str(admin.id),
                          "reviewed_at":now().isoformat(),"notes":req.reason,"remark":req.remark}}
        r.remark=req.remark
        app.decided_at=now() if kind!="request_correction" else None
        app.reviewer_id=admin.id
    elif kind=="suspend":
        assert_state(r,"APPROVED","RE_VERIFICATION_REQUIRED")
        r.status="SUSPENDED"
        r.remark=req.remark or "Your practice profile is suspended pending review."
        complaint.status="INVESTIGATING"
    elif kind=="investigate":
        complaint.status="INVESTIGATING"
    elif kind=="resolve":
        if complaint.status!="INVESTIGATING":
            raise ConflictException(message="Record the investigation before resolving the complaint.")
        complaint.status="RESOLVED"
        complaint.resolution=req.reason
    elif kind=="reinstate":
        assert_state(r,"SUSPENDED")
        unresolved=await db.scalar(select(func.count()).select_from(AdvocateComplaint).where(
            AdvocateComplaint.application_id==app_id,AdvocateComplaint.status!="RESOLVED"))
        if unresolved or not r.next_review_due or r.next_review_due<=date.today() or r.checks["final"]["status"]!="COMPLETED":
            raise ConflictException(message="Resolve complaints and complete current verification before reinstatement.")
        r.status="APPROVED"
        r.remark=req.remark
    elif kind=="reverify":
        assert_state(r,"APPROVED","SUSPENDED")
        if previous=="SUSPENDED" and await db.scalar(select(AdvocateComplaint.id).where(
                AdvocateComplaint.application_id==app_id,AdvocateComplaint.status!="RESOLVED").limit(1)):
            raise ConflictException(message="Resolve the suspension investigation first.")
        r.status="RE_VERIFICATION_REQUIRED"
        r.checks=checklist()
        r.flagged=False
        r.senior_review_by=None
        r.remark=req.remark
    elif kind=="purge":
        assert_state(r,"REJECTED","DRAFT")
        if r.updated_at.date()+timedelta(days=max(0,settings.ADVOCATE_RETENTION_DAYS))>date.today():
            raise ConflictException(message="The configured retention interval has not elapsed.")
        await db.execute(delete(ReviewDocument).where(ReviewDocument.application_id==app_id))
        r.fields={}
        r.declaration={}
        r.checks=checklist()
    else:
        raise BadRequestException(message="Unknown review action.")
    synchronize(r,app,p)
    audit(db,r,admin,kind.upper(),previous,r.status,req.reason,
          reviewer_id=str(r.assigned_to) if r.assigned_to else None,complaint_id=str(complaint.id) if complaint else None,
          complaint_status=complaint.status if complaint else None,evidence_id=str(doc.id) if doc else None,remark=req.remark)
    return await view(db,r,True)


async def queue(db,q,status,due,offset,limit):
    query=select(ReviewFile,Application).join(Application,Application.id==ReviewFile.application_id)
    expired=(ReviewFile.status=="APPROVED") & (ReviewFile.next_review_due<=date.today())
    if due or status=="RE_VERIFICATION_REQUIRED":
        query=query.where(or_(expired, ReviewFile.status=="RE_VERIFICATION_REQUIRED"))
    elif status:
        query=query.where(ReviewFile.status==status)
        if status=="APPROVED":
            query=query.where(ReviewFile.next_review_due>date.today())
    if q:
        query=query.where(or_(Application.enrollment_name.icontains(q,autoescape=True),
                              Application.enrollment_number.icontains(q,autoescape=True),
                              func.lower(func.cast(Application.id, __import__("sqlalchemy").String)).contains(q.lower().replace("-",""))))
    total=await db.scalar(select(func.count()).select_from(query.subquery()))
    rows=(await db.execute(query.order_by(ReviewFile.updated_at.desc(),ReviewFile.application_id).offset(offset).limit(limit))).all()
    return dict(total=total,items=[dict(id=a.id,applicant_name=r.fields.get("full_name",a.enrollment_name),
                status=effective_status(r),next_review_due=r.next_review_due) for r,a in rows])
