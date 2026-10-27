"""Validated configuration.

All environment variables are read and checked once, at import. Problems are collected and
reported together; secret values are never echoed in error messages.
`load_settings(env)` is a pure function so the rules can be unit-tested.
"""
import os, datetime as _dt
from dataclasses import dataclass
from urllib.parse import urlparse

ENVIRONMENTS = ("development", "staging", "production")
# Staging holds copies of real-shaped data and is internet-reachable, so it gets production rules.
PRODUCTION_LIKE = ("staging", "production")
DEV_SECRET_KEY = "dev-only-insecure-key-never-use-in-staging-or-production"
KNOWN_DEFAULT_KEYS = {DEV_SECRET_KEY, "dev-only-change-me", "change-me-use-a-long-random-value", "change-me", "changeme", "secret", "password"}
MIN_KEY_BYTES = 32


class ConfigError(RuntimeError):
    """Raised at startup when configuration is invalid. The message lists every problem found."""


@dataclass(frozen=True)
class Settings:
    env: str
    secret_key: str
    database_url: str
    access_minutes: int
    rate_limit_per_min: int
    lab_slot_capacity: int
    clinic_tz: str
    cors_origins: tuple


def _int(env, name, default, lo, hi, errors):
    raw = env.get(name)
    if raw is None or raw == "": return default
    try: v = int(raw)
    except ValueError:
        errors.append(f"{name} must be an integer"); return default
    if not lo <= v <= hi:
        errors.append(f"{name} must be between {lo} and {hi}"); return default
    return v


def _weak_key(k: str) -> bool:
    low = k.strip().lower()
    return k in KNOWN_DEFAULT_KEYS or low in KNOWN_DEFAULT_KEYS or low.startswith(("change-me", "changeme", "dev-only")) or len(set(k)) < 8


def load_settings(env) -> Settings:
    errors: list[str] = []
    app_env = (env.get("APP_ENV") or "development").strip().lower()
    if app_env not in ENVIRONMENTS:
        errors.append(f"APP_ENV must be one of {', '.join(ENVIRONMENTS)}"); app_env = "production"  # judge the rest strictly
    prod_like = app_env in PRODUCTION_LIKE

    key = env.get("SECRET_KEY")
    if not key:
        if prod_like: errors.append("SECRET_KEY is required in staging/production")
        key = DEV_SECRET_KEY
    elif prod_like:
        if len(key.encode()) < MIN_KEY_BYTES: errors.append(f"SECRET_KEY must be at least {MIN_KEY_BYTES} bytes in staging/production")
        if _weak_key(key): errors.append("SECRET_KEY is a default or placeholder value; generate a random one (python -c 'import secrets; print(secrets.token_urlsafe(48))')")

    db_url = env.get("DATABASE_URL") or ("sqlite:///./healthvault.db" if not prod_like else "")
    if not db_url: errors.append("DATABASE_URL is required in staging/production")
    elif prod_like and db_url.startswith("sqlite"): errors.append("DATABASE_URL must be PostgreSQL in staging/production (SQLite is development/test only)")
    elif not db_url.startswith(("sqlite", "postgresql")): errors.append("DATABASE_URL must start with sqlite or postgresql")

    access = _int(env, "ACCESS_MINUTES", 15, 1, 60, errors)
    rate = _int(env, "RATE_LIMIT_PER_MIN", 600, 0, 100000, errors)
    if prod_like and rate == 0: errors.append("RATE_LIMIT_PER_MIN=0 (disabled) is not allowed in staging/production")
    cap = _int(env, "LAB_SLOT_CAPACITY", 10, 1, 1000, errors)

    tz = env.get("CLINIC_TZ") or "Asia/Kolkata"
    try:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        try: ZoneInfo(tz)
        except ZoneInfoNotFoundError:
            if tz != "Asia/Kolkata": errors.append(f"CLINIC_TZ '{tz}' is not a known time zone")  # Asia/Kolkata alone may fall back to fixed IST
        except Exception: errors.append("CLINIC_TZ is invalid")
    except ImportError: pass

    origins = tuple(o.strip().rstrip("/") for o in (env.get("CORS_ORIGINS") or "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip())
    if not origins: errors.append("CORS_ORIGINS must list at least one origin")
    for o in origins:
        u = urlparse(o)
        if o == "*" or "*" in o: errors.append("CORS_ORIGINS must be an explicit allow-list; wildcards are not allowed")
        elif u.scheme not in ("http", "https") or not u.netloc or u.path or u.query: errors.append(f"CORS_ORIGINS entry '{o}' must look like https://host[:port] (no path)")
        elif prod_like and u.scheme != "https" and u.hostname not in ("localhost", "127.0.0.1"): errors.append(f"CORS_ORIGINS entry '{o}' must use https in staging/production")
        elif app_env == "production" and u.hostname in ("localhost", "127.0.0.1"): errors.append(f"CORS_ORIGINS entry '{o}' is a local address; not allowed in production")

    if errors:
        raise ConfigError("Invalid configuration (" + str(len(errors)) + "):\n - " + "\n - ".join(errors))
    return Settings(app_env, key, db_url, access, rate, cap, tz, origins)


_S = load_settings(os.environ)
ENV = _S.env
SECRET_KEY = _S.secret_key
DATABASE_URL = _S.database_url
ACCESS_MINUTES = _S.access_minutes
RATE_LIMIT_PER_MIN = _S.rate_limit_per_min   # per client IP; 0 disables (development/test only)
LAB_SLOT_CAPACITY = _S.lab_slot_capacity     # max bookings per lab, date and time window
CORS_ORIGINS = list(_S.cors_origins)
IS_PRODUCTION_LIKE = ENV in PRODUCTION_LIKE
try:
    from zoneinfo import ZoneInfo
    _TZ = ZoneInfo(_S.clinic_tz)
except Exception:  # tzdata missing: fall back to fixed IST offset (India has no DST)
    _TZ = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
def clinic_now() -> _dt.datetime:
    """Naive clinic-local time (IST by default). Appointment times are stored clinic-local."""
    return _dt.datetime.now(_TZ).replace(tzinfo=None)
def clinic_today() -> _dt.date: return clinic_now().date()
