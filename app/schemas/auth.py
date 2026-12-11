# To use EmailStr, run { pip install email-validator }

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str | None = None


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str | None = None

# ..............POST /auth/password-reset/reques
class PasswordResetRequest(BaseModel):
    email: EmailStr
class PasswordResetConfirm(BaseModel):
    token: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8)

"""
Verification
python -c "from app.schemas.auth import LoginRequest, TokenResponse; req = LoginRequest(email='hr@example.com', password='DemoPassword@123'); res = TokenResponse(access_token='sample.jwt.token'); print(req.email, res.token_type)"
"""