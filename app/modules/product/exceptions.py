from app.core.exceptions import ApplicationError


class ProductPageOutOfRangeError(ApplicationError):
    """请求的产品页码超出范围"""

    status_code = 400
    code = "PRODUCT_PAGE_OUT_OF_RANGE"
    message = "查询页码超出总页数"


class ProductUnavailableError(ApplicationError):
    status_code = 404
    code = "PRODUCT_UNAVAILABLE"
    message = "该保险产品不存在或已下架"
