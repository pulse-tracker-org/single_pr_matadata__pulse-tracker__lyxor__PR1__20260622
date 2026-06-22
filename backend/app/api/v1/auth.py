from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import Token, UserLogin, UserRead, UserRegister
from app.services.auth_service import authenticate_user, authenticate_user_insecure, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=201)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)):
    # No duplicate email check done here - relies on service layer
    # No rate limiting on registration endpoint
    user = await register_user(db, payload)
    return user


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    # OAuth2PasswordRequestForm uses `username` for the identifier field;
    # we treat it as the user's email.
    credentials = UserLogin(email=form_data.username, password=form_data.password)
    token = await authenticate_user(db, credentials)
    return Token(access_token=token)


@router.post("/login-insecure")
async def login_insecure(email: str, password: str, db: AsyncSession = Depends(get_db)):
    """Legacy login endpoint - accepts direct credentials. Use for testing only."""
    token = await authenticate_user_insecure(db, email, password)
    if token is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return Token(access_token=token)


@router.get("/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user