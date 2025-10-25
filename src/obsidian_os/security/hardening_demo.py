#!/usr/bin/env python3
"""
Production Security Hardening Demonstration for ObsidianOS.

This script demonstrates the comprehensive security hardening capabilities
including network segmentation, intrusion detection, vulnerability scanning,
and backup/recovery systems.
"""

import asyncio
import time
import json
from pathlib import Path

from obsidian_os.security.production_hardening import ProductionSecurityHardening
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.security.network_segmentation import NetworkZone, Protocol
from obsidian_os.security.vulnerability_scanner import ScanType
from obsidian_os.security.backup_recovery import BackupType
from obsidian_os.utils.logging import get_component_logger


async def demonstrate_security_hardening():
    """Demonstrate the complete security hardening system."""
    logger = get_component_logger("hardening_demo")
    
    print("=" * 80)
    print("ObsidianOS Production Security Hardening Demonstration")
    print("=" * 80)
    
    # Initialize the system
    print("\n1. Initializing Security Hardening System...")
    key_manager = CryptographicKeyManager()
    await key_manager.initialize()
    
    hardening_system = ProductionSecurityHardening(key_manager)
    
    # Show initial status
    print("\n2. Initial System Status:")
    status = hardening_system.get_hardening_status()
    print(f"   - Is Hardened: {status['is_hardened']}")
    print(f"   - Total Tasks: {status['total_tasks']}")
    print(f"   - Completion: {status['completion_percentage']:.1f}%")
    
    # Demonstrate network segmentation
    print("\n3. Network Segmentation Configuration:")
    await demonstrate_network_segmentation(hardening_system)
    
    # Demonstrate intrusion detection
    print("\n4. Intrusion Detection System:")
    await demonstrate_intrusion_detection(hardening_system)
    
    # Demonstrate vulnerability scanning
    print("\n5. Vulnerability Scanning:")
    await demonstrate_vulnerability_scanning(hardening_system)
    
    # Demonstrate backup and recovery
    print("\n6. Backup and Recovery System:")
    await demonstrate_backup_recovery(hardening_system)
    
    # Demonstrate security metrics
    print("\n7. Security Metrics Collection:")
    await demonstrate_security_metrics(hardening_system)
    
    # Show security dashboard
    print("\n8. Security Dashboard:")
    await demonstrate_security_dashboard(hardening_system)
    
    # Cleanup
    print("\n9. Cleanup:")
    await cleanup_systems(hardening_system, key_manager)
    
    print("\n" + "=" * 80)
    print("Security Hardening Demonstration Complete!")
    print("=" * 80)


async def demonstrate_network_segmentation(hardening_system):
    """Demonstrate network segmentation capabilities."""
    network_manager = hardening_system.network_manager
    
    # Register test components
    success = await hardening_system._register_components()
    print(f"   - Component Registration: {'✓' if success else '✗'}")
    
    # Show registered components
    print(f"   - Registered Components: {len(network_manager.components)}")
    
    # Test traffic rules
    allowed, rule_id = network_manager.check_traffic_allowed(
        source_component_id=1,  # Super AI Alpha
        destination_component_id=2,  # Super AI Omega
        protocol=Protocol.BINARY_FRAME,
        destination_port=8002
    )
    print(f"   - Core Governance Communication: {'✓ Allowed' if allowed else '✗ Denied'} ({rule_id})")
    
    # Test denied traffic
    denied, rule_id = network_manager.check_traffic_allowed(
        source_component_id=20,  # Persona
        destination_component_id=1,  # Super AI Alpha
        protocol=Protocol.TCP,
        destination_port=8001
    )
    print(f"   - Unauthorized Access Attempt: {'✗ Denied' if not denied else '✓ Allowed'} ({rule_id})")
    
    # Show traffic statistics
    stats = network_manager.get_traffic_statistics()
    print(f"   - Active Components: {stats['active_components']}")
    print(f"   - Active Rules: {stats['active_rules']}")


async def demonstrate_intrusion_detection(hardening_system):
    """Demonstrate intrusion detection capabilities."""
    ids_system = hardening_system.ids_system
    
    # Start IDS
    await ids_system.start_monitoring()
    print("   - IDS Monitoring: ✓ Started")
    
    # Show IDS status
    status = ids_system.get_security_status()
    print(f"   - Threat Signatures: {status['total_signatures']}")
    print(f"   - Component Profiles: {status['component_profiles']}")
    print(f"   - Active Threats: {status['active_threats']}")
    
    # Simulate threat detection (would normally be triggered by actual frames)
    print("   - Threat Detection: Ready for monitoring")


async def demonstrate_vulnerability_scanning(hardening_system):
    """Demonstrate vulnerability scanning capabilities."""
    scanner = hardening_system.vulnerability_scanner
    
    # Start scanner
    await scanner.start_scanner()
    print("   - Scanner Service: ✓ Started")
    
    # Schedule test scans
    config_scan_id = await scanner.schedule_scan(ScanType.CONFIGURATION_SCAN, "system")
    crypto_scan_id = await scanner.schedule_scan(ScanType.CRYPTOGRAPHIC_SCAN, "cryptography")
    
    print(f"   - Configuration Scan: {config_scan_id}")
    print(f"   - Cryptographic Scan: {crypto_scan_id}")
    
    # Wait for scans to process
    await asyncio.sleep(2)
    
    # Show scan results
    config_status = scanner.get_scan_status(config_scan_id)
    crypto_status = scanner.get_scan_status(crypto_scan_id)
    
    print(f"   - Config Scan Status: {config_status['status'] if config_status else 'Unknown'}")
    print(f"   - Crypto Scan Status: {crypto_status['status'] if crypto_status else 'Unknown'}")
    
    # Show security posture
    posture = scanner.get_security_posture_summary()
    print(f"   - Total Vulnerabilities: {posture['total_vulnerabilities']}")
    print(f"   - Completed Scans: {posture['completed_scans']}")


