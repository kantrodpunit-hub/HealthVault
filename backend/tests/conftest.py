import os; os.environ["DATABASE_URL"] = "sqlite:///./test.db"; os.environ["RATE_LIMIT_PER_MIN"] = "0"; os.environ["APP_ENV"] = "development"; os.environ.setdefault("SECRET_KEY", "test-only-secret-key-0123456789abcdef-xyz")
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import Base, engine
@pytest.fixture()
def client():
    from app import main; main._FAILS.clear(); main._HITS.clear()
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    load_sample_drugs()
    return TestClient(app)
def load_sample_drugs():
    from pathlib import Path
    from app import drugs; from app.db import SessionLocal
    db = SessionLocal()
    try: drugs.import_csv(db, Path(__file__).parent.parent / "data" / "sample_drugs.csv", key="sample", label="sample", is_sample=True)
    finally: db.close()
def drug_id(c, h, q):
    """id of the first list entry whose name starts with q (looked up through the real search API)."""
    return c.get("/drugs/search", params={"q": q}, headers=h).json()["results"][0]["id"]
def make_user(c, email, role="patient"):
    c.post("/auth/register", json={"email": email, "password": "longpassword1", "full_name": "T", "role": role})
    r = c.post("/auth/login", json={"email": email, "password": "longpassword1"}).json()
    return r["user_id"], {"Authorization": f"Bearer {r['access_token']}"}
