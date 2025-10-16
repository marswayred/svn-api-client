"""
输入验证模块
"""

import re
import time
from datetime import datetime, date
from urllib.parse import urlparse
from typing import Optional, List

from ..client.exceptions import ValidationError


def validate_url(url: str) -> bool:
    """验证URL格式"""
    try:
        parsed = urlparse(url)
        return bool(parsed.scheme and parsed.netloc)
    except Exception:
        return False


def validate_repository_name(name: str) -> bool:
    """验证仓库名称"""
    if not name:
        return False
    
    # 仓库名不能包含特殊字符
    invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|', ' ']
    if any(char in name for char in invalid_chars):
        return False
    
    # 不能以点开头
    if name.startswith('.'):
        return False
    
    return True


def validate_username(username: str) -> bool:
    """验证用户名"""
    if not username:
        return False
    
    # 基本的用户名验证规则
    if len(username) < 1 or len(username) > 64:
        return False
    
    # 用户名只能包含字母、数字、下划线、连字符和点
    if not re.match(r'^[a-zA-Z0-9._-]+$', username):
        return False
    
    return True


def validate_permission_type(permission: str) -> bool:
    """验证权限类型"""
    valid_permissions = ['r', 'rw', '']
    return permission in valid_permissions


def validate_path(path: str) -> bool:
    """验证路径格式"""
    if not path:
        return False
    
    # 路径必须以/开头
    if not path.startswith('/'):
        return False
    
    # 不能包含连续的斜杠
    if '//' in path:
        return False
    
    # 不能以/结尾（除非是根路径）
    if len(path) > 1 and path.endswith('/'):
        return False
    
    return True


def validate_date_format(date_str: str) -> bool:
    """验证日期格式 (YYYY-MM-DD)"""
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False


def validate_alias(alias: str) -> bool:
    """验证别名格式"""
    if not alias:
        return False
    
    # 别名只能包含字母、数字、下划线和连字符
    if not re.match(r'^[a-zA-Z0-9_-]+$', alias):
        return False
    
    # 长度限制
    if len(alias) < 1 or len(alias) > 32:
        return False
    
    return True


def validate_and_convert_expiry_date(date_str: str) -> int:
    """验证并转换过期日期为时间戳"""
    if not validate_date_format(date_str):
        raise ValidationError(f"无效的日期格式: {date_str}，请使用 YYYY-MM-DD 格式")
    
    try:
        # 解析日期
        expiry_date = datetime.strptime(date_str, '%Y-%m-%d')
        
        # 检查日期是否在未来
        if expiry_date.date() <= date.today():
            raise ValidationError(f"过期日期必须是未来的日期，当前输入: {date_str}")
        
        # 转换为时间戳（当天结束时间）
        expiry_datetime = expiry_date.replace(hour=23, minute=59, second=59)
        return int(expiry_datetime.timestamp())
        
    except ValueError as e:
        raise ValidationError(f"日期转换失败: {str(e)}")


def validate_required_params(params: dict, required_fields: List[str]) -> None:
    """验证必需参数"""
    missing_fields = []
    
    for field in required_fields:
        if field not in params or params[field] is None or params[field] == "":
            missing_fields.append(field)
    
    if missing_fields:
        raise ValidationError(f"缺少必需参数: {', '.join(missing_fields)}")


def sanitize_repository_name(name: str) -> str:
    """清理仓库名称"""
    if not name:
        raise ValidationError("仓库名称不能为空")
    
    # 移除前后空格
    name = name.strip()
    
    # 验证格式
    if not validate_repository_name(name):
        raise ValidationError(f"无效的仓库名称: {name}")
    
    return name


def sanitize_username(username: str) -> str:
    """清理用户名"""
    if not username:
        raise ValidationError("用户名不能为空")
    
    # 移除前后空格和@符号（如果是组名）
    username = username.strip().lstrip('@')
    
    # 验证格式
    if not validate_username(username):
        raise ValidationError(f"无效的用户名: {username}")
    
    return username


def sanitize_path(path: str) -> str:
    """清理路径"""
    if not path:
        path = "/"
    
    # 确保以/开头
    if not path.startswith('/'):
        path = '/' + path
    
    # 移除末尾的/（除非是根路径）
    if len(path) > 1 and path.endswith('/'):
        path = path.rstrip('/')
    
    # 标准化路径分隔符
    path = path.replace('//', '/')
    
    # 验证格式
    if not validate_path(path):
        raise ValidationError(f"无效的路径: {path}")
    
    return path


def sanitize_permission_type(permission: str) -> str:
    """清理权限类型"""
    if not permission:
        permission = "r"
    
    permission = safe_str_lower(permission).strip()
    
    # 验证格式
    if not validate_permission_type(permission):
        raise ValidationError(f"无效的权限类型: {permission}，支持的类型: r, rw")
    
    return permission


def validate_server_connection_params(url: str) -> dict:
    """验证服务器连接参数"""
    if not validate_url(url):
        raise ValidationError(f"无效的服务器URL: {url}")
    
    parsed = urlparse(url)
    
    # 检查协议
    if parsed.scheme not in ['http', 'https']:
        raise ValidationError(f"不支持的协议: {parsed.scheme}，仅支持 http 和 https")
    
    # 检查端口
    port = parsed.port
    if port and (port < 1 or port > 65535):
        raise ValidationError(f"无效的端口号: {port}")
    
    return {
        'scheme': parsed.scheme,
        'hostname': parsed.hostname,
        'port': port or (80 if parsed.scheme == 'http' else 443),
        'path': parsed.path or '/'
    }


def safe_str_lower(value) -> str:
    """安全地转换值为小写字符串，处理 OptionInfo 对象
    
    Args:
        value: 可能是字符串、None 或 OptionInfo 对象
        
    Returns:
        str: 转换后的小写字符串
    """
    if value is None:
        return ''
    
    # 检查是否为 Typer 的 OptionInfo 对象
    if hasattr(value, 'default') and hasattr(value, 'help'):
        return str(value.default or '').lower()
    
    return str(value).lower() 