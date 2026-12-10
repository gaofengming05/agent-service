from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from .exceptions import InvalidCredentialsError, UserAlreadyExistsError
from .models import User
from .repository import UserRepository
from .schemas import LoginRequest, RegisterRequest

password_hasher = PasswordHash((Argon2Hasher(), BcryptHasher()))
# 不存在的用户名也执行一次验证，使两种登录失败的耗时接近。
dummy_hash = password_hasher.hash("unused-password")


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = UserRepository(session)

    async def register(self, request: RegisterRequest) -> User:
        password_hash = await run_in_threadpool(
            password_hasher.hash, request.password.get_secret_value()
        )
        user = User(
            username=request.username,
            email=request.email,
            password_hash=password_hash,
            display_name=request.username,
        )
        self.repository.add(user)
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if getattr(exc.orig, "sqlstate", None) == "23505":
                raise UserAlreadyExistsError() from exc
            raise
        return user

    async def login(self, request: LoginRequest) -> User:
        user = await self.repository.find_by_username(request.username)
        try:
            matches = await run_in_threadpool(
                password_hasher.verify,
                request.password.get_secret_value(),
                user.password_hash if user else dummy_hash,
            )
        except (UnknownHashError, ValueError):
            matches = False
        if user is None or user.status != "active" or not matches:
            raise InvalidCredentialsError()
        return user
