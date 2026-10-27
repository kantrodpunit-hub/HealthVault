import hashlib, hmac, os, datetime as dt, jwt
from . import config
def hash_password(p: str) -> str:
    salt = os.urandom(16)
    h = hashlib.scrypt(p.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + "$" + h.hex()
def verify_password(p: str, stored: str) -> bool:
    salt, h = stored.split("$")
    c = hashlib.scrypt(p.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
    return hmac.compare_digest(c.hex(), h)
def make_token(user_id: str, role: str) -> str:
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=config.ACCESS_MINUTES)
    return jwt.encode({"sub": user_id, "role": role, "exp": exp}, config.SECRET_KEY, algorithm="HS256")
def decode_token(t: str) -> dict:
    return jwt.decode(t, config.SECRET_KEY, algorithms=["HS256"])
