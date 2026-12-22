"""
Employer / Recruiter API routes.
Handles employer dashboard, internship CRUD, applicant viewing, status management, and analytics.
"""

import uuid
from typing import List, Optional
from pydantic import BaseModel

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import CurrentEmployer
from app.core.exceptions import http_400, http_403, http_404
from app.database import get_db
from app.models.application import Application
from app.models.internship import Internship, InternshipSkill
from app.models.notification import Notification
from app.models.resume import Resume, ResumeSkill
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.internship import (
    InternshipCreate,
    InternshipResponse,
    InternshipUpdate,
)

router = APIRouter(prefix="/employer", tags=["Employer"])


# ── Schemas for Employer Responses ─────────────────────────────


class EmployerStatsResponse(BaseModel):
    total_internships: int
    active_postings: int
    total_applicants: int


class EmployerInternshipItem(InternshipResponse):
    applicant_count: int = 0


class EmployerInternshipListResponse(BaseModel):
    total: int
    items: List[EmployerInternshipItem]


class ApplicantItem(BaseModel):
    application_id: uuid.UUID
    internship_id: uuid.UUID
    user_id: uuid.UUID
    applicant_name: str
    applicant_email: str
    applicant_phone: Optional[str] = None
    status: str
    applied_at: str
    cover_letter: Optional[str] = None
    skills: List[str] = []
    resume_id: Optional[uuid.UUID] = None
    resume_filename: Optional[str] = None


class ApplicantListResponse(BaseModel):
    total: int
    internship_title: str
    items: List[ApplicantItem]


class StatusUpdatePayload(BaseModel):
    status: str


# ── 1. Stats / Dashboard Summary ───────────────────────────────


@router.get(
    "/stats",
    response_model=EmployerStatsResponse,
    summary="Get summary metrics for current employer",
)
async def get_employer_stats(
    current_employer: CurrentEmployer,
    db: AsyncSession = Depends(get_db),
) -> EmployerStatsResponse:
    """Return total internships, active postings, and total applicants for employer."""
    # Count total internships owned
    tot_res = await db.execute(
        select(func.count(Internship.id)).where(
            Internship.employer_id == current_employer.id
        )
    )
    total_internships = tot_res.scalar_one() or 0

    # Count active postings
    act_res = await db.execute(
        select(func.count(Internship.id)).where(
            Internship.employer_id == current_employer.id,
            Internship.is_active == True,  # noqa: E712
        )
    )
    active_postings = act_res.scalar_one() or 0

    # Count total applicants across employer's internships
    app_res = await db.execute(
        select(func.count(Application.id))
        .join(Internship, Application.internship_id == Internship.id)
        .where(Internship.employer_id == current_employer.id)
    )
    total_applicants = app_res.scalar_one() or 0

    return EmployerStatsResponse(
        total_internships=total_internships,
        active_postings=active_postings,
        total_applicants=total_applicants,
    )


# ── 2. Employer Internship Management ──────────────────────────


@router.get(
    "/internships",
    response_model=EmployerInternshipListResponse,
    summary="List internships owned by authenticated employer",
)
async def list_employer_internships(
    current_employer: CurrentEmployer,
    db: AsyncSession = Depends(get_db),
) -> EmployerInternshipListResponse:
    """Return all internships created by the authenticated employer along with applicant counts."""
    # Query employer's internships
    result = await db.execute(
        select(Internship)
        .where(Internship.employer_id == current_employer.id)
        .order_by(Internship.created_at.desc())
    )
    internships = result.scalars().all()

    items = []
    for i in internships:
        # Get applicant count for each internship
        cnt_res = await db.execute(
            select(func.count(Application.id)).where(
                Application.internship_id == i.id
            )
        )
        cnt = cnt_res.scalar_one() or 0

        item_dict = InternshipResponse.model_validate(i).model_dump()
        item_dict["applicant_count"] = cnt
        items.append(EmployerInternshipItem(**item_dict))

    return EmployerInternshipListResponse(total=len(items), items=items)


@router.post(
    "/internships",
    response_model=InternshipResponse,
    status_code=201,
    summary="Post a new internship (employer)",
)
async def create_employer_internship(
    payload: InternshipCreate,
    current_employer: CurrentEmployer,
    db: AsyncSession = Depends(get_db),
) -> InternshipResponse:
    """Create a new internship listing owned by the current employer.
    
    The employer_id is ALWAYS set from current_employer.id and client values are ignored.
    """
    data = payload.model_dump()
    data["employer_id"] = current_employer.id

    internship = Internship(**data)

    # Generate semantic embedding (best-effort)
    try:
        from app.services.embeddings import embed_one, internship_to_text

        vector = await embed_one(internship_to_text(internship))
        if vector:
            internship.embedding = vector
    except Exception:
        pass

    db.add(internship)
    await db.commit()
    await db.refresh(internship)

    return InternshipResponse.model_validate(internship)


