"""
SVN API客户端工具主程序
"""

import typer
import sys
from typing import Optional

from .commands import repo, perm, backup, config
from .utils.output import display_error, display_info, console
from .utils.interactive import interactive_repository_creation, interactive_add_server, interactive_permission_query, interactive_permission_grant, interactive_permission_revoke, interactive_permission_clear, interactive_repository_deletion
from .config.manager import ConfigManager
from .client.exceptions import SVNToolError

# 修改子命令应用，设置为无参数时显示帮助
repo.app.no_args_is_help = True
perm.app.no_args_is_help = True  
backup.app.no_args_is_help = True
config.app.no_args_is_help = True

app = typer.Typer(
    help="SVN API客户端工具 - 管理SVN仓库和权限",
    context_settings={"help_option_names": ["-h", "--help"]},
    no_args_is_help=False  # 重要：无参数时不显示帮助，而是进入交互模式
)

# 添加子命令组
app.add_typer(repo.app, name="repo", help="仓库管理")
app.add_typer(perm.app, name="perm", help="权限管理")
app.add_typer(backup.app, name="backup", help="备份管理")
app.add_typer(config.app, name="config", help="配置管理")

# 全局配置管理器
config_manager = ConfigManager()

# 子命令名称列表
SUBCOMMANDS = {"repo", "perm", "backup", "config"}


def main_entry():
    """主入口点 - 处理参数解析逻辑"""
    import sys
    
    # 检查命令行参数
    args = sys.argv[1:] if len(sys.argv) > 1 else []
    
    # 如果没有参数，进入交互模式
    if not args:
        return run_interactive_mode(None)
    
    # 如果第一个参数是-h或--help，显示帮助
    if args[0] in ['-h', '--help']:
        app(args)
        return
    
    # 如果第一个参数是子命令，交给typer处理
    if args[0] in SUBCOMMANDS:
        app(args)
        return
    
    # 否则，第一个参数可能是服务器名，进入交互模式
    server_name = args[0]
    
    # 检查是否有其他参数，如果有则可能是错误命令
    if len(args) > 1:
        console.print(f"[red]错误: 未知命令或参数组合 '{' '.join(args)}'[/red]")
        console.print("使用 'svntool -h' 查看帮助信息")
        sys.exit(1)
    
    # 进入指定服务器的交互模式
    return run_interactive_mode(server_name)


def run_interactive_mode(server_name: Optional[str]):
    """运行交互模式"""
    try:
        # 确定服务器
        target_server = resolve_server_for_interactive(server_name)
        
        # 进入交互模式
        start_interactive_mode(target_server)
        
    except SVNToolError as e:
        display_error(str(e))
        sys.exit(1)
    except KeyboardInterrupt:
        console.print("\n[yellow]已取消[/yellow]")
        sys.exit(1)


@app.callback()
def app_callback(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, "--verbose", "-v", help="详细输出")
):
    """SVN API客户端工具 - 管理SVN仓库和权限"""
    
    # 设置全局上下文
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    ctx.obj['server'] = None


def resolve_server_for_interactive(server_input: Optional[str]) -> Optional[str]:
    """解析用于交互模式的服务器"""
    try:
        servers = config_manager.list_servers()
        
        # 如果没有配置任何服务器
        if not servers:
            console.print("[yellow]没有配置服务器，请先添加服务器配置[/yellow]")
            add_first_server()
            servers = config_manager.list_servers()
            if not servers:
                raise SVNToolError("无法添加服务器配置")
        
        # 如果指定了服务器
        if server_input:
            # 检查是否是已配置的别名
            if server_input in servers:
                return server_input
            
            # 检查是否是有效的URL格式
            from .utils.validation import validate_url
            if validate_url(server_input):
                return server_input
            
            # 无效的服务器标识
            raise SVNToolError(f"未找到服务器 '{server_input}'，使用 'svntool config list-servers' 查看可用服务器")
        
        # 没有指定服务器时
        if len(servers) == 1:
            # 只有一个服务器，使用它
            return list(servers.keys())[0]
        
        # 多个服务器，检查是否有默认服务器
        default_server = None
        for alias, config in servers.items():
            if config.get('is_default', False):
                default_server = alias
                break
        
        if default_server:
            return default_server
        
        # 没有默认服务器，需要用户选择
        raise SVNToolError("存在多个服务器配置但未设置默认服务器，请指定服务器别名或设置默认服务器")
        
    except Exception as e:
        if isinstance(e, SVNToolError):
            raise
        raise SVNToolError(f"解析服务器配置失败: {str(e)}")


def add_first_server():
    """添加第一个服务器配置"""
    console.print("\n[blue]检测到首次使用，请配置SVN服务器：[/blue]")
    try:
        params = interactive_add_server()
        config_manager.add_server(
            params["alias"], 
            params["url"], 
            params.get("description")
        )
        console.print(f"[green]✅ 服务器 '{params['alias']}' 配置成功[/green]")
    except Exception as e:
        console.print(f"[red]配置失败: {str(e)}[/red]")


