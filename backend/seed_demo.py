from database import SessionLocal, create_tables
from models import User
from auth import hash_password


def create_demo_user():

    create_tables()

    db = SessionLocal()

    try:
        existing_user = db.query(User).filter(
            User.email == "student@demo.com"
        ).first()

        if existing_user:
            print("Demo user already exists!")
            return

        demo_user = User(
            name="Demo Student",
            email="student@demo.com",
            password=hash_password("demo123")
        )

        db.add(demo_user)
        db.commit()

        print("Demo student created successfully!")

    finally:
        db.close()


if __name__ == "__main__":
    create_demo_user()