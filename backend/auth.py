import hashlib
import hmac
import secrets


def password_digest(password, salt=None):
    salt = salt or secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600000)
    return f"pbkdf2_sha256${salt}${key.hex()}"


def matches(password, stored):
    if not stored.startswith("pbkdf2_sha256$"):
        return False
    try:
        return hmac.compare_digest(password_digest(password, stored.split("$")[1]), stored)
    except (ValueError, TypeError):
        return False


from fastapi import APIRouter, HTTPException
from backend.session import issue
from pydantic import BaseModel, Field

from database.db import SessionLocal
from database.models import User

router = APIRouter()


# -------------------------
# Signup Schema
# -------------------------
class UserSignup(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")
    password: str = Field(min_length=8, max_length=256)


# -------------------------
# Login Schema
# -------------------------
class UserLogin(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")
    password: str = Field(min_length=8, max_length=256)


# -------------------------
# Signup API
# -------------------------
@router.post("/signup")
def signup(user: UserSignup):

    user.email = user.email.strip().lower()
    db = SessionLocal()

    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    new_user = User(
        name=user.name,
        email=user.email,
        password=password_digest(user.password)
    )

    db.add(new_user)
    db.commit()

    return {
        "message": "User registered successfully"
    }


# -------------------------
# Login API
# -------------------------
@router.post("/login")
def login(user: UserLogin):

    user.email = user.email.strip().lower()
    db = SessionLocal()

    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials"
        )

    if not matches(user.password, existing_user.password):
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials"
        )

    return {
        "message": "Login successful",
        "token": issue(existing_user.id),
        "name": existing_user.name,
        "email": existing_user.email
    }