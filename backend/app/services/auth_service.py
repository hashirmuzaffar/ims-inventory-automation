# app/services/auth_service.py

from fastapi import HTTPException, status
from passlib.context import CryptContext

from app.database import SessionLocal
from app.db_models import UserDB
from app.auth.jwt_handler import create_access_token

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str):
    return pwd_context.hash(password)


def verify_password(password: str, hashed: str):
    return pwd_context.verify(password, hashed)


def authenticate_user(email: str, password: str):
    db = SessionLocal()
    try:
        user = db.query(UserDB).filter(UserDB.email == email).first()
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user
    finally:
        db.close()


def create_user(email: str, password: str):
    db = SessionLocal()
    try:
        hashed = hash_password(password)
        user = UserDB(email=email, hashed_password=hashed)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    finally:
        db.close()