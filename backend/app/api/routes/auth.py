from pathlib import Path
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models.location import College
from app.models.user import User, UserRole, VerificationStatus
from app.schemas.auth import LoginRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["Authentication"])
UPLOAD_DIR = Path("uploads/id_cards")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register_user(
    full_name: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    phone_number: str = Form(...),
    password: str = Form(...),
    college_id: uuid.UUID = Form(...),
    college_id_card: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not college_id_card.content_type or not college_id_card.content_type.startswith("image/"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="College ID card must be an image")

    college = await db.get(College, college_id)
    if not college:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid college ID")

    existing = await db.execute(
        select(User).where(or_(User.username == username, User.email == email, User.phone_number == phone_number))
    )
    if existing.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username, email, or phone number already exists",
        )

    ext = Path(college_id_card.filename or "id.jpg").suffix or ".jpg"
    file_path = UPLOAD_DIR / f"{uuid.uuid4()}{ext}"
    file_path.write_bytes(await college_id_card.read())

    new_user = User(
        full_name=full_name,
        username=username,
        email=email,
        phone_number=phone_number,
        password_hash=hash_password(password),
        role=UserRole.STUDENT,
        college_id=college_id,
        college_id_card_url=f"/uploads/id_cards/{file_path.name}",
        student_verification_status=VerificationStatus.PENDING,
    )
    db.add(new_user)
    await db.commit()

    result = await db.execute(
        select(User).where(User.id == new_user.id).options(selectinload(User.driver_profile))
    )
    return result.scalars().one()


@router.post("/login", response_model=TokenResponse)
async def login_user(credentials: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    result = await db.execute(select(User).where(User.username == credentials.username))
    user = result.scalars().first()
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    token = create_access_token(subject=str(user.id), role=user.role.value)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserOut)
async def get_current_user_info(current_user: User = Depends(get_current_user)) -> User:
    return current_user