"""Service layer for Student Academic & Non-Academic Profile."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tables import StudentActivity, StudentProfile, User
from app.schemas.profile import (
    StudentActivityCreateRequest,
    StudentActivityResponse,
    StudentProfileResponse,
    StudentProfileUpsertRequest,
)


def _compute_completeness(
    profile: StudentProfile | None,
    activities: list[StudentActivity],
) -> int:
    if profile is None and not activities:
        return 0

    checks = [
        bool(profile and profile.institution),
        bool(profile and profile.degree),
        bool(profile and profile.branch),
        bool(profile and profile.graduation_year),
        bool(profile and profile.coursework),
        bool(profile and profile.bio_headline),
        bool(profile and (profile.clubs or profile.hobbies)),
        bool(profile and (profile.github_url or profile.linkedin_url or profile.portfolio_url)),
        any(a.section == "academic" for a in activities),
        any(a.section == "non_academic" for a in activities),
    ]
    return round((sum(1 for ok in checks if ok) / len(checks)) * 100)


async def get_student_profile(
    db: AsyncSession,
    user: User,
) -> StudentProfileResponse:
    profile = (
        await db.execute(select(StudentProfile).where(StudentProfile.user_id == user.id))
    ).scalar_one_or_none()

    activities = list(
        (
            await db.execute(
                select(StudentActivity)
                .where(StudentActivity.user_id == user.id)
                .order_by(StudentActivity.created_at.desc())
            )
        ).scalars()
    )

    pct = _compute_completeness(profile, activities)
    act_dtos = [StudentActivityResponse.model_validate(a) for a in activities]

    if profile is None:
        return StudentProfileResponse(completeness_pct=pct, activities=act_dtos)

    return StudentProfileResponse(
        institution=profile.institution,
        degree=profile.degree,
        branch=profile.branch,
        current_year=profile.current_year,
        graduation_year=profile.graduation_year,
        gpa=profile.gpa,
        coursework=profile.coursework,
        bio_headline=profile.bio_headline,
        clubs=profile.clubs,
        hobbies=profile.hobbies,
        github_url=profile.github_url,
        linkedin_url=profile.linkedin_url,
        portfolio_url=profile.portfolio_url,
        resume_url=profile.resume_url,
        show_on_public_profile=profile.show_on_public_profile,
        completeness_pct=pct,
        activities=act_dtos,
    )


async def upsert_student_profile(
    db: AsyncSession,
    user: User,
    payload: StudentProfileUpsertRequest,
) -> StudentProfileResponse:
    profile = (
        await db.execute(select(StudentProfile).where(StudentProfile.user_id == user.id))
    ).scalar_one_or_none()
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)

    profile.institution = payload.institution.strip() if payload.institution else None
    profile.degree = payload.degree.strip() if payload.degree else None
    profile.branch = payload.branch.strip() if payload.branch else None
    profile.current_year = payload.current_year.strip() if payload.current_year else None
    profile.graduation_year = payload.graduation_year
    profile.gpa = payload.gpa.strip() if payload.gpa else None
    profile.coursework = payload.coursework

    profile.bio_headline = payload.bio_headline.strip() if payload.bio_headline else None
    profile.clubs = payload.clubs
    profile.hobbies = payload.hobbies
    profile.github_url = payload.github_url
    profile.linkedin_url = payload.linkedin_url
    profile.portfolio_url = payload.portfolio_url
    profile.resume_url = payload.resume_url
    profile.show_on_public_profile = payload.show_on_public_profile

    await db.commit()
    return await get_student_profile(db, user)


async def add_student_activity(
    db: AsyncSession,
    user: User,
    payload: StudentActivityCreateRequest,
) -> StudentActivity:
    item = StudentActivity(
        user_id=user.id,
        section=payload.section,
        category=payload.category,
        title=payload.title,
        organization=payload.organization.strip() if payload.organization else None,
        role=payload.role.strip() if payload.role else None,
        period=payload.period.strip() if payload.period else None,
        description=payload.description.strip() if payload.description else None,
        link_url=payload.link_url,
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


async def delete_student_activity(
    db: AsyncSession,
    user: User,
    activity_id: str,
) -> None:
    item = (
        await db.execute(
            select(StudentActivity).where(
                StudentActivity.id == activity_id,
                StudentActivity.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise LookupError("Activity not found")
    await db.delete(item)
    await db.commit()