async def demonstrate_backup_recovery(hardening_system):
    """Demonstrate backup and recovery capabilities."""
    backup_system = hardening_system.backup_system
    
    # Start backup service
    await backup_system.start_backup_service()
    print("   - Backup Service: ✓ Started")
    
    # Create test backups
    config_backup_id = await backup_system.create_backup(BackupType.CONFIGURATION)
    keys_backup_id = await backup_system.create_backup(BackupType.CRYPTOGRAPHIC_KEYS)
    
    print(f"   - Configuration Backup: {config_backup_id}")
    print(f"   - Keys Backup: {keys_backup_id}")
    
    # Wait for backups to process
    await asyncio.sleep(3)
    
    # Show backup status
    config_backup_status = backup_system.get_backup_status(config_backup_id)
    keys_backup_status = backup_system.get_backup_status(keys_backup_id)
    
    print(f"   - Config Backup Status: {config_backup_status['status'] if config_backup_status else 'Unknown'}")
    print(f"   - Keys Backup Status: {keys_backup_status['status'] if keys_backup_status else 'Unknown'}")
    
    # Show system summary
    summary = backup_system.get_system_backup_summary()
    print(f"   - Total Backups: {summary['total_backups']}")
    print(f"   - Completed Backups: {summary['completed_backups']}")
    print(f"   - Recovery Plans: {summary['recovery_plans']}")


async def demonstrate_security_metrics(hardening_system):
    """Demonstrate security metrics collection."""
    # Collect metrics
    metrics = await hardening_system._collect_security_metrics()
    
    print(f"   - Overall Security Score: {metrics.overall_security_score:.1f}/100")
    print(f"   - Security Posture: {metrics.security_posture.value}")
    print(f"   - Network Security: {metrics.network_security_score:.1f}/100")
    print(f"   - IDS Score: {metrics.intrusion_detection_score:.1f}/100")
    print(f"   - Vulnerability Score: {metrics.vulnerability_score:.1f}/100")
    print(f"   - Backup Score: {metrics.backup_recovery_score:.1f}/100")
    print(f"   - Active Threats: {metrics.active_threats}")
    print(f"   - Critical Vulnerabilities: {metrics.critical_vulnerabilities}")
    print(f"   - Backup Health: {metrics.backup_health}")
    
    if metrics.recommendations:
        print("   - Recommendations:")
        for rec in metrics.recommendations[:3]:  # Show first 3
            print(f"     • {rec}")


async def demonstrate_security_dashboard(hardening_system):
    """Demonstrate security dashboard functionality."""
    # Add metrics to history for dashboard
    metrics = await hardening_system._collect_security_metrics()
    hardening_system.security_metrics_history.append(metrics)
    
    # Get dashboard data
    dashboard = hardening_system.get_security_dashboard()
    
    print(f"   - Security Posture: {dashboard['security_posture']}")
    print(f"   - Overall Score: {dashboard['overall_security_score']:.1f}/100")
    print(f"   - Active Threats: {dashboard['active_threats']}")
    print(f"   - Critical Vulnerabilities: {dashboard['critical_vulnerabilities']}")
    
    # Network security
    net_sec = dashboard['network_security']
    print(f"   - Network Components: {net_sec['active_components']}")
    print(f"   - Denied Connections: {net_sec['denied_connections']}")
    
    # Threat detection
    threat_det = dashboard['threat_detection']
    print(f"   - Monitoring Active: {threat_det['monitoring_active']}")
    print(f"   - Blocked Components: {threat_det['blocked_components']}")
    
    # Vulnerability management
    vuln_mgmt = dashboard['vulnerability_management']
    print(f"   - Total Vulnerabilities: {vuln_mgmt['total_vulnerabilities']}")
    print(f"   - Risk Score: {vuln_mgmt['risk_score']:.1f}")
    
    # Backup recovery
    backup_rec = dashboard['backup_recovery']
    print(f"   - Total Backups: {backup_rec['total_backups']}")
    print(f"   - Service Running: {backup_rec['service_running']}")


async def cleanup_systems(hardening_system, key_manager):
    """Clean up all systems."""
    try:
        # Stop all services
        if hardening_system.ids_system.is_running:
            await hardening_system.ids_system.stop_monitoring()
            print("   - IDS Monitoring: ✓ Stopped")
        
        if hardening_system.vulnerability_scanner.is_running:
            await hardening_system.vulnerability_scanner.stop_scanner()
            print("   - Vulnerability Scanner: ✓ Stopped")
        
        if hardening_system.backup_system.is_running:
            await hardening_system.backup_system.stop_backup_service()
            print("   - Backup Service: ✓ Stopped")
        
        if hardening_system.monitoring_active:
            await hardening_system.stop_security_monitoring()
            print("   - Security Monitoring: ✓ Stopped")
        
        # Cleanup key manager
        await key_manager.cleanup()
        print("   - Key Manager: ✓ Cleaned up")
        
    except Exception as e:
        print(f"   - Cleanup Error: {e}")


def main():
    """Main demonstration function."""
    try:
        asyncio.run(demonstrate_security_hardening())
    except KeyboardInterrupt:
        print("\n\nDemonstration interrupted by user.")
    except Exception as e:
        print(f"\nDemonstration failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()