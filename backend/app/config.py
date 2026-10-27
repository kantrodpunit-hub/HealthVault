import os
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./healthvault.db")
ACCESS_MINUTES = int(os.environ.get("ACCESS_MINUTES", "15"))
ENV = os.environ.get("APP_ENV", "development")
if ENV == "production" and SECRET_KEY == "dev-only-change-me":
    raise RuntimeError("SECRET_KEY must be set in production")
RATE_LIMIT_PER_MIN = int(os.environ.get("RATE_LIMIT_PER_MIN", "600"))   # per client IP; 0 disables
LAB_SLOT_CAPACITY = int(os.environ.get("LAB_SLOT_CAPACITY", "10"))      # max bookings per lab, date and time window
import datetime as _dt
try:
    from zoneinfo import ZoneInfo
    _TZ = ZoneInfo(os.environ.get("CLINIC_TZ", "Asia/Kolkata"))
except Exception:  # tzdata missing: fall back to fixed IST offset (India has no DST)
    _TZ = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
def clinic_now() -> _dt.datetime:
    """Naive clinic-local time (IST by default). Appointment times are stored clinic-local."""
    return _dt.datetime.now(_TZ).replace(tzinfo=None)
def clinic_today() -> _dt.date: return clinic_now().date()
