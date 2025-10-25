"""System-wide configuration management for ObsidianOS."""

import os
from dataclasses import dataclass
from typing import Dict, Any, Optional
import json


@dataclass
class SecurityConfig:
    """Security-related configuration settings."""
    frame_size: int = 64
    mac_size: int = 32
    key_rotation_interval: int = 3600  # seconds
    consensus_threshold: float = 0.67  # 2/3 consensus
    taint_threshold: float = 0.8


@dataclass
class SystemConfig:
    """Main system configuration container."""
    
    def __init__(self):
        self.security = SecurityConfig()
        self.debug_mode = os.getenv("OBSIDIAN_DEBUG", "false").lower() == "true"
        self.log_level = os.getenv("OBSIDIAN_LOG_LEVEL", "INFO")
    
    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> 'SystemConfig':
        """Create configuration from dictionary."""
        config = cls()
        
        if 'security' in config_dict:
            sec_dict = config_dict['security']
            config.security = SecurityConfig(**sec_dict)
        
        config.debug_mode = config_dict.get('debug_mode', config.debug_mode)
        config.log_level = config_dict.get('log_level', config.log_level)
        
        return config
    
    @classmethod
    def from_file(cls, config_path: str) -> 'SystemConfig':
        """Load configuration from JSON file."""
        with open(config_path, 'r') as f:
            config_dict = json.load(f)
        return cls.from_dict(config_dict)


# Global configuration instance
_global_config: Optional[SystemConfig] = None


def get_config() -> SystemConfig:
    """Get the global system configuration."""
    global _global_config
    if _global_config is None:
        _global_config = SystemConfig()
    return _global_config


def set_config(config: SystemConfig) -> None:
    """Set the global system configuration."""
    global _global_config
    _global_config = config