"""Five-layer review extension of the existing credential application."""
from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, JSON, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin


class ReviewFile(Base, TimestampMixin):
    __tablename__ = "advocate_review_files"

    application_id: Mapped[UUID] = mapped_column(ForeignKey("advocate_verification_applications.id", ondelete="CASCADE"), primary_key=True)
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    fields: Mapped[dict] = mapped_column(JSON, default=dict)
    checks: Mapped[dict] = mapped_column(JSON, default=dict)
    declaration: Mapped[dict] = mapped_column(JSON, default=dict)
    step: Mapped[int] = mapped_column(default=1)
    is_demo: Mapped[bool] = mapped_column(default=False)
    flagged: Mapped[bool] = mapped_column(default=False)
    assigned_to: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    senior_review_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    remark: Mapped[str | None]
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_review_due: Mapped[date | None] = mapped_column(index=True)
    initial_progress: Mapped[int | None]
    version: Mapped[int] = mapped_column(default=1)
    __mapper_args__ = {"version_id_col": version}


class ReviewDocument(Base, TimestampMixin):
    __tablename__ = "advocate_review_documents"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("advocate_review_files.application_id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(200))
    mime: Mapped[str] = mapped_column(String(64))
    content: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)
    sample: Mapped[bool] = mapped_column(default=False)
    current: Mapped[bool] = mapped_column(default=True)


class AdvocateComplaint(Base, TimestampMixin):
    __tablename__ = "advocate_complaints"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("advocate_review_files.application_id", ondelete="CASCADE"), index=True)
    reporter_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str]
    status: Mapped[str] = mapped_column(String(32), default="OPEN")
    resolution: Mapped[str | None]
