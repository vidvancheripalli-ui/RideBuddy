from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.api.deps import require_verified_driver, require_verified_student
from app.database import get_db
from app.models.location import Location
from app.models.ride import Booking, BookingStatus, Ride, RideStatus
from app.models.user import User, VehicleType
from app.schemas.ride import (
    BookingAction,
    BookingCreate,
    BookingOut,
    RideCreate,
    RideOut,
)

router = APIRouter(tags=["Rides & Bookings"])

RIDE_LOAD_OPTIONS = [
    selectinload(Ride.driver).selectinload(User.driver_profile),
    selectinload(Ride.origin),
    selectinload(Ride.destination),
]

BOOKING_LOAD_OPTIONS = [
    selectinload(Booking.passenger).selectinload(User.driver_profile),
]


@router.post("/rides", response_model=RideOut, status_code=status.HTTP_201_CREATED)
async def create_ride(
    payload: RideCreate,
    current_user: User = Depends(require_verified_driver),
    db: AsyncSession = Depends(get_db),
):
    if payload.origin_location_id == payload.destination_location_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Origin and destination cannot be the same location.",
        )

    departure_utc = (
        payload.departure_time.replace(tzinfo=timezone.utc)
        if payload.departure_time.tzinfo is None
        else payload.departure_time.astimezone(timezone.utc)
    )
    if departure_utc <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Departure time must be in the future.",
        )

    if (
        current_user.driver_profile
        and current_user.driver_profile.vehicle_type == VehicleType.BIKE
        and payload.total_seats > 1
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bikes can offer at most 1 pillion seat.",
        )

    origin = await db.get(Location, payload.origin_location_id)
    destination = await db.get(Location, payload.destination_location_id)
    if not origin or not origin.is_active or not destination or not destination.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid or inactive origin/destination location.",
        )

    ride = Ride(
        driver_id=current_user.id,
        origin_location_id=payload.origin_location_id,
        destination_location_id=payload.destination_location_id,
        departure_time=departure_utc,
        price_per_seat=payload.price_per_seat,
        total_seats=payload.total_seats,
        available_seats=payload.total_seats,
        status=RideStatus.SCHEDULED,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(ride)
    await db.commit()

    result = await db.execute(
        select(Ride).where(Ride.id == ride.id).options(*RIDE_LOAD_OPTIONS)
    )
    return result.scalars().one()


@router.get("/rides", response_model=list[RideOut])
async def list_available_rides(
    origin_id: uuid.UUID | None = Query(None),
    destination_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Ride)
        .options(*RIDE_LOAD_OPTIONS)
        .where(
            Ride.status == RideStatus.SCHEDULED,
            Ride.available_seats > 0,
            Ride.departure_time >= datetime.now(timezone.utc),
        )
    )
    if origin_id:
        stmt = stmt.where(Ride.origin_location_id == origin_id)
    if destination_id:
        stmt = stmt.where(Ride.destination_location_id == destination_id)

    stmt = stmt.order_by(Ride.departure_time.asc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/rides/{ride_id}/book", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
async def request_booking(
    ride_id: uuid.UUID,
    payload: BookingCreate,
    current_user: User = Depends(require_verified_student),
    db: AsyncSession = Depends(get_db),
):
    ride = await db.get(Ride, ride_id)
    if not ride:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")

    if ride.status != RideStatus.SCHEDULED or ride.departure_time <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This ride is no longer open for bookings.",
        )

    if ride.driver_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot book a seat on your own ride.",
        )

    if ride.available_seats < payload.seats_requested:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only {ride.available_seats} seat(s) available.",
        )

    booking = Booking(
        ride_id=ride.id,
        passenger_id=current_user.id,
        seats_requested=payload.seats_requested,
        status=BookingStatus.PENDING,
    )
    db.add(booking)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already submitted a booking request for this ride.",
        )

    result = await db.execute(
        select(Booking).where(Booking.id == booking.id).options(*BOOKING_LOAD_OPTIONS)
    )
    return result.scalars().one()


@router.get("/rides/{ride_id}/bookings", response_model=list[BookingOut])
async def get_ride_bookings(
    ride_id: uuid.UUID,
    current_user: User = Depends(require_verified_driver),
    db: AsyncSession = Depends(get_db),
):
    ride = await db.get(Ride, ride_id)
    if not ride:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")

    if ride.driver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the driver of this ride can view its booking requests.",
        )

    result = await db.execute(
        select(Booking)
        .where(Booking.ride_id == ride_id)
        .options(*BOOKING_LOAD_OPTIONS)
        .order_by(Booking.created_at.asc())
    )
    return result.scalars().all()


@router.patch("/bookings/{booking_id}/respond", response_model=BookingOut)
async def respond_to_booking(
    booking_id: uuid.UUID,
    payload: BookingAction,
    current_user: User = Depends(require_verified_driver),
    db: AsyncSession = Depends(get_db),
):
    if payload.status not in (BookingStatus.APPROVED, BookingStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Action must be APPROVED or REJECTED.",
        )

    booking = await db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    # Row-level lock (SELECT ... FOR UPDATE) prevents concurrent seat overbooking
    ride_result = await db.execute(
        select(Ride).where(Ride.id == booking.ride_id).with_for_update()
    )
    ride = ride_result.scalars().one()

    if ride.driver_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the ride driver can approve or reject bookings.",
        )

    if booking.status != BookingStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot respond to a booking with status {booking.status.value}.",
        )

    if payload.status == BookingStatus.APPROVED:
        if ride.status != RideStatus.SCHEDULED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot approve bookings for a ride that is not scheduled.",
            )
        if ride.available_seats < booking.seats_requested:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Not enough available seats remaining to approve this booking.",
            )
        ride.available_seats -= booking.seats_requested

    booking.status = payload.status
    await db.commit()

    result = await db.execute(
        select(Booking).where(Booking.id == booking.id).options(*BOOKING_LOAD_OPTIONS)
    )
    return result.scalars().one()


@router.patch("/bookings/{booking_id}/cancel", response_model=BookingOut)
async def cancel_booking(
    booking_id: uuid.UUID,
    current_user: User = Depends(require_verified_student),
    db: AsyncSession = Depends(get_db),
):
    booking = await db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    if booking.passenger_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only cancel your own booking.",
        )

    if booking.status not in (BookingStatus.PENDING, BookingStatus.APPROVED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Booking is already {booking.status.value}.",
        )

    if booking.status == BookingStatus.APPROVED:
        ride_result = await db.execute(
            select(Ride).where(Ride.id == booking.ride_id).with_for_update()
        )
        ride = ride_result.scalars().one()
        ride.available_seats += booking.seats_requested

    booking.status = BookingStatus.CANCELLED
    await db.commit()

    result = await db.execute(
        select(Booking).where(Booking.id == booking.id).options(*BOOKING_LOAD_OPTIONS)
    )
    return result.scalars().one()