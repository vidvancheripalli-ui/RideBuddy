import asyncio
from sqlalchemy import select
from app.core.security import hash_password
from app.database import AsyncSessionLocal
from app.models.location import College, Location, LocationType
from app.models.user import User, UserRole, VerificationStatus

INITIAL_COLLEGES = [
    {"name": "Gokaraju Rangaraju Institute of Engineering and Technology", "short_code": "GRIET", "area": "Bachupally"},
    {"name": "VNR Vignana Jyothi Institute of Engineering and Technology", "short_code": "VNRVJIET", "area": "Bachupally"},
    {"name": "Jawaharlal Nehru Technological University Hyderabad", "short_code": "JNTUH", "area": "Kukatpally"},
]

INITIAL_LOCATIONS = [
    {"name": "GRIET Main Gate", "location_type": LocationType.COLLEGE, "area": "Bachupally"},
    {"name": "VNR VJIET Gate", "location_type": LocationType.COLLEGE, "area": "Bachupally"},
    {"name": "JNTUH Main Gate", "location_type": LocationType.COLLEGE, "area": "Kukatpally"},
    {"name": "Miyapur Metro Station", "location_type": LocationType.LOCALITY, "area": "Miyapur"},
    {"name": "KPHB Metro Station", "location_type": LocationType.LOCALITY, "area": "Kukatpally"},
    {"name": "Nizampet X Roads", "location_type": LocationType.LOCALITY, "area": "Nizampet"},
    {"name": "Bachupally X Roads", "location_type": LocationType.LOCALITY, "area": "Bachupally"},
    {"name": "HITEC City Metro", "location_type": LocationType.LOCALITY, "area": "Madhapur"},
]

async def seed_data()->None:
    async with AsyncSessionLocal() as session:
        # Seed Colleges
        for college_data in INITIAL_COLLEGES:
            existing_college = await session.execute(select(College).where(College.short_code == college_data["short_code"]))
            if not existing_college.scalars().first():
                college = College(**college_data)
                session.add(college)

        # Seed Locations
        for location_data in INITIAL_LOCATIONS:
            existing_location = await session.execute(select(Location).where(Location.name == location_data["name"]))
            if not existing_location.scalars().first():
                location = Location(**location_data)
                session.add(location)

        # Seed Admin User
        admin_email = "vidvan@admin.com"
        # Seed Admin User
        admin_username = "@admin"
        existing_admin = await session.execute(select(User).where(User.username == admin_username))
        if not existing_admin.scalars().first():
            admin_user = User(
                full_name="RideBuddy Admin",
                username=admin_username,
                email="vidvan@admin.com",
                phone_number="9999999999",
                password_hash=hash_password("Admin@1234"),
                role=UserRole.ADMIN,
                student_verification_status=VerificationStatus.VERIFIED,
            )
            session.add(admin_user)

        await session.commit()
        print("Database seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed_data())