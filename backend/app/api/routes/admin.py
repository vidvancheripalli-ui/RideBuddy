import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.api.deps import require_admin
from app.database import get_db
from app.models.location import College, Location
from app.models.user import DriverProfile, User, VerificationStatus
from app.schemas.auth import DriverProfileOut, UserOut
from app.schemas.directory import (
    CollegeCreate,
    CollegeOut,
    LocationCreate,
    LocationOut,
    VerificationAction,
)

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])


@router.get("/students/pending", response_model=list[UserOut])
async def get_pending_students(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(User)
        .options(selectinload(User.driver_profile))
        .where(User.student_verification_status == VerificationStatus.PENDING)
        .order_by(User.created_at)
    )
    return result.scalars().all()


@router.patch("/students/{user_id}/verify", response_model=UserOut)
async def verify_student(
    user_id: uuid.UUID,
    payload: VerificationAction,
    db: AsyncSession = Depends(get_db),
):
    if payload.status not in (VerificationStatus.VERIFIED, VerificationStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be VERIFIED or REJECTED.",
        )

    result = await db.execute(
        select(User)
        .options(selectinload(User.driver_profile))
        .where(User.id == user_id)
    )
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    user.student_verification_status = payload.status
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/drivers/pending", response_model=list[DriverProfileOut])
async def get_pending_drivers(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(DriverProfile).where(
            DriverProfile.driver_verification_status == VerificationStatus.PENDING
        )
    )
    return result.scalars().all()


@router.patch("/drivers/{driver_profile_id}/verify", response_model=DriverProfileOut)
async def verify_driver(
    driver_profile_id: uuid.UUID,
    payload: VerificationAction,
    db: AsyncSession = Depends(get_db),
):
    if payload.status not in (VerificationStatus.VERIFIED, VerificationStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be VERIFIED or REJECTED.",
        )

    profile = await db.get(DriverProfile, driver_profile_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver profile not found.",
        )

    profile.driver_verification_status = payload.status
    await db.commit()
    await db.refresh(profile)
    return profile


@router.post("/colleges", response_model=CollegeOut, status_code=status.HTTP_201_CREATED)
async def create_college(payload: CollegeCreate, db: AsyncSession = Depends(get_db)):
    normalized_code = payload.short_code.strip().upper()
    existing = await db.execute(select(College).where(College.short_code == normalized_code))
    if existing.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="College with this short code already exists.",
        )

    college = College(
        name=payload.name.strip(),
        short_code=normalized_code,
        area=payload.area.strip(),
    )
    db.add(college)
    await db.commit()
    await db.refresh(college)
    return college


@router.post("/locations", response_model=LocationOut, status_code=status.HTTP_201_CREATED)
async def create_location(payload: LocationCreate, db: AsyncSession = Depends(get_db)):
    normalized_name = payload.name.strip()
    existing = await db.execute(select(Location).where(Location.name == normalized_name))
    if existing.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Location with this name already exists.",
        )

    location = Location(
        name=normalized_name,
        location_type=payload.location_type,
        area=payload.area.strip(),
    )
    db.add(location)
    await db.commit()
    await db.refresh(location)
    return location