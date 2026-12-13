from datetime import datetime
from decimal import Decimal
import enum
import uuid
from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, Numeric, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.user import User
from app.models.location import Location

class RideStatus(str, enum.Enum):
    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
class BookingStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
class Ride(Base):
    __tablename__ = "rides"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    driver_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True),ForeignKey("users.id"), nullable=False)
    origin_location_id:Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True),ForeignKey("locations.id"), nullable=False)
    destination_location_id:Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True),ForeignKey("locations.id"), nullable=False)
    departure_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    price_per_seat: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    total_seats: Mapped[int] = mapped_column(Integer, nullable=False)
    available_seats: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[RideStatus] = mapped_column(SAEnum(RideStatus), nullable=False, default=RideStatus.SCHEDULED)
    notes: Mapped[str|None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    driver: Mapped["User"] = relationship("User")
    origin:Mapped["Location"] = relationship("Location", foreign_keys=[origin_location_id])
    destination:Mapped["Location"] = relationship("Location", foreign_keys=[destination_location_id])
    bookings: Mapped[list["Booking"]] = relationship("Booking", back_populates="ride")

class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ride_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("rides.id"), nullable=False)
    passenger_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    seats_requested: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[BookingStatus] = mapped_column(SAEnum(BookingStatus), nullable=False, default=BookingStatus.PENDING)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (UniqueConstraint("ride_id", "passenger_id", name="uq_ride_passenger"),)

    ride:Mapped["Ride"] = relationship("Ride", back_populates="bookings")
    passenger:Mapped["User"] = relationship("User")