@router.get(
    "/internships/{internship_id}",
    response_model=EmployerInternshipItem,
    summary="Get an internship owned by current employer",
)
async def get_employer_internship(
    internship_id: uuid.UUID,
    current_employer: CurrentEmployer,
    db: AsyncSession = Depends(get_db),
) -> EmployerInternshipItem:
    """Fetch an internship owned by current employer. Returns 403 if owned by another employer."""
    result = await db.execute(
        select(Internship).where(Internship.id == internship_id)
    )
    internship = result.scalar_one_or_none()
    if not internship:
        raise http_404(f"Internship {internship_id} not found.")

    if internship.employer_id != current_employer.id:
        raise http_403("You do not have access to this internship.")

    cnt_res = await db.execute(
        select(func.count(Application.id)).where(
            Application.internship_id == internship.id
        )
    )
    cnt = cnt_res.scalar_one() or 0

    item_dict = InternshipResponse.model_validate(internship).model_dump()
    item_dict["applicant_count"] = cnt
    return EmployerInternshipItem(**item_dict)


@router.patch(
    "/internships/{internship_id}",
    response_model=InternshipResponse,
    summary="Edit an internship owned by current employer",
)
async def update_employer_internship(
    internship_id: uuid.UUID,
    payload: InternshipUpdate,
    current_employer: CurrentEmployer,
    db: AsyncSession = Depends(get_db),
) -> InternshipResponse:
    """Update an internship owned by current employer. Rejects ownership changes."""
    result = await db.execute(
        select(Internship).where(Internship.id == internship_id)
    )
    internship = result.scalar_one_or_none()
    if not internship:
        raise http_404(f"Internship {internship_id} not found.")

    if internship.employer_id != current_employer.id:
        raise http_403("You are not authorized to edit this internship.")

    update_data = payload.model_dump(exclude_unset=True)
    # Never allow client to mutate ownership
    update_data.pop("employer_id", None)

    for field, value in update_data.items():
        setattr(internship, field, value)

    await db.commit()
    await db.refresh(internship)
    return InternshipResponse.model_validate(internship)


@router.post(
    "/internships/{internship_id}/close",
    response_model=InternshipResponse,
    summary="Close an internship owned by current employer",
)
async def close_employer_internship(
    internship_id: uuid.UUID,
    current_employer: CurrentEmployer,
    db: AsyncSession = Depends(get_db),
) -> InternshipResponse:
    """Deactivate (close) an internship owned by current employer."""
    result = await db.execute(
        select(Internship).where(Internship.id == internship_id)
    )
    internship = result.scalar_one_or_none()
    if not internship:
        raise http_404(f"Internship {internship_id} not found.")

    if internship.employer_id != current_employer.id:
        raise http_403("You are not authorized to close this internship.")

    internship.is_active = False
    await db.commit()
    await db.refresh(internship)
    return InternshipResponse.model_validate(internship)


