from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User, UserRole
from app.schemas import SignupRequest


def main() -> None:
    try:
        data = SignupRequest(
            username=input("Admin username: ").strip(),
            email=input("Admin email: ").strip(),
            password=getpass("Admin password (8+ characters, hidden): "),
        )
    except ValidationError as exc:
        for error in exc.errors():
            print(f"{error['loc'][0]}: {error['msg']}")
        return

    email = data.email.lower()
    with SessionLocal() as db:
        if db.scalar(select(User).where((User.email == email) | (User.username == data.username))):
            print("That email or username already exists. Nothing changed.")
            return
        db.add(User(
            username=data.username,
            email=email,
            password_hash=hash_password(data.password.get_secret_value()),
            role=UserRole.ADMIN,
        ))
        db.commit()
    print("Admin created.")


if __name__ == "__main__":
    main()
