"""
Configuration
"""
import json
import os
from pathlib import Path

from .models import SystemConfig


class Config:
    """全局配置"""
    
    _instance: SystemConfig = None
    
    @classmethod
    def get(cls) -> SystemConfig:
        """获取配置（单例）"""
        if cls._instance is None:
            cls._instance = cls._load()
            # 确保目录存在
            cls._instance.adapters_dir.mkdir(parents=True, exist_ok=True)
            cls._instance.data_dir.mkdir(parents=True, exist_ok=True)
            cls._instance.logs_dir.mkdir(parents=True, exist_ok=True)
        return cls._instance
    
    @classmethod
    def _load(cls) -> SystemConfig:
        """加载配置"""
        config_file = Path("config.json")
        
        # 默认配置
        default_config = SystemConfig(
            api_port=int(os.getenv("CRAWFISH_PORT", 18765)),
            adapters_dir=Path(os.getenv("CRAWFISH_ADAPTERS_DIR", "./adapters")),
            data_dir=Path(os.getenv("CRAWFISH_DATA_DIR", "./data")),
            logs_dir=Path(os.getenv("CRAWFISH_LOGS_DIR", "./logs")),
            chrome_debugging_port=int(os.getenv("CRAWFISH_CHROME_PORT", 9222)),
        )
        
        # 从文件加载
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # 合并配置
                if "adapters_dir" in data:
                    data["adapters_dir"] = Path(data["adapters_dir"])
                if "data_dir" in data:
                    data["data_dir"] = Path(data["data_dir"])
                if "logs_dir" in data:
                    data["logs_dir"] = Path(data["logs_dir"])
                
                return SystemConfig(**{**default_config.model_dump(), **data})
            except Exception as e:
                print(f"Failed to load config: {e}")
        
        return default_config
    
    @classmethod
    def save(cls, config: SystemConfig):
        """保存配置"""
        data = config.model_dump(mode='json')
        # 转换 Path 为字符串
        data['adapters_dir'] = str(data['adapters_dir'])
        data['data_dir'] = str(data['data_dir'])
        data['logs_dir'] = str(data['logs_dir'])
        
        with open("config.json", 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        cls._instance = config


# 便捷函数
def get_config() -> SystemConfig:
    return Config.get()
