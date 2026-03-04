from datetime import datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, status
from jose import jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from sqlalchemy import select

from app.api.dependencies import CurrentUser, Session
from app.core.config import get_config
from app.models.models import Profile

router = APIRouter(prefix="/auth", tags=["Authentication"])
config = get_config()
password_context = CryptContext(schemes=["argon2"], deprecated="auto")


class SignUpRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    profile_type: str = "other"


class SignInRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class SupabaseAuthRequest(BaseModel):
    supabase_user_id: str
    email: str
    name: str
    profile_type: str = "other"


@router.post("/signup", response_model=AuthResponse)
async def sign_up(request: SignUpRequest, session: Session):
    if len(request.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters",
        )

    result = await session.execute(
        select(Profile).where(Profile.email == request.email)
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    admin_emails = {email.lower() for email in config.admin_emails}
    user_id = uuid4()
    user = Profile(
        id=user_id,
        name=request.name,
        email=request.email,
        profile_type=request.profile_type,
        password_hash=hash_password(request.password),
        is_admin=request.email.lower() in admin_emails,
    )
    
    session.add(user)
    await session.commit()
    await session.refresh(user)
    
    access_token = create_access_token(str(user.id))
    
    return AuthResponse(
        access_token=access_token,
        user={
            "id": str(user.id),
            "name": user.name,
            "email": user.email,
            "profile_type": user.profile_type,
            "is_admin": user.is_admin,
        },
    )


@router.post("/signin", response_model=AuthResponse)
async def sign_in(request: SignInRequest, session: Session):
    result = await session.execute(
        select(Profile).where(Profile.email == request.email)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    
    access_token = create_access_token(str(user.id))
    
    return AuthResponse(
        access_token=access_token,
        user={
            "id": str(user.id),
            "name": user.name,
            "email": user.email,
            "profile_type": user.profile_type,
            "is_admin": user.is_admin,
        },
    )


@router.post("/supabase", response_model=AuthResponse)
async def supabase_auth(request: SupabaseAuthRequest, session: Session):
    admin_emails = {email.lower() for email in config.admin_emails}
    try:
        supabase_user_uuid = UUID(request.supabase_user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid supabase user id",
        ) from exc

    result = await session.execute(
        select(Profile).where(Profile.id == supabase_user_uuid)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        user = Profile(
            id=supabase_user_uuid,
            name=request.name,
            email=request.email,
            profile_type=request.profile_type,
            is_admin=request.email.lower() in admin_emails,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    elif user.email and user.email.lower() in admin_emails and not user.is_admin:
        user.is_admin = True
        await session.commit()
        await session.refresh(user)
    
    access_token = create_access_token(str(user.id))
    
    return AuthResponse(
        access_token=access_token,
        user={
            "id": str(user.id),
            "name": user.name,
            "email": user.email,
            "profile_type": user.profile_type,
            "is_admin": user.is_admin,
        },
    )


@router.get("/me")
async def get_current_user_info(current_user: CurrentUser):
    return {
        "id": str(current_user.id),
        "name": current_user.name,
        "email": current_user.email,
        "profile_type": current_user.profile_type,
        "is_admin": current_user.is_admin,
    }


def create_access_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=config.jwt_expiration_minutes)
    to_encode = {"sub": user_id, "exp": expire}
    return jwt.encode(to_encode, config.jwt_secret, algorithm=config.jwt_algorithm)


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return password_context.verify(plain_password, password_hash)
