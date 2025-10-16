"""
数据模型定义
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class ServerConfig(BaseModel):
    """服务器配置模型"""
    url: str = Field(..., description="服务器URL")
    description: Optional[str] = Field(None, description="服务器描述")


class ClientConfig(BaseModel):
    """客户端配置模型"""
    timeout: int = Field(30, description="请求超时时间（秒）")
    retry_attempts: int = Field(3, description="重试次数")
    output_format: str = Field("table", description="默认输出格式")


class AppConfig(BaseModel):
    """应用配置模型"""
    servers: Dict[str, ServerConfig] = Field(default_factory=dict, description="服务器配置")
    default: Optional[str] = Field(None, description="默认服务器别名")
    client: ClientConfig = Field(default_factory=ClientConfig, description="客户端配置")


class Permission(BaseModel):
    """权限模型"""
    repo_path: str = Field(..., description="仓库路径")
    path: str = Field(..., description="路径")
    user_or_group: str = Field(..., description="用户名或组名")
    is_group: bool = Field(..., description="是否为组")
    permission_type: str = Field(..., description="权限类型")
    expiry_timestamp: Optional[int] = Field(None, description="过期时间戳")
    id: Optional[int] = Field(None, description="权限ID")


class Repository(BaseModel):
    """仓库模型"""
    name: str = Field(..., description="仓库名称")
    path: str = Field(..., description="仓库路径")
    description: Optional[str] = Field(None, description="仓库描述")


class PermissionRequest(BaseModel):
    """权限请求模型"""
    path: str = Field(..., description="路径")
    user_or_group: str = Field(..., description="用户名或组名")
    is_group: bool = Field(..., description="是否为组")
    permission_type: str = Field(..., description="权限类型")
    expiry_timestamp: Optional[int] = Field(None, description="过期时间戳")
    expiry_date: Optional[str] = Field(None, description="过期日期")


class RepositoryRequest(BaseModel):
    """仓库创建请求模型"""
    name: str = Field(..., description="仓库名称")
    description: Optional[str] = Field(None, description="仓库描述")


class BackupStatus(BaseModel):
    """备份状态模型"""
    last_backup_time: Optional[str] = Field(None, description="最后备份时间")
    backup_count: int = Field(0, description="备份数量")
    latest_backup_file: Optional[str] = Field(None, description="最新备份文件")


class APIResponse(BaseModel):
    """API响应基础模型"""
    success: bool = Field(..., description="操作是否成功")
    message: str = Field(..., description="响应消息")
    data: Optional[Any] = Field(None, description="响应数据")


class DeleteUserPermissionsResponse(BaseModel):
    """删除用户权限响应模型"""
    success: bool = Field(..., description="操作是否成功")
    message: str = Field(..., description="操作结果消息")
    authz_removed_count: int = Field(..., description="从authz文件删除的权限数量")
    db_removed_count: int = Field(..., description="从数据库删除的权限数量")
    removed_paths: List[str] = Field(..., description="删除权限的路径列表") 