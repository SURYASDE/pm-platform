from fastapi import APIRouter, Depends, Response

from app.core.deps import get_current_user, get_token_payload
from app.database import get_db
from app.models import User
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.schemas.common import Envelope
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=201, response_model=Envelope[UserOut])
def register(data: RegisterIn, db=Depends(get_db)):
    user = auth_service.register(db, data)
    return Envelope(data=UserOut.model_validate(user))


@router.post("/login", response_model=Envelope[TokenOut])
def login(data: LoginIn, db=Depends(get_db)):
    user, token, expires_in = auth_service.login(db, data)
    return Envelope(
        data=TokenOut(access_token=token, expires_in=expires_in, user=UserOut.model_validate(user))
    )


@router.post("/logout", status_code=204, response_class=Response)
def logout(payload: dict = Depends(get_token_payload), db=Depends(get_db)):
    auth_service.logout(db, payload)
    return Response(status_code=204)


@router.get("/me", response_model=Envelope[UserOut])
def me(user: User = Depends(get_current_user)):
    return Envelope(data=UserOut.model_validate(user))
