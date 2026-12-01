from hashlib import scrypt, sha256
from hmac import compare_digest
import secrets
import time
from uuid import uuid4

from typing import Literal
from fastapi import Header, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .repository import database


def uid():
    return uuid4().hex


def password_hash(password, salt):
    return scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


def signup(q, email, password, role):
    salt = secrets.token_hex(16)
    stored = salt + "." + password_hash(password, salt)
    if not q("INSERT INTO users VALUES (?,?,?,?) ON CONFLICT(email) DO NOTHING",
             (uid(), email, stored, role)).rowcount:
        raise HTTPException(409, "E-mail já cadastrado.")


def login(q, email, password):
    user = q("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    salt, digest = user["password"].split(".") if user else ("00"*16, "")
    if not compare_digest(password_hash(password, salt), digest):
        raise HTTPException(401, "Credenciais inválidas.")
    token = secrets.token_urlsafe(32)
    q("INSERT INTO sessions VALUES (?,?,?)",
      (sha256(token.encode()).hexdigest(), user["id"], int(time.time())+28800))
    return {"token": token, "role": user["role"]}


bearer = HTTPBearer(auto_error=False)


def current(credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
            x_operation_mode: Literal["solicitante","transportador"] | None = Header(default=None)):
    if not credentials:
        raise HTTPException(401, "Entre novamente.")
    token = credentials.credentials
    with database() as q:
        row = q("""SELECT u.id,u.role FROM sessions s JOIN users u ON s.owner=u.id
                   WHERE s.token=? AND s.expires>?""",(sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()
    if not row:
        raise HTTPException(401,"Entre novamente.")
    return {"id": row["id"], "role": x_operation_mode or row["role"]}

def role(user, expected):
    if user["role"] != expected:
        raise HTTPException(403,"Perfil sem permissão.")

