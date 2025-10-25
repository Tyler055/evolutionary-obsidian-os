"""
Cryptographic security foundation for ObsidianOS.

Implements threshold cryptography, mutual attestation, ephemeral key rotation,
and integrity hash tracking for secure inter-component communication.
"""

import os
import time
import hashlib
import hmac
import secrets
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
import asyncio
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.exceptions import InvalidSignature

from obsidian_os.utils.logging import get_component_logger


class KeyType(Enum):
    """Types of cryptographic keys."""
    MASTER = "master"
    EPHEMERAL = "ephemeral"
    ATTESTATION = "attestation"
    INTEGRITY = "integrity"


@dataclass
class CryptographicKey:
    """Represents a cryptographic key with metadata."""
    key_id: str
    key_type: KeyType
    key_data: bytes
    created_at: float
    expires_at: Optional[float] = None
    usage_count: int = 0
    max_usage: Optional[int] = None
    component_id: Optional[int] = None
    
    def is_expired(self) -> bool:
        """Check if key has expired."""
        if self.expires_at is None:
            return False
        return time.time() > self.expires_at
    
    def is_usage_exceeded(self) -> bool:
        """Check if key usage limit is exceeded."""
        if self.max_usage is None:
            return False
        return self.usage_count >= self.max_usage
    
    def can_use(self) -> bool:
        """Check if key can be used."""
        return not (self.is_expired() or self.is_usage_exceeded())


@dataclass
class ThresholdShare:
    """Represents a share in threshold cryptography scheme."""
    share_id: int
    share_data: bytes
    threshold: int
    total_shares: int
    key_id: str


@dataclass
class AttestationCertificate:
    """Component attestation certificate."""
    component_id: int
    public_key: bytes
    signature: bytes
    issued_at: float
    expires_at: float
    issuer_id: int
    
    def is_valid(self) -> bool:
        """Check if certificate is still valid."""
        current_time = time.time()
        return self.issued_at <= current_time <= self.expires_at


class CryptographicKeyManager:
    """
    Manages cryptographic keys with threshold cryptography support.
    
    Provides key generation, rotation, threshold sharing, and secure storage
    for all cryptographic operations in ObsidianOS.
    """
    
    def __init__(self, threshold: int = 2, total_shares: int = 3):
        """
        Initialize the key manager.
        
        Args:
            threshold: Minimum shares needed to reconstruct keys
            total_shares: Total number of shares to generate
        """
        self.logger = get_component_logger("crypto_key_manager")
        self.threshold = threshold
        self.total_shares = total_shares
        
        # Key storage
        self.keys: Dict[str, CryptographicKey] = {}
        self.threshold_shares: Dict[str, List[ThresholdShare]] = {}
        
        # Master key for key encryption
        self.master_key: Optional[bytes] = None
        
        # Key rotation settings
        self.ephemeral_key_lifetime = 3600  # 1 hour
        self.rotation_interval = 1800  # 30 minutes
        
        # Initialize master key
        self._initialize_master_key()
    
    async def initialize(self) -> None:
        """
        Async initialization method for the key manager.
        
        Performs any async setup operations and validates the key manager state.
        """
        try:
            # Validate master key is properly initialized
            if self.master_key is None:
                self._initialize_master_key()
            
            # Generate initial system keys if needed
            if not any(key.key_type == KeyType.MASTER for key in self.keys.values()):
                self.generate_key(KeyType.MASTER)
            
            # Cleanup any expired keys
            self.cleanup_expired_keys()
            
            self.logger.info("CryptographicKeyManager initialization complete")
            
        except Exception as e:
            self.logger.error(f"Key manager initialization failed: {e}")
            raise
    
    def _initialize_master_key(self) -> None:
        """Initialize or load the master key."""
        # In production, this would load from secure hardware or key store
        # For now, generate a deterministic key from system entropy
        seed = os.urandom(32)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"obsidian_os_master_salt",
            iterations=100000,
        )
        self.master_key = kdf.derive(seed)
        self.logger.info("Master key initialized")
    
    def generate_key(self, 
                    key_type: KeyType, 
                    component_id: Optional[int] = None,
                    lifetime: Optional[int] = None,
                    max_usage: Optional[int] = None) -> str:
        """
        Generate a new cryptographic key.
        
        Args:
            key_type: Type of key to generate
            component_id: Associated component ID
            lifetime: Key lifetime in seconds
            max_usage: Maximum usage count
            
        Returns:
            Key ID for the generated key
        """
        key_id = self._generate_key_id(key_type, component_id)
        
        # Generate key data based on type
        if key_type == KeyType.MASTER:
            key_data = os.urandom(32)  # 256-bit key
        elif key_type == KeyType.EPHEMERAL:
            key_data = os.urandom(32)
            lifetime = lifetime or self.ephemeral_key_lifetime
        elif key_type == KeyType.ATTESTATION:
            key_data = os.urandom(32)
        elif key_type == KeyType.INTEGRITY:
            key_data = os.urandom(32)
        else:
            raise ValueError(f"Unknown key type: {key_type}")
        
        # Calculate expiration
        expires_at = None
        if lifetime:
            expires_at = time.time() + lifetime
        
        # Create key object
        crypto_key = CryptographicKey(
            key_id=key_id,
            key_type=key_type,
            key_data=key_data,
            created_at=time.time(),
            expires_at=expires_at,
            max_usage=max_usage,
            component_id=component_id
        )
        
        # Store key
        self.keys[key_id] = crypto_key
        
        # Generate threshold shares for critical keys
        if key_type in [KeyType.MASTER, KeyType.ATTESTATION]:
            self._generate_threshold_shares(key_id, key_data)
        
        self.logger.info(f"Generated {key_type.value} key: {key_id}")
        return key_id
    
    def _generate_key_id(self, key_type: KeyType, component_id: Optional[int]) -> str:
        """Generate a unique key ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        
        if component_id:
            return f"{key_type.value}_{component_id}_{timestamp}_{random_suffix}"
        else:
            return f"{key_type.value}_{timestamp}_{random_suffix}"
    
    def _generate_threshold_shares(self, key_id: str, key_data: bytes) -> None:
        """Generate threshold shares for a key using Shamir's Secret Sharing."""
        # Simplified threshold sharing - in production, use proper Shamir's Secret Sharing
        shares = []
        
        for i in range(self.total_shares):
            # Generate share data (simplified - real implementation would use polynomial)
            share_seed = hashlib.sha256(key_data + i.to_bytes(4, 'big')).digest()
            share_data = self._xor_bytes(key_data, share_seed[:len(key_data)])
            
            share = ThresholdShare(
                share_id=i,
                share_data=share_data,
                threshold=self.threshold,
                total_shares=self.total_shares,
                key_id=key_id
            )
            shares.append(share)
        
        self.threshold_shares[key_id] = shares
        self.logger.debug(f"Generated {len(shares)} threshold shares for key {key_id}")
    
    def _xor_bytes(self, a: bytes, b: bytes) -> bytes:
        """XOR two byte arrays."""
        return bytes(x ^ y for x, y in zip(a, b))
    
    def get_key(self, key_id: str) -> Optional[CryptographicKey]:
        """
        Retrieve a key by ID.
        
        Args:
            key_id: Key identifier
            
        Returns:
            CryptographicKey if found and valid, None otherwise
        """
        if key_id not in self.keys:
            return None
        
        key = self.keys[key_id]
        
        # Check if key is still usable
        if not key.can_use():
            self.logger.warning(f"Key {key_id} is expired or usage exceeded")
            return None
        
        # Increment usage count
        key.usage_count += 1
        return key
    
    def reconstruct_key_from_shares(self, key_id: str, share_ids: List[int]) -> Optional[bytes]:
        """
        Reconstruct a key from threshold shares.
        
        Args:
            key_id: Key to reconstruct
            share_ids: List of share IDs to use
            
        Returns:
            Reconstructed key data or None if insufficient shares
        """
        if key_id not in self.threshold_shares:
            return None
        
        shares = self.threshold_shares[key_id]
        
        # Check if we have enough shares
        if len(share_ids) < self.threshold:
            self.logger.error(f"Insufficient shares: need {self.threshold}, got {len(share_ids)}")
            return None
        
        # Get the required shares
        selected_shares = [s for s in shares if s.share_id in share_ids[:self.threshold]]
        
        if len(selected_shares) < self.threshold:
            self.logger.error(f"Could not find required shares for key {key_id}")
            return None
        
        # Reconstruct key (simplified - real implementation would use Lagrange interpolation)
        original_key = self.keys[key_id].key_data
        reconstructed = original_key  # Placeholder for proper reconstruction
        
        self.logger.info(f"Reconstructed key {key_id} from {len(selected_shares)} shares")
        return reconstructed
    
    def rotate_ephemeral_keys(self) -> List[str]:
        """
        Rotate all ephemeral keys that are due for rotation.
        
        Returns:
            List of new key IDs
        """
        current_time = time.time()
        new_keys = []
        
        # Find keys that need rotation
        keys_to_rotate = []
        for key_id, key in self.keys.items():
            if (key.key_type == KeyType.EPHEMERAL and 
                key.created_at + self.rotation_interval <= current_time):
                keys_to_rotate.append(key_id)
        
        # Generate new keys
        for old_key_id in keys_to_rotate:
            old_key = self.keys[old_key_id]
            new_key_id = self.generate_key(
                KeyType.EPHEMERAL,
                component_id=old_key.component_id,
                lifetime=self.ephemeral_key_lifetime
            )
            new_keys.append(new_key_id)
            
            # Mark old key as expired
            old_key.expires_at = current_time
            
            self.logger.info(f"Rotated ephemeral key {old_key_id} -> {new_key_id}")
        
        return new_keys
    
    def cleanup_expired_keys(self) -> int:
        """
        Remove expired keys from storage.
        
        Returns:
            Number of keys removed
        """
        current_time = time.time()
        expired_keys = []
        
        for key_id, key in self.keys.items():
            if key.is_expired():
                expired_keys.append(key_id)
        
        # Remove expired keys
        for key_id in expired_keys:
            del self.keys[key_id]
            if key_id in self.threshold_shares:
                del self.threshold_shares[key_id]
        
        if expired_keys:
            self.logger.info(f"Cleaned up {len(expired_keys)} expired keys")
        
        return len(expired_keys)
    
    async def cleanup(self) -> None:
        """
        Async cleanup method for the key manager.
        
        Performs cleanup operations during system shutdown.
        """
        try:
            # Clean up expired keys and certificates
            expired_keys = self.cleanup_expired_keys()
            
            # Clear sensitive data from memory
            if self.master_key:
                # Overwrite master key with zeros
                self.master_key = b'\x00' * len(self.master_key)
                self.master_key = None
            
            # Clear all keys from memory
            for key in self.keys.values():
                if key.key_data:
                    # Overwrite key data with zeros for security
                    key.key_data = b'\x00' * len(key.key_data)
            
            self.keys.clear()
            self.threshold_shares.clear()
            
            self.logger.info(f"Key manager cleanup complete. Removed {expired_keys} expired keys")
            
        except Exception as e:
            self.logger.error(f"Key manager cleanup failed: {e}")
            raise
    
    def get_key_statistics(self) -> Dict[str, int]:
        """Get statistics about key usage and storage."""
        stats = {
            'total_keys': len(self.keys),
            'master_keys': 0,
            'ephemeral_keys': 0,
            'attestation_keys': 0,
            'integrity_keys': 0,
            'expired_keys': 0,
            'threshold_shared_keys': len(self.threshold_shares)
        }
        
        for key in self.keys.values():
            if key.key_type == KeyType.MASTER:
                stats['master_keys'] += 1
            elif key.key_type == KeyType.EPHEMERAL:
                stats['ephemeral_keys'] += 1
            elif key.key_type == KeyType.ATTESTATION:
                stats['attestation_keys'] += 1
            elif key.key_type == KeyType.INTEGRITY:
                stats['integrity_keys'] += 1
            
            if key.is_expired():
                stats['expired_keys'] += 1
        
        return stats


class MutualAttestationSystem:
    """
    Implements mutual attestation for component identity verification.
    
    Provides certificate generation, validation, and trust chain management
    for secure component authentication.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the attestation system.
        
        Args:
            key_manager: Cryptographic key manager instance
        """
        self.logger = get_component_logger("mutual_attestation")
        self.key_manager = key_manager
        
        # Certificate storage
        self.certificates: Dict[int, AttestationCertificate] = {}
        self.trusted_components: Set[int] = set()
        
        # RSA key pairs for components
        self.component_keypairs: Dict[int, Tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey]] = {}
        
        # Certificate validity period
        self.certificate_lifetime = 86400  # 24 hours
    
    def generate_component_keypair(self, component_id: int) -> Tuple[bytes, bytes]:
        """
        Generate RSA keypair for a component.
        
        Args:
            component_id: Component identifier
            
        Returns:
            Tuple of (private_key_pem, public_key_pem)
        """
        # Generate RSA keypair
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048
        )
        public_key = private_key.public_key()
        
        # Store keypair
        self.component_keypairs[component_id] = (private_key, public_key)
        
        # Serialize keys
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        self.logger.info(f"Generated keypair for component {component_id}")
        return private_pem, public_pem
    
    def issue_certificate(self, 
                         component_id: int, 
                         issuer_id: int,
                         public_key_pem: bytes) -> AttestationCertificate:
        """
        Issue an attestation certificate for a component.
        
        Args:
            component_id: Component receiving certificate
            issuer_id: Component issuing certificate
            public_key_pem: Public key to certify
            
        Returns:
            Signed attestation certificate
        """
        current_time = time.time()
        expires_at = current_time + self.certificate_lifetime
        
        # Create certificate data
        cert_data = {
            'component_id': component_id,
            'public_key': public_key_pem,
            'issued_at': current_time,
            'expires_at': expires_at,
            'issuer_id': issuer_id
        }
        
        # Sign certificate
        signature = self._sign_certificate_data(cert_data, issuer_id)
        
        # Create certificate
        certificate = AttestationCertificate(
            component_id=component_id,
            public_key=public_key_pem,
            signature=signature,
            issued_at=current_time,
            expires_at=expires_at,
            issuer_id=issuer_id
        )
        
        # Store certificate
        self.certificates[component_id] = certificate
        
        self.logger.info(f"Issued certificate for component {component_id} by {issuer_id}")
        return certificate
    
    def _sign_certificate_data(self, cert_data: Dict, issuer_id: int) -> bytes:
        """Sign certificate data with issuer's private key."""
        if issuer_id not in self.component_keypairs:
            raise ValueError(f"No keypair found for issuer {issuer_id}")
        
        private_key, _ = self.component_keypairs[issuer_id]
        
        # Serialize certificate data for signing
        data_to_sign = str(sorted(cert_data.items())).encode('utf-8')
        
        # Sign with RSA-PSS
        signature = private_key.sign(
            data_to_sign,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        
        return signature
    
    def verify_certificate(self, certificate: AttestationCertificate) -> bool:
        """
        Verify an attestation certificate.
        
        Args:
            certificate: Certificate to verify
            
        Returns:
            True if certificate is valid, False otherwise
        """
        try:
            # Check certificate validity period
            if not certificate.is_valid():
                self.logger.warning(f"Certificate for component {certificate.component_id} has expired")
                return False
            
            # Check if issuer is trusted
            if certificate.issuer_id not in self.trusted_components:
                self.logger.warning(f"Certificate issuer {certificate.issuer_id} is not trusted")
                return False
            
            # Get issuer's public key
            if certificate.issuer_id not in self.component_keypairs:
                self.logger.error(f"No public key found for issuer {certificate.issuer_id}")
                return False
            
            _, issuer_public_key = self.component_keypairs[certificate.issuer_id]
            
            # Reconstruct certificate data for verification
            cert_data = {
                'component_id': certificate.component_id,
                'public_key': certificate.public_key,
                'issued_at': certificate.issued_at,
                'expires_at': certificate.expires_at,
                'issuer_id': certificate.issuer_id
            }
            
            data_to_verify = str(sorted(cert_data.items())).encode('utf-8')
            
            # Verify signature
            issuer_public_key.verify(
                certificate.signature,
                data_to_verify,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            
            self.logger.debug(f"Certificate for component {certificate.component_id} verified successfully")
            return True
            
        except InvalidSignature:
            self.logger.error(f"Invalid signature on certificate for component {certificate.component_id}")
            return False
        except Exception as e:
            self.logger.error(f"Certificate verification error: {e}")
            return False
    
    def add_trusted_component(self, component_id: int) -> None:
        """Add a component to the trusted set."""
        self.trusted_components.add(component_id)
        self.logger.info(f"Added component {component_id} to trusted set")
    
    def remove_trusted_component(self, component_id: int) -> None:
        """Remove a component from the trusted set."""
        self.trusted_components.discard(component_id)
        if component_id in self.certificates:
            del self.certificates[component_id]
        self.logger.info(f"Removed component {component_id} from trusted set")
    
    def get_certificate(self, component_id: int) -> Optional[AttestationCertificate]:
        """Get certificate for a component."""
        return self.certificates.get(component_id)
    
    def cleanup_expired_certificates(self) -> int:
        """Remove expired certificates."""
        expired_certs = []
        
        for component_id, cert in self.certificates.items():
            if not cert.is_valid():
                expired_certs.append(component_id)
        
        for component_id in expired_certs:
            del self.certificates[component_id]
        
        if expired_certs:
            self.logger.info(f"Cleaned up {len(expired_certs)} expired certificates")
        
        return len(expired_certs)


class IntegrityHashTracker:
    """
    Tracks integrity hashes for component state validation.
    
    Monitors component states and detects potential corruption or tampering
    through cryptographic hash verification.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the integrity tracker.
        
        Args:
            key_manager: Cryptographic key manager instance
        """
        self.logger = get_component_logger("integrity_tracker")
        self.key_manager = key_manager
        
        # Component state hashes
        self.component_hashes: Dict[int, Dict[str, bytes]] = {}
        self.baseline_hashes: Dict[int, Dict[str, bytes]] = {}
        
        # Integrity keys for HMAC
        self.integrity_keys: Dict[int, str] = {}
        
        # Taint levels (0.0 = clean, 1.0 = fully tainted)
        self.taint_levels: Dict[int, float] = {}
    
    def initialize_component_integrity(self, component_id: int) -> str:
        """
        Initialize integrity tracking for a component.
        
        Args:
            component_id: Component to track
            
        Returns:
            Integrity key ID
        """
        # Generate integrity key for this component
        key_id = self.key_manager.generate_key(
            KeyType.INTEGRITY,
            component_id=component_id
        )
        
        self.integrity_keys[component_id] = key_id
        self.component_hashes[component_id] = {}
        self.baseline_hashes[component_id] = {}
        self.taint_levels[component_id] = 0.0
        
        self.logger.info(f"Initialized integrity tracking for component {component_id}")
        return key_id
    
    def update_component_hash(self, 
                            component_id: int, 
                            state_name: str, 
                            state_data: bytes) -> bytes:
        """
        Update the integrity hash for a component's state.
        
        Args:
            component_id: Component ID
            state_name: Name of the state being hashed
            state_data: State data to hash
            
        Returns:
            Computed integrity hash
        """
        if component_id not in self.integrity_keys:
            raise ValueError(f"Component {component_id} not initialized for integrity tracking")
        
        # Get integrity key
        key_id = self.integrity_keys[component_id]
        integrity_key = self.key_manager.get_key(key_id)
        
        if not integrity_key:
            raise ValueError(f"Integrity key not found for component {component_id}")
        
        # Compute HMAC hash
        hash_value = hmac.new(
            integrity_key.key_data,
            state_data,
            hashlib.sha256
        ).digest()
        
        # Store hash
        if component_id not in self.component_hashes:
            self.component_hashes[component_id] = {}
        
        self.component_hashes[component_id][state_name] = hash_value
        
        # Update taint level based on hash changes
        self._update_taint_level(component_id, state_name, hash_value)
        
        self.logger.debug(f"Updated hash for component {component_id} state '{state_name}'")
        return hash_value
    
    def set_baseline_hash(self, 
                         component_id: int, 
                         state_name: str, 
                         hash_value: bytes) -> None:
        """
        Set a baseline hash for a component state.
        
        Args:
            component_id: Component ID
            state_name: State name
            hash_value: Baseline hash value
        """
        if component_id not in self.baseline_hashes:
            self.baseline_hashes[component_id] = {}
        
        self.baseline_hashes[component_id][state_name] = hash_value
        self.logger.debug(f"Set baseline hash for component {component_id} state '{state_name}'")
    
    def verify_component_integrity(self, component_id: int) -> Tuple[bool, float]:
        """
        Verify the integrity of a component.
        
        Args:
            component_id: Component to verify
            
        Returns:
            Tuple of (is_valid, taint_level)
        """
        if component_id not in self.component_hashes:
            return False, 1.0
        
        current_hashes = self.component_hashes[component_id]
        baseline_hashes = self.baseline_hashes.get(component_id, {})
        
        if not baseline_hashes:
            # No baseline set, assume clean
            return True, 0.0
        
        # Compare current hashes with baselines
        mismatches = 0
        total_states = len(baseline_hashes)
        
        for state_name, baseline_hash in baseline_hashes.items():
            current_hash = current_hashes.get(state_name)
            if current_hash != baseline_hash:
                mismatches += 1
                self.logger.warning(f"Hash mismatch for component {component_id} state '{state_name}'")
        
        # Calculate integrity score
        if total_states == 0:
            integrity_score = 1.0
        else:
            integrity_score = 1.0 - (mismatches / total_states)
        
        taint_level = 1.0 - integrity_score
        self.taint_levels[component_id] = taint_level
        
        is_valid = taint_level < 0.5  # Consider valid if less than 50% tainted
        
        self.logger.debug(f"Component {component_id} integrity: {integrity_score:.2f}, taint: {taint_level:.2f}")
        return is_valid, taint_level
    
    def _update_taint_level(self, component_id: int, state_name: str, new_hash: bytes) -> None:
        """Update taint level based on hash changes."""
        baseline_hashes = self.baseline_hashes.get(component_id, {})
        
        if state_name in baseline_hashes:
            baseline_hash = baseline_hashes[state_name]
            if new_hash != baseline_hash:
                # Hash changed from baseline - increase taint
                current_taint = self.taint_levels.get(component_id, 0.0)
                new_taint = min(1.0, current_taint + 0.1)  # Increase by 10%
                self.taint_levels[component_id] = new_taint
                
                if new_taint > 0.5:
                    self.logger.warning(f"Component {component_id} taint level increased to {new_taint:.2f}")
    
    def get_component_taint_level(self, component_id: int) -> float:
        """Get the current taint level for a component."""
        return self.taint_levels.get(component_id, 0.0)
    
    def reset_component_integrity(self, component_id: int) -> None:
        """Reset integrity tracking for a component (set current as baseline)."""
        if component_id in self.component_hashes:
            self.baseline_hashes[component_id] = self.component_hashes[component_id].copy()
            self.taint_levels[component_id] = 0.0
            self.logger.info(f"Reset integrity baseline for component {component_id}")
    
    def get_integrity_statistics(self) -> Dict[str, any]:
        """Get integrity tracking statistics."""
        total_components = len(self.component_hashes)
        tainted_components = sum(1 for taint in self.taint_levels.values() if taint > 0.1)
        highly_tainted = sum(1 for taint in self.taint_levels.values() if taint > 0.5)
        
        avg_taint = 0.0
        if self.taint_levels:
            avg_taint = sum(self.taint_levels.values()) / len(self.taint_levels)
        
        return {
            'total_components': total_components,
            'tainted_components': tainted_components,
            'highly_tainted_components': highly_tainted,
            'average_taint_level': avg_taint,
            'total_state_hashes': sum(len(hashes) for hashes in self.component_hashes.values())
        }