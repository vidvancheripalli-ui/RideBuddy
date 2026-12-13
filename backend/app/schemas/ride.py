from datetime import datetime
from decimal import Decimal
import uuid
from pydantic import BaseModel, ConfigDict, Field
from app.models.ride import BookingStatus, RideStatus
from app.schemas.auth import UserOut
from app.schemas.directory import LocationOut

class RideCreate(BaseModel):
    origin_location_id: uuid.UUID
    destination_location_id: uuid.UUID
    departure_time: datetime
    price_per_seat: Decimal = Field(...,ge = 0,max_digits=8,decimal_places= 2)
    total_seats: int = Field(...,ge=1,le=6)
    notes: str | None = Field(default=None, max_length=500)

class RideOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    driver_id: uuid.UUID
    origin_location_id:uuid.UUID
    destination_location_id: uuid.UUID
    departure_time: datetime
    price_per_seat : Decimal
    total_seats : int
    available_seats : int
    status: RideStatus
    notes:str|None
    created_at: datetime
    driver: UserOut
    origin: LocationOut
    destination: LocationOut

class BookingCreate(BaseModel):
    seats_requires: int = Field(default=1,ge=1,le = 6)
class BookingAction(BaseModel):
    status: BookingStatus
class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    ride_id:uuid.UUID
    passenger_id: uuid.UUID
    seats_requested : int
    status: BookingStatus
    created_at: datetime
    passenger: UserOut
