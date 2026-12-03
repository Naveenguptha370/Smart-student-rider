from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import limit_auth_requests
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.entities import RiderProfile, StudentProfile, User, VerificationRequest
from app.schemas.schemas import (
    AccountDeactivateRequest,
    LoginRequest,
    PasswordChangeRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(limit_auth_requests)])
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new Student or Community Rider with Argon2 password hashing."""
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip(),
        role=payload.role,
        is_active=True,
        is_suspended=False,
        is_verified=(payload.role == "student"),
        location_consent=payload.location_consent,
    )
    db.add(user)
    db.flush()

    if payload.role == "student":
        profile = StudentProfile(
            user_id=user.id,
            college_name=payload.college_name,
            student_id_number=payload.student_id_number,
            department=payload.department,
        )
        db.add(profile)
    elif payload.role == "rider":
        rider_profile = RiderProfile(
            user_id=user.id,
            license_number=payload.license_number,
            id_document_type=payload.id_document_type,
            id_document_number=payload.id_document_number,
            verification_status="pending",
            is_available=False,
        )
        db.add(rider_profile)
        db.flush()

        ver_req = VerificationRequest(
            user_id=user.id,
            rider_profile_id=rider_profile.id,
            request_type="rider_identity",
            status="pending",
        )
        db.add(ver_req)

    db.commit()
    db.refresh(user)

    token = create_access_token(subject=str(user.id), role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(limit_auth_requests)])
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate an existing Student, Rider, or Admin and issue a JWT token."""
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active or user.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended or deactivated. Contact an administrator.",
        )

    token = create_access_token(subject=str(user.id), role=user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's basic profile."""
    return current_user


@router.put("/password", dependencies=[Depends(limit_auth_requests)])
def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow an authenticated user to rotate their password after verifying the current one."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect.",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must differ from current password.",
        )

    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully."}


@router.post("/deactivate", dependencies=[Depends(limit_auth_requests)])
def deactivate_account(
    payload: AccountDeactivateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow a user to deactivate their own account after password confirmation."""
    if not verify_password(payload.password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid password confirmation.",
        )
    current_user.is_active = False
    db.commit()
    return {"message": "Account deactivated.", "is_active": False}
