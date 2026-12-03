import os
from dotenv import load_dotenv
load_dotenv()
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
ALGORITHM = "HS256"
password_hash = PasswordHash.recommended()
def hash_password(password: str) -> str:
    return password_hash.hash(password)
def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)
def create_access_token(username: str) -> str:
    if not SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY орнатылмаған")
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    payload = {
        "sub": username,
        "exp": expires}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
def decode_access_token(token: str):
    if not SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY орнатылмаған")
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM])