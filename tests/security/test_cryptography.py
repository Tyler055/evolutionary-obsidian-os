"""Tests for cryptographic security foundation."""

import pytest
import time
from obsidian_os.security.cryptography import (
    CryptographicKeyManager, MutualAttestationSystem, IntegrityHashTracker,
    KeyType, CryptographicKey, AttestationCertificate
)


class TestCryptographicKeyManager:
    """Test cases for CryptographicKeyManager."""
    
    def test_key_manager_initialization(self):
        """Test key manager initialization."""
        key_manager = CryptographicKeyManager(threshold=2, total_shares=3)
        
        assert key_manager.threshold == 2
        assert key_manager.total_shares == 3
        assert key_manager.master_key is not None
        assert len(key_manager.keys) == 0
    
    def test_generate_ephemeral_key(self):
        """Test ephemeral key generation."""
        key_manager = CryptographicKeyManager()
        
        key_id = key_manager.generate_key(
            KeyType.EPHEMERAL,
            component_id=1,
            lifetime=3600
        )
        
        assert key_id is not None
        assert key_id in key_manager.keys
        
        key = key_manager.keys[key_id]
        assert key.key_type == KeyType.EPHEMERAL
        assert key.component_id == 1
        assert key.expires_at is not None
        assert len(key.key_data) == 32
    
    def test_generate_master_key_with_threshold_shares(self):
        """Test master key generation with threshold shares."""
        key_manager = CryptographicKeyManager(threshold=2, total_shares=3)
        
        key_id = key_manager.generate_key(KeyType.MASTER)
        
        assert key_id in key_manager.keys
        assert key_id in key_manager.threshold_shares
        assert len(key_manager.threshold_shares[key_id]) == 3
        
        # Check threshold share properties
        shares = key_manager.threshold_shares[key_id]
        for share in shares:
            assert share.threshold == 2
            assert share.total_shares == 3
            assert share.key_id == key_id
    
    def test_key_retrieval_and_usage_tracking(self):
        """Test key retrieval and usage counting."""
        key_manager = CryptographicKeyManager()
        
        key_id = key_manager.generate_key(
            KeyType.EPHEMERAL,
            max_usage=5
        )
        
        # First retrieval
        key1 = key_manager.get_key(key_id)
        assert key1 is not None
        assert key1.usage_count == 1
        
        # Second retrieval
        key2 = key_manager.get_key(key_id)
        assert key2 is not None
        assert key2.usage_count == 2
        
        # Same key object
        assert key1 is key2
    
    def test_key_expiration(self):
        """Test key expiration handling."""
        key_manager = CryptographicKeyManager()
        
        # Generate key with 1 second lifetime
        key_id = key_manager.generate_key(
            KeyType.EPHEMERAL,
            lifetime=1
        )
        
        # Key should be available immediately
        key = key_manager.get_key(key_id)
        assert key is not None
        
        # Wait for expiration
        time.sleep(1.1)
        
        # Key should be expired
        expired_key = key_manager.get_key(key_id)
        assert expired_key is None
    
    def test_key_usage_limit(self):
        """Test key usage limit enforcement."""
        key_manager = CryptographicKeyManager()
        
        key_id = key_manager.generate_key(
            KeyType.EPHEMERAL,
            max_usage=2
        )
        
        # Use key twice
        key1 = key_manager.get_key(key_id)
        key2 = key_manager.get_key(key_id)
        assert key1 is not None
        assert key2 is not None
        
        # Third usage should fail
        key3 = key_manager.get_key(key_id)
        assert key3 is None
    
    def test_threshold_key_reconstruction(self):
        """Test key reconstruction from threshold shares."""
        key_manager = CryptographicKeyManager(threshold=2, total_shares=3)
        
        key_id = key_manager.generate_key(KeyType.MASTER)
        original_key = key_manager.keys[key_id].key_data
        
        # Reconstruct with sufficient shares
        reconstructed = key_manager.reconstruct_key_from_shares(key_id, [0, 1])
        assert reconstructed == original_key
        
        # Fail with insufficient shares
        insufficient = key_manager.reconstruct_key_from_shares(key_id, [0])
        assert insufficient is None
    
    def test_ephemeral_key_rotation(self):
        """Test ephemeral key rotation."""
        key_manager = CryptographicKeyManager()
        key_manager.rotation_interval = 1  # 1 second for testing
        
        # Generate ephemeral key
        key_id = key_manager.generate_key(KeyType.EPHEMERAL, component_id=1)
        
        # Wait for rotation interval
        time.sleep(1.1)
        
        # Rotate keys
        new_keys = key_manager.rotate_ephemeral_keys()
        assert len(new_keys) == 1
        
        # Original key should be expired
        original_key = key_manager.keys[key_id]
        assert original_key.is_expired()
    
    def test_cleanup_expired_keys(self):
        """Test cleanup of expired keys."""
        key_manager = CryptographicKeyManager()
        
        # Generate expired key
        key_id = key_manager.generate_key(KeyType.EPHEMERAL, lifetime=1)
        time.sleep(1.1)
        
        # Cleanup
        removed_count = key_manager.cleanup_expired_keys()
        assert removed_count == 1
        assert key_id not in key_manager.keys
    
    def test_key_statistics(self):
        """Test key statistics reporting."""
        key_manager = CryptographicKeyManager()
        
        # Generate various key types
        key_manager.generate_key(KeyType.MASTER)
        key_manager.generate_key(KeyType.EPHEMERAL, component_id=1)
        key_manager.generate_key(KeyType.ATTESTATION, component_id=2)
        key_manager.generate_key(KeyType.INTEGRITY, component_id=3)
        
        stats = key_manager.get_key_statistics()
        
        assert stats['total_keys'] == 4
        assert stats['master_keys'] == 1
        assert stats['ephemeral_keys'] == 1
        assert stats['attestation_keys'] == 1
        assert stats['integrity_keys'] == 1
        assert stats['threshold_shared_keys'] == 2  # Master and attestation


