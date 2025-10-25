"""Tests for ephemeral key rotation system."""

import pytest
import asyncio
import time
from obsidian_os.security.cryptography import CryptographicKeyManager, KeyType
from obsidian_os.security.key_rotation import (
    EphemeralKeyRotationSystem, SecureKeyDistribution,
    RotationStatus, RotationEvent
)


class TestEphemeralKeyRotationSystem:
    """Test cases for EphemeralKeyRotationSystem."""
    
    def test_rotation_system_initialization(self):
        """Test rotation system initialization."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(
            key_manager,
            default_rotation_interval=1800,
            max_key_age=3600
        )
        
        assert rotation_system.key_manager is key_manager
        assert rotation_system.default_rotation_interval == 1800
        assert rotation_system.max_key_age == 3600
        assert len(rotation_system.rotation_schedules) == 0
        assert not rotation_system.is_running
    
    def test_component_registration(self):
        """Test component registration for key rotation."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # Register component
        success = rotation_system.register_component(1, rotation_interval=900)
        assert success
        
        # Check registration
        assert 1 in rotation_system.rotation_schedules
        schedule = rotation_system.rotation_schedules[1]
        assert schedule.component_id == 1
        assert schedule.rotation_interval == 900
        assert schedule.is_active
        
        # Should have generated initial ephemeral key
        ephemeral_keys = [k for k in key_manager.keys.values() 
                         if k.key_type == KeyType.EPHEMERAL and k.component_id == 1]
        assert len(ephemeral_keys) == 1
    
    def test_duplicate_registration_rejection(self):
        """Test rejection of duplicate component registration."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # First registration should succeed
        success1 = rotation_system.register_component(1)
        assert success1
        
        # Second registration should fail
        success2 = rotation_system.register_component(1)
        assert not success2
    
    def test_component_unregistration(self):
        """Test component unregistration."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # Register and then unregister
        rotation_system.register_component(1)
        assert 1 in rotation_system.rotation_schedules
        
        success = rotation_system.unregister_component(1)
        assert success
        assert 1 not in rotation_system.rotation_schedules
        
        # Unregistering non-existent component should fail
        success = rotation_system.unregister_component(999)
        assert not success
    
    @pytest.mark.asyncio
    async def test_manual_key_rotation(self):
        """Test manual key rotation for a component."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # Register component
        rotation_system.register_component(1)
        
        # Get initial key count
        initial_keys = len([k for k in key_manager.keys.values() 
                           if k.key_type == KeyType.EPHEMERAL and k.component_id == 1])
        
        # Perform rotation
        success = await rotation_system._perform_rotation(1)
        assert success
        
        # Should have new key
        final_keys = len([k for k in key_manager.keys.values() 
                         if k.key_type == KeyType.EPHEMERAL and k.component_id == 1])
        assert final_keys > initial_keys
        
        # Check statistics
        stats = rotation_system.rotation_stats
        assert stats['total_rotations'] == 1
        assert stats['successful_rotations'] == 1
    
    def test_emergency_rotation_trigger(self):
        """Test emergency rotation triggering."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # Register component
        rotation_system.register_component(1)
        
        # Trigger emergency rotation
        success = rotation_system.trigger_emergency_rotation(1)
        assert success
        assert 1 in rotation_system.emergency_rotation_triggers
        
        # Non-existent component should fail
        success = rotation_system.trigger_emergency_rotation(999)
        assert not success
    
    def test_rotation_pause_and_resume(self):
        """Test pausing and resuming key rotation."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # Register component
        rotation_system.register_component(1)
        assert rotation_system.rotation_schedules[1].is_active
        
        # Pause rotation
        success = rotation_system.pause_rotation(1)
        assert success
        assert not rotation_system.rotation_schedules[1].is_active
        
        # Resume rotation
        success = rotation_system.resume_rotation(1)
        assert success
        assert rotation_system.rotation_schedules[1].is_active
    
    def test_rotation_interval_update(self):
        """Test updating rotation interval."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # Register component
        rotation_system.register_component(1, rotation_interval=1800)
        assert rotation_system.rotation_schedules[1].rotation_interval == 1800
        
        # Update interval
        success = rotation_system.update_rotation_interval(1, 3600)
        assert success
        assert rotation_system.rotation_schedules[1].rotation_interval == 3600
        
        # Non-existent component should fail
        success = rotation_system.update_rotation_interval(999, 1800)
        assert not success
    
    def test_rotation_status_retrieval(self):
        """Test rotation status retrieval."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # Register component
        rotation_system.register_component(1, rotation_interval=1800)
        
        # Get status
        status = rotation_system.get_rotation_status(1)
        assert status is not None
        assert status['component_id'] == 1
        assert status['is_active']
        assert status['rotation_interval'] == 1800
        assert status['current_key_id'] is not None
        assert status['key_age_seconds'] >= 0
        
        # Non-existent component should return None
        status = rotation_system.get_rotation_status(999)
        assert status is None
    
    def test_system_status_retrieval(self):
        """Test system status retrieval."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # Register multiple components
        rotation_system.register_component(1)
        rotation_system.register_component(2)
        rotation_system.pause_rotation(2)
        
        # Get system status
        status = rotation_system.get_system_status()
        
        assert not status['is_running']  # Service not started
        assert status['total_components'] == 2
        assert status['active_components'] == 1  # One paused
        assert status['overdue_rotations'] == 0
        assert 'statistics' in status
    
    @pytest.mark.asyncio
    async def test_rotation_service_lifecycle(self):
        """Test rotation service start and stop."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(key_manager)
        
        # Start service
        await rotation_system.start_rotation_service()
        assert rotation_system.is_running
        assert rotation_system.rotation_task is not None
        
        # Stop service
        await rotation_system.stop_rotation_service()
        assert not rotation_system.is_running
        assert rotation_system.rotation_task.cancelled()
    
    @pytest.mark.asyncio
    async def test_automatic_rotation_scheduling(self):
        """Test automatic rotation based on schedule."""
        key_manager = CryptographicKeyManager()
        rotation_system = EphemeralKeyRotationSystem(
            key_manager,
            default_rotation_interval=1  # 1 second for testing
        )
        
        # Register component
        rotation_system.register_component(1)
        
        # Start service
        await rotation_system.start_rotation_service()
        
        # Wait for rotation to occur
        await asyncio.sleep(1.5)
        
        # Stop service
        await rotation_system.stop_rotation_service()
        
        # Check that rotation occurred
        assert rotation_system.rotation_stats['total_rotations'] > 0


class TestSecureKeyDistribution:
    """Test cases for SecureKeyDistribution."""
    
    def test_distribution_system_initialization(self):
        """Test key distribution system initialization."""
        key_manager = CryptographicKeyManager()
        distribution = SecureKeyDistribution(key_manager)
        
        assert distribution.key_manager is key_manager
        assert len(distribution.pending_distributions) == 0
        assert distribution.distribution_stats['total_distributions'] == 0
    
    @pytest.mark.asyncio
    async def test_successful_key_distribution(self):
        """Test successful key distribution."""
        key_manager = CryptographicKeyManager()
        distribution = SecureKeyDistribution(key_manager)
        
        # Generate a key to distribute
        key_id = key_manager.generate_key(KeyType.EPHEMERAL, component_id=1)
        
        # Mock delivery callback that always succeeds
        async def mock_delivery_callback(component_id: int, encrypted_key: bytes) -> bool:
            assert component_id == 1
            assert len(encrypted_key) > 0
            return True
        
        # Distribute key
        success = await distribution.distribute_key(1, key_id, mock_delivery_callback)
        assert success
        
        # Check statistics
        stats = distribution.get_distribution_statistics()
        assert stats['total_distributions'] == 1
        assert stats['successful_distributions'] == 1
        assert stats['failed_distributions'] == 0
    
    @pytest.mark.asyncio
    async def test_failed_key_distribution(self):
        """Test failed key distribution."""
        key_manager = CryptographicKeyManager()
        distribution = SecureKeyDistribution(key_manager)
        
        # Generate a key to distribute
        key_id = key_manager.generate_key(KeyType.EPHEMERAL, component_id=1)
        
        # Mock delivery callback that always fails
        async def mock_delivery_callback(component_id: int, encrypted_key: bytes) -> bool:
            return False
        
        # Distribute key
        success = await distribution.distribute_key(1, key_id, mock_delivery_callback)
        assert not success
        
        # Check statistics
        stats = distribution.get_distribution_statistics()
        assert stats['total_distributions'] == 1
        assert stats['successful_distributions'] == 0
        assert stats['failed_distributions'] == 1
    
    @pytest.mark.asyncio
    async def test_nonexistent_key_distribution(self):
        """Test distribution of non-existent key."""
        key_manager = CryptographicKeyManager()
        distribution = SecureKeyDistribution(key_manager)
        
        # Mock delivery callback
        async def mock_delivery_callback(component_id: int, encrypted_key: bytes) -> bool:
            return True
        
        # Try to distribute non-existent key
        success = await distribution.distribute_key(1, "nonexistent_key", mock_delivery_callback)
        assert not success
        
        # Check statistics
        stats = distribution.get_distribution_statistics()
        assert stats['total_distributions'] == 1
        assert stats['failed_distributions'] == 1
    
    def test_key_encryption_for_transport(self):
        """Test key encryption for secure transport."""
        key_manager = CryptographicKeyManager()
        distribution = SecureKeyDistribution(key_manager)
        
        # Test key encryption
        key_data = b"test_key_data_32_bytes_long_here"
        encrypted = distribution._encrypt_key_for_transport(key_data, 1)
        
        assert len(encrypted) == len(key_data)
        assert encrypted != key_data  # Should be different after encryption
        
        # Same component should produce same encryption
        encrypted2 = distribution._encrypt_key_for_transport(key_data, 1)
        assert encrypted == encrypted2
        
        # Different component should produce different encryption
        encrypted3 = distribution._encrypt_key_for_transport(key_data, 2)
        assert encrypted != encrypted3