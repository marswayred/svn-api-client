"""
备份管理命令
"""

import typer
from typing import Optional

from ..config.manager import ConfigManager
from ..client.api_client import SVNAPIClient
from ..utils.output import (
    display_backup_status, display_success, display_error,
    format_output, console
)
from ..utils.validation import safe_str_lower
from ..client.exceptions import SVNToolError

app = typer.Typer(help="备份管理")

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
    server: str = typer.Option(None, "--server", help="服务器地址或别名")
):
    """手动创建authz文件备份"""
    try:
        client = get_api_client(server)
        result = client.manual_backup_authz()
        
        display_success(
            "authz文件备份创建成功",
            result.get("message", "")
        )
        
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("创建备份失败", str(e))
        raise typer.Exit(1)


@app.command()
def status(
    server: str = typer.Option(None, "--server", help="服务器地址或别名"),
    output_format: str = typer.Option("table", "--format", help="输出格式")
):
    """获取备份状态信息"""
    try:
        client = get_api_client(server)
        status_data = client.get_backup_status()
        
        if safe_str_lower(output_format) == "table":
            display_backup_status(status_data)
        else:
            output = format_output(status_data, output_format)
            console.print(output)
            
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("获取备份状态失败", str(e))
        raise typer.Exit(1)


@app.command()
def sync(
    server: str = typer.Option(None, "--server", help="服务器地址或别名")
):
    """手动同步authz到数据库"""
    try:
        client = get_api_client(server)
        result = client.manual_sync_authz()
        
        display_success(
            "authz到数据库同步完成",
            result.get("message", "")
        )
        
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("同步失败", str(e))
        raise typer.Exit(1)
