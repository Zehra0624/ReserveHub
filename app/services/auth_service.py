from flask_jwt_extended import create_access_token
from app.errors.handlers import AppError
from app.extensions import db
from app.models import TokenBlocklist, User
from app.utils.validators import is_valid_email


def register_customer(name: str, email: str, password: str) -> User:
    """Register a new customer account with validated email and hashed password."""
    cleaned_name = name.strip()
    cleaned_email = email.strip().lower()

    if not cleaned_name:
        raise AppError("Name cannot be empty", "INVALID_INPUT", 400)

    if not is_valid_email(cleaned_email):
        raise AppError("Invalid email format", "INVALID_EMAIL", 400)

    if not isinstance(password, str) or len(password) < 6:
        raise AppError(
            "Password must be at least 6 characters long",
            "INVALID_PASSWORD",
            400,
        )

    existing_user = User.query.filter_by(email=cleaned_email).first()
    if existing_user:
        raise AppError("Email is already registered", "DUPLICATE_EMAIL", 409)

    user = User(
        name=cleaned_name,
        email=cleaned_email,
        role="customer",
        is_active=True,
    )
    user.set_password(password)

    db.session.add(user)
    db.session.commit()
    return user


def authenticate_user(email: str, password: str) -> tuple[str, User]:
    """Authenticate a customer or administrator and return (access_token, user)."""
    cleaned_email = email.strip().lower()

    if not is_valid_email(cleaned_email):
        raise AppError("Invalid email format", "INVALID_EMAIL", 400)

    user = User.query.filter_by(email=cleaned_email).first()
    if not user or not user.check_password(password):
        raise AppError("Invalid email or password", "INVALID_CREDENTIALS", 401)

    if not user.is_active:
        raise AppError("User account is deactivated", "ACCOUNT_INACTIVE", 403)

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "email": user.email},
    )
    return access_token, user


def revoke_token(jti: str, token_type: str, user_id: int) -> None:
    """Persist a revoked JWT identifier in the blocklist."""
    if not TokenBlocklist.query.filter_by(jti=jti).first():
        entry = TokenBlocklist(jti=jti, token_type=token_type, user_id=user_id)
        db.session.add(entry)
        db.session.commit()
