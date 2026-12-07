import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configure isolated test DB before importing app modules
os.environ["DATABASE_URL"] = "sqlite:///./test_fintrack.db"
os.environ["ENVIRONMENT"] = "development"

from app.core.rate_limit import rate_limiter  # noqa: E402
from app.database.connection import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.services.seed_service import ensure_default_categories  # noqa: E402

TEST_DATABASE_URL = "sqlite:///./test_fintrack.db"
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    ensure_default_categories(db)
    db.close()
    yield
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()
    if os.path.exists("./test_fintrack.db"):
        try:
            os.remove("./test_fintrack.db")
        except OSError:
            pass


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    rate_limiter.reset()


@pytest.fixture()
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
