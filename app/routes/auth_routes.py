from flask import Blueprint
from flask_jwt_extended import get_jwt
from app.services.auth_service import authenticate_user, register_customer, revoke_token
from app.utils.decorators import active_user_required, get_authenticated_user
from app.utils.responses import error_response, success_response
from app.utils.validators import parse_json_body, validate_required_fields

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    """Register a new customer account."""
    data, err = parse_json_body()
    if err:
        return error_response(err, "INVALID_JSON", 400)

    missing = validate_required_fields(data, ["name", "email", "password"])
    if missing:
        return error_response(
            f"Missing required fields: {', '.join(missing)}",
            "MISSING_FIELDS",
            400,
        )

    user = register_customer(
        name=str(data["name"]),
        email=str(data["email"]),
        password=str(data["password"]),
    )
    return success_response(
        "Customer registered successfully",
        data={"user": user.to_dict()},
        status_code=201,
    )


@auth_bp.post("/login")
def login():
    """Authenticate customer or administrator and issue a JWT access token."""
    data, err = parse_json_body()
    if err:
        return error_response(err, "INVALID_JSON", 400)

    missing = validate_required_fields(data, ["email", "password"])
    if missing:
        return error_response(
            f"Missing required fields: {', '.join(missing)}",
            "MISSING_FIELDS",
            400,
        )

    access_token, user = authenticate_user(
        email=str(data["email"]),
        password=str(data["password"]),
    )
    return success_response(
        "Login successful",
        data={
            "access_token": access_token,
            "token_type": "Bearer",
            "user": user.to_dict(),
        },
        status_code=200,
    )


@auth_bp.get("/me")
@active_user_required
def get_me():
    """Return the authenticated user's profile."""
    user, err = get_authenticated_user()
    if err:
        return err
    return success_response(
        "User profile retrieved successfully",
        data={"user": user.to_dict()},
        status_code=200,
    )


@auth_bp.post("/logout")
@active_user_required
def logout():
    """Revoke the current JWT access token."""
    user, err = get_authenticated_user()
    if err:
        return err

    jwt_data = get_jwt()
    revoke_token(
        jti=jwt_data["jti"],
        token_type=jwt_data.get("type", "access"),
        user_id=user.id,
    )
    return success_response("Logged out successfully", status_code=200)
