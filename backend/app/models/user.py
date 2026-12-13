import enum
import uuid
from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, Enum as SAEnum, String, DateTime, ForeignKey, func, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column,relationship
from app.database import Base
from datetime import datetime


class UserRole(str, enum.Enum):
    ADMIN="ADMIN"
    STUDENT="STUDENT"
class VerificationStatus(str, enum.Enum):
    PENDING = "PENDING"
    VERIFIED="VERIFIED"
    REJECTED="REJECTED"
class VehicleType(str, enum.Enum):
    CAR="CAR"
    BIKE="BIKE"

class User(Base):
    __tablename__ ="users"
    id:Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name:Mapped[str]=mapped_column(String(150), nullable=False)
    username:Mapped[str]=mapped_column(String(50), unique=True, index=True, nullable=False)
    email:Mapped[str]=mapped_column(String(150), unique=True, nullable=False)
    phone_number:Mapped[str]=mapped_column(String(15), unique=True, nullable=False)
    password_hash:Mapped[str]=mapped_column(Text, nullable=False)
    role:Mapped[UserRole]=mapped_column(SAEnum(UserRole), nullable=False, default=UserRole.STUDENT)
    college_id:Mapped[uuid.UUID|None]=mapped_column(UUID(as_uuid=True), ForeignKey("colleges.id"), nullable=True)
    college_id_card_url:Mapped[str|None]=mapped_column(Text, nullable=True)
    student_verification_status:Mapped[VerificationStatus]=mapped_column(SAEnum(VerificationStatus), nullable=False, default=VerificationStatus.PENDING)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    driver_profile:Mapped["DriverProfile|None"]=relationship("DriverProfile", back_populates="user", uselist=False)

class DriverProfile(Base):
    __tablename__="driver_profiles"
    id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    license_photo_url:Mapped[str]=mapped_column(Text, nullable=False)
    vehicle_photo_url:Mapped[str]=mapped_column(Text, nullable=False)
    vehicle_type:Mapped[VehicleType]=mapped_column(SAEnum(VehicleType), nullable=False)
    vehicle_plate_number:Mapped[str]=mapped_column(String(20), unique=True, nullable=False)
    vehicle_model:Mapped[str]=mapped_column(String(50), nullable=False)
    driver_verification_status:Mapped[VerificationStatus]=mapped_column(SAEnum(VerificationStatus), nullable=False, default=VerificationStatus.PENDING)

    user:Mapped["User"]=relationship("User", back_populates="driver_profile")