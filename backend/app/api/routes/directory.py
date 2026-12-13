from pathlib import Path
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import require_verified_student
from app.database import get_db
from app.models.location import College, Location
from app.models.user import DriverProfile, User, VehicleType, VerificationStatus
from app.schemas.auth import DriverProfileOut
from app.schemas.directory import CollegeOut, LocationOut

router = APIRouter(tags=["Directory & Driver Onboarding"])
DRIVER_UPLOAD_DIR = Path("uploads/driver_docs")
DRIVER_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.get("/colleges", response_model=list[CollegeOut])
async def get_colleges(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(College).order_by(College.short_code))
    return result.scalars().all()


@router.get("/locations", response_model=list[LocationOut])
async def get_locations(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Location)
        .where(Location.is_active == True)
        .order_by(Location.location_type, Location.name)
    )
    return result.scalars().all()


@router.post("/drivers/apply", response_model=DriverProfileOut, status_code=status.HTTP_201_CREATED)
async def apply_driver(
    vehicle_type: VehicleType = Form(...),
    vehicle_model: str = Form(...),
    vehicle_plate_number: str = Form(...),
    license_photo: UploadFile = File(...),
    vehicle_photo: UploadFile = File(...),
    current_user: User = Depends(require_verified_student),
    db: AsyncSession = Depends(get_db),
):
    if current_user.driver_profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already submitted a driver profile.",
        )

    for label, file in [("License photo", license_photo), ("Vehicle photo", vehicle_photo)]:
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{label} must be an image file.",
            )

    normalized_plate = vehicle_plate_number.strip().upper()
    existing_plate = await db.execute(
        select(DriverProfile).where(DriverProfile.vehicle_plate_number == normalized_plate)
    )
    if existing_plate.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This vehicle plate number is already registered.",
        )

    lic_ext = Path(license_photo.filename or "license.jpg").suffix or ".jpg"
    veh_ext = Path(vehicle_photo.filename or "vehicle.jpg").suffix or ".jpg"
    lic_path = DRIVER_UPLOAD_DIR / f"{uuid.uuid4()}{lic_ext}"
    veh_path = DRIVER_UPLOAD_DIR / f"{uuid.uuid4()}{veh_ext}"

    lic_path.write_bytes(await license_photo.read())
    veh_path.write_bytes(await vehicle_photo.read())

    driver_profile = DriverProfile(
        user_id=current_user.id,
        license_photo_url=f"/uploads/driver_docs/{lic_path.name}",
        vehicle_photo_url=f"/uploads/driver_docs/{veh_path.name}",
        vehicle_type=vehicle_type,
        vehicle_plate_number=normalized_plate,
        vehicle_model=vehicle_model.strip(),
        driver_verification_status=VerificationStatus.PENDING,
    )
    db.add(driver_profile)
    await db.commit()
    await db.refresh(driver_profile)
    return driver_profile