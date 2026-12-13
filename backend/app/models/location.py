import enum
import uuid
from sqlalchemy import Boolean, Enum as SAEnum, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
class College(Base):
    __tablename__ = "colleges"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    short_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    area: Mapped[str] = mapped_column(String(150), nullable=False)
class LocationType(str, enum.Enum):
        COLLEGE = "COLLEGE"
        LOCALITY = "LOCALITY"

class Location(Base):
    __tablename__ = "locations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    location_type: Mapped[LocationType] = mapped_column(SAEnum(LocationType), nullable=False)
    area: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)