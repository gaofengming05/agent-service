import sys
from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from starlette.responses import JSONResponse
from app.agents.orchestrator import init_insurance_agent
from app.core.config import settings
from app.core.exceptions import ApplicationError
from app.core.logging import configure_logging,get_logger

# 日志配置
configure_logging(settings.logging.level)
# 获取日志记录
logger = get_logger(__name__)


# 初始化生命周期钩子
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("项目启动中，正在初始化...")
    from app.infra.database import check_database, close_database
    from app.infra.checkpointer import init_checkpointer,close_checkpointer
    from app.rag import close_rag
    try:
        # 1.导入数据库管理函数，完成数据化
        await check_database()
        checkpointer = await init_checkpointer()
        # 初始化agent并将其保存在FastAPI的全局State中，一切进入FastAPI的请求都共享这个State
        app.state.agent = await init_insurance_agent(checkpointer)
        yield
    finally:
        # 2.关闭数据库连接池
        logger.info("应用关闭中...")
        close_rag()
        await close_database()
        await close_checkpointer()


# 初始化FastAPI
app = FastAPI(
    title=settings.app.name,
    debug=settings.app.debug,
    lifespan=lifespan
)

from app.modules.user.router import router as user_router
from app.modules.chat_thread.router import router as chat_thread_router
from app.modules.product.router import router as product_router
from app.modules.chat.router import router as chat_router
app.include_router(product_router)
app.include_router(chat_thread_router)
app.include_router(user_router)
app.include_router(chat_router)


@app.exception_handler(RequestValidationError)
async def handle_request_validation(request: Request, exc: RequestValidationError):
    if request.url.path in {"/api/v1/user/login", "/api/v1/user/register"}:
        return JSONResponse(
            status_code=422,
            content={"code": "INVALID_USER_INPUT", "message": "请检查填写的账户信息"},
        )
    return await request_validation_exception_handler(request, exc)

# 测试接口
@app.get("/healthy",summary="健康接口描述")
async def healthy() -> dict[str,str]:
    logger.info("健康检测接口正常使用")
    return {"status": "ok"}

# 统一异常处理
@app.exception_handler(ApplicationError)
def handler_exception(request: Request,exc: ApplicationError):
    logger.error(f"处理异常，请求路径:{request.url}，异常信息:{exc}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.code,
            "message": exc.message,
        }
    )


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
        loop= "asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto",
    )


















