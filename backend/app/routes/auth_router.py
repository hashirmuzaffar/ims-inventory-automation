from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.models import UserLogin, TokenResponse
from app.services.auth_service import authenticate_user, create_user
from app.auth.jwt_handler import create_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_access_token({"sub": user.email})
    return TokenResponse(access_token=token)


@router.post("/register", response_model=TokenResponse)
def register_user(data: UserLogin):
    user = create_user(data.email, data.password)
    token = create_access_token({"sub": user.email})
    return TokenResponse(access_token=token)