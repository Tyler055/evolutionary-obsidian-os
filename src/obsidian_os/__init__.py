"""
Evolutionary ObsidianOS - A self-optimizing AI operating system.

This package implements a sophisticated AI operating system with multiple
subsystems working in coordination, featuring robust safety mechanisms
and adaptive fidelity computation.
"""

__version__ = "0.1.0"
__author__ = "ObsidianOS Development Team"

# Core system imports
from obsidian_os.core.config import SystemConfig
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.security.frame_router import FrameRouter, ComponentType

__all__ = [
    "SystemConfig",
    "BinaryFrame",
    "OpCode",
    "FrameFlags", 
    "FrameRouter",
    "ComponentType",
]