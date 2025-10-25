"""
Tests for production security hardening system.

Tests the integration and functionality of network segmentation, intrusion detection,
vulnerability scanning, and backup/recovery systems.
"""

import pytest
import pytest_asyncio
import asyncio
import tempfile
import shutil
from pathlib import Path

from obsidian_os.security.production_hardening import (
    ProductionSecurityHardening, SecurityPosture, HardeningStatus
)
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.security.network_segmentation import NetworkZone, Protocol
from obsidian_os.security.intrusion_detection import ThreatLevel, AttackType
from obsidian_os.security.vulnerability_scanner import ScanType, SeverityLevel
from obsidian_os.security.backup_recovery import BackupType


class TestProductionSecurityHardening:
    """Test suite for production security hardening."""
    
    @pytest_asyncio.fixture
    async def key_manager(self):
        """Create a test cryptographic key manager."""
        manager = CryptographicKeyManager()
        await manager.initialize()
        yield manager
        await manager.cleanup()
    
    @pytest_asyncio.fixture
    async def temp_backup_dir(self):
        """Create temporary backup directory."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest_asyncio.fixture
    async def hardening_system(self, key_manager, temp_backup_dir):
        """Create a test hardening system."""
        # Override backup directory for testing
        system = ProductionSecurityHardening(key_manager)
        system.backup_system.backup_root = Path(temp_backup_dir)
        return system
    
    @pytest.mark.asyncio
    async def test_hardening_system_initialization(self, hardening_system):
        """Test hardening system initialization."""
        assert hardening_system is not None
        assert not hardening_system.is_hardened
        assert not hardening_system.hardening_in_progress
        assert not hardening_system.monitoring_active
        
        # Check that all subsystems are initialized
        assert hardening_system.network_manager is not None
        assert hardening_system.ids_system is not None
        assert hardening_system.vulnerability_scanner is not None
        assert hardening_system.backup_system is not None
        
        # Check hardening tasks are initialized
        assert len(hardening_system.hardening_tasks) > 0
        
        # Verify task dependencies
        task_ids = set(hardening_system.hardening_tasks.keys())
        for task in hardening_system.hardening_tasks.values():
            for dep in task.dependencies:
                assert dep in task_ids, f"Task {task.task_id} has invalid dependency {dep}"
    
    @pytest.mark.asyncio
    async def test_network_segmentation_setup(self, hardening_system):
        """Test network segmentation configuration."""
        # Test component registration
        success = await hardening_system._register_components()
        assert success
        
        # Verify components are registered
        assert len(hardening_system.network_manager.components) > 0
        
        # Test traffic checking
        # Should allow core governance internal communication
        allowed, rule_id = hardening_system.network_manager.check_traffic_allowed(
            source_component_id=1,  # Super AI Alpha
            destination_component_id=2,  # Super AI Omega
            protocol=Protocol.BINARY_FRAME,
            destination_port=8002
        )
        assert allowed, f"Core governance communication should be allowed: {rule_id}"
        
        # Test network isolation enforcement
        isolation_result = await hardening_system.network_manager.enforce_isolation()
        assert isolation_result['status'] == 'completed'
    
    @pytest.mark.asyncio
    async def test_intrusion_detection_system(self, hardening_system):
        """Test intrusion detection system functionality."""
        # Start IDS
        await hardening_system.ids_system.start_monitoring()
        assert hardening_system.ids_system.is_running
        
        # Test security status
        status = hardening_system.ids_system.get_security_status()
        assert status['monitoring_active']
        assert status['total_signatures'] > 0
        
        # Test component blocking
        component_id = 999  # Test component
        assert not hardening_system.ids_system.is_component_blocked(component_id)
        
        # Stop IDS
        await hardening_system.ids_system.stop_monitoring()
        assert not hardening_system.ids_system.is_running
    
    @pytest.mark.asyncio
    async def test_vulnerability_scanner(self, hardening_system):
        """Test vulnerability scanning functionality."""
        # Start scanner
        await hardening_system.vulnerability_scanner.start_scanner()
        assert hardening_system.vulnerability_scanner.is_running
        
        # Schedule a test scan
        scan_id = await hardening_system.vulnerability_scanner.schedule_scan(
            ScanType.CONFIGURATION_SCAN,
            "test_target"
        )
        assert scan_id is not None
        
        # Wait a moment for scan to be processed
        await asyncio.sleep(1)
        
        # Check scan status
        scan_status = hardening_system.vulnerability_scanner.get_scan_status(scan_id)
        assert scan_status is not None
        
        # Get security posture summary
        summary = hardening_system.vulnerability_scanner.get_security_posture_summary()
        assert 'total_vulnerabilities' in summary
        assert 'completed_scans' in summary
        
        # Stop scanner
        await hardening_system.vulnerability_scanner.stop_scanner()
        assert not hardening_system.vulnerability_scanner.is_running
    
    @pytest.mark.asyncio
    async def test_backup_recovery_system(self, hardening_system):
        """Test backup and recovery system functionality."""
        # Start backup service
        await hardening_system.backup_system.start_backup_service()
        assert hardening_system.backup_system.is_running
        
        # Create a test backup
        backup_id = await hardening_system.backup_system.create_backup(
            BackupType.CONFIGURATION
        )
        assert backup_id is not None
        
        # Wait for backup to be processed
        await asyncio.sleep(2)
        
        # Check backup status
        backup_status = hardening_system.backup_system.get_backup_status(backup_id)
        assert backup_status is not None
        
        # Get system backup summary
        summary = hardening_system.backup_system.get_system_backup_summary()
        assert summary['backup_service_running']
        assert summary['total_backups'] >= 1
        
        # Stop backup service
        await hardening_system.backup_system.stop_backup_service()
        assert not hardening_system.backup_system.is_running
    
    @pytest.mark.asyncio
    async def test_security_metrics_collection(self, hardening_system):
        """Test security metrics collection."""
        # Start necessary services for metrics collection
        await hardening_system.ids_system.start_monitoring()
        await hardening_system.vulnerability_scanner.start_scanner()
        await hardening_system.backup_system.start_backup_service()
        
        try:
            # Collect security metrics
            metrics = await hardening_system._collect_security_metrics()
            
            # Verify metrics structure
            assert metrics.timestamp > 0
            assert 0 <= metrics.network_security_score <= 100
            assert 0 <= metrics.intrusion_detection_score <= 100
            assert 0 <= metrics.vulnerability_score <= 100
            assert 0 <= metrics.backup_recovery_score <= 100
            assert 0 <= metrics.overall_security_score <= 100
            assert isinstance(metrics.security_posture, SecurityPosture)
            assert metrics.active_threats >= 0
            assert metrics.critical_vulnerabilities >= 0
            assert metrics.backup_health in ['healthy', 'unhealthy']
            assert isinstance(metrics.recommendations, list)
            
        finally:
            # Clean up
            await hardening_system.ids_system.stop_monitoring()
            await hardening_system.vulnerability_scanner.stop_scanner()
            await hardening_system.backup_system.stop_backup_service()
    
    @pytest.mark.asyncio
    async def test_hardening_task_execution_order(self, hardening_system):
        """Test hardening task execution order calculation."""
        execution_order = hardening_system._calculate_execution_order()
        
        # Verify all tasks are included
        assert len(execution_order) == len(hardening_system.hardening_tasks)
        assert set(execution_order) == set(hardening_system.hardening_tasks.keys())
        
        # Verify dependencies are respected
        task_positions = {task_id: i for i, task_id in enumerate(execution_order)}
        
        for task_id, task in hardening_system.hardening_tasks.items():
            task_position = task_positions[task_id]
            for dep_id in task.dependencies:
                dep_position = task_positions[dep_id]
                assert dep_position < task_position, \
                    f"Dependency {dep_id} should come before {task_id}"
    
    @pytest.mark.asyncio
    async def test_individual_hardening_tasks(self, hardening_system):
        """Test individual hardening task execution."""
        # Test network segmentation setup
        success = await hardening_system._setup_network_segmentation()
        assert success
        
        # Test IDS deployment
        success = await hardening_system._deploy_ids_system()
        assert success
        assert hardening_system.ids_system.is_running
        
        # Test vulnerability scanning setup
        success = await hardening_system._setup_vulnerability_scanning()
        assert success
        assert hardening_system.vulnerability_scanner.is_running
        
        # Test backup recovery setup
        success = await hardening_system._setup_backup_recovery()
        assert success
        assert hardening_system.backup_system.is_running
        
        # Test component registration
        success = await hardening_system._register_components()
        assert success
        assert len(hardening_system.network_manager.components) > 0
        
        # Test security policy enforcement
        success = await hardening_system._enforce_security_policies()
        assert success
        
        # Test monitoring activation
        success = await hardening_system._activate_monitoring()
        assert success
        
        # Test hardening validation
        success = await hardening_system._validate_hardening()
        assert success
        
        # Clean up
        await hardening_system.ids_system.stop_monitoring()
        await hardening_system.vulnerability_scanner.stop_scanner()
        await hardening_system.backup_system.stop_backup_service()
    
    @pytest.mark.asyncio
    async def test_hardening_status_reporting(self, hardening_system):
        """Test hardening status reporting."""
        # Get initial status
        status = hardening_system.get_hardening_status()
        
        assert not status['is_hardened']
        assert not status['hardening_in_progress']
        assert not status['monitoring_active']
        assert status['total_tasks'] > 0
        assert status['completed_tasks'] == 0
        assert status['completion_percentage'] == 0.0
        
        # Mark a task as completed
        task_id = list(hardening_system.hardening_tasks.keys())[0]
        hardening_system.hardening_tasks[task_id].status = HardeningStatus.COMPLETED
        
        # Check updated status
        status = hardening_system.get_hardening_status()
        assert status['completed_tasks'] == 1
        assert status['completion_percentage'] > 0
    
    @pytest.mark.asyncio
    async def test_security_dashboard(self, hardening_system):
        """Test security dashboard data generation."""
        # Start services to populate dashboard
        await hardening_system.ids_system.start_monitoring()
        await hardening_system.vulnerability_scanner.start_scanner()
        await hardening_system.backup_system.start_backup_service()
        
        try:
            # Collect metrics first
            metrics = await hardening_system._collect_security_metrics()
            hardening_system.security_metrics_history.append(metrics)
            
            # Get dashboard data
            dashboard = hardening_system.get_security_dashboard()
            
            # Verify dashboard structure
            assert 'security_posture' in dashboard
            assert 'overall_security_score' in dashboard
            assert 'active_threats' in dashboard
            assert 'critical_vulnerabilities' in dashboard
            assert 'recommendations' in dashboard
            assert 'network_security' in dashboard
            assert 'threat_detection' in dashboard
            assert 'vulnerability_management' in dashboard
            assert 'backup_recovery' in dashboard
            assert 'hardening_status' in dashboard
            
            # Verify subsystem data
            assert isinstance(dashboard['network_security'], dict)
            assert isinstance(dashboard['threat_detection'], dict)
            assert isinstance(dashboard['vulnerability_management'], dict)
            assert isinstance(dashboard['backup_recovery'], dict)
            
        finally:
            # Clean up
            await hardening_system.ids_system.stop_monitoring()
            await hardening_system.vulnerability_scanner.stop_scanner()
            await hardening_system.backup_system.stop_backup_service()
    
    @pytest.mark.asyncio
    async def test_security_monitoring_lifecycle(self, hardening_system):
        """Test security monitoring start/stop lifecycle."""
        # Initially not monitoring
        assert not hardening_system.monitoring_active
        
        # Start monitoring
        await hardening_system.start_security_monitoring()
        assert hardening_system.monitoring_active
        assert hardening_system.monitoring_task is not None
        
        # Wait a moment for monitoring loop to run
        await asyncio.sleep(0.1)
        
        # Stop monitoring
        await hardening_system.stop_security_monitoring()
        assert not hardening_system.monitoring_active
        assert hardening_system.monitoring_task is None or hardening_system.monitoring_task.cancelled()
    
    def test_configuration_validation(self, hardening_system):
        """Test hardening configuration validation."""
        config = hardening_system.hardening_config
        
        # Verify required configuration keys
        required_keys = [
            'auto_remediation_enabled',
            'threat_response_enabled',
            'backup_frequency_hours',
            'vulnerability_scan_frequency_hours',
            'security_metrics_interval_minutes',
            'critical_threat_threshold',
            'high_vulnerability_threshold'
        ]
        
        for key in required_keys:
            assert key in config, f"Missing required configuration key: {key}"
        
        # Verify configuration value types and ranges
        assert isinstance(config['auto_remediation_enabled'], bool)
        assert isinstance(config['threat_response_enabled'], bool)
        assert config['backup_frequency_hours'] > 0
        assert config['vulnerability_scan_frequency_hours'] > 0
        assert config['security_metrics_interval_minutes'] > 0
        assert config['critical_threat_threshold'] > 0
        assert config['high_vulnerability_threshold'] > 0