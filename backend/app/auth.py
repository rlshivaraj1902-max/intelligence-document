import os
import base64
import logging
import re
import secrets
import smtplib
import urllib.parse
import urllib.request
from email.message import EmailMessage
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.user_models import User
from app.models import Document
from app.otp_models import OTPChallenge


logger = logging.getLogger(__name__)


SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-this-secret-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/verify-otp")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def normalize_identifier(identifier: str) -> tuple[str, str]:
    value = identifier.strip()
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        return "email", value.lower()

    mobile = re.sub(r"[\s().-]", "", value)
    if re.fullmatch(r"\+[1-9]\d{7,14}", mobile):
        return "mobile", mobile
    raise ValueError("Enter a valid email address or mobile number in international format.")


def create_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def send_otp(channel: str, identifier: str, code: str) -> None:
    message = f"Your document intelligence verification code is {code}. It expires in 10 minutes."
    if channel == "email" and os.getenv("SMTP_HOST"):
        email = EmailMessage()
        email["Subject"] = "Your verification code"
        email["From"] = os.environ["SMTP_FROM"]
        email["To"] = identifier
        email.set_content(message)
        with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "587"))) as smtp:
            smtp.starttls()
            smtp.login(os.environ["SMTP_USERNAME"], os.environ["SMTP_PASSWORD"])
            smtp.send_message(email)
        return

    if channel == "mobile" and os.getenv("TWILIO_ACCOUNT_SID"):
        payload = urllib.parse.urlencode(
            {"From": os.environ["TWILIO_FROM_NUMBER"], "To": identifier, "Body": message}
        ).encode()
        auth = (f"{os.environ['TWILIO_ACCOUNT_SID']}:{os.environ['TWILIO_AUTH_TOKEN']}").encode()
        request = urllib.request.Request(
            "https://api.twilio.com/2010-04-01/Accounts/"
            f"{os.environ['TWILIO_ACCOUNT_SID']}/Messages.json",
            data=payload,
            headers={"Authorization": f"Basic {base64.b64encode(auth).decode()}"},
        )
        urllib.request.urlopen(request, timeout=10).read()
        return

    if os.getenv("OTP_DEBUG") != "true":
        raise RuntimeError("OTP delivery is not configured.")
    logger.warning("OTP debug delivery for %s. Code: %s", identifier, code)


def create_access_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
    return jwt.encode(
        {"sub": str(user_id), "exp": expires_at},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub", ""))
    except (jwt.InvalidTokenError, TypeError, ValueError) as exc:
        raise credentials_error from exc

    user = db.get(User, user_id)
    if user is None:
        raise credentials_error
    return user


def get_owned_document(db: Session, file_id: str, user: User) -> Document | None:
    return (
        db.query(Document)
        .filter(Document.file_id == file_id, Document.user_id == user.id)
        .first()
    )