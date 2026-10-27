import os, subprocess, sys, pathlib, pytest
from app.config import load_settings, ConfigError, DEV_SECRET_KEY

BACKEND = pathlib.Path(__file__).resolve().parent.parent
GOOD_KEY = "k9Xv2mQ7rT4wZ8pL1nB6cD3fG5hJ0sAe"          # 32 bytes, random-looking, test only
PROD = {"APP_ENV": "production", "SECRET_KEY": GOOD_KEY, "DATABASE_URL": "postgresql+psycopg://u:p@db:5432/hv",
        "CORS_ORIGINS": "https://app.example.test"}
def env(**kw):
    e = dict(PROD); e.update(kw)
    return {k: v for k, v in e.items() if v is not None}
def errs(e):
    with pytest.raises(ConfigError) as x: load_settings(e)
    return str(x.value)

def test_valid_production_loads():
    s = load_settings(env()); assert s.env == "production" and s.rate_limit_per_min == 600 and s.cors_origins == ("https://app.example.test",)
def test_development_defaults_need_no_env():
    s = load_settings({}); assert s.env == "development" and s.secret_key == DEV_SECRET_KEY and len(s.secret_key.encode()) >= 32
    assert s.database_url.startswith("sqlite")
@pytest.mark.parametrize("name", ["production", "staging"])
def test_missing_key_fails(name): assert "SECRET_KEY is required" in errs(env(APP_ENV=name, SECRET_KEY=None))
@pytest.mark.parametrize("name", ["production", "staging"])
def test_short_key_fails(name): assert "at least 32 bytes" in errs(env(APP_ENV=name, SECRET_KEY="a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P"))  # 31 bytes
def test_key_length_is_counted_in_bytes_not_characters():
    four_byte_char_key = "\U0001F511" * 8   # 8 characters = 32 bytes but only 1 distinct char
    assert "default or placeholder" in errs(env(SECRET_KEY=four_byte_char_key))
    assert "at least 32 bytes" in errs(env(SECRET_KEY="é" * 15))  # 15 chars = 30 bytes
@pytest.mark.parametrize("bad", [DEV_SECRET_KEY, "change-me-use-a-long-random-value", "CHANGE-ME-generate-a-random-key-of-48-bytes-min", "dev-only-change-me-padding-padding-padding", "a" * 40])
def test_default_or_placeholder_keys_fail(bad): assert "default or placeholder" in errs(env(SECRET_KEY=bad))
def test_error_never_echoes_secret_value():
    msg = errs(env(SECRET_KEY="change-me-super-secret-value-0123456789abcdef")); assert "super-secret-value" not in msg
def test_unknown_app_env_fails_strictly(): assert "APP_ENV must be one of" in errs(env(APP_ENV="prod"))
def test_sqlite_rejected_outside_development():
    assert "must be PostgreSQL" in errs(env(DATABASE_URL="sqlite:///./x.db"))
    assert "DATABASE_URL is required" in errs(env(DATABASE_URL=None))
def test_unknown_database_scheme_fails(): assert "must start with" in errs({"DATABASE_URL": "mysql://x"})
def test_rate_limit_cannot_be_disabled_outside_development():
    assert "not allowed in staging/production" in errs(env(RATE_LIMIT_PER_MIN="0")); assert load_settings({"RATE_LIMIT_PER_MIN": "0"}).rate_limit_per_min == 0
@pytest.mark.parametrize("var,val", [("ACCESS_MINUTES", "abc"), ("ACCESS_MINUTES", "0"), ("ACCESS_MINUTES", "600"), ("RATE_LIMIT_PER_MIN", "-1"), ("LAB_SLOT_CAPACITY", "0")])
def test_numeric_bounds(var, val): assert var in errs({var: val})
def test_unknown_timezone_fails(): assert "CLINIC_TZ" in errs({"CLINIC_TZ": "Mars/Olympus"})
@pytest.mark.parametrize("o", ["*", "https://*.example.test", "app.example.test", "https://app.example.test/path", "ftp://x.test"])
def test_cors_allow_list_must_be_explicit(o): assert "CORS_ORIGINS" in errs(env(CORS_ORIGINS=o))
def test_cors_http_and_localhost_rules():
    assert "must use https" in errs(env(CORS_ORIGINS="http://app.example.test"))
    assert "local address" in errs(env(CORS_ORIGINS="https://app.example.test,http://localhost:5173"))
    assert load_settings(env(APP_ENV="staging", CORS_ORIGINS="https://s.example.test,http://localhost:5173")).env == "staging"  # staging may allow local dev origin
    assert load_settings({}).cors_origins == ("http://localhost:5173", "http://127.0.0.1:5173")
def test_all_problems_reported_together():
    msg = errs({"APP_ENV": "production", "ACCESS_MINUTES": "x", "CORS_ORIGINS": "*"}); assert msg.count("\n - ") >= 4

def _run(code, **e):
    base = {k: v for k, v in os.environ.items() if k not in ("APP_ENV", "SECRET_KEY", "DATABASE_URL", "CORS_ORIGINS", "RATE_LIMIT_PER_MIN")}
    base.update(e); return subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=base, capture_output=True, text=True)
def test_app_really_refuses_to_start_in_production_with_default_key():
    r = _run("import app.main", APP_ENV="production", DATABASE_URL=PROD["DATABASE_URL"], CORS_ORIGINS=PROD["CORS_ORIGINS"])
    assert r.returncode != 0 and "SECRET_KEY is required" in r.stderr
def test_app_starts_import_with_valid_production_env_up_to_db_connection():
    r = _run("from app import config; print(config.ENV, config.IS_PRODUCTION_LIKE)", **{k: v for k, v in PROD.items()})
    assert r.returncode == 0 and r.stdout.strip() == "production True", r.stderr
@pytest.mark.parametrize("name", ["staging", "production"])
def test_seed_refuses_outside_development(name):
    r = _run("import runpy, sys; sys.argv=['seed.py']; runpy.run_path('seed.py')", **{**PROD, "APP_ENV": name})
    assert r.returncode != 0 and "Refusing to seed" in (r.stderr + r.stdout)

def _dotenv(path):
    out = {}
    for line in (BACKEND.parent / path).read_text().splitlines():
        if line.strip() and not line.lstrip().startswith("#") and "=" in line:
            k, v = line.split("=", 1); out[k.strip()] = v.strip()
    return out
@pytest.mark.parametrize("name", ["staging", "production"])
def test_example_files_are_rejected_until_placeholders_are_replaced(name):
    e = _dotenv(f".env.{name}.example"); assert e["APP_ENV"] == name
    assert "default or placeholder" in errs(e)
    e["SECRET_KEY"] = GOOD_KEY; assert load_settings(e).env == name  # only the key was blocking; the rest is well-formed
def test_dev_example_loads(): assert load_settings(_dotenv(".env.example")).env == "development"
