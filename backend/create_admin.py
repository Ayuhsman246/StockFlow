"""Create the first administrator from a trusted local terminal."""
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, OperationalError

from backend.app.database import SessionLocal
from backend.app.schemas.user import UserCreate
from backend.app.services.user_service import create_user


def main() -> None:
    email = input("Admin email: ").strip()
    password = getpass("Password (at least 12 characters): ")
    if password != getpass("Confirm password: "):
        print("Passwords do not match.")
        return
    try:
        data = UserCreate(email=email, password=password)
    except ValidationError:
        print("Enter a valid email and a password of 12 to 128 characters.")
        return
    try:
        with SessionLocal() as session:
            create_user(session, data, role="admin")
    except IntegrityError:
        print("An account with that email already exists.")
        return
    except OperationalError:
        print("Cannot connect to MySQL. Check .env and apply migrations first.")
        return
    print("Administrator created.")


if __name__ == "__main__":
    main()
