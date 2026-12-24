import hashlib, secrets
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.db import db

def hash_password(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()

def sha(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def issue_token(user_id) -> str:
    token = secrets.token_urlsafe(32)
    db.tokens.insert_one({"_id": sha(token), "user_id": user_id})  # store only the hash
    return token

def current_user(cred: HTTPAuthorizationCredentials = Depends(HTTPBearer())):
    row = db.tokens.find_one({"_id": sha(cred.credentials)})
    if not row:
        raise HTTPException(401, "Invalid token")
    return db.users.find_one({"_id": row["user_id"]})
