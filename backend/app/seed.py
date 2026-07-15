"""Seed the database with sample HCPs for demo purposes."""
from datetime import datetime
from app.database import SessionLocal
from app.models import HCP, SpecialtyEnum


SAMPLE_HCPS = [
    {
        "first_name": "Sarah", "last_name": "Mitchell",
        "email": "s.mitchell@citymed.com", "phone": "555-0101",
        "specialty": SpecialtyEnum.CARDIOLOGY,
        "institution": "City Medical Center", "city": "New York", "state": "NY",
        "npi_number": "1234567890", "tier": 1,
        "notes": "KOL in interventional cardiology. Very engaged with new data.",
    },
    {
        "first_name": "James", "last_name": "Okoye",
        "email": "j.okoye@oncohospital.org", "phone": "555-0102",
        "specialty": SpecialtyEnum.ONCOLOGY,
        "institution": "Onco Hospital", "city": "Chicago", "state": "IL",
        "npi_number": "1234567891", "tier": 1,
        "notes": "Research-focused. Runs Phase II trials.",
    },
    {
        "first_name": "Linda", "last_name": "Fernandez",
        "email": "l.fernandez@neuromed.edu", "phone": "555-0103",
        "specialty": SpecialtyEnum.NEUROLOGY,
        "institution": "NeuroMed University", "city": "Boston", "state": "MA",
        "npi_number": "1234567892", "tier": 2,
        "notes": "Interested in MS and Parkinson's therapies.",
    },
    {
        "first_name": "David", "last_name": "Kim",
        "email": "d.kim@gpClinic.com", "phone": "555-0104",
        "specialty": SpecialtyEnum.GENERAL_PRACTICE,
        "institution": "GP Clinic", "city": "Austin", "state": "TX",
        "npi_number": "1234567893", "tier": 3,
        "notes": "High prescribing volume in primary care segment.",
    },
    {
        "first_name": "Priya", "last_name": "Sharma",
        "email": "p.sharma@endoclinic.net", "phone": "555-0105",
        "specialty": SpecialtyEnum.ENDOCRINOLOGY,
        "institution": "Endo Clinic", "city": "San Francisco", "state": "CA",
        "npi_number": "1234567894", "tier": 2,
        "notes": "Focuses on type 2 diabetes and thyroid disorders.",
    },
]


def seed():
    db = SessionLocal()
    try:
        existing = db.query(HCP).count()
        if existing > 0:
            print(f"Database already has {existing} HCPs — skipping seed.")
            return
        for data in SAMPLE_HCPS:
            hcp = HCP(**data)
            db.add(hcp)
        db.commit()
        print(f"Seeded {len(SAMPLE_HCPS)} HCPs.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
