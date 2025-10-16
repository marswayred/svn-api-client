"""
权限管理命令
"""

import typer
from typing import Optional
from datetime import datetime

from ..config.manager import ConfigManager
from ..client.api_client import SVNAPIClient
from ..models.types import PermissionRequest
from ..utils.output import (
    display_permissions_table, display_success, display_error, display_info,
    format_output, console, confirm_operation
)
from ..utils.validation import validate_and_convert_expiry_date, safe_str_lower
from ..utils.interactive import confirm_dangerous_operation
from ..client.exceptions import SVNToolError

app = typer.Typer(help="权限管理")

config_manager = ConfigManager()


def get_api_client(server: Optional[str] = None) -> SVNAPIClient:
    """获取API客户端"""
    try:
        url = config_manager.resolve_server_url(server)
        client_config = config_manager.get_client_config()
        return SVNAPIClient(
            base_url=url,
            timeout=client_config.timeout,
            retry_attempts=client_config.retry_attempts
        )
    except Exception as e:
        raise SVNToolError(f"连接服务器失败: {str(e)}")


@app.command()
def grant(
    user: str = typer.Argument(help="用户名"),
    repo: str = typer.Argument(help="仓库名称"),
    path: str = typer.Option("/", "--path", help="仓库内路径"),
    permission: str = typer.Option("r", "--perm", help="权限类型 (r/rw)"),
    expiry_date: str = typer.Option(None, "--expires", help="过期日期 (YYYY-MM-DD)"),
    is_group: bool = typer.Option(False, "--group", help="是否为组权限"),
    server: str = typer.Option(None, "--server", help="服务器地址或别名")
):
    """授权用户/组对仓库的访问权限"""
    try:
        # 处理过期时间
        expiry_timestamp = None
        if expiry_date:
            expiry_timestamp = validate_and_convert_expiry_date(expiry_date)
        
        # 创建权限请求
        perm_request = PermissionRequest(
            path=path,
            user_or_group=user,
            is_group=is_group,
            permission_type=permission,
            expiry_timestamp=expiry_timestamp,
            expiry_date=expiry_date
        )
        
        # 获取API客户端
        client = get_api_client(server)
        
        # 添加权限
        result = client.add_repository_permission(repo, perm_request)
        
        user_type = "组" if is_group else "用户"
        expiry_info = f"\n过期时间: {expiry_date}" if expiry_date else ""
        
        display_success(
            f"{user_type} '{user}' 权限授予成功",
            f"仓库: {repo}\n路径: {path}\n权限: {permission}{expiry_info}"
        )
        
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("授权失败", str(e))
        raise typer.Exit(1)


@app.command()
def revoke(
    user: str = typer.Argument(help="用户名或组名"),
    repo: str = typer.Argument(help="仓库名称"),
    path: str = typer.Option(None, "--path", help="仓库内路径"),
    is_group: bool = typer.Option(False, "--group", help="是否为组权限"),
    remove_children: bool = typer.Option(False, "--recursive", help="同时删除子目录权限"),
    server: str = typer.Option(None, "--server", help="服务器地址或别名")
):
    """撤销用户/组对仓库的访问权限"""
    try:
        # 获取API客户端
        client = get_api_client(server)
        
        # 删除权限
        result = client.delete_repository_permission(
            repo_path=repo,
            user_or_group=user,
            path=path,
            is_group=is_group,
            remove_children=remove_children
        )
        
        user_type = "组" if is_group else "用户"
        path_info = f"\n路径: {path}" if path else ""
        
        display_success(
            f"{user_type} '{user}' 权限撤销成功",
            f"仓库: {repo}{path_info}"
        )
        
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("撤销权限失败", str(e))
        raise typer.Exit(1)


@app.command()
def query(
    repo: str = typer.Option(None, "--repo", help="按仓库过滤"),
    user: str = typer.Option(None, "--user", help="按用户过滤"),
    path: str = typer.Option(None, "--path", help="按路径过滤"),
    show_expired: bool = typer.Option(False, "--show-expired", help="显示已过期权限"),
    output_format: str = typer.Option("table", "--format", help="输出格式"),
    server: str = typer.Option(None, "--server", help="服务器地址或别名")
):
    """查询权限信息"""
    try:
        client = get_api_client(server)
        
        if repo:
            # 查询指定仓库的权限
            permissions = client.get_repository_permissions(repo, path)
            
            # 用户过滤
            if user:
                permissions = [p for p in permissions if safe_str_lower(user) in p.user_or_group.lower()]
        else:
            # 跨仓库聚合查询
            permissions = client.get_all_permissions(
                user_filter=user,
                path_filter=path,
                show_expired=show_expired
            )
        
        if safe_str_lower(output_format) == "table":
            perm_data = [perm.model_dump() for perm in permissions]
            display_permissions_table(perm_data)
        else:
            perm_data = [perm.model_dump() for perm in permissions]
            output = format_output(perm_data, output_format)
            console.print(output)
            
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("查询权限失败", str(e))
        raise typer.Exit(1)


@app.command()
def clear_user(
    username: str = typer.Argument(help="用户名"),
    confirm: bool = typer.Option(False, "--confirm", help="跳过确认步骤"),
    server: str = typer.Option(None, "--server", help="服务器地址或别名")
):
    """清除用户的所有权限"""
    try:
        # 确认操作
        if not confirm:
            if not confirm_dangerous_operation("清除用户所有权限", username):
                display_info("操作已取消")
                return
        
        # 获取API客户端
        client = get_api_client(server)
        
        # 删除用户权限
        result = client.delete_user_permissions(username)
        
        display_success(
            f"用户 '{username}' 的所有权限已清除",
            f"删除的权限数量: authz文件 {result.authz_removed_count}, 数据库 {result.db_removed_count}\n"
            f"涉及路径: {', '.join(result.removed_paths) if result.removed_paths else '无'}"
        )
        
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("清除用户权限失败", str(e))
        raise typer.Exit(1)
