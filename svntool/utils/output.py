"""
输出格式化模块
"""

import json
import yaml
from typing import List, Dict, Any, Optional
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


def format_output(data: Any, format_type: str = "table") -> str:
    """格式化输出数据"""
    if format_type.lower() == "json":
        return json.dumps(data, indent=2, ensure_ascii=False, default=str)
    elif format_type.lower() == "yaml":
        return yaml.dump(data, default_flow_style=False, allow_unicode=True)
    else:
        return str(data)


def display_table(data: List[Dict], headers: List[str], title: str = None):
    """显示表格"""
    if not data:
        console.print("[yellow]没有数据可显示[/yellow]")
        return
    
    table = Table(title=title, show_header=True, header_style="bold blue")
    
    # 添加列
    for header in headers:
        table.add_column(header)
    
    # 添加行
    for row_data in data:
        row = []
        for header in headers:
            value = row_data.get(header, "")
            # 格式化特殊值
            if value is None:
                value = ""
            elif isinstance(value, bool):
                value = "✓" if value else "✗"
            elif isinstance(value, (int, float)) and header.endswith("timestamp"):
                # 时间戳转换
                if value > 0:
                    value = datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M:%S")
                else:
                    value = ""
            
            row.append(str(value))
        
        table.add_row(*row)
    
    console.print(table)


def display_servers_table(servers: Dict[str, Dict[str, Any]]):
    """显示服务器列表表格"""
    if not servers:
        console.print("[yellow]没有配置的服务器[/yellow]")
        return
    
    table = Table(title="SVN服务器列表", show_header=True, header_style="bold blue")
    table.add_column("别名", style="cyan")
    table.add_column("URL", style="green")
    table.add_column("描述")
    table.add_column("默认", justify="center")
    
    for alias, config in servers.items():
        default_mark = "✓" if config.get('is_default', False) else ""
        description = config.get('description', '') or ''
        
        table.add_row(
            alias,
            config['url'],
            description,
            default_mark
        )
    
    console.print(table)


def display_repositories_table(repositories: List[Dict[str, Any]]):
    """显示仓库列表表格"""
    if not repositories:
        console.print("[yellow]没有找到仓库[/yellow]")
        return
    
    table = Table(title="SVN仓库列表", show_header=True, header_style="bold blue")
    table.add_column("仓库名", style="cyan")
    table.add_column("路径", style="green")
    table.add_column("描述")
    
    for repo in repositories:
        description = repo.get('description', '') or ''
        table.add_row(
            repo['name'],
            repo['path'],
            description
        )
    
    console.print(table)


def display_permissions_table(permissions: List[Dict[str, Any]]):
    """显示权限列表表格"""
    if not permissions:
        console.print("[yellow]没有找到权限[/yellow]")
        return
    
    table = Table(title="权限列表", show_header=True, header_style="bold blue")
    table.add_column("仓库", style="cyan")
    table.add_column("路径", style="green")
    table.add_column("用户/组", style="yellow")
    table.add_column("类型", justify="center")
    table.add_column("权限", justify="center")
    table.add_column("过期时间")
    
    for perm in permissions:
        user_type = "组" if perm.get('is_group', False) else "用户"
        permission_type = perm.get('permission_type', '')
        
        # 格式化过期时间
        expiry_time = ""
        if perm.get('expiry_timestamp'):
            try:
                expiry_time = datetime.fromtimestamp(perm['expiry_timestamp']).strftime("%Y-%m-%d %H:%M")
                # 检查是否已过期
                if datetime.now().timestamp() > perm['expiry_timestamp']:
                    expiry_time = f"[red]{expiry_time} (已过期)[/red]"
            except (ValueError, OSError):
                expiry_time = "无效时间"
        
        table.add_row(
            perm.get('repo_path', ''),
            perm.get('path', ''),
            perm.get('user_or_group', ''),
            user_type,
            permission_type,
            expiry_time
        )
    
    console.print(table)


def display_error(message: str, details: str = None):
    """显示错误消息"""
    error_text = Text()
    error_text.append("❌ 错误: ", style="bold red")
    error_text.append(message, style="red")
    
    if details:
        error_text.append(f"\n💡 详情: {details}", style="dim red")
    
    console.print(Panel(error_text, border_style="red", title="错误"))


def display_success(message: str, details: str = None):
    """显示成功消息"""
    success_text = Text()
    success_text.append("✅ 成功: ", style="bold green")
    success_text.append(message, style="green")
    
    if details:
        success_text.append(f"\n📝 详情: {details}", style="dim green")
    
    console.print(Panel(success_text, border_style="green", title="成功"))


def display_warning(message: str, details: str = None):
    """显示警告消息"""
    warning_text = Text()
    warning_text.append("⚠️  警告: ", style="bold yellow")
    warning_text.append(message, style="yellow")
    
    if details:
        warning_text.append(f"\n💡 详情: {details}", style="dim yellow")
    
    console.print(Panel(warning_text, border_style="yellow", title="警告"))


def display_info(message: str, details: str = None):
    """显示信息消息"""
    info_text = Text()
    info_text.append("ℹ️  信息: ", style="bold blue")
    info_text.append(message, style="blue")
    
    if details:
        info_text.append(f"\n📝 详情: {details}", style="dim blue")
    
    console.print(Panel(info_text, border_style="blue", title="信息"))


def confirm_operation(message: str, default: bool = False) -> bool:
    """确认操作"""
    default_prompt = "[Y/n]" if default else "[y/N]"
    response = console.input(f"[yellow]{message} {default_prompt}:[/yellow] ").strip().lower()
    
    if not response:
        return default
    
    return response in ('y', 'yes', 'true', '1')


def prompt_input(message: str, required: bool = True) -> Optional[str]:
    """提示输入"""
    while True:
        value = console.input(f"[cyan]{message}:[/cyan] ").strip()
        
        if value or not required:
            return value if value else None
        
        console.print("[red]此项为必填项，请输入值[/red]")


def show_progress_bar(description: str = "处理中..."):
    """显示进度条上下文管理器"""
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    )


def display_backup_status(status: Dict[str, Any]):
    """显示备份状态"""
    table = Table(title="备份状态", show_header=True, header_style="bold blue")
    table.add_column("项目", style="cyan")
    table.add_column("值", style="green")
    
    for key, value in status.items():
        # 格式化键名
        display_key = key.replace('_', ' ').title()
        
        # 格式化值
        if isinstance(value, bool):
            display_value = "✓" if value else "✗"
        elif isinstance(value, (int, float)) and 'time' in key.lower():
            try:
                display_value = datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M:%S")
            except (ValueError, OSError):
                display_value = str(value)
        else:
            display_value = str(value) if value is not None else ""
        
        table.add_row(display_key, display_value)
    
    console.print(table) 