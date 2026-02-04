"""
Authentication endpoints for user management and Breeze session.
"""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app_config import get_settings
from database import get_db
from models.models import User, VirtualPortfolio
from services.breeze_client import get_breeze_client, BreezeClient

router = APIRouter()
settings = get_settings()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


# ============ SCHEMAS ============

class UserCreate(BaseModel):
    """User registration request."""
    email: EmailStr
    username: str
    password: str


class UserResponse(BaseModel):
    """User response (without password)."""
    id: UUID
    email: str
    username: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class BreezeConnectRequest(BaseModel):
    """Request to connect Breeze API.
    
    API key and secret are read from environment variables.
    Only session_token is required from the user for 2FA.
    """
    session_token: str
    # These are optional - if not provided, will be read from environment
    api_key: Optional[str] = None
    api_secret: Optional[str] = None


class BreezeConnectResponse(BaseModel):
    """Breeze connection response."""
    success: bool
    message: str
    session_expiry: Optional[datetime] = None


# ============ HELPERS ============

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(hours=settings.jwt_expiry_hours))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get the current authenticated user from JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    result = await db.execute(select(User).where(User.id == UUID(user_id)))
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    return user


# ============ ENDPOINTS ============

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user account.
    Creates user with a default virtual portfolio.
    """
    # Check if email exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if username exists
    result = await db.execute(select(User).where(User.username == user_data.username))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Create user
    user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=get_password_hash(user_data.password),
    )
    db.add(user)
    await db.flush()
    
    # Create default portfolio
    portfolio = VirtualPortfolio(
        user_id=user.id,
        name="Default Portfolio",
        initial_balance=settings.initial_virtual_balance,
        current_balance=settings.initial_virtual_balance,
    )
    db.add(portfolio)
    await db.commit()
    await db.refresh(user)
    
    return user


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    Login with username/email and password.
    Returns JWT access token.
    """
    # Find user by email or username
    result = await db.execute(
        select(User).where(
            (User.email == form_data.username) | (User.username == form_data.username)
        )
    )
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled"
        )
    
    # Create token
    access_token = create_access_token(data={"sub": str(user.id)})
    
    return Token(
        access_token=access_token,
        expires_in=settings.jwt_expiry_hours * 3600,
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's information.
    """
    return current_user


@router.post("/breeze-connect", response_model=BreezeConnectResponse)
async def connect_breeze(
    request: BreezeConnectRequest,
    breeze: BreezeClient = Depends(get_breeze_client),
):
    """
    Connect to ICICI Breeze API.
    
    API key and secret are read from environment variables.
    Only session_token needs to be provided for 2FA authentication.
    """
    # Use environment credentials if not provided in request
    api_key = request.api_key if request.api_key else settings.breeze_api_key
    api_secret = request.api_secret if request.api_secret else settings.breeze_api_secret
    
    if not api_key or not api_secret:
        return BreezeConnectResponse(
            success=False,
            message="API credentials not configured. Please set BREEZE_API_KEY and BREEZE_API_SECRET in .env file.",
        )
    
    if not request.session_token:
        return BreezeConnectResponse(
            success=False,
            message="Session token is required for 2FA authentication.",
        )
    
    try:
        # Initialize and connect
        breeze.initialize(api_key=api_key)
        success = breeze.generate_session(
            api_secret=api_secret,
            session_token=request.session_token
        )
        
        if success:
            return BreezeConnectResponse(
                success=True,
                message="Successfully connected to Breeze API",
                session_expiry=breeze._session_expiry,
            )
        else:
            return BreezeConnectResponse(
                success=False,
                message="Failed to connect to Breeze API. Please check your session token.",
            )
    
    except Exception as e:
        return BreezeConnectResponse(
            success=False,
            message=f"Error connecting to Breeze: {str(e)}\nPlease check your API Key and Secret in .env file.",
        )


@router.post("/breeze-disconnect")
async def disconnect_breeze(
    current_user: User = Depends(get_current_user),
    breeze: BreezeClient = Depends(get_breeze_client)
):
    """
    Disconnect from ICICI Breeze API.
    """
    breeze.disconnect_websocket()
    breeze._is_connected = False
    
    return {"message": "Disconnected from Breeze API"}
