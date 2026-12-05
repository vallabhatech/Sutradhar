import os
import uuid
from datetime import timedelta

import pytest
import httpx
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

# These values allow importing the app in tests without production secrets.
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-only-secret-key-not-for-production")

from app.main import app
from app.database.session import get_db, Base
from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.database.models.user import User, UserRole

# Test database URL
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Create test engine
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, future=True)

# Create test session factory
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture
async def db_session():
    """
    Create a test database session.
    """
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestSessionLocal() as session:
        yield session
        await session.rollback()

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session):
    """
    Create a test client with database dependency override.
    """

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = httpx.ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


async def create_test_user(db_session, *, email: str, role: str) -> User:
    user = User(
        uuid=str(uuid.uuid4()),
        full_name="Test User",
        email=email,
        hashed_password=get_password_hash("testpassword123"),
        is_active=True,
        is_admin=role == UserRole.ADMIN.value,
        role=role,
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest.fixture
async def admin_token(db_session):
    user = await create_test_user(
        db_session, email="admin@example.com", role=UserRole.ADMIN.value
    )
    return create_access_token(
        data={"sub": str(user.id), "role": user.role},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


@pytest.fixture
async def user_token(db_session):
    user = await create_test_user(
        db_session, email="viewer@example.com", role=UserRole.VIEWER.value
    )
    return create_access_token(
        data={"sub": str(user.id), "role": user.role},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


@pytest.fixture
async def user_id(db_session):
    user = await create_test_user(
        db_session, email="target@example.com", role=UserRole.VIEWER.value
    )
    return str(user.id)
