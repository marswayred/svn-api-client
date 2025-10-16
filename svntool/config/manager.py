"""
配置管理模块
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Optional, Any
from urllib.parse import urlparse

from ..models.types import AppConfig, ServerConfig, ClientConfig
from ..client.exceptions import ConfigurationError, ServerNotFoundError, NoDefaultServerError


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_dir: str = "/etc/svn-api-client"):
        self.config_dir = Path(config_dir)
        self.config_file = self.config_dir / "config.yaml"
        self._config: Optional[AppConfig] = None
        self._ensure_config_dir()
    
    def _ensure_config_dir(self):
        """确保配置目录存在"""
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
        except PermissionError:
            # 如果无法创建系统目录，使用用户目录
            self.config_dir = Path.home() / ".svn-api-client"
            self.config_file = self.config_dir / "config.yaml"
            self.config_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_config(self) -> AppConfig:
        """加载配置文件"""
        if self._config is not None:
            return self._config
            
        if not self.config_file.exists():
            # 创建默认配置
            self._config = AppConfig()
            self._save_config()
            return self._config
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f) or {}
            
            # 转换旧格式配置
            if 'servers' in data and 'aliases' in data['servers']:
                # 旧格式兼容
                servers = {}
                aliases = data['servers'].get('aliases', {})
                for alias, config in aliases.items():
                    if isinstance(config, dict):
                        servers[alias] = ServerConfig(**config)
                    else:
                        # 兼容字符串格式
                        servers[alias] = ServerConfig(url=config)
                
                self._config = AppConfig(
                    servers=servers,
                    default=data['servers'].get('default'),
                    client=ClientConfig(**(data.get('client', {})))
                )
            else:
                # 新格式
                self._config = AppConfig(**data)
                
        except Exception as e:
            raise ConfigurationError(f"配置文件格式错误: {str(e)}")
        
        return self._config
    
    def _save_config(self):
        """保存配置文件"""
        if self._config is None:
            return
        
        config_data = {
            'servers': {
                'default': self._config.default,
                'aliases': {alias: config.model_dump() for alias, config in self._config.servers.items()}
            },
            'client': self._config.client.model_dump()
        }
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
        except Exception as e:
            raise ConfigurationError(f"保存配置文件失败: {str(e)}")
    
    def add_server(self, alias: str, url: str, description: str = None) -> bool:
        """添加服务器配置"""
        # 验证URL格式
        try:
            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                raise ConfigurationError(f"无效的URL格式: {url}")
        except Exception:
            raise ConfigurationError(f"无效的URL格式: {url}")
        
        config = self._load_config()
        config.servers[alias] = ServerConfig(url=url, description=description)
        
        # 如果这是第一个服务器，设为默认
        if not config.default:
            config.default = alias
        
        self._save_config()
        return True
    
    def remove_server(self, alias: str) -> bool:
        """删除服务器配置"""
        config = self._load_config()
        
        if alias not in config.servers:
            raise ServerNotFoundError(alias)
        
        del config.servers[alias]
        
        # 如果删除的是默认服务器，清除默认设置
        if config.default == alias:
            config.default = None
            if config.servers:
                # 设置第一个服务器为默认
                config.default = next(iter(config.servers.keys()))
        
        self._save_config()
        return True
    
    def list_servers(self) -> Dict[str, Dict[str, Any]]:
        """列出所有服务器配置"""
        config = self._load_config()
        result = {}
        
        for alias, server_config in config.servers.items():
            result[alias] = {
                'url': server_config.url,
                'description': server_config.description,
                'is_default': alias == config.default
            }
        
        return result
    
    def set_default_server(self, alias: str) -> bool:
        """设置默认服务器"""
        config = self._load_config()
        
        if alias not in config.servers:
            raise ServerNotFoundError(alias)
        
        config.default = alias
        self._save_config()
        return True
    
    def get_server_config(self, alias: str) -> ServerConfig:
        """获取服务器配置"""
        config = self._load_config()
        
        if alias not in config.servers:
            raise ServerNotFoundError(alias)
        
        return config.servers[alias]
    
    def resolve_server_url(self, server_input: Optional[str] = None) -> str:
        """解析服务器URL"""
        config = self._load_config()
        
        if server_input is None:
            # 使用默认服务器
            if not config.default:
                raise NoDefaultServerError()
            server_input = config.default
        
        # 检查是否是别名
        if server_input in config.servers:
            return config.servers[server_input].url
        
        # 检查是否是直接URL
        try:
            parsed = urlparse(server_input)
            if parsed.scheme and parsed.netloc:
                return server_input
        except Exception:
            pass
        
        # 无法解析
        raise ConfigurationError(f"无法解析服务器: {server_input}")
    
    def get_client_config(self) -> ClientConfig:
        """获取客户端配置"""
        config = self._load_config()
        return config.client
    
    def update_client_config(self, **kwargs) -> bool:
        """更新客户端配置"""
        config = self._load_config()
        
        for key, value in kwargs.items():
            if hasattr(config.client, key):
                setattr(config.client, key, value)
        
        self._save_config()
        return True 