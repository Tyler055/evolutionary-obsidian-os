"""Component-specific logging infrastructure for ObsidianOS."""

import logging
import sys
from typing import Dict
from obsidian_os.core.config import get_config


# Component logger registry
_component_loggers: Dict[str, logging.Logger] = {}


def get_component_logger(component_name: str) -> logging.Logger:
    """Get or create a logger for a specific component."""
    if component_name not in _component_loggers:
        logger = logging.getLogger(f"obsidian_os.{component_name}")
        
        # Configure logger if not already configured
        if not logger.handlers:
            config = get_config()
            
            # Create handler
            handler = logging.StreamHandler(sys.stdout)
            
            # Create formatter
            formatter = logging.Formatter(
                fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            handler.setFormatter(formatter)
            
            # Set level
            level = getattr(logging, config.log_level.upper(), logging.INFO)
            logger.setLevel(level)
            handler.setLevel(level)
            
            logger.addHandler(handler)
            logger.propagate = False
        
        _component_loggers[component_name] = logger
    
    return _component_loggers[component_name]


def setup_logging() -> None:
    """Initialize the logging system."""
    config = get_config()
    
    # Configure root logger
    root_logger = logging.getLogger("obsidian_os")
    root_logger.setLevel(getattr(logging, config.log_level.upper(), logging.INFO))
    
    if config.debug_mode:
        # Enable debug logging for all components
        logging.getLogger().setLevel(logging.DEBUG)