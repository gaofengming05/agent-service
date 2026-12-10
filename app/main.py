from contextlib import asynccontextmanager
from urllib.request import Request

import uvicorn
from fastapi import FastAPI
from starlette.responses import JSONResponse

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
    from app.infra.database import check_database,close_database
    try:
        # 1.导入数据库管理函数，完成数据化
        await check_database()

        yield
    finally:
        # 2.关闭数据库连接池
        await close_database()



# 初始化FastAPI
app = FastAPI(
    title=settings.app.name,
    debug=settings.app.debug,
    lifespan=lifespan
)

from app.modules.chat_thread.router import router as chat_thread_router
from app.modules.product.router import router as product_router
app.include_router(product_router)
app.include_router(chat_thread_router)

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
        reload=False
    )


















