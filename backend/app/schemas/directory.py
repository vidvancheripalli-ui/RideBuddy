import uuid
from pydantic import BaseModel, ConfigDict, Field
from app.models.location import LocationType
from app.models.user import VerificationStatus

class CollegeCreate(BaseModel):
    name: str = Field(...,min_length=3, max_length=150)
    short_code: str = Field(..., max_length=20)
    area: str = Field(...,min_length=2, max_length=150)

class CollegeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    short_code: str
    area: str
class LocationCreate(BaseModel):
    name: str = Field(...,min_length=3,max_length=150)
    location_type: LocationType
    area: str = Field(...,min_length=2, max_length = 100)
class LocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    location_type: LocationType
    area: str
    is_active: bool
class VerificationAction(BaseModel):
    status: VerificationStatus