class TestMutualAttestationSystem:
    """Test cases for MutualAttestationSystem."""
    
    def test_attestation_system_initialization(self):
        """Test attestation system initialization."""
        key_manager = CryptographicKeyManager()
        attestation = MutualAttestationSystem(key_manager)
        
        assert attestation.key_manager is key_manager
        assert len(attestation.certificates) == 0
        assert len(attestation.trusted_components) == 0
    
    def test_component_keypair_generation(self):
        """Test RSA keypair generation for components."""
        key_manager = CryptographicKeyManager()
        attestation = MutualAttestationSystem(key_manager)
        
        private_pem, public_pem = attestation.generate_component_keypair(1)
        
        assert private_pem.startswith(b'-----BEGIN PRIVATE KEY-----')
        assert public_pem.startswith(b'-----BEGIN PUBLIC KEY-----')
        assert 1 in attestation.component_keypairs
    
    def test_certificate_issuance_and_verification(self):
        """Test certificate issuance and verification."""
        key_manager = CryptographicKeyManager()
        attestation = MutualAttestationSystem(key_manager)
        
        # Generate keypairs for issuer and component
        issuer_private, issuer_public = attestation.generate_component_keypair(1)
        comp_private, comp_public = attestation.generate_component_keypair(2)
        
        # Add issuer to trusted set
        attestation.add_trusted_component(1)
        
        # Issue certificate
        certificate = attestation.issue_certificate(2, 1, comp_public)
        
        assert certificate.component_id == 2
        assert certificate.issuer_id == 1
        assert certificate.public_key == comp_public
        assert certificate.is_valid()
        
        # Verify certificate
        is_valid = attestation.verify_certificate(certificate)
        assert is_valid
    
    def test_certificate_expiration(self):
        """Test certificate expiration handling."""
        key_manager = CryptographicKeyManager()
        attestation = MutualAttestationSystem(key_manager)
        attestation.certificate_lifetime = 1  # 1 second for testing
        
        # Generate keypairs
        issuer_private, issuer_public = attestation.generate_component_keypair(1)
        comp_private, comp_public = attestation.generate_component_keypair(2)
        
        # Add issuer to trusted set
        attestation.add_trusted_component(1)
        
        # Issue certificate
        certificate = attestation.issue_certificate(2, 1, comp_public)
        assert certificate.is_valid()
        
        # Wait for expiration
        time.sleep(1.1)
        assert not certificate.is_valid()
        
        # Verification should fail
        is_valid = attestation.verify_certificate(certificate)
        assert not is_valid
    
    def test_untrusted_issuer_rejection(self):
        """Test rejection of certificates from untrusted issuers."""
        key_manager = CryptographicKeyManager()
        attestation = MutualAttestationSystem(key_manager)
        
        # Generate keypairs
        issuer_private, issuer_public = attestation.generate_component_keypair(1)
        comp_private, comp_public = attestation.generate_component_keypair(2)
        
        # Don't add issuer to trusted set
        
        # Issue certificate
        certificate = attestation.issue_certificate(2, 1, comp_public)
        
        # Verification should fail due to untrusted issuer
        is_valid = attestation.verify_certificate(certificate)
        assert not is_valid
    
    def test_trusted_component_management(self):
        """Test trusted component management."""
        key_manager = CryptographicKeyManager()
        attestation = MutualAttestationSystem(key_manager)
        
        # Add trusted component
        attestation.add_trusted_component(1)
        assert 1 in attestation.trusted_components
        
        # Remove trusted component
        attestation.remove_trusted_component(1)
        assert 1 not in attestation.trusted_components
    
    def test_certificate_cleanup(self):
        """Test cleanup of expired certificates."""
        key_manager = CryptographicKeyManager()
        attestation = MutualAttestationSystem(key_manager)
        attestation.certificate_lifetime = 1  # 1 second for testing
        
        # Generate and issue certificate
        issuer_private, issuer_public = attestation.generate_component_keypair(1)
        comp_private, comp_public = attestation.generate_component_keypair(2)
        attestation.add_trusted_component(1)
        
        certificate = attestation.issue_certificate(2, 1, comp_public)
        assert 2 in attestation.certificates
        
        # Wait for expiration and cleanup
        time.sleep(1.1)
        removed_count = attestation.cleanup_expired_certificates()
        
        assert removed_count == 1
        assert 2 not in attestation.certificates


class TestIntegrityHashTracker:
    """Test cases for IntegrityHashTracker."""
    
    def test_integrity_tracker_initialization(self):
        """Test integrity tracker initialization."""
        key_manager = CryptographicKeyManager()
        tracker = IntegrityHashTracker(key_manager)
        
        assert tracker.key_manager is key_manager
        assert len(tracker.component_hashes) == 0
        assert len(tracker.taint_levels) == 0
    
    def test_component_integrity_initialization(self):
        """Test component integrity initialization."""
        key_manager = CryptographicKeyManager()
        tracker = IntegrityHashTracker(key_manager)
        
        key_id = tracker.initialize_component_integrity(1)
        
        assert key_id is not None
        assert 1 in tracker.integrity_keys
        assert 1 in tracker.component_hashes
        assert 1 in tracker.baseline_hashes
        assert tracker.taint_levels[1] == 0.0
    
    def test_component_hash_update(self):
        """Test component state hash updates."""
        key_manager = CryptographicKeyManager()
        tracker = IntegrityHashTracker(key_manager)
        
        tracker.initialize_component_integrity(1)
        
        # Update component hash
        state_data = b"component_state_data"
        hash_value = tracker.update_component_hash(1, "main_state", state_data)
        
        assert len(hash_value) == 32  # SHA256 hash
        assert "main_state" in tracker.component_hashes[1]
        assert tracker.component_hashes[1]["main_state"] == hash_value
    
    def test_baseline_hash_management(self):
        """Test baseline hash setting and comparison."""
        key_manager = CryptographicKeyManager()
        tracker = IntegrityHashTracker(key_manager)
        
        tracker.initialize_component_integrity(1)
        
        # Set baseline
        state_data = b"baseline_state"
        hash_value = tracker.update_component_hash(1, "state1", state_data)
        tracker.set_baseline_hash(1, "state1", hash_value)
        
        # Verify integrity (should be valid)
        is_valid, taint_level = tracker.verify_component_integrity(1)
        assert is_valid
        assert taint_level == 0.0
        
        # Change state
        new_state_data = b"modified_state"
        tracker.update_component_hash(1, "state1", new_state_data)
        
        # Verify integrity (should detect change)
        is_valid, taint_level = tracker.verify_component_integrity(1)
        assert not is_valid
        assert taint_level > 0.0
    
    def test_taint_level_calculation(self):
        """Test taint level calculation and updates."""
        key_manager = CryptographicKeyManager()
        tracker = IntegrityHashTracker(key_manager)
        
        tracker.initialize_component_integrity(1)
        
        # Set multiple baseline states
        for i in range(3):
            state_data = f"state_{i}".encode()
            hash_value = tracker.update_component_hash(1, f"state_{i}", state_data)
            tracker.set_baseline_hash(1, f"state_{i}", hash_value)
        
        # Modify one state
        tracker.update_component_hash(1, "state_0", b"modified_state_0")
        
        # Check taint level (1/3 states modified = ~33% taint)
        is_valid, taint_level = tracker.verify_component_integrity(1)
        assert taint_level > 0.3
        assert taint_level < 0.4
    
    def test_component_taint_level_retrieval(self):
        """Test taint level retrieval."""
        key_manager = CryptographicKeyManager()
        tracker = IntegrityHashTracker(key_manager)
        
        tracker.initialize_component_integrity(1)
        
        # Initial taint should be 0
        taint = tracker.get_component_taint_level(1)
        assert taint == 0.0
        
        # Non-existent component should return 0
        taint = tracker.get_component_taint_level(999)
        assert taint == 0.0
    
    def test_integrity_reset(self):
        """Test integrity baseline reset."""
        key_manager = CryptographicKeyManager()
        tracker = IntegrityHashTracker(key_manager)
        
        tracker.initialize_component_integrity(1)
        
        # Set initial state and baseline
        hash1 = tracker.update_component_hash(1, "state1", b"initial")
        tracker.set_baseline_hash(1, "state1", hash1)
        
        # Modify state (creates taint)
        tracker.update_component_hash(1, "state1", b"modified")
        is_valid, taint = tracker.verify_component_integrity(1)
        assert taint > 0.0
        
        # Reset integrity (current becomes baseline)
        tracker.reset_component_integrity(1)
        
        # Should be clean again
        is_valid, taint = tracker.verify_component_integrity(1)
        assert is_valid
        assert taint == 0.0
    
    def test_integrity_statistics(self):
        """Test integrity statistics reporting."""
        key_manager = CryptographicKeyManager()
        tracker = IntegrityHashTracker(key_manager)
        
        # Initialize multiple components
        for i in range(3):
            tracker.initialize_component_integrity(i)
            tracker.update_component_hash(i, "state", f"data_{i}".encode())
        
        # Taint one component
        tracker.taint_levels[1] = 0.6
        
        stats = tracker.get_integrity_statistics()
        
        assert stats['total_components'] == 3
        assert stats['tainted_components'] == 1  # One with taint > 0.1
        assert stats['highly_tainted_components'] == 1  # One with taint > 0.5
        assert stats['total_state_hashes'] == 3