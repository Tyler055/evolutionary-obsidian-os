#!/usr/bin/env python3
"""Simple security hardening demonstration."""

import sys
import asyncio
sys.path.insert(0, 'src')

from obsidian_os.security.production_hardening import ProductionSecurityHardening
from obsidian_os.security.cryptography import CryptographicKeyManager


async def simple_demo():
    print('=' * 60)
    print('ObsidianOS Security Hardening Demo')
    print('=' * 60)
    
    # Initialize
    print('\n1. Initializing systems...')
    key_manager = CryptographicKeyManager()
    await key_manager.initialize()
    
    hardening_system = ProductionSecurityHardening(key_manager)
    print('   ✓ Security hardening system initialized')
    
    # Show status
    print('\n2. System Status:')
    status = hardening_system.get_hardening_status()
    print(f'   - Total hardening tasks: {status["total_tasks"]}')
    print(f'   - Completion: {status["completion_percentage"]:.1f}%')
    print(f'   - Is hardened: {status["is_hardened"]}')
    
    # Show subsystems
    print('\n3. Security Subsystems:')
    subsystems = status['subsystem_status']
    for name, active in subsystems.items():
        status_icon = '✓' if active else '○'
        print(f'   {status_icon} {name.replace("_", " ").title()}')
    
    # Show hardening tasks
    print('\n4. Hardening Tasks:')
    for i, (task_id, task) in enumerate(hardening_system.hardening_tasks.items(), 1):
        status_icon = '✓' if task.status.value == 'completed' else '○'
        print(f'   {status_icon} {task.name}')
        if i >= 5:  # Show first 5 tasks
            remaining = len(hardening_system.hardening_tasks) - 5
            print(f'   ... and {remaining} more tasks')
            break
    
    # Test network segmentation
    print('\n5. Network Segmentation Test:')
    await hardening_system._register_components()
    network_manager = hardening_system.network_manager
    print(f'   - Registered {len(network_manager.components)} components')
    print(f'   - Active firewall rules: {len(network_manager.firewall_rules)}')
    
    # Show security zones
    print('\n6. Security Zones:')
    for zone, config in network_manager.zones.items():
        print(f'   - {config["name"]}: {config["security_level"]} security')
    
    print('\n7. Cleanup...')
    await key_manager.cleanup()
    print('   ✓ Systems cleaned up')
    
    print('\n' + '=' * 60)
    print('Demo completed successfully!')
    print('=' * 60)


if __name__ == "__main__":
    asyncio.run(simple_demo())