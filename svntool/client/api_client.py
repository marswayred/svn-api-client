"""
API客户端模块
"""

import time
import requests
from typing import Dict, List, Optional, Any
from urllib.parse import urljoin

from ..models.types import (
    Repository, Permission, RepositoryRequest, PermissionRequest,
    BackupStatus, DeleteUserPermissionsResponse
)
from .exceptions import APIConnectionError, APIResponseError


class SVNAPIClient:
    """SVN API客户端"""
    
    def __init__(self, base_url: str, timeout: int = 30, retry_attempts: int = 3):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.retry_attempts = retry_attempts
        self.session = requests.Session()
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """发送HTTP请求"""
        url = urljoin(self.base_url + '/', endpoint.lstrip('/'))
        
        # 设置默认超时
        kwargs.setdefault('timeout', self.timeout)
        
        last_exception = None
        
        for attempt in range(self.retry_attempts):
            try:
                response = self.session.request(method, url, **kwargs)
                
                # 检查HTTP状态码
                if response.status_code >= 400:
                    try:
                        error_data = response.json()
                    except ValueError:
                        error_data = {"detail": response.text}
                    
                    raise APIResponseError(
                        f"API请求失败",
                        status_code=response.status_code,
                        response_data=error_data
                    )
                
                # 解析响应
                if response.status_code == 204:  # No Content
                    return {}
                
                try:
                    return response.json()
                except ValueError:
                    return {"data": response.text}
                    
            except requests.exceptions.RequestException as e:
                last_exception = APIConnectionError(
                    f"连接失败 (尝试 {attempt + 1}/{self.retry_attempts})",
                    url=url
                )
                
                if attempt < self.retry_attempts - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                    continue
                break
        
        if last_exception:
            raise last_exception
    
    def _get(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """GET请求"""
        return self._make_request('GET', endpoint, params=params)
    
    def _post(self, endpoint: str, data: Optional[Dict] = None, json: Optional[Dict] = None) -> Dict[str, Any]:
        """POST请求"""
        return self._make_request('POST', endpoint, data=data, json=json)
    
    def _delete(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """DELETE请求"""
        return self._make_request('DELETE', endpoint, params=params)
    
    # 仓库管理API
    def create_repository(self, name: str, description: str = None) -> Repository:
        """创建仓库"""
        data = RepositoryRequest(name=name, description=description).model_dump(exclude_none=True)
        response = self._post('/repos', json=data)
        return Repository(**response)
    
    def list_repositories(self, skip: int = 0, limit: int = 100) -> List[Repository]:
        """列出仓库"""
        params = {'skip': skip, 'limit': limit}
        response = self._get('/repos', params=params)
        return [Repository(**repo) for repo in response]
    
    def delete_repository(self, repo_name: str) -> bool:
        """删除仓库"""
        self._delete(f'/repos/{repo_name}')
        return True
    
    def get_repository_paths(self, repo_name: str) -> List[str]:
        """获取仓库路径"""
        response = self._get(f'/repos/{repo_name}/paths')
        return response
    
    # 权限管理API
    def get_repository_permissions(self, repo_path: str, path: str = None) -> List[Permission]:
        """获取仓库权限"""
        params = {}
        if path:
            params['path'] = path
        
        response = self._get(f'/repos/{repo_path}/permissions', params=params)
        return [Permission(**perm) for perm in response]
    
    def add_repository_permission(self, repo_path: str, permission: PermissionRequest) -> Dict[str, Any]:
        """添加仓库权限"""
        data = permission.model_dump(exclude_none=True)
        return self._post(f'/repos/{repo_path}/permissions', json=data)
    
    def delete_repository_permission(
        self, 
        repo_path: str, 
        user_or_group: str,
        path: str = None,
        is_group: bool = False,
        remove_children: bool = False
    ) -> Dict[str, Any]:
        """删除仓库权限"""
        params = {
            'user_or_group': user_or_group,
            'is_group': is_group,
            'remove_children': remove_children
        }
        if path:
            params['path'] = path
        
        return self._delete(f'/repos/{repo_path}/permissions', params=params)
    
    def delete_user_permissions(self, username: str) -> DeleteUserPermissionsResponse:
        """删除用户所有权限"""
        response = self._delete(f'/users/{username}/permissions')
        return DeleteUserPermissionsResponse(**response)
    
    # 备份管理API
    def manual_backup_authz(self) -> Dict[str, Any]:
        """手动备份authz文件"""
        return self._post('/backup_authz')
    
    def get_backup_status(self) -> Dict[str, Any]:
        """获取备份状态"""
        return self._get('/backup_status')
    
    def manual_sync_authz(self) -> Dict[str, Any]:
        """手动同步authz到数据库"""
        return self._post('/sync_authz')
    
    # 权限聚合查询
    def get_all_permissions(
        self, 
        user_filter: str = None, 
        path_filter: str = None,
        show_expired: bool = False
    ) -> List[Permission]:
        """获取所有权限（跨仓库聚合查询）"""
        # 首先获取所有仓库
        repositories = self.list_repositories()
        all_permissions = []
        
        for repo in repositories:
            try:
                # 获取每个仓库的权限
                repo_permissions = self.get_repository_permissions(repo.name)
                
                # 客户端过滤
                for perm in repo_permissions:
                    # 用户过滤
                    if user_filter and user_filter.lower() not in perm.user_or_group.lower():
                        continue
                    
                    # 路径过滤
                    if path_filter and path_filter not in perm.path:
                        continue
                    
                    # 过期权限过滤
                    if not show_expired and perm.expiry_timestamp:
                        import time
                        if time.time() > perm.expiry_timestamp:
                            continue
                    
                    all_permissions.append(perm)
                    
            except APIResponseError:
                # 某个仓库权限查询失败时继续处理其他仓库
                continue
        
        return all_permissions 