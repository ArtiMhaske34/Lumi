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
from pydantic import BaseModel

from database.db import SessionLocal
from database.models import User

router = APIRouter()


# -------------------------
# Signup Schema
# -------------------------
class UserSignup(BaseModel):
    name: str
    email: str
    password: str


# -------------------------
# Login Schema
# -------------------------
class UserLogin(BaseModel):
    email: str
    password: str


# -------------------------
# Signup API
# -------------------------
@router.post("/signup")
def signup(user: UserSignup):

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

    db = SessionLocal()

    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if not existing_user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if not matches(user.password, existing_user.password):
        raise HTTPException(
            status_code=401,
            detail="Invalid password"
        )

    return {
        "message": "Login successful",
        "user_id": existing_user.id,
        "name": existing_user.name,
        "email": existing_user.email
    }