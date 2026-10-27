import os; os.environ["DATABASE_URL"] = "sqlite:///./test.db"; os.environ["RATE_LIMIT_PER_MIN"] = "0"
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import Base, engine
@pytest.fixture()
def client():
    from app import main; main._FAILS.clear(); main._HITS.clear()
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    return TestClient(app)
def make_user(c, email, role="patient"):
    c.post("/auth/register", json={"email": email, "password": "longpassword1", "full_name": "T", "role": role})
    r = c.post("/auth/login", json={"email": email, "password": "longpassword1"}).json()
    return r["user_id"], {"Authorization": f"Bearer {r['access_token']}"}