@router.delete(
    "/internships/{internship_id}",
    status_code=204,
    summary="Delete/deactivate an internship owned by current employer",
)
async def delete_employer_internship(
    internship_id: uuid.UUID,
    current_employer: CurrentEmployer,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete an internship owned by current employer."""
    result = await db.execute(
        select(Internship).where(Internship.id == internship_id)
    )
    internship = result.scalar_one_or_none()
    if not internship:
        raise http_404(f"Internship {internship_id} not found.")

    if internship.employer_id != current_employer.id:
        raise http_403("You are not authorized to delete this internship.")

    await db.delete(internship)
    await db.commit()


# ── 3. Employer Applicants Management ─────────────────────────


@router.get(
    "/internships/{internship_id}/applicants",
    response_model=ApplicantListResponse,
    summary="Get applicants for an internship owned by employer",
)
async def get_internship_applicants(
    internship_id: uuid.UUID,
    current_employer: CurrentEmployer,
    db: AsyncSession = Depends(get_db),
) -> ApplicantListResponse:
    """List all applicants for an internship owned by current employer."""
    # Verify internship exists and check ownership
    res_int = await db.execute(
        select(Internship).where(Internship.id == internship_id)
    )
    internship = res_int.scalar_one_or_none()
    if not internship:
        raise http_404(f"Internship {internship_id} not found.")

    if internship.employer_id != current_employer.id:
        raise http_403("You are not authorized to view applicants for this internship.")

    # Query applications for this internship
    res_apps = await db.execute(
        select(Application)
        .where(Application.internship_id == internship_id)
        .options(selectinload(Application.user))
        .order_by(Application.created_at.desc())
    )
    applications = res_apps.scalars().all()

    items = []
    for app in applications:
        candidate = app.user
        cand_name = candidate.full_name if candidate else "Unknown Candidate"
        cand_email = candidate.email if candidate else ""
        cand_phone = candidate.phone if candidate else None

        # Fetch active resume and skills for candidate
        res_res = await db.execute(
            select(Resume)
            .where(Resume.user_id == app.user_id, Resume.is_active.is_(True))
            .options(
                selectinload(Resume.resume_skills).selectinload(ResumeSkill.skill)
            )
            .order_by(Resume.created_at.desc())
        )
        resume = res_res.scalars().first()

        skills = []
        resume_id = None
        resume_filename = None

        if resume:
            resume_id = resume.id
            resume_filename = resume.original_filename
            for rs in resume.resume_skills:
                if rs.skill and rs.skill.name:
                    skills.append(rs.skill.name)

        # Normalize status display
        st = app.status.lower() if app.status else "applied"
        if st in ("pending", "under_review"):
            st = "applied"

        items.append(
            ApplicantItem(
                application_id=app.id,
                internship_id=app.internship_id,
                user_id=app.user_id,
                applicant_name=cand_name,
                applicant_email=cand_email,
                applicant_phone=cand_phone,
                status=st,
                applied_at=app.created_at.isoformat() if app.created_at else "",
                cover_letter=app.cover_letter,
                skills=skills,
                resume_id=resume_id,
                resume_filename=resume_filename,
            )
        )

    return ApplicantListResponse(
        total=len(items),
        internship_title=internship.title,
        items=items,
    )


@router.patch(
    "/applications/{application_id}/status",
    response_model=ApplicantItem,
    summary="Update application status (shortlist / reject)",
)
async def update_applicant_status(
    application_id: uuid.UUID,
    payload: StatusUpdatePayload,
    current_employer: CurrentEmployer,
    db: AsyncSession = Depends(get_db),
) -> ApplicantItem:
    """Update status of an applicant for an internship owned by current employer."""
    res_app = await db.execute(
        select(Application)
        .where(Application.id == application_id)
        .options(
            selectinload(Application.internship),
            selectinload(Application.user),
        )
    )
    application = res_app.scalar_one_or_none()
    if not application:
        raise http_404(f"Application {application_id} not found.")

    if not application.internship or application.internship.employer_id != current_employer.id:
        raise http_403("You are not authorized to update status for this application.")

    new_status = payload.status.strip().lower()
    if new_status not in ("applied", "pending", "shortlisted", "rejected"):
        raise http_400(f"Invalid status '{payload.status}'. Allowed: applied, shortlisted, rejected.")

    db_status = "SHORTLISTED" if new_status == "shortlisted" else ("REJECTED" if new_status == "rejected" else "PENDING")
    application.status = db_status

    # Notify student
    role_title = application.internship.title if application.internship else "Internship"
    company = application.internship.company if application.internship else "Employer"
    status_disp = new_status.capitalize()

    notification = Notification(
        user_id=application.user_id,
        title="Application Status Update",
        message=f"Your application for {role_title} at {company} has been updated to {status_disp}.",
    )
    db.add(notification)
    await db.commit()
    await db.refresh(application)

    # Return updated applicant item
    res_res = await db.execute(
        select(Resume)
        .where(Resume.user_id == application.user_id, Resume.is_active.is_(True))
        .options(selectinload(Resume.resume_skills).selectinload(ResumeSkill.skill))
        .order_by(Resume.created_at.desc())
    )
    resume = res_res.scalars().first()
    skills = [rs.skill.name for rs in (resume.resume_skills if resume else []) if rs.skill]

    return ApplicantItem(
        application_id=application.id,
        internship_id=application.internship_id,
        user_id=application.user_id,
        applicant_name=application.user.full_name if application.user else "Candidate",
        applicant_email=application.user.email if application.user else "",
        applicant_phone=application.user.phone if application.user else None,
        status=new_status,
        applied_at=application.created_at.isoformat() if application.created_at else "",
        cover_letter=application.cover_letter,
        skills=skills,
        resume_id=resume.id if resume else None,
        resume_filename=resume.original_filename if resume else None,
    )
