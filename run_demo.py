#!/usr/bin/env python3
"""
ObsidianOS Demonstration Runner.

Simple script to launch ObsidianOS demonstrations from the project root.
"""

import sys
import os
import asyncio

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from obsidian_os.demo.demo_launcher import main

if __name__ == "__main__":
    print("🔮 ObsidianOS Demonstration Suite")
    print("Starting demonstration launcher...")
    print()
    
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\nGoodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"Failed to start demonstrations: {e}")
        sys.exit(1)