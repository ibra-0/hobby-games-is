import hashlib
import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg import Connection

from .passwords import DUMMY_HASH, verify_password
from .store import Account, Role, get_db

router = APIRouter(prefix="/api/auth", tags=["authentication"])
bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
Database = Annotated[Connection, Depends(get_db)]


def _unauthorized(detail: str = "Sign in to continue.") -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def _token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


def current_account(credentials: Credentials, db: Database) -> Account:
    if credentials is None or len(credentials.credentials) != 43:
        raise _unauthorized()
    row = db.execute(
        """
        SELECT a.id, a.email, a.display_name, a.role
        FROM auth_sessions s JOIN auth_accounts a ON a.id = s.account_id
        WHERE s.token_hash = %s AND s.expires_at > now() AND a.is_active
        """,
        (_token_hash(credentials.credentials),),
    ).fetchone()
    if row is None:
        raise _unauthorized()
    return Account(row["id"], row["email"], row["display_name"], Role(row["role"]))


def require_role(role: Role):
    def check(account: Annotated[Account, Depends(current_account)]) -> Account:
        if account.role != role:
            raise HTTPException(403, "This account cannot access this resource.")
        return account

    return check


require_customer = require_role(Role.CUSTOMER)
require_employee = require_role(Role.EMPLOYEE)
require_manager = require_role(Role.MANAGER)


async def _login_fields(request: Request) -> tuple[str, str]:
    # Parse credentials without reflecting submitted values in validation errors.
    try:
        body = await request.json()
        email = body["email"].strip().lower()
        password = body["password"]
        if not email or len(email) > 254 or "\0" in email:
            raise ValueError
        if not isinstance(password, str) or not 1 <= len(password) <= 256:
            raise ValueError
        email.encode("utf-8")
        password.encode("utf-8")
    except (AttributeError, KeyError, TypeError, ValueError):
        raise HTTPException(422, "Enter a valid email and password.") from None
    return email, password


@router.post("/login")
def login(
    fields: Annotated[tuple[str, str], Depends(_login_fields)],
    db: Database,
    response: Response,
):
    email, password = fields
    row = db.execute(
        "SELECT id, email, display_name, role, password_hash FROM auth_accounts WHERE email = %s AND is_active",
        (email,),
    ).fetchone()
    if not verify_password(password, row["password_hash"] if row else DUMMY_HASH) or row is None:
        raise _unauthorized("Invalid email or password.")

    token = secrets.token_urlsafe(32)
    db.execute(
        "INSERT INTO auth_sessions VALUES (%s, %s, now() + interval '8 hours')",
        (_token_hash(token), row["id"]),
    )
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {
        "access_token": token,
        "token_type": "bearer",
        "account": Account(row["id"], row["email"], row["display_name"], Role(row["role"])),
    }


@router.get("/me")
def me(account: Annotated[Account, Depends(current_account)], response: Response) -> Account:
    response.headers["Cache-Control"] = "no-store"
    return account


@router.post("/logout", status_code=204)
def logout(credentials: Credentials, db: Database):
    if credentials is not None and len(credentials.credentials) == 43:
        db.execute("DELETE FROM auth_sessions WHERE token_hash = %s", (_token_hash(credentials.credentials),))
        db.commit()
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
