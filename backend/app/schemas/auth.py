from datetime import datetime
import uuid
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.models.user import UserRole, VerificationStatus, VehicleType

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class DriverProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id : uuid.UUID
    vehicle_type: VehicleType
    vehicle_model: str
    vehicle_plate_number: str
    driver_verification_status: VerificationStatus

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    full_name: str
    username: str
    email: EmailStr
    phone_number: str
    role: UserRole
    college_id: uuid.UUID | None = None
    college_id_card_url: str | None = None
    student_verification_status: VerificationStatus
    created_at: datetime
    driver_profile: DriverProfileOut | None = None

class LoginRequest(BaseModel):
    username: str
    password: str
    