"""
仓库管理命令
"""

import typer
from typing import Optional

from ..config.manager import ConfigManager
from ..client.api_client import SVNAPIClient
from ..utils.output import (
    display_repositories_table, display_success, display_error, display_info,
    format_output, console, confirm_operation
)
from ..utils.interactive import interactive_repository_creation, confirm_dangerous_operation
from ..utils.validation import safe_str_lower
from ..client.exceptions import SVNToolError

app = typer.Typer(help="仓库管理")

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
def create(
    name: str = typer.Argument(None, help="仓库名称"),
    description: str = typer.Option(None, "--desc", help="仓库描述"),
    server: str = typer.Option(None, "--server", help="服务器地址或别名")
):
    """创建SVN仓库"""
    try:
        # 如果缺少参数，进入交互模式
        if not name:
            params = interactive_repository_creation()
            name = params["name"]
            description = params.get("description")
        
        # 获取API客户端
        client = get_api_client(server)
        
        # 创建仓库
        repo = client.create_repository(name, description)
        
        display_success(
            f"仓库 '{repo.name}' 创建成功",
            f"路径: {repo.path}" + (f"\n描述: {repo.description}" if repo.description else "")
        )
        
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("创建仓库失败", str(e))
        raise typer.Exit(1)


@app.command("list")
def list_repos(
    server: str = typer.Option(None, "--server", help="服务器地址或别名"),
    output_format: str = typer.Option("table", "--format", help="输出格式 (table/json/yaml)")
):
    """列出所有仓库"""
    try:
        client = get_api_client(server)
        repositories = client.list_repositories()
        
        if safe_str_lower(output_format) == "table":
            repo_data = [repo.model_dump() for repo in repositories]
            display_repositories_table(repo_data)
        else:
            repo_data = [repo.model_dump() for repo in repositories]
            output = format_output(repo_data, output_format)
            console.print(output)
            
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("获取仓库列表失败", str(e))
        raise typer.Exit(1)


@app.command()
def delete(
    name: str = typer.Argument(help="仓库名称"),
    confirm: bool = typer.Option(False, "--confirm", help="跳过确认步骤"),
    server: str = typer.Option(None, "--server", help="服务器地址或别名")
):
    """删除SVN仓库"""
    try:
        # 确认删除操作
        if not confirm:
            if not confirm_dangerous_operation("删除仓库", name):
                display_info("操作已取消")
                return
            
            # 再次确认
            if not confirm_operation(f"请再次确认删除仓库 '{name}'？", default=False):
                display_info("操作已取消")
                return
        
        # 获取API客户端
        client = get_api_client(server)
        
        # 删除仓库
        client.delete_repository(name)
        
        display_success(f"仓库 '{name}' 已删除")
        
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("删除仓库失败", str(e))
        raise typer.Exit(1)


@app.command()
def paths(
    name: str = typer.Argument(help="仓库名称"),
    server: str = typer.Option(None, "--server", help="服务器地址或别名"),
    output_format: str = typer.Option("table", "--format", help="输出格式")
):
    """列出仓库路径"""
    try:
        client = get_api_client(server)
        paths = client.get_repository_paths(name)
        
        if safe_str_lower(output_format) == "table":
            if paths:
                console.print(f"\n[bold blue]仓库 '{name}' 的路径:[/bold blue]")
                for path in paths:
                    console.print(f"  {path}")
            else:
                console.print(f"[yellow]仓库 '{name}' 没有配置路径[/yellow]")
        else:
            output = format_output(paths, output_format)
            console.print(output)
            
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("获取仓库路径失败", str(e))
        raise typer.Exit(1)
