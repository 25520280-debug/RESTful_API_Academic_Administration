from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.repositories.accounts_repositories import (
    admin_account_exists,
    create_account
)
from app.schemas.accounts_schema import AccountCreate


def initialize_admin(db: Session, username: str, password: str) -> None:
    """Tạo Admin đầu tiên nếu database chưa có Admin."""
    if admin_account_exists(db):
        raise RuntimeError("An Admin account already exists.")

    account = AccountCreate(TENDANGNHAP=username, MATKHAU=password)
    try:
        create_account(
            db,
            account.TENDANGNHAP,
            hash_password(account.MATKHAU),
            "Admin",
            is_active=True
        )
        db.commit()
    except Exception:
        db.rollback()
        raise


def main() -> int:
    Base.metadata.create_all(bind=engine)
    username = input("Admin username: ").strip()
    password = getpass("Admin password: ")
    confirmation = getpass("Confirm admin password: ")
    if password != confirmation:
        print("Passwords do not match.")
        return 1

    try:
        with SessionLocal() as db:
            initialize_admin(db, username, password)
    except RuntimeError as error:
        print(f"Could not create Admin: {error}")
        return 1
    except ValidationError:
        print("Could not create Admin: username or password is invalid.")
        return 1
    except ValueError:
        print("Could not create Admin: password is invalid.")
        return 1
    except Exception:
        print("Could not create Admin because of a database error.")
        raise

    print("Admin account created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
