import os, subprocess, sys, pathlib
def test_dashboards(tmp_path):
    root = pathlib.Path(__file__).parent.parent
    env = {**os.environ, "APP_ENV": "development", "DATABASE_URL": f"sqlite:///{tmp_path}/d.db"}
    code = '''
import seed
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)
def h(e): return {"Authorization": "Bearer " + c.post("/auth/login", json={"email": e + "@example.test", "password": "demo-password-123"}).json()["access_token"]}
d = c.get("/lab/dashboard", headers=h("lab1")).json(); assert d["avg_turnaround_hours"] and d["awaiting_report"] == 1, d
assert c.get("/admin/overview", headers=h("demo.admin")).json()["Patients"] == 5
p = h("demo.patient"); assert c.get("/admin/overview", headers=p).status_code == 403 and c.get("/lab/dashboard", headers=p).status_code == 403
r = c.get("/labs-compare?tests=cbc&tests=lipid", headers=p).json(); assert r[0]["total"] and not r[0]["missing"], r
'''
    x = subprocess.run([sys.executable, "-c", code], cwd=root, env=env, capture_output=True, text=True)
    assert x.returncode == 0, x.stderr
