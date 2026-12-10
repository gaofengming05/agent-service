from app.core.exceptions import ApplicationError


class UserAlreadyExistsError(ApplicationError):
    status_code = 409
    code = "USER_ALREADY_EXISTS"
    message = "用户名或邮箱已被使用"


class InvalidCredentialsError(ApplicationError):
    status_code = 401
    code = "INVALID_CREDENTIALS"
    message = "用户名或密码错误"


class LoginRequiredError(ApplicationError):
    status_code = 401
    code = "LOGIN_REQUIRED"
    message = "请先登录"
