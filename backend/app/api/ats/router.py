"""
ATS Score Matcher — score a student's resume against ONE specific internship,
the way an Applicant Tracking System would: keyword (skill) overlap + semantic
fit, with matched / missing keywords and concrete improvement tips.

Reuses the same signals as the recommendation engine:
  • skill overlap  = matched required-skills / required-skills
  • semantic fit   = cosine similarity of the (normalized) resume & role vectors
"""

import uuid
from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser
from app.core.exceptions import http_400, http_404
from app.database import get_db
from app.models.internship import Internship, InternshipSkill
from app.models.resume import Resume, ResumeSkill

router = APIRouter(prefix="/ats", tags=["ATS Score"])


class ATSRequest(BaseModel):
    internship_id: uuid.UUID


class ATSResponse(BaseModel):
    score: int  # overall ATS score 0-100
    semantic: int  # semantic fit 0-100
    skill: int  # keyword/skill match 0-100
    matched_keywords: List[str]
    missing_keywords: List[str]
    tips: List[str]


def _cosine(a, b) -> float:
    """Cosine similarity of two vectors. Our embeddings are L2-normalized, so
    the dot product already equals cosine. Guards against missing vectors."""
    if a is None or b is None:
        return 0.0
    dot = sum(float(x) * float(y) for x, y in zip(list(a), list(b)))
    return max(0.0, min(1.0, dot))


@router.post(
    "/score",
    response_model=ATSResponse,
    summary="ATS score of your resume against one internship",
)
async def ats_score(
    payload: ATSRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> ATSResponse:
    # 1. Student's active resume (with skills + embedding).
    resume = (
        (
            await db.execute(
                select(Resume)
                .where(
                    Resume.user_id == current_user.id,
                    Resume.is_active.is_(True),
                )
                .options(
                    selectinload(Resume.resume_skills).selectinload(ResumeSkill.skill)
                )
                .order_by(Resume.created_at.desc())
            )
        )
        .scalars()
        .first()
    )
    if not resume:
        raise http_400("Upload a resume first to check your ATS score.")

    # Ensure the resume has an embedding (older/re-processed resumes may not).
    if resume.embedding is None and resume.extracted_text:
        from app.services.embeddings import embed_one

        vec = await embed_one(resume.extracted_text)
        if vec:
            resume.embedding = vec
            await db.commit()

    # 2. The target internship (with its required skills + embedding).
    internship = (
        await db.execute(
            select(Internship)
            .where(Internship.id == payload.internship_id)
            .options(
                selectinload(Internship.internship_skills).selectinload(
                    InternshipSkill.skill
                )
            )
        )
    ).scalar_one_or_none()
    if not internship:
        raise http_404("Internship not found.")

    # 3. Keyword (skill) overlap.
    user_skills = {rs.skill.name for rs in resume.resume_skills if rs.skill}
    user_lower = {s.lower() for s in user_skills}
    req_skills = [is_.skill.name for is_ in internship.internship_skills if is_.skill]

    matched = [s for s in req_skills if s.lower() in user_lower]
    missing = [s for s in req_skills if s.lower() not in user_lower]
    skill_score = (len(matched) / len(req_skills)) if req_skills else 0.5

    # 4. Semantic fit (resume vector vs role vector).
    semantic = _cosine(resume.embedding, internship.embedding)

    # 5. Blend — ATS is keyword-heavy, so skills weigh most.
    ats = max(0.0, min(1.0, 0.5 * skill_score + 0.4 * semantic + 0.1))

    # 6. Actionable tips.
    tips: List[str] = []
    if missing:
        tips.append(
            "Add these keywords to your resume if you have them: "
            + ", ".join(missing[:6])
            + "."
        )
    if semantic < 0.40:
        tips.append("Rephrase your summary to mirror this role's language and duties.")
    if skill_score >= 0.60 and semantic >= 0.40:
        tips.append("Strong match — tailor one line to this role and apply.")
    if not tips:
        tips.append(
            "Decent match. Mirror a few keywords from the description to lift your score."
        )

    return ATSResponse(
        score=round(ats * 100),
        semantic=round(semantic * 100),
        skill=round(skill_score * 100),
        matched_keywords=matched[:12],
        missing_keywords=missing[:12],
        tips=tips,
    )
