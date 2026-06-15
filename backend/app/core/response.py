"""
统一响应格式定义
所有接口返回格式: {"code": 200, "message": "success", "data": null}
"""
from typing import Any, Optional, TypeVar, Generic
from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """统一 API 响应模型"""
    code: int = 200
    message: str = "success"
    data: Optional[T] = None

    @classmethod
    def ok(cls, data: Any = None, message: str = "success") -> "ApiResponse":
        """成功响应"""
        return cls(code=200, message=message, data=data)

    @classmethod
    def created(cls, data: Any = None, message: str = "创建成功") -> "ApiResponse":
        """创建成功"""
        return cls(code=201, message=message, data=data)

    @classmethod
    def error(cls, code: int = 400, message: str = "请求错误", data: Any = None) -> "ApiResponse":
        """错误响应"""
        return cls(code=code, message=message, data=data)


class PaginatedData(BaseModel):
    """分页数据结构"""
    items: list = []
    total: int = 0
    page: int = 1
    page_size: int = 20
    total_pages: int = 0
