
from getpass import getpass

from app.db import SessionLocal
from app.models import User
from app.main import hash_pw

email = input("Enter admin email: ").strip().lower()
password = getpass("Enter admin password: ")
confirm_password = getpass("Confirm admin password: ")

if not email or not password:
    print("Email and password cannot be empty.")
    raise SystemExit

if password != confirm_password:
    print("Passwords do not match.")
    raise SystemExit

db = SessionLocal()

try:
    existing_user = db.query(User).filter(User.email == email).first()

    if existing_user:
        print("This email already exists. No account was changed.")
    else:
        admin = User(
            email=email,
            password_hash=hash_pw(password),
            role="admin",
            business_name=None
        )

        db.add(admin)
        db.commit()

        print("Admin account created successfully!")

finally:
    db.close()
