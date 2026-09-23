import os
from datetime import datetime, timedelta, timezone
from typing import Literal

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import (
    create_access_token,
    create_otp,
    get_current_user,
    normalize_identifier,
    send_otp,
)
from app.database import get_db
from app.otp_models import OTPChallenge
from app.user_models import User


router = APIRouter()


class OTPRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=255)
    purpose: Literal["login", "register"]


class OTPVerifyRequest(OTPRequest):
    code: str = Field(..., pattern=r"^\d{6}$")


class OTPResponse(BaseModel):
    message: str
    development_otp: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileResponse(BaseModel):
    id: int
    email: str | None
    mobile_number: str | None
    is_active: bool


def _find_user(db: Session, channel: str, identifier: str) -> User | None:
    field = User.email if channel == "email" else User.mobile_number
    return db.execute(select(User).where(field == identifier)).scalar_one_or_none()


@router.get("/me", response_model=ProfileResponse)
def get_profile(user: User = Depends(get_current_user)):
    return ProfileResponse(
        id=user.id,
        email=user.email,
        mobile_number=user.mobile_number,
        is_active=user.is_active,
    )


@router.post("/request-otp", response_model=OTPResponse)
def request_otp(request: OTPRequest, db: Session = Depends(get_db)):
    try:
        channel, identifier = normalize_identifier(request.identifier)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    user = _find_user(db, channel, identifier)
    if request.purpose == "login" and user is None:
        raise HTTPException(status_code=404, detail="No account exists for this identifier.")
    if request.purpose == "register" and user is not None:
        raise HTTPException(status_code=409, detail="An account already exists for this identifier.")

    active_challenges = db.scalars(
        select(OTPChallenge).where(
            OTPChallenge.identifier == identifier,
            OTPChallenge.purpose == request.purpose,
            OTPChallenge.used_at.is_(None),
        )
    ).all()
    for challenge in active_challenges:
        challenge.used_at = datetime.now(timezone.utc)

    code = create_otp()
    challenge = OTPChallenge(
        identifier=identifier,
        channel=channel,
        purpose=request.purpose,
        code_hash=bcrypt.hashpw(code.encode(), bcrypt.gensalt()).decode(),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )
    db.add(challenge)
    db.commit()

    try:
        send_otp(channel, identifier, code)
    except Exception as exc:
        db.delete(challenge)
        db.commit()
        raise HTTPException(status_code=502, detail="Could not deliver the verification code.") from exc

    development_otp = code if __import__("os").getenv("OTP_DEBUG") == "true" else None
    return OTPResponse(message=f"A verification code was sent to your {channel}.", development_otp=development_otp)


@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(request: OTPVerifyRequest, db: Session = Depends(get_db)):
    try:
        channel, identifier = normalize_identifier(request.identifier)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    challenge = db.scalars(
        select(OTPChallenge)
        .where(
            OTPChallenge.identifier == identifier,
            OTPChallenge.purpose == request.purpose,
            OTPChallenge.used_at.is_(None),
        )
        .order_by(OTPChallenge.created_at.desc())
    ).first()
    now = datetime.now(timezone.utc)
    if challenge is None or challenge.expires_at < now or challenge.attempts >= 5:
        raise HTTPException(status_code=400, detail="The verification code is invalid or expired.")

    challenge.attempts += 1
    if not bcrypt.checkpw(request.code.encode(), challenge.code_hash.encode()):
        db.commit()
        raise HTTPException(status_code=400, detail="The verification code is invalid or expired.")

    challenge.used_at = now
    user = _find_user(db, channel, identifier)
    if request.purpose == "register":
        if user is not None:
            raise HTTPException(status_code=409, detail="An account already exists for this identifier.")
        user = User(email=identifier if channel == "email" else None, mobile_number=identifier if channel == "mobile" else None)
        db.add(user)
        db.flush()
    elif user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is unavailable.")

    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(user.id))