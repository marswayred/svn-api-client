"""
交互式功能模块
"""

import typer
from typing import Dict, Any, Optional, List

from .output import (
    prompt_input, confirm_operation, display_info, display_warning,
    console
)
from .validation import (
    validate_alias, validate_url,
    sanitize_repository_name, sanitize_username, sanitize_path,
    sanitize_permission_type, validate_and_convert_expiry_date
)
from ..client.exceptions import ValidationError


def interactive_repository_creation() -> Dict[str, Any]:
    """交互式仓库创建"""
    console.print("\n[bold blue]创建SVN仓库向导[/bold blue]")
    console.print("请提供以下信息：\n")
    
    # 仓库名称
    while True:
        name = prompt_input("仓库名称")
        try:
            name = sanitize_repository_name(name)
            break
        except ValidationError as e:
            console.print(f"[red]{str(e)}[/red]")
    
    # 仓库描述（可选）
    description = prompt_input("仓库描述（可选）", required=False)
    
    params = {"name": name}
    if description:
        params["description"] = description
    
    return params


def interactive_add_server() -> Dict[str, Any]:
    """交互式添加服务器"""
    console.print("\n[bold blue]添加SVN服务器向导[/bold blue]")
    console.print("请提供以下信息：\n")
    
    # 服务器别名
    while True:
        alias = prompt_input("服务器别名")
        if validate_alias(alias):
            break
        console.print("[red]别名只能包含字母、数字、下划线和连字符，长度1-32字符[/red]")
    
    # 服务器URL
    while True:
        url = prompt_input("服务器URL (例: http://svn01:8080)")
        if validate_url(url):
            break
        console.print("[red]请输入有效的URL（包含协议和主机名）[/red]")
    
    # 服务器描述（可选）
    description = prompt_input("服务器描述（可选）", required=False)
    
    params = {"alias": alias, "url": url}
    if description:
        params["description"] = description
    
    return params


def confirm_dangerous_operation(operation: str, target: str) -> bool:
    """确认危险操作"""
    display_warning(
        f"您即将执行危险操作: {operation}",
        f"目标: {target}\n这个操作不能撤销，请谨慎操作。"
    )
    
    return confirm_operation("确认要继续吗？", default=False)


def interactive_permission_query() -> Dict[str, Any]:
    """交互式权限查询"""
    console.print("\n[bold blue]权限查询向导[/bold blue]")
    console.print("请设置查询条件（可选项可直接回车跳过）：\n")
    
    # 仓库过滤
    repo = prompt_input("仓库名称（留空查询所有仓库）", required=False)
    
    # 用户过滤
    user = prompt_input("用户名过滤（留空显示所有用户）", required=False)
    
    # 路径过滤
    path = prompt_input("路径过滤（留空显示所有路径）", required=False)
    
    # 是否显示过期权限
    show_expired_input = prompt_input("是否显示已过期权限？(y/N)", required=False)
    show_expired = (show_expired_input or '').lower() in ['y', 'yes', '是']
    
    # 输出格式
    format_options = ["table", "json", "yaml"]
    console.print("选择输出格式：")
    for i, fmt in enumerate(format_options, 1):
        console.print(f"  {i}. {fmt}")
    
    while True:
        choice = prompt_input("输出格式 (1-3，默认table)", required=False) or "1"
        try:
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(format_options):
                output_format = format_options[choice_idx]
                break
        except ValueError:
            pass
        console.print("[red]请输入有效的数字 (1-3)[/red]")
    
    params = {"output_format": output_format, "show_expired": show_expired}
    if repo:
        params["repo"] = repo
    if user:
        params["user"] = user  
    if path:
        params["path"] = path
    
    return params


def interactive_permission_grant() -> Dict[str, Any]:
    """交互式权限授予"""
    console.print("\n[bold blue]权限授予向导[/bold blue]")
    console.print("请提供以下信息：\n")
    
    # 用户名
    while True:
        user = prompt_input("用户名或组名")
        try:
            user = sanitize_username(user)
            break
        except ValidationError as e:
            console.print(f"[red]{str(e)}[/red]")
    
    # 仓库名称
    repo = prompt_input("仓库名称")
    
    # 路径
    while True:
        path = prompt_input("路径（默认为根路径 /）", required=False) or "/"
        try:
            path = sanitize_path(path)
            break
        except ValidationError as e:
            console.print(f"[red]{str(e)}[/red]")
    
    # 权限类型
    perm_options = ["r", "rw"]
    console.print("选择权限类型：")
    for i, perm in enumerate(perm_options, 1):
        desc = "只读" if perm == "r" else "读写"
        console.print(f"  {i}. {perm} ({desc})")
    
    while True:
        choice = prompt_input("权限类型 (1-2，默认只读)", required=False) or "1"
        try:
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(perm_options):
                permission = perm_options[choice_idx]
                break
        except ValueError:
            pass
        console.print("[red]请输入有效的数字 (1-2)[/red]")
    
    # 是否为组权限
    is_group_input = prompt_input("是否为组权限？(y/N)", required=False)
    is_group = (is_group_input or '').lower() in ['y', 'yes', '是']
    
    # 过期日期
    expiry_date = None
    while True:
        expiry_input = prompt_input("过期日期（YYYY-MM-DD格式，留空为永久）", required=False)
        if not expiry_input:
            break
        try:
            validate_and_convert_expiry_date(expiry_input)
            expiry_date = expiry_input
            break
        except ValidationError as e:
            console.print(f"[red]{str(e)}[/red]")
    
    params = {
        "user": user,
        "repo": repo,
        "path": path,
        "permission": permission,
        "is_group": is_group
    }
    if expiry_date:
        params["expiry_date"] = expiry_date
    
    return params


def interactive_permission_revoke() -> Dict[str, Any]:
    """交互式权限撤销"""
    console.print("\n[bold blue]权限撤销向导[/bold blue]")
    console.print("请提供以下信息：\n")
    
    # 用户名
    while True:
        user = prompt_input("用户名或组名")
        try:
            user = sanitize_username(user)
            break
        except ValidationError as e:
            console.print(f"[red]{str(e)}[/red]")
    
    # 仓库名称
    repo = prompt_input("仓库名称")
    
    # 路径（可选）
    path = None
    path_input = prompt_input("特定路径（留空撤销仓库所有权限）", required=False)
    if path_input:
        try:
            path = sanitize_path(path_input)
        except ValidationError as e:
            console.print(f"[red]{str(e)}[/red]")
            path = None
    
    # 是否为组权限
    is_group_input = prompt_input("是否为组权限？(y/N)", required=False)
    is_group = (is_group_input or '').lower() in ['y', 'yes', '是']
    
    # 是否递归删除
    recursive_input = prompt_input("是否同时删除子目录权限？(y/N)", required=False)
    remove_children = (recursive_input or '').lower() in ['y', 'yes', '是']
    
    params = {
        "user": user,
        "repo": repo,
        "is_group": is_group,
        "remove_children": remove_children
    }
    if path:
        params["path"] = path
    
    return params


def interactive_permission_clear() -> Dict[str, Any]:
    """交互式用户权限清除"""
    console.print("\n[bold blue]清除用户权限向导[/bold blue]")
    console.print("[red]⚠️  警告：此操作将清除用户的所有权限！[/red]\n")
    
    # 用户名
    while True:
        username = prompt_input("要清除权限的用户名")
        try:
            username = sanitize_username(username)
            break
        except ValidationError as e:
            console.print(f"[red]{str(e)}[/red]")
    
    # 确认操作
    if not confirm_dangerous_operation("清除用户所有权限", username):
        raise ValidationError("操作已取消")
    
    return {"username": username, "confirm": True}


def interactive_repository_deletion() -> Dict[str, Any]:
    """交互式仓库删除"""
    console.print("\n[bold blue]删除仓库向导[/bold blue]")
    console.print("[red]⚠️  警告：此操作将永久删除仓库及其所有数据！[/red]\n")
    
    # 仓库名称
    name = prompt_input("要删除的仓库名称")
    
    # 确认操作
    if not confirm_dangerous_operation("删除仓库", name):
        raise ValidationError("操作已取消")
    
    return {"name": name, "confirm": True}
