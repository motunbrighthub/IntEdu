from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user
from app.core.jwt import create_access_token
from app.core.rate_limit import login_limiter
from app.core.security import hash_password, verify_password
from app.database.session import get_db
from app.models import Student, User
from app.schemas.auth import LoginRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])

# Verified against when the email is unknown, so timing does not reveal valid accounts.
_DUMMY_HASH = hash_password("not-a-real-password")


def _user_out(db: Session, user: User) -> UserOut:
    student_id = db.scalar(select(Student.id).where(Student.user_id == user.id))
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name,
        preferred_language_code=user.preferred_language_code,
        student_id=student_id,
    )


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    key = f"{request.client.host if request.client else 'unknown'}:{body.email.lower()}"
    if not login_limiter.allow(key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Try again later.")
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    ok = verify_password(body.password, user.hashed_password if user else _DUMMY_HASH)
    if not user or not ok or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    return TokenResponse(
        access_token=create_access_token(user.id, user.role.name),
        user=_user_out(db, user),
    )


@router.get("/me", response_model=UserOut)
def me(current: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)) -> UserOut:
    return _user_out(db, current.user)
