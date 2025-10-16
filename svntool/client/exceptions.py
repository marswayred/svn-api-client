"""
自定义异常类定义
"""


class SVNToolError(Exception):
    """基础异常类"""
    def __init__(self, message: str, details: str = None):
        self.message = message
        self.details = details
        super().__init__(self.message)

    def __str__(self):
        if self.details:
            return f"{self.message}: {self.details}"
        return self.message


class ConfigurationError(SVNToolError):
    """配置相关错误"""
    pass


class APIConnectionError(SVNToolError):
    """API连接错误"""
    def __init__(self, message: str, url: str = None, status_code: int = None):
        self.url = url
        self.status_code = status_code
        details = []
        if url:
            details.append(f"URL: {url}")
        if status_code:
            details.append(f"状态码: {status_code}")
        
        super().__init__(message, "; ".join(details) if details else None)


class APIResponseError(SVNToolError):
    """API响应错误"""
    def __init__(self, message: str, status_code: int = None, response_data: dict = None):
        self.status_code = status_code
        self.response_data = response_data
        details = []
        if status_code:
            details.append(f"状态码: {status_code}")
        if response_data and "detail" in response_data:
            details.append(f"详情: {response_data['detail']}")
        
        super().__init__(message, "; ".join(details) if details else None)


class ValidationError(SVNToolError):
    """输入验证错误"""
    pass


class ServerNotFoundError(ConfigurationError):
    """服务器未找到错误"""
    def __init__(self, server_alias: str):
        super().__init__(
            f"服务器别名 '{server_alias}' 未找到",
            "使用 'svntool config list-servers' 查看可用服务器"
        )


class NoDefaultServerError(ConfigurationError):
    """未设置默认服务器错误"""
    def __init__(self):
        super().__init__(
            "未设置默认服务器",
            "使用 'svntool config set-default <alias>' 设置默认服务器或使用 --server 参数指定服务器"
        ) 