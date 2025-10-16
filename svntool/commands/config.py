"""
配置管理命令
"""

import typer
from typing import Optional

from ..config.manager import ConfigManager
from ..utils.output import (
    display_servers_table, display_success, display_error, display_info,
    format_output, console
)
from ..utils.validation import safe_str_lower
from ..utils.interactive import interactive_add_server
from ..client.exceptions import SVNToolError

app = typer.Typer(help="配置管理")

# 全局配置管理器
config_manager = ConfigManager()


@app.command()
def add_server(
    alias: str = typer.Argument(None, help="服务器别名"),
    url: str = typer.Argument(None, help="服务器URL"),
    description: str = typer.Option(None, "--desc", help="服务器描述")
):
    """添加SVN服务器配置"""
    try:
        # 如果缺少参数，进入交互模式
        if not alias or not url:
            params = interactive_add_server()
            alias = params["alias"]
            url = params["url"]
            description = params.get("description")
        
        # 添加服务器
        config_manager.add_server(alias, url, description)
        
        display_success(
            f"服务器 '{alias}' 已添加",
            f"URL: {url}" + (f"\n描述: {description}" if description else "")
        )
        
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("添加服务器失败", str(e))
        raise typer.Exit(1)


@app.command()
def list_servers(
    output_format: str = typer.Option("table", "--format", help="输出格式 (table/json/yaml)")
):
    """列出所有配置的服务器"""
    try:
        servers = config_manager.list_servers()
        
        if safe_str_lower(output_format) == "table":
            display_servers_table(servers)
        else:
            output = format_output(servers, output_format)
            console.print(output)
            
    except Exception as e:
        display_error("获取服务器列表失败", str(e))
        raise typer.Exit(1)


@app.command()
def set_default(
    alias: str = typer.Argument(help="服务器别名")
):
    """设置默认服务器"""
    try:
        config_manager.set_default_server(alias)
        display_success(f"默认服务器已设置为 '{alias}'")
        
    except SVNToolError as e:
        display_error(str(e))
        raise typer.Exit(1)
    except Exception as e:
        display_error("设置默认服务器失败", str(e))
        raise typer.Exit(1)
