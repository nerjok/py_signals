from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ...core.security import hash_password, verify_password
from ...models import User
from ...schemas.auth import Credentials
from ..deps import current_user, get_db

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/register", status_code=201)
def register(body: Credentials, request: Request, session: Session = Depends(get_db)):
    user = User(username=body.username.lower(), password_hash=hash_password(body.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Username already taken")
    request.session["user_id"] = user.id
    return {"username": user.username}


@router.post("/login")
def login(body: Credentials, request: Request, session: Session = Depends(get_db)):
    user = session.scalar(select(User).where(User.username == body.username.lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid username or password")
    request.session["user_id"] = user.id
    return {"username": user.username}


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"username": user.username}
