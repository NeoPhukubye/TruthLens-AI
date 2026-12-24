import pytest
from jose import jwt

from app.api.routes.auth import create_access_token, get_current_user, login, pwd_context, settings
from app.models.models import User


class FakeResult:
    def __init__(self, user):
        self.user = user

    def scalar_one_or_none(self):
        return self.user


class FakeSession:
    """Returns the same user for every query."""

    def __init__(self, user):
        self.user = user

    async def execute(self, _query):
        return FakeResult(self.user)


class LoginForm:
    username = "ada@example.com"
    password = "correct horse"


def test_password_can_be_hashed_and_verified():
    assert pwd_context.verify("correct horse", pwd_context.hash("correct horse"))


@pytest.mark.asyncio
async def test_login_token_is_accepted():
    user = User(id=7, email="ada@example.com", hashed_password=pwd_context.hash("correct horse"))
    db = FakeSession(user)

    token = (await login(LoginForm(), db))["access_token"]

    assert jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])["sub"] == "7"
    assert await get_current_user(token, db) is user


@pytest.mark.asyncio
async def test_accounts_return_503_without_database(client):
    headers = {"Authorization": f"Bearer {create_access_token({'sub': '7'})}"}
    async with client:
        register = await client.post(
            "/api/auth/register",
            json={"email": "ada@example.com", "username": "ada", "password": "correct horse"},
        )
        login_response = await client.post(
            "/api/auth/login", data={"username": "ada@example.com", "password": "correct horse"}
        )
        me = await client.get("/api/auth/me", headers=headers)
    assert [register.status_code, login_response.status_code, me.status_code] == [503, 503, 503]