def start_interactive_mode(server: Optional[str]):
    """启动交互模式"""
    if server:
        try:
            server_url = config_manager.resolve_server_url(server)
            console.print(f"\n[bold blue]🌐 SVN API客户端工具 - 交互模式[/bold blue]")
            console.print(f"[dim]连接服务器: {server} ({server_url})[/dim]")
        except Exception as e:
            console.print(f"\n[bold blue]🌐 SVN API客户端工具 - 交互模式[/bold blue]")
            console.print(f"[red]⚠️  服务器连接可能有问题: {str(e)}[/red]")
    else:
        console.print(f"\n[bold blue]🌐 SVN API客户端工具 - 交互模式[/bold blue]")
    
    interactive(server)


def interactive(target_server: Optional[str] = None):
    """交互模式主函数"""
    console.print("请选择要执行的操作：\n")
    
    options = {
        "1": ("创建仓库", "repo_create"),
        "2": ("列出仓库", "repo_list"),
        "3": ("删除仓库", "repo_delete"),
        "4": ("授权权限", "perm_grant"),
        "5": ("撤销权限", "perm_revoke"),
        "6": ("查询权限", "perm_query"),
        "7": ("清除用户权限", "perm_clear"),
        "8": ("添加服务器", "config_add"),
        "9": ("查看服务器配置", "config_list"),
        "0": ("退出", "exit")
    }
    
    for key, (desc, _) in options.items():
        console.print(f"  {key}. {desc}")
    
    try:
        while True:
            choice = console.input("\n[cyan]请选择操作 (0-9):[/cyan] ").strip()
            
            if choice == "0":
                console.print("[yellow]再见！[/yellow]")
                break
            elif choice in options:
                _, command = options[choice]
                execute_interactive_command(command, target_server)
                console.print()  # 空行分隔
            else:
                console.print("[red]无效选择，请输入 0-9 之间的数字[/red]")
                
    except KeyboardInterrupt:
        console.print("\n[yellow]操作已取消，再见！[/yellow]")
    except Exception as e:
        display_error("交互模式发生错误", str(e))


def execute_interactive_command(command: str, server: Optional[str] = None):
    """执行交互式命令"""
    try:
        if command == "repo_create":
            params = interactive_repository_creation()
            # 调用实际的创建仓库命令
            from .commands.repo import create
            create(name=params["name"], description=params.get("description"), server=server)
            
        elif command == "repo_list":
            from .commands.repo import list_repos
            list_repos(server=server)
            
        elif command == "repo_delete":
            params = interactive_repository_deletion()
            from .commands.repo import delete
            delete(name=params["name"], confirm=params["confirm"], server=server)
            
        elif command == "perm_query":
            params = interactive_permission_query()
            from .commands.perm import query
            query(server=server, **params)
            
        elif command == "perm_grant":
            params = interactive_permission_grant()
            from .commands.perm import grant
            grant(server=server, **params)
            
        elif command == "perm_revoke":
            params = interactive_permission_revoke()
            from .commands.perm import revoke
            revoke(server=server, **params)
            
        elif command == "perm_clear":
            params = interactive_permission_clear()
            from .commands.perm import clear_user
            clear_user(username=params["username"], confirm=params["confirm"], server=server)
            
        elif command == "config_add":
            params = interactive_add_server()
            from .commands.config import add_server
            add_server(alias=params["alias"], url=params["url"], description=params.get("description"))
            
        elif command == "config_list":
            from .commands.config import list_servers
            list_servers()
            
        else:
            display_info(f"命令 '{command}' 尚未实现交互模式")
            
    except SVNToolError as e:
        display_error(str(e))
    except Exception as e:
        display_error("执行命令失败", str(e))


def check_first_run():
    """检查是否为首次运行"""
    try:
        servers = config_manager.list_servers()
        if not servers:
            console.print("\n[yellow]检测到首次运行，建议先配置SVN服务器：[/yellow]")
            console.print("  svntool config add-server <别名> <URL>")
            console.print("  例如: svntool config add-server yellow http://svn01:8080")
            console.print("  或者运行: svntool interactive\n")
            return False
    except Exception:
        # 配置文件不存在或损坏
        console.print("\n[yellow]配置文件不存在，将创建默认配置[/yellow]")
        return False
    
    return True


if __name__ == "__main__":
    try:
        # 检查首次运行
        if len(sys.argv) == 1:  # 没有参数时检查配置
            check_first_run()
        
        app()
    except KeyboardInterrupt:
        console.print("\n[yellow]操作已取消[/yellow]")
        sys.exit(1)
    except Exception as e:
        display_error("程序执行失败", str(e))
        sys.exit(1)
