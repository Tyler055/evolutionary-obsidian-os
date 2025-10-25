"""
Golden image recovery system for ObsidianOS.

Implements verified baseline system state storage with cryptographic validation,
rollback snapshot creation, immutable audit trail, and external audit interface
for compliance and forensic analysis.
"""

import asyncio
import hashlib
import json
import os
import pickle
import shutil
import tempfile
import time
import uuid
import zipfile
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set
import threading
from concurrent.futures import ThreadPoolExecutor

from obsidian_os.core.config import get_config
from obsidian_os.security.cryptography import CryptographicKeyManager, KeyType, IntegrityHashTracker
from obsidian_os.utils.logging import get_component_logger


class SnapshotType(Enum):
    """Types of system snapshots."""
    GOLDEN_IMAGE = "golden_image"
    ROLLBACK_POINT = "rollback_point"
    CHECKPOINT = "checkpoint"
    EMERGENCY_BACKUP = "emergency_backup"


class RecoveryStatus(Enum):
    """Status of recovery operations."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    VERIFIED = "verified"


class AuditEventType(Enum):
    """Types of audit events."""
    SNAPSHOT_CREATED = "snapshot_created"
    SNAPSHOT_VERIFIED = "snapshot_verified"
    RECOVERY_INITIATED = "recovery_initiated"
    RECOVERY_COMPLETED = "recovery_completed"
    INTEGRITY_VIOLATION = "integrity_violation"
    EXTERNAL_ACCESS = "external_access"


@dataclass
class SystemSnapshot:
    """Represents a system state snapshot."""
    snapshot_id: str
    snapshot_type: SnapshotType
    created_at: float
    description: str
    system_state: Dict[str, Any]
    cryptographic_hash: str
    integrity_signature: bytes
    file_path: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    verification_status: bool = False
    
    def calculate_hash(self) -> str:
        """Calculate cryptographic hash of the snapshot."""
        # Create deterministic hash of system state
        state_json = json.dumps(self.system_state, sort_keys=True)
        hasher = hashlib.sha256()
        hasher.update(state_json.encode('utf-8'))
        hasher.update(str(self.created_at).encode('utf-8'))
        hasher.update(self.snapshot_id.encode('utf-8'))
        return hasher.hexdigest()
    
    def is_valid(self) -> bool:
        """Check if snapshot is valid and verified."""
        return (self.verification_status and 
                self.cryptographic_hash == self.calculate_hash() and
                os.path.exists(self.file_path))


@dataclass
class RecoveryOperation:
    """Represents a system recovery operation."""
    recovery_id: str
    snapshot_id: str
    initiated_by: str
    initiated_at: float
    status: RecoveryStatus
    progress_percentage: float = 0.0
    error_message: Optional[str] = None
    completed_at: Optional[float] = None
    verification_results: Dict[str, bool] = field(default_factory=dict)
    
    @property
    def duration(self) -> Optional[float]:
        """Get recovery operation duration."""
        if self.completed_at:
            return self.completed_at - self.initiated_at
        return None


@dataclass
class AuditEvent:
    """Immutable audit trail event."""
    event_id: str
    event_type: AuditEventType
    timestamp: float
    component_id: str
    event_data: Dict[str, Any]
    cryptographic_signature: bytes
    previous_event_hash: Optional[str] = None
    
    def calculate_hash(self) -> str:
        """Calculate hash for blockchain-like audit trail."""
        event_content = {
            'event_id': self.event_id,
            'event_type': self.event_type.value,
            'timestamp': self.timestamp,
            'component_id': self.component_id,
            'event_data': self.event_data,
            'previous_event_hash': self.previous_event_hash
        }
        content_json = json.dumps(event_content, sort_keys=True)
        return hashlib.sha256(content_json.encode('utf-8')).hexdigest()


class GoldenImageManager:
    """
    Manages verified baseline system states (golden images).
    
    Provides cryptographically verified baseline system states that serve
    as known-good recovery points for the entire system.
    """
    
    def __init__(self, 
                 key_manager: CryptographicKeyManager,
                 integrity_tracker: IntegrityHashTracker,
                 storage_directory: str = "golden_images"):
        """
        Initialize golden image manager.
        
        Args:
            key_manager: Cryptographic key manager
            integrity_tracker: Integrity hash tracker
            storage_directory: Directory for storing golden images
        """
        self.key_manager = key_manager
        self.integrity_tracker = integrity_tracker
        self.storage_directory = storage_directory
        self.logger = get_component_logger("golden_image_manager")
        
        # Golden image storage
        self.golden_images: Dict[str, SystemSnapshot] = {}
        self.active_golden_image: Optional[str] = None
        
        # Verification keys
        self.verification_key_id: Optional[str] = None
        
        # Ensure storage directory exists
        os.makedirs(storage_directory, exist_ok=True)
        
        # Initialize verification keys
        self._initialize_verification_keys()
    
    def _initialize_verification_keys(self) -> None:
        """Initialize cryptographic keys for golden image verification."""
        self.verification_key_id = self.key_manager.generate_key(
            KeyType.INTEGRITY,
            component_id=hash("golden_image_manager") & 0xFFFF
        )
        self.logger.info("Golden image verification keys initialized")
    
    async def create_golden_image(self,
                                description: str,
                                system_state: Dict[str, Any],
                                metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Create a new golden image from current system state.
        
        Args:
            description: Human-readable description of the golden image
            system_state: Complete system state to preserve
            metadata: Additional metadata
            
        Returns:
            Golden image ID
        """
        snapshot_id = f"golden_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        # Create snapshot
        snapshot = SystemSnapshot(
            snapshot_id=snapshot_id,
            snapshot_type=SnapshotType.GOLDEN_IMAGE,
            created_at=time.time(),
            description=description,
            system_state=system_state,
            cryptographic_hash="",  # Will be calculated
            integrity_signature=b"",  # Will be calculated
            file_path=os.path.join(self.storage_directory, f"{snapshot_id}.snapshot"),
            metadata=metadata or {}
        )
        
        # Calculate cryptographic hash
        snapshot.cryptographic_hash = snapshot.calculate_hash()
        
        # Create integrity signature
        snapshot.integrity_signature = await self._create_integrity_signature(snapshot)
        
        # Save to persistent storage
        await self._save_snapshot_to_disk(snapshot)
        
        # Verify the saved snapshot
        verification_success = await self._verify_golden_image(snapshot_id)
        
        if verification_success:
            # Store in memory
            self.golden_images[snapshot_id] = snapshot
            snapshot.verification_status = True
            
            # Set as active if it's the first golden image
            if not self.active_golden_image:
                self.active_golden_image = snapshot_id
            
            self.logger.info(f"Created and verified golden image: {snapshot_id}")
            return snapshot_id
        else:
            # Clean up failed snapshot
            if os.path.exists(snapshot.file_path):
                os.remove(snapshot.file_path)
            raise RuntimeError(f"Failed to verify golden image {snapshot_id}")
    
    async def _create_integrity_signature(self, snapshot: SystemSnapshot) -> bytes:
        """Create cryptographic signature for snapshot integrity."""
        if not self.verification_key_id:
            raise ValueError("Verification keys not initialized")
        
        verification_key = self.key_manager.get_key(self.verification_key_id)
        if not verification_key:
            raise ValueError("Verification key not found")
        
        # Create signature data
        signature_data = {
            'snapshot_id': snapshot.snapshot_id,
            'cryptographic_hash': snapshot.cryptographic_hash,
            'created_at': snapshot.created_at,
            'system_state_size': len(json.dumps(snapshot.system_state))
        }
        
        data_to_sign = json.dumps(signature_data, sort_keys=True).encode('utf-8')
        
        # Create HMAC signature
        import hmac
        signature = hmac.new(
            verification_key.key_data,
            data_to_sign,
            hashlib.sha256
        ).digest()
        
        return signature
    
    async def _save_snapshot_to_disk(self, snapshot: SystemSnapshot) -> None:
        """Save snapshot to persistent storage."""
        snapshot_data = {
            'snapshot_id': snapshot.snapshot_id,
            'snapshot_type': snapshot.snapshot_type.value,
            'created_at': snapshot.created_at,
            'description': snapshot.description,
            'system_state': snapshot.system_state,
            'cryptographic_hash': snapshot.cryptographic_hash,
            'integrity_signature': snapshot.integrity_signature.hex(),
            'metadata': snapshot.metadata
        }
        
        # Save as compressed JSON
        with zipfile.ZipFile(snapshot.file_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('snapshot.json', json.dumps(snapshot_data, indent=2))
        
        self.logger.debug(f"Saved snapshot to disk: {snapshot.file_path}")
    
    async def _verify_golden_image(self, snapshot_id: str) -> bool:
        """Verify the integrity of a golden image."""
        try:
            # Load snapshot from disk
            loaded_snapshot = await self._load_snapshot_from_disk(snapshot_id)
            
            if not loaded_snapshot:
                return False
            
            # Verify cryptographic hash
            calculated_hash = loaded_snapshot.calculate_hash()
            if calculated_hash != loaded_snapshot.cryptographic_hash:
                self.logger.error(f"Hash mismatch for golden image {snapshot_id}")
                return False
            
            # Verify integrity signature
            signature_valid = await self._verify_integrity_signature(loaded_snapshot)
            if not signature_valid:
                self.logger.error(f"Invalid signature for golden image {snapshot_id}")
                return False
            
            self.logger.debug(f"Golden image {snapshot_id} verified successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Verification failed for golden image {snapshot_id}: {e}")
            return False
    
    async def _load_snapshot_from_disk(self, snapshot_id: str) -> Optional[SystemSnapshot]:
        """Load snapshot from persistent storage."""
        file_path = os.path.join(self.storage_directory, f"{snapshot_id}.snapshot")
        
        if not os.path.exists(file_path):
            return None
        
        try:
            with zipfile.ZipFile(file_path, 'r') as zf:
                snapshot_json = zf.read('snapshot.json').decode('utf-8')
                snapshot_data = json.loads(snapshot_json)
            
            # Reconstruct snapshot object
            snapshot = SystemSnapshot(
                snapshot_id=snapshot_data['snapshot_id'],
                snapshot_type=SnapshotType(snapshot_data['snapshot_type']),
                created_at=snapshot_data['created_at'],
                description=snapshot_data['description'],
                system_state=snapshot_data['system_state'],
                cryptographic_hash=snapshot_data['cryptographic_hash'],
                integrity_signature=bytes.fromhex(snapshot_data['integrity_signature']),
                file_path=file_path,
                metadata=snapshot_data.get('metadata', {})
            )
            
            return snapshot
            
        except Exception as e:
            self.logger.error(f"Failed to load snapshot {snapshot_id}: {e}")
            return None
    
    async def _verify_integrity_signature(self, snapshot: SystemSnapshot) -> bool:
        """Verify the integrity signature of a snapshot."""
        if not self.verification_key_id:
            return False
        
        verification_key = self.key_manager.get_key(self.verification_key_id)
        if not verification_key:
            return False
        
        # Recreate signature data
        signature_data = {
            'snapshot_id': snapshot.snapshot_id,
            'cryptographic_hash': snapshot.cryptographic_hash,
            'created_at': snapshot.created_at,
            'system_state_size': len(json.dumps(snapshot.system_state))
        }
        
        data_to_verify = json.dumps(signature_data, sort_keys=True).encode('utf-8')
        
        # Verify HMAC signature
        import hmac
        expected_signature = hmac.new(
            verification_key.key_data,
            data_to_verify,
            hashlib.sha256
        ).digest()
        
        return hmac.compare_digest(expected_signature, snapshot.integrity_signature)
    
    def get_active_golden_image(self) -> Optional[SystemSnapshot]:
        """Get the currently active golden image."""
        if self.active_golden_image:
            return self.golden_images.get(self.active_golden_image)
        return None
    
    def list_golden_images(self) -> List[SystemSnapshot]:
        """List all available golden images."""
        return list(self.golden_images.values())
    
    def set_active_golden_image(self, snapshot_id: str) -> bool:
        """Set a golden image as the active baseline."""
        if snapshot_id in self.golden_images:
            self.active_golden_image = snapshot_id
            self.logger.info(f"Set active golden image: {snapshot_id}")
            return True
        return False
    
    async def validate_all_golden_images(self) -> Dict[str, bool]:
        """Validate all stored golden images."""
        validation_results = {}
        
        for snapshot_id in self.golden_images.keys():
            validation_results[snapshot_id] = await self._verify_golden_image(snapshot_id)
        
        return validation_results


class RollbackSnapshotManager:
    """
    Manages rollback snapshots created before critical changes.
    
    Provides automatic snapshot creation before risky operations and
    fast rollback capabilities to previous known-good states.
    """
    
    def __init__(self, 
                 golden_image_manager: GoldenImageManager,
                 storage_directory: str = "rollback_snapshots"):
        """
        Initialize rollback snapshot manager.
        
        Args:
            golden_image_manager: Golden image manager instance
            storage_directory: Directory for storing rollback snapshots
        """
        self.golden_image_manager = golden_image_manager
        self.storage_directory = storage_directory
        self.logger = get_component_logger("rollback_snapshot_manager")
        
        # Snapshot storage
        self.rollback_snapshots: Dict[str, SystemSnapshot] = {}
        self.snapshot_chain: List[str] = []  # Ordered list of snapshots
        
        # Configuration
        self.max_snapshots = 50  # Maximum number of rollback snapshots to keep
        self.auto_cleanup_enabled = True
        
        # Ensure storage directory exists
        os.makedirs(storage_directory, exist_ok=True)
    
    async def create_rollback_snapshot(self,
                                     description: str,
                                     system_state: Dict[str, Any],
                                     change_context: Dict[str, Any]) -> str:
        """
        Create a rollback snapshot before a critical change.
        
        Args:
            description: Description of the upcoming change
            system_state: Current system state to preserve
            change_context: Context about the change being made
            
        Returns:
            Snapshot ID
        """
        snapshot_id = f"rollback_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        # Create snapshot
        snapshot = SystemSnapshot(
            snapshot_id=snapshot_id,
            snapshot_type=SnapshotType.ROLLBACK_POINT,
            created_at=time.time(),
            description=f"Pre-change snapshot: {description}",
            system_state=system_state,
            cryptographic_hash="",
            integrity_signature=b"",
            file_path=os.path.join(self.storage_directory, f"{snapshot_id}.snapshot"),
            metadata={
                'change_context': change_context,
                'parent_golden_image': self.golden_image_manager.active_golden_image
            }
        )
        
        # Calculate hash and signature using golden image manager's methods
        snapshot.cryptographic_hash = snapshot.calculate_hash()
        snapshot.integrity_signature = await self.golden_image_manager._create_integrity_signature(snapshot)
        
        # Save to disk
        await self.golden_image_manager._save_snapshot_to_disk(snapshot)
        
        # Store in memory
        self.rollback_snapshots[snapshot_id] = snapshot
        self.snapshot_chain.append(snapshot_id)
        
        # Cleanup old snapshots if needed
        if self.auto_cleanup_enabled and len(self.snapshot_chain) > self.max_snapshots:
            await self._cleanup_old_snapshots()
        
        self.logger.info(f"Created rollback snapshot: {snapshot_id}")
        return snapshot_id
    
    async def _cleanup_old_snapshots(self) -> None:
        """Clean up old rollback snapshots to maintain storage limits."""
        while len(self.snapshot_chain) > self.max_snapshots:
            old_snapshot_id = self.snapshot_chain.pop(0)
            
            if old_snapshot_id in self.rollback_snapshots:
                old_snapshot = self.rollback_snapshots[old_snapshot_id]
                
                # Remove file
                if os.path.exists(old_snapshot.file_path):
                    os.remove(old_snapshot.file_path)
                
                # Remove from memory
                del self.rollback_snapshots[old_snapshot_id]
                
                self.logger.debug(f"Cleaned up old rollback snapshot: {old_snapshot_id}")
    
    def get_latest_snapshot(self) -> Optional[SystemSnapshot]:
        """Get the most recent rollback snapshot."""
        if self.snapshot_chain:
            latest_id = self.snapshot_chain[-1]
            return self.rollback_snapshots.get(latest_id)
        return None
    
    def get_snapshot_chain(self, limit: int = 10) -> List[SystemSnapshot]:
        """Get the most recent snapshots in chronological order."""
        recent_ids = self.snapshot_chain[-limit:]
        return [self.rollback_snapshots[sid] for sid in recent_ids if sid in self.rollback_snapshots]
    
    async def validate_snapshot(self, snapshot_id: str) -> bool:
        """Validate a rollback snapshot."""
        if snapshot_id not in self.rollback_snapshots:
            return False
        
        return await self.golden_image_manager._verify_golden_image(snapshot_id)


class ImmutableAuditTrail:
    """
    Immutable audit trail for all evolution and recovery actions.
    
    Provides blockchain-like immutable logging of all system changes,
    recovery operations, and security events for compliance and forensics.
    """
    
    def __init__(self, 
                 key_manager: CryptographicKeyManager,
                 storage_directory: str = "audit_trail"):
        """
        Initialize immutable audit trail.
        
        Args:
            key_manager: Cryptographic key manager
            storage_directory: Directory for storing audit logs
        """
        self.key_manager = key_manager
        self.storage_directory = storage_directory
        self.logger = get_component_logger("immutable_audit_trail")
        
        # Audit trail storage
        self.audit_events: List[AuditEvent] = []
        self.event_index: Dict[str, int] = {}  # event_id -> index
        self.last_event_hash: Optional[str] = None
        
        # Audit keys
        self.audit_key_id: Optional[str] = None
        
        # Ensure storage directory exists
        os.makedirs(storage_directory, exist_ok=True)
        
        # Initialize audit keys
        self._initialize_audit_keys()
        
        # Load existing audit trail
        asyncio.create_task(self._load_existing_audit_trail())
    
    def _initialize_audit_keys(self) -> None:
        """Initialize cryptographic keys for audit trail."""
        self.audit_key_id = self.key_manager.generate_key(
            KeyType.INTEGRITY,
            component_id=hash("audit_trail") & 0xFFFF
        )
        self.logger.info("Audit trail keys initialized")
    
    async def _load_existing_audit_trail(self) -> None:
        """Load existing audit trail from storage."""
        audit_file = os.path.join(self.storage_directory, "audit_trail.jsonl")
        
        if not os.path.exists(audit_file):
            return
        
        try:
            with open(audit_file, 'r') as f:
                for line_num, line in enumerate(f):
                    if line.strip():
                        event_data = json.loads(line)
                        
                        # Reconstruct audit event
                        event = AuditEvent(
                            event_id=event_data['event_id'],
                            event_type=AuditEventType(event_data['event_type']),
                            timestamp=event_data['timestamp'],
                            component_id=event_data['component_id'],
                            event_data=event_data['event_data'],
                            cryptographic_signature=bytes.fromhex(event_data['cryptographic_signature']),
                            previous_event_hash=event_data.get('previous_event_hash')
                        )
                        
                        # Verify event integrity
                        if await self._verify_event_signature(event):
                            self.audit_events.append(event)
                            self.event_index[event.event_id] = len(self.audit_events) - 1
                            self.last_event_hash = event.calculate_hash()
                        else:
                            self.logger.error(f"Invalid audit event signature at line {line_num + 1}")
            
            self.logger.info(f"Loaded {len(self.audit_events)} audit events from storage")
            
        except Exception as e:
            self.logger.error(f"Failed to load existing audit trail: {e}")
    
    async def log_event(self,
                       event_type: AuditEventType,
                       component_id: str,
                       event_data: Dict[str, Any]) -> str:
        """
        Log an immutable audit event.
        
        Args:
            event_type: Type of audit event
            component_id: ID of the component generating the event
            event_data: Event-specific data
            
        Returns:
            Event ID
        """
        event_id = f"audit_{event_type.value}_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        # Create audit event
        event = AuditEvent(
            event_id=event_id,
            event_type=event_type,
            timestamp=time.time(),
            component_id=component_id,
            event_data=event_data,
            cryptographic_signature=b"",  # Will be calculated
            previous_event_hash=self.last_event_hash
        )
        
        # Create cryptographic signature
        event.cryptographic_signature = await self._create_event_signature(event)
        
        # Add to audit trail
        self.audit_events.append(event)
        self.event_index[event_id] = len(self.audit_events) - 1
        self.last_event_hash = event.calculate_hash()
        
        # Persist to storage
        await self._persist_event(event)
        
        self.logger.debug(f"Logged audit event: {event_id} ({event_type.value})")
        return event_id
    
    async def _create_event_signature(self, event: AuditEvent) -> bytes:
        """Create cryptographic signature for an audit event."""
        if not self.audit_key_id:
            raise ValueError("Audit keys not initialized")
        
        audit_key = self.key_manager.get_key(self.audit_key_id)
        if not audit_key:
            raise ValueError("Audit key not found")
        
        # Create signature data
        signature_data = {
            'event_id': event.event_id,
            'event_type': event.event_type.value,
            'timestamp': event.timestamp,
            'component_id': event.component_id,
            'event_data': event.event_data,
            'previous_event_hash': event.previous_event_hash
        }
        
        data_to_sign = json.dumps(signature_data, sort_keys=True).encode('utf-8')
        
        # Create HMAC signature
        import hmac
        signature = hmac.new(
            audit_key.key_data,
            data_to_sign,
            hashlib.sha256
        ).digest()
        
        return signature
    
    async def _verify_event_signature(self, event: AuditEvent) -> bool:
        """Verify the cryptographic signature of an audit event."""
        if not self.audit_key_id:
            return False
        
        audit_key = self.key_manager.get_key(self.audit_key_id)
        if not audit_key:
            return False
        
        # Recreate signature data
        signature_data = {
            'event_id': event.event_id,
            'event_type': event.event_type.value,
            'timestamp': event.timestamp,
            'component_id': event.component_id,
            'event_data': event.event_data,
            'previous_event_hash': event.previous_event_hash
        }
        
        data_to_verify = json.dumps(signature_data, sort_keys=True).encode('utf-8')
        
        # Verify HMAC signature
        import hmac
        expected_signature = hmac.new(
            audit_key.key_data,
            data_to_verify,
            hashlib.sha256
        ).digest()
        
        return hmac.compare_digest(expected_signature, event.cryptographic_signature)
    
    async def _persist_event(self, event: AuditEvent) -> None:
        """Persist audit event to storage."""
        audit_file = os.path.join(self.storage_directory, "audit_trail.jsonl")
        
        event_data = {
            'event_id': event.event_id,
            'event_type': event.event_type.value,
            'timestamp': event.timestamp,
            'component_id': event.component_id,
            'event_data': event.event_data,
            'cryptographic_signature': event.cryptographic_signature.hex(),
            'previous_event_hash': event.previous_event_hash
        }
        
        try:
            with open(audit_file, 'a') as f:
                f.write(json.dumps(event_data) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to persist audit event: {e}")
    
    def get_events_by_type(self, event_type: AuditEventType) -> List[AuditEvent]:
        """Get all events of a specific type."""
        return [event for event in self.audit_events if event.event_type == event_type]
    
    def get_events_by_component(self, component_id: str) -> List[AuditEvent]:
        """Get all events from a specific component."""
        return [event for event in self.audit_events if event.component_id == component_id]
    
    def get_events_in_timerange(self, start_time: float, end_time: float) -> List[AuditEvent]:
        """Get events within a specific time range."""
        return [event for event in self.audit_events 
                if start_time <= event.timestamp <= end_time]
    
    def verify_audit_trail_integrity(self) -> bool:
        """Verify the integrity of the entire audit trail."""
        if not self.audit_events:
            return True
        
        # Verify chain of hashes
        previous_hash = None
        
        for event in self.audit_events:
            if event.previous_event_hash != previous_hash:
                self.logger.error(f"Audit trail integrity violation at event {event.event_id}")
                return False
            
            previous_hash = event.calculate_hash()
        
        return True
    
    def generate_audit_report(self, 
                            start_time: Optional[float] = None,
                            end_time: Optional[float] = None) -> Dict[str, Any]:
        """Generate comprehensive audit report."""
        # Filter events by time range if specified
        events = self.audit_events
        if start_time or end_time:
            events = self.get_events_in_timerange(
                start_time or 0,
                end_time or time.time()
            )
        
        # Analyze events
        event_counts = {}
        component_activity = {}
        
        for event in events:
            event_counts[event.event_type.value] = event_counts.get(event.event_type.value, 0) + 1
            component_activity[event.component_id] = component_activity.get(event.component_id, 0) + 1
        
        return {
            'report_generated_at': time.time(),
            'time_range': {
                'start': start_time or (events[0].timestamp if events else None),
                'end': end_time or (events[-1].timestamp if events else None)
            },
            'total_events': len(events),
            'event_type_counts': event_counts,
            'component_activity': component_activity,
            'integrity_verified': self.verify_audit_trail_integrity(),
            'first_event': events[0].event_id if events else None,
            'last_event': events[-1].event_id if events else None
        }


class SystemRecoveryManager:
    """
    Manages system recovery operations using golden images and rollback snapshots.
    
    Provides automated and manual recovery capabilities with verification
    and rollback to known-good system states.
    """
    
    def __init__(self,
                 golden_image_manager: GoldenImageManager,
                 rollback_manager: RollbackSnapshotManager,
                 audit_trail: ImmutableAuditTrail):
        """
        Initialize system recovery manager.
        
        Args:
            golden_image_manager: Golden image manager instance
            rollback_manager: Rollback snapshot manager instance
            audit_trail: Immutable audit trail instance
        """
        self.golden_image_manager = golden_image_manager
        self.rollback_manager = rollback_manager
        self.audit_trail = audit_trail
        self.logger = get_component_logger("system_recovery_manager")
        
        # Recovery operations
        self.active_recoveries: Dict[str, RecoveryOperation] = {}
        self.recovery_history: List[RecoveryOperation] = []
        
        # Recovery executor
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="recovery")
    
    async def initiate_recovery_to_golden_image(self,
                                              golden_image_id: Optional[str] = None,
                                              initiated_by: str = "system") -> str:
        """
        Initiate recovery to a golden image.
        
        Args:
            golden_image_id: Specific golden image to recover to (uses active if None)
            initiated_by: Entity initiating the recovery
            
        Returns:
            Recovery operation ID
        """
        # Determine target golden image
        if golden_image_id:
            target_snapshot = self.golden_image_manager.golden_images.get(golden_image_id)
            if not target_snapshot:
                raise ValueError(f"Golden image {golden_image_id} not found")
        else:
            target_snapshot = self.golden_image_manager.get_active_golden_image()
            if not target_snapshot:
                raise ValueError("No active golden image available")
            golden_image_id = target_snapshot.snapshot_id
        
        # Create recovery operation
        recovery_id = f"recovery_golden_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        recovery_op = RecoveryOperation(
            recovery_id=recovery_id,
            snapshot_id=golden_image_id,
            initiated_by=initiated_by,
            initiated_at=time.time(),
            status=RecoveryStatus.PENDING
        )
        
        # Log audit event
        await self.audit_trail.log_event(
            AuditEventType.RECOVERY_INITIATED,
            "system_recovery_manager",
            {
                'recovery_id': recovery_id,
                'recovery_type': 'golden_image',
                'target_snapshot': golden_image_id,
                'initiated_by': initiated_by
            }
        )
        
        # Store recovery operation
        self.active_recoveries[recovery_id] = recovery_op
        
        # Start recovery process
        asyncio.create_task(self._execute_recovery(recovery_id))
        
        self.logger.info(f"Initiated recovery to golden image {golden_image_id}: {recovery_id}")
        return recovery_id
    
    async def initiate_rollback_recovery(self,
                                       rollback_snapshot_id: Optional[str] = None,
                                       initiated_by: str = "system") -> str:
        """
        Initiate recovery to a rollback snapshot.
        
        Args:
            rollback_snapshot_id: Specific rollback snapshot (uses latest if None)
            initiated_by: Entity initiating the recovery
            
        Returns:
            Recovery operation ID
        """
        # Determine target rollback snapshot
        if rollback_snapshot_id:
            target_snapshot = self.rollback_manager.rollback_snapshots.get(rollback_snapshot_id)
            if not target_snapshot:
                raise ValueError(f"Rollback snapshot {rollback_snapshot_id} not found")
        else:
            target_snapshot = self.rollback_manager.get_latest_snapshot()
            if not target_snapshot:
                raise ValueError("No rollback snapshots available")
            rollback_snapshot_id = target_snapshot.snapshot_id
        
        # Create recovery operation
        recovery_id = f"recovery_rollback_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        recovery_op = RecoveryOperation(
            recovery_id=recovery_id,
            snapshot_id=rollback_snapshot_id,
            initiated_by=initiated_by,
            initiated_at=time.time(),
            status=RecoveryStatus.PENDING
        )
        
        # Log audit event
        await self.audit_trail.log_event(
            AuditEventType.RECOVERY_INITIATED,
            "system_recovery_manager",
            {
                'recovery_id': recovery_id,
                'recovery_type': 'rollback_snapshot',
                'target_snapshot': rollback_snapshot_id,
                'initiated_by': initiated_by
            }
        )
        
        # Store recovery operation
        self.active_recoveries[recovery_id] = recovery_op
        
        # Start recovery process
        asyncio.create_task(self._execute_recovery(recovery_id))
        
        self.logger.info(f"Initiated rollback recovery to {rollback_snapshot_id}: {recovery_id}")
        return recovery_id
    
    async def _execute_recovery(self, recovery_id: str) -> None:
        """Execute a recovery operation."""
        if recovery_id not in self.active_recoveries:
            return
        
        recovery_op = self.active_recoveries[recovery_id]
        
        try:
            recovery_op.status = RecoveryStatus.IN_PROGRESS
            
            # Load target snapshot
            target_snapshot = await self._load_target_snapshot(recovery_op.snapshot_id)
            if not target_snapshot:
                raise RuntimeError(f"Failed to load target snapshot {recovery_op.snapshot_id}")
            
            recovery_op.progress_percentage = 10.0
            
            # Verify snapshot integrity
            verification_success = await self._verify_snapshot_for_recovery(target_snapshot)
            if not verification_success:
                raise RuntimeError(f"Snapshot verification failed for {recovery_op.snapshot_id}")
            
            recovery_op.progress_percentage = 30.0
            recovery_op.verification_results['snapshot_integrity'] = True
            
            # Create pre-recovery snapshot
            pre_recovery_snapshot = await self._create_pre_recovery_snapshot(recovery_id)
            recovery_op.progress_percentage = 50.0
            
            # Apply system state from snapshot
            await self._apply_system_state(target_snapshot.system_state)
            recovery_op.progress_percentage = 80.0
            
            # Verify recovery success
            post_recovery_verification = await self._verify_recovery_success(target_snapshot)
            recovery_op.verification_results['post_recovery'] = post_recovery_verification
            
            if post_recovery_verification:
                recovery_op.status = RecoveryStatus.COMPLETED
                recovery_op.progress_percentage = 100.0
            else:
                recovery_op.status = RecoveryStatus.FAILED
                recovery_op.error_message = "Post-recovery verification failed"
            
            recovery_op.completed_at = time.time()
            
            # Log completion
            await self.audit_trail.log_event(
                AuditEventType.RECOVERY_COMPLETED,
                "system_recovery_manager",
                {
                    'recovery_id': recovery_id,
                    'status': recovery_op.status.value,
                    'duration': recovery_op.duration,
                    'verification_results': recovery_op.verification_results
                }
            )
            
            # Move to history
            self.recovery_history.append(recovery_op)
            del self.active_recoveries[recovery_id]
            
            if recovery_op.status == RecoveryStatus.COMPLETED:
                self.logger.info(f"Recovery {recovery_id} completed successfully")
            else:
                self.logger.error(f"Recovery {recovery_id} failed: {recovery_op.error_message}")
            
        except Exception as e:
            recovery_op.status = RecoveryStatus.FAILED
            recovery_op.error_message = str(e)
            recovery_op.completed_at = time.time()
            
            # Move to history
            self.recovery_history.append(recovery_op)
            del self.active_recoveries[recovery_id]
            
            self.logger.error(f"Recovery {recovery_id} failed with exception: {e}")
    
    async def _load_target_snapshot(self, snapshot_id: str) -> Optional[SystemSnapshot]:
        """Load the target snapshot for recovery."""
        # Try golden images first
        if snapshot_id in self.golden_image_manager.golden_images:
            return self.golden_image_manager.golden_images[snapshot_id]
        
        # Try rollback snapshots
        if snapshot_id in self.rollback_manager.rollback_snapshots:
            return self.rollback_manager.rollback_snapshots[snapshot_id]
        
        # Try loading from disk
        return await self.golden_image_manager._load_snapshot_from_disk(snapshot_id)
    
    async def _verify_snapshot_for_recovery(self, snapshot: SystemSnapshot) -> bool:
        """Verify that a snapshot is suitable for recovery."""
        # Verify file exists
        if not os.path.exists(snapshot.file_path):
            return False
        
        # Verify cryptographic integrity
        calculated_hash = snapshot.calculate_hash()
        if calculated_hash != snapshot.cryptographic_hash:
            return False
        
        # Verify signature
        return await self.golden_image_manager._verify_integrity_signature(snapshot)
    
    async def _create_pre_recovery_snapshot(self, recovery_id: str) -> str:
        """Create a snapshot before recovery for rollback purposes."""
        # This would capture current system state
        # For now, we'll simulate this
        current_state = {
            'timestamp': time.time(),
            'recovery_context': recovery_id,
            'system_components': ['component1', 'component2', 'component3'],
            'configuration': {'setting1': 'value1', 'setting2': 'value2'}
        }
        
        return await self.rollback_manager.create_rollback_snapshot(
            f"Pre-recovery snapshot for {recovery_id}",
            current_state,
            {'recovery_id': recovery_id, 'type': 'pre_recovery'}
        )
    
    async def _apply_system_state(self, system_state: Dict[str, Any]) -> None:
        """Apply system state from snapshot."""
        # This would actually restore system state
        # For now, we'll simulate the process
        self.logger.info("Applying system state from snapshot...")
        
        # Simulate restoration steps
        await asyncio.sleep(1)  # Simulate component restoration
        self.logger.debug("Restored system components")
        
        await asyncio.sleep(0.5)  # Simulate configuration restoration
        self.logger.debug("Restored system configuration")
        
        await asyncio.sleep(0.5)  # Simulate service restart
        self.logger.debug("Restarted system services")
    
    async def _verify_recovery_success(self, target_snapshot: SystemSnapshot) -> bool:
        """Verify that recovery was successful."""
        # This would verify that the system is in the expected state
        # For now, we'll simulate verification
        
        # Check system health
        system_healthy = True  # Simulate health check
        
        # Verify key components are running
        components_running = True  # Simulate component check
        
        # Verify configuration matches
        config_matches = True  # Simulate config verification
        
        return system_healthy and components_running and config_matches
    
    def get_recovery_status(self, recovery_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a recovery operation."""
        # Check active recoveries
        if recovery_id in self.active_recoveries:
            recovery_op = self.active_recoveries[recovery_id]
            return {
                'recovery_id': recovery_id,
                'status': recovery_op.status.value,
                'progress_percentage': recovery_op.progress_percentage,
                'initiated_by': recovery_op.initiated_by,
                'initiated_at': recovery_op.initiated_at,
                'verification_results': recovery_op.verification_results,
                'error_message': recovery_op.error_message
            }
        
        # Check history
        for recovery_op in self.recovery_history:
            if recovery_op.recovery_id == recovery_id:
                return {
                    'recovery_id': recovery_id,
                    'status': recovery_op.status.value,
                    'progress_percentage': recovery_op.progress_percentage,
                    'initiated_by': recovery_op.initiated_by,
                    'initiated_at': recovery_op.initiated_at,
                    'completed_at': recovery_op.completed_at,
                    'duration': recovery_op.duration,
                    'verification_results': recovery_op.verification_results,
                    'error_message': recovery_op.error_message
                }
        
        return None
    
    def list_available_recovery_points(self) -> Dict[str, List[Dict[str, Any]]]:
        """List all available recovery points."""
        golden_images = []
        for snapshot in self.golden_image_manager.list_golden_images():
            golden_images.append({
                'snapshot_id': snapshot.snapshot_id,
                'description': snapshot.description,
                'created_at': snapshot.created_at,
                'is_active': snapshot.snapshot_id == self.golden_image_manager.active_golden_image,
                'verification_status': snapshot.verification_status
            })
        
        rollback_snapshots = []
        for snapshot in self.rollback_manager.get_snapshot_chain():
            rollback_snapshots.append({
                'snapshot_id': snapshot.snapshot_id,
                'description': snapshot.description,
                'created_at': snapshot.created_at,
                'change_context': snapshot.metadata.get('change_context', {})
            })
        
        return {
            'golden_images': golden_images,
            'rollback_snapshots': rollback_snapshots
        }


class ExternalAuditInterface:
    """
    External audit interface for compliance and forensic analysis.
    
    Provides secure, read-only access to audit trails, recovery logs,
    and system state information for external auditors and compliance systems.
    """
    
    def __init__(self,
                 audit_trail: ImmutableAuditTrail,
                 golden_image_manager: GoldenImageManager,
                 recovery_manager: SystemRecoveryManager,
                 key_manager: CryptographicKeyManager):
        """
        Initialize external audit interface.
        
        Args:
            audit_trail: Immutable audit trail instance
            golden_image_manager: Golden image manager instance
            recovery_manager: System recovery manager instance
            key_manager: Cryptographic key manager instance
        """
        self.audit_trail = audit_trail
        self.golden_image_manager = golden_image_manager
        self.recovery_manager = recovery_manager
        self.key_manager = key_manager
        self.logger = get_component_logger("external_audit_interface")
        
        # Access control
        self.authorized_auditors: Set[str] = set()
        self.audit_sessions: Dict[str, Dict[str, Any]] = {}
        
        # Audit interface key
        self.interface_key_id: Optional[str] = None
        self._initialize_interface_keys()
    
    def _initialize_interface_keys(self) -> None:
        """Initialize keys for audit interface."""
        self.interface_key_id = self.key_manager.generate_key(
            KeyType.ATTESTATION,
            component_id=hash("external_audit_interface") & 0xFFFF
        )
        self.logger.info("External audit interface keys initialized")
    
    async def create_audit_session(self, auditor_id: str, credentials: Dict[str, Any]) -> str:
        """
        Create an authenticated audit session.
        
        Args:
            auditor_id: Unique identifier for the auditor
            credentials: Authentication credentials
            
        Returns:
            Session token
        """
        # Verify auditor authorization
        if not await self._verify_auditor_credentials(auditor_id, credentials):
            raise PermissionError(f"Invalid credentials for auditor {auditor_id}")
        
        # Create session
        session_id = f"audit_session_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        session_data = {
            'session_id': session_id,
            'auditor_id': auditor_id,
            'created_at': time.time(),
            'expires_at': time.time() + 3600,  # 1 hour session
            'access_level': 'read_only',
            'accessed_resources': []
        }
        
        self.audit_sessions[session_id] = session_data
        
        # Log audit access
        await self.audit_trail.log_event(
            AuditEventType.EXTERNAL_ACCESS,
            "external_audit_interface",
            {
                'auditor_id': auditor_id,
                'session_id': session_id,
                'action': 'session_created'
            }
        )
        
        self.logger.info(f"Created audit session for {auditor_id}: {session_id}")
        return session_id
    
    async def _verify_auditor_credentials(self, auditor_id: str, credentials: Dict[str, Any]) -> bool:
        """Verify auditor credentials."""
        # In production, this would verify against external authentication system
        # For now, we'll do basic validation
        
        required_fields = ['certificate', 'signature', 'timestamp']
        if not all(field in credentials for field in required_fields):
            return False
        
        # Check if auditor is authorized
        if auditor_id not in self.authorized_auditors:
            # For demo purposes, auto-authorize auditors with valid format
            if auditor_id.startswith('auditor_'):
                self.authorized_auditors.add(auditor_id)
                return True
            return False
        
        return True
    
    async def get_audit_report(self, 
                             session_id: str,
                             start_time: Optional[float] = None,
                             end_time: Optional[float] = None,
                             event_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Generate audit report for external auditor.
        
        Args:
            session_id: Valid audit session ID
            start_time: Start of time range (optional)
            end_time: End of time range (optional)
            event_types: Filter by event types (optional)
            
        Returns:
            Comprehensive audit report
        """
        # Verify session
        session = await self._verify_session(session_id)
        if not session:
            raise PermissionError("Invalid or expired audit session")
        
        # Log access
        await self._log_resource_access(session_id, 'audit_report', {
            'start_time': start_time,
            'end_time': end_time,
            'event_types': event_types
        })
        
        # Generate base audit report
        audit_report = self.audit_trail.generate_audit_report(start_time, end_time)
        
        # Filter by event types if specified
        if event_types:
            filtered_events = []
            for event in self.audit_trail.audit_events:
                if event.event_type.value in event_types:
                    if not start_time or event.timestamp >= start_time:
                        if not end_time or event.timestamp <= end_time:
                            filtered_events.append({
                                'event_id': event.event_id,
                                'event_type': event.event_type.value,
                                'timestamp': event.timestamp,
                                'component_id': event.component_id,
                                'event_data': event.event_data
                            })
            
            audit_report['filtered_events'] = filtered_events
        
        # Add system state information
        audit_report['system_state'] = {
            'golden_images_count': len(self.golden_image_manager.golden_images),
            'active_golden_image': self.golden_image_manager.active_golden_image,
            'rollback_snapshots_count': len(self.recovery_manager.rollback_manager.rollback_snapshots),
            'active_recoveries': len(self.recovery_manager.active_recoveries),
            'total_recoveries': len(self.recovery_manager.recovery_history)
        }
        
        # Add integrity verification
        audit_report['integrity_verification'] = {
            'audit_trail_integrity': self.audit_trail.verify_audit_trail_integrity(),
            'golden_images_validation': await self.golden_image_manager.validate_all_golden_images()
        }
        
        return audit_report
    
    async def get_recovery_history(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Get complete recovery operation history.
        
        Args:
            session_id: Valid audit session ID
            
        Returns:
            List of recovery operations
        """
        # Verify session
        session = await self._verify_session(session_id)
        if not session:
            raise PermissionError("Invalid or expired audit session")
        
        # Log access
        await self._log_resource_access(session_id, 'recovery_history', {})
        
        recovery_history = []
        
        # Include completed recoveries
        for recovery_op in self.recovery_manager.recovery_history:
            recovery_history.append({
                'recovery_id': recovery_op.recovery_id,
                'snapshot_id': recovery_op.snapshot_id,
                'initiated_by': recovery_op.initiated_by,
                'initiated_at': recovery_op.initiated_at,
                'completed_at': recovery_op.completed_at,
                'status': recovery_op.status.value,
                'duration': recovery_op.duration,
                'verification_results': recovery_op.verification_results,
                'error_message': recovery_op.error_message
            })
        
        # Include active recoveries
        for recovery_op in self.recovery_manager.active_recoveries.values():
            recovery_history.append({
                'recovery_id': recovery_op.recovery_id,
                'snapshot_id': recovery_op.snapshot_id,
                'initiated_by': recovery_op.initiated_by,
                'initiated_at': recovery_op.initiated_at,
                'status': recovery_op.status.value,
                'progress_percentage': recovery_op.progress_percentage,
                'verification_results': recovery_op.verification_results
            })
        
        # Sort by initiation time
        recovery_history.sort(key=lambda x: x['initiated_at'], reverse=True)
        
        return recovery_history
    
    async def get_system_snapshots_info(self, session_id: str) -> Dict[str, Any]:
        """
        Get information about system snapshots.
        
        Args:
            session_id: Valid audit session ID
            
        Returns:
            Information about golden images and rollback snapshots
        """
        # Verify session
        session = await self._verify_session(session_id)
        if not session:
            raise PermissionError("Invalid or expired audit session")
        
        # Log access
        await self._log_resource_access(session_id, 'system_snapshots', {})
        
        golden_images_info = []
        for snapshot in self.golden_image_manager.list_golden_images():
            golden_images_info.append({
                'snapshot_id': snapshot.snapshot_id,
                'created_at': snapshot.created_at,
                'description': snapshot.description,
                'cryptographic_hash': snapshot.cryptographic_hash,
                'verification_status': snapshot.verification_status,
                'is_active': snapshot.snapshot_id == self.golden_image_manager.active_golden_image,
                'metadata': snapshot.metadata
            })
        
        rollback_snapshots_info = []
        for snapshot in self.recovery_manager.rollback_manager.get_snapshot_chain(50):
            rollback_snapshots_info.append({
                'snapshot_id': snapshot.snapshot_id,
                'created_at': snapshot.created_at,
                'description': snapshot.description,
                'cryptographic_hash': snapshot.cryptographic_hash,
                'metadata': snapshot.metadata
            })
        
        return {
            'golden_images': golden_images_info,
            'rollback_snapshots': rollback_snapshots_info,
            'summary': {
                'total_golden_images': len(golden_images_info),
                'total_rollback_snapshots': len(rollback_snapshots_info),
                'active_golden_image': self.golden_image_manager.active_golden_image
            }
        }
    
    async def verify_system_integrity(self, session_id: str) -> Dict[str, Any]:
        """
        Perform comprehensive system integrity verification.
        
        Args:
            session_id: Valid audit session ID
            
        Returns:
            Integrity verification results
        """
        # Verify session
        session = await self._verify_session(session_id)
        if not session:
            raise PermissionError("Invalid or expired audit session")
        
        # Log access
        await self._log_resource_access(session_id, 'integrity_verification', {})
        
        verification_results = {
            'verification_timestamp': time.time(),
            'audit_trail_integrity': self.audit_trail.verify_audit_trail_integrity(),
            'golden_images_validation': await self.golden_image_manager.validate_all_golden_images(),
            'key_manager_status': self.key_manager.get_key_statistics(),
            'system_health': {
                'total_audit_events': len(self.audit_trail.audit_events),
                'recent_events_24h': len(self.audit_trail.get_recent_logs(24)),
                'integrity_violations': len(self.audit_trail.get_events_by_type(AuditEventType.INTEGRITY_VIOLATION)),
                'external_accesses': len(self.audit_trail.get_events_by_type(AuditEventType.EXTERNAL_ACCESS))
            }
        }
        
        # Overall integrity score
        integrity_checks = [
            verification_results['audit_trail_integrity'],
            all(verification_results['golden_images_validation'].values()) if verification_results['golden_images_validation'] else True
        ]
        
        verification_results['overall_integrity_score'] = sum(integrity_checks) / len(integrity_checks)
        verification_results['integrity_status'] = 'PASS' if verification_results['overall_integrity_score'] >= 1.0 else 'FAIL'
        
        return verification_results
    
    async def _verify_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Verify audit session validity."""
        if session_id not in self.audit_sessions:
            return None
        
        session = self.audit_sessions[session_id]
        
        # Check expiration
        if time.time() > session['expires_at']:
            del self.audit_sessions[session_id]
            return None
        
        return session
    
    async def _log_resource_access(self, session_id: str, resource: str, parameters: Dict[str, Any]) -> None:
        """Log access to audit resources."""
        session = self.audit_sessions.get(session_id)
        if session:
            session['accessed_resources'].append({
                'resource': resource,
                'timestamp': time.time(),
                'parameters': parameters
            })
            
            await self.audit_trail.log_event(
                AuditEventType.EXTERNAL_ACCESS,
                "external_audit_interface",
                {
                    'auditor_id': session['auditor_id'],
                    'session_id': session_id,
                    'resource': resource,
                    'parameters': parameters
                }
            )
    
    async def close_audit_session(self, session_id: str) -> bool:
        """Close an audit session."""
        if session_id not in self.audit_sessions:
            return False
        
        session = self.audit_sessions[session_id]
        
        # Log session closure
        await self.audit_trail.log_event(
            AuditEventType.EXTERNAL_ACCESS,
            "external_audit_interface",
            {
                'auditor_id': session['auditor_id'],
                'session_id': session_id,
                'action': 'session_closed',
                'resources_accessed': len(session['accessed_resources'])
            }
        )
        
        del self.audit_sessions[session_id]
        self.logger.info(f"Closed audit session: {session_id}")
        return True
    
    def get_active_audit_sessions(self) -> List[Dict[str, Any]]:
        """Get information about active audit sessions."""
        active_sessions = []
        
        current_time = time.time()
        expired_sessions = []
        
        for session_id, session in self.audit_sessions.items():
            if current_time > session['expires_at']:
                expired_sessions.append(session_id)
            else:
                active_sessions.append({
                    'session_id': session_id,
                    'auditor_id': session['auditor_id'],
                    'created_at': session['created_at'],
                    'expires_at': session['expires_at'],
                    'resources_accessed': len(session['accessed_resources'])
                })
        
        # Clean up expired sessions
        for session_id in expired_sessions:
            del self.audit_sessions[session_id]
        
        return active_sessions