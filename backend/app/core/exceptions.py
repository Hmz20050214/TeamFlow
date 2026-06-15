"""
全局异常捕获与处理
统一异常格式，避免敏感信息泄露
"""
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.response import ApiResponse


# ---------- 自定义业务异常 ----------
class BusinessException(Exception):
    """业务逻辑异常基类"""
    def __init__(self, message: str = "业务异常", code: int = 400):
        self.message = message
        self.code = code
        super().__init__(self.message)


class UnauthorizedException(BusinessException):
    """未认证异常 (401)"""
    def __init__(self, message: str = "未登录或令牌已过期"):
        super().__init__(message=message, code=401)


class ForbiddenException(BusinessException):
    """无权限异常 (403)"""
    def __init__(self, message: str = "无操作权限"):
        super().__init__(message=message, code=403)


class NotFoundException(BusinessException):
    """资源不存在异常 (404)"""
    def __init__(self, message: str = "资源不存在"):
        super().__init__(message=message, code=404)


# ---------- 全局异常处理器 ----------
async def business_exception_handler(request: Request, exc: BusinessException) -> JSONResponse:
    """处理自定义业务异常"""
    return JSONResponse(
        status_code=exc.code,
        content=ApiResponse.error(code=exc.code, message=exc.message).model_dump()
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """处理 HTTP 标准异常"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ApiResponse.error(code=exc.status_code, message=exc.detail).model_dump()
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """处理 Pydantic 参数校验异常，提取友好提示"""
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"])
        errors.append(f"{field}: {error['msg']}")
    message = "; ".join(errors)
    return JSONResponse(
        status_code=422,
        content=ApiResponse.error(code=422, message=f"参数校验失败: {message}").model_dump()
    )


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """兜底捕获未预期的服务器内部错误"""
    # 生产环境不暴露详细错误信息
    return JSONResponse(
        status_code=500,
        content=ApiResponse.error(code=500, message="服务器内部错误，请稍后重试").model_dump()
    )


def register_exception_handlers(app):
    """向 FastAPI 应用注册所有异常处理器"""
    app.add_exception_handler(BusinessException, business_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, global_exception_handler)
