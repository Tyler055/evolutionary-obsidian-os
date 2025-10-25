"""
Ephemeral key rotation system for secure communication in ObsidianOS.

Provides automated key rotation, secure key distribution, and rotation
scheduling for maintaining forward secrecy in inter-component communication.
"""

import asyncio
import time
import hashlib
from typing import Dict, List, Optional, Callable, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
import secrets

from obsidian_os.security.cryptography import CryptographicKeyManager, KeyType
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class RotationStatus(Enum):
    """Key rotation status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class RotationEvent:
    """Represents a key rotation event."""
    rotation_id: str
    component_id: int
    old_key_id: str
    new_key_id: str
    initiated_at: float
    completed_at: Optional[float] = None
    status: RotationStatus = RotationStatus.PENDING
    error_message: Optional[str] = None


@dataclass
class RotationSchedule:
    """Defines rotation schedule for a component."""
    component_id: int
    rotation_interval: int  # seconds
    max_key_age: int  # seconds
    last_rotation: float
    next_rotation: float
    is_active: bool = True


class EphemeralKeyRotationSystem:
    """
    Manages ephemeral key rotation for secure communication.
    
    Provides automated key rotation, secure distribution, and coordination
    between components to maintain forward secrecy.
    """
    
    def __init__(self, 
                 key_manager: CryptographicKeyManager,
                 default_rotation_interval: int = 1800,  # 30 minutes
                 max_key_age: int = 3600):  # 1 hour
        """
        Initialize the key rotation system.
        
        Args:
            key_manager: Cryptographic key manager
            default_rotation_interval: Default rotation interval in seconds
            max_key_age: Maximum age for keys before forced rotation
        """
        self.logger = get_component_logger("key_rotation")
        self.key_manager = key_manager
        self.default_rotation_interval = default_rotation_interval
        self.max_key_age = max_key_age
        
        # Rotation schedules for components
        self.rotation_schedules: Dict[int, RotationSchedule] = {}
        
        # Active rotation events
        self.rotation_events: Dict[str, RotationEvent] = {}
        
        # Component notification callbacks
        self.notification_callbacks: Dict[int, Callable[[str, str], None]] = {}
        
        # Rotation statistics
        self.rotation_stats = {
            'total_rotations': 0,
            'successful_rotations': 0,
            'failed_rotations': 0,
            'forced_rotations': 0
        }
        
        # System state
        self.is_running = False
        self.rotation_task: Optional[asyncio.Task] = None
        
        # Emergency rotation triggers
        self.emergency_rotation_triggers: Set[int] = set()
    
    def register_component(self, 
                          component_id: int,
                          rotation_interval: Optional[int] = None,
                          notification_callback: Optional[Callable[[str, str], None]] = None) -> bool:
        """
        Register a component for key rotation.
        
        Args:
            component_id: Component to register
            rotation_interval: Custom rotation interval (uses default if None)
            notification_callback: Callback for rotation notifications
            
        Returns:
            True if registration successful
        """
        if component_id in self.rotation_schedules:
            self.logger.warning(f"Component {component_id} already registered for rotation")
            return False
        
        interval = rotation_interval or self.default_rotation_interval
        current_time = time.time()
        
        schedule = RotationSchedule(
            component_id=component_id,
            rotation_interval=interval,
            max_key_age=self.max_key_age,
            last_rotation=current_time,
            next_rotation=current_time + interval
        )
        
        self.rotation_schedules[component_id] = schedule
        
        if notification_callback:
            self.notification_callbacks[component_id] = notification_callback
        
        # Generate initial ephemeral key
        self.key_manager.generate_key(
            KeyType.EPHEMERAL,
            component_id=component_id,
            lifetime=self.max_key_age
        )
        
        self.logger.info(f"Registered component {component_id} for key rotation (interval: {interval}s)")
        return True
    
    def unregister_component(self, component_id: int) -> bool:
        """
        Unregister a component from key rotation.
        
        Args:
            component_id: Component to unregister
            
        Returns:
            True if unregistration successful
        """
        if component_id not in self.rotation_schedules:
            return False
        
        del self.rotation_schedules[component_id]
        self.notification_callbacks.pop(component_id, None)
        self.emergency_rotation_triggers.discard(component_id)
        
        self.logger.info(f"Unregistered component {component_id} from key rotation")
        return True
    
    async def start_rotation_service(self) -> None:
        """Start the automatic key rotation service."""
        if self.is_running:
            return
        
        self.is_running = True
        self.rotation_task = asyncio.create_task(self._rotation_loop())
        self.logger.info("Key rotation service started")
    
    async def stop_rotation_service(self) -> None:
        """Stop the automatic key rotation service."""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.rotation_task:
            self.rotation_task.cancel()
            try:
                await self.rotation_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Key rotation service stopped")
    
    async def _rotation_loop(self) -> None:
        """Main rotation loop."""
        while self.is_running:
            try:
                current_time = time.time()
                
                # Check for scheduled rotations
                for component_id, schedule in self.rotation_schedules.items():
                    if not schedule.is_active:
                        continue
                    
                    # Check if rotation is due
                    if (current_time >= schedule.next_rotation or 
                        component_id in self.emergency_rotation_triggers):
                        
                        await self._perform_rotation(component_id, 
                                                   component_id in self.emergency_rotation_triggers)
                        self.emergency_rotation_triggers.discard(component_id)
                
                # Clean up completed rotation events
                self._cleanup_rotation_events()
                
                # Sleep for a short interval
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                self.logger.error(f"Rotation loop error: {e}")
                await asyncio.sleep(30)  # Wait longer on error
    
    async def _perform_rotation(self, component_id: int, is_emergency: bool = False) -> bool:
        """
        Perform key rotation for a component.
        
        Args:
            component_id: Component to rotate keys for
            is_emergency: Whether this is an emergency rotation
            
        Returns:
            True if rotation successful
        """
        if component_id not in self.rotation_schedules:
            return False
        
        schedule = self.rotation_schedules[component_id]
        rotation_id = self._generate_rotation_id()
        
        self.logger.info(f"Starting {'emergency ' if is_emergency else ''}key rotation for component {component_id}")
        
        try:
            # Find current ephemeral key
            current_keys = [k for k in self.key_manager.keys.values() 
                          if k.key_type == KeyType.EPHEMERAL and k.component_id == component_id]
            
            old_key_id = current_keys[0].key_id if current_keys else None
            
            # Generate new ephemeral key
            new_key_id = self.key_manager.generate_key(
                KeyType.EPHEMERAL,
                component_id=component_id,
                lifetime=self.max_key_age
            )
            
            # Create rotation event
            rotation_event = RotationEvent(
                rotation_id=rotation_id,
                component_id=component_id,
                old_key_id=old_key_id or "none",
                new_key_id=new_key_id,
                initiated_at=time.time(),
                status=RotationStatus.IN_PROGRESS
            )
            
            self.rotation_events[rotation_id] = rotation_event
            
            # Notify component of new key
            if component_id in self.notification_callbacks:
                try:
                    self.notification_callbacks[component_id](old_key_id or "none", new_key_id)
                except Exception as e:
                    self.logger.error(f"Notification callback failed for component {component_id}: {e}")
            
            # Update schedule
            current_time = time.time()
            schedule.last_rotation = current_time
            schedule.next_rotation = current_time + schedule.rotation_interval
            
            # Mark rotation as completed
            rotation_event.status = RotationStatus.COMPLETED
            rotation_event.completed_at = current_time
            
            # Update statistics
            self.rotation_stats['total_rotations'] += 1
            self.rotation_stats['successful_rotations'] += 1
            if is_emergency:
                self.rotation_stats['forced_rotations'] += 1
            
            self.logger.info(f"Key rotation completed for component {component_id}: {old_key_id} -> {new_key_id}")
            return True
            
        except Exception as e:
            # Mark rotation as failed
            if rotation_id in self.rotation_events:
                self.rotation_events[rotation_id].status = RotationStatus.FAILED
                self.rotation_events[rotation_id].error_message = str(e)
            
            self.rotation_stats['total_rotations'] += 1
            self.rotation_stats['failed_rotations'] += 1
            
            self.logger.error(f"Key rotation failed for component {component_id}: {e}")
            return False
    
    def trigger_emergency_rotation(self, component_id: int) -> bool:
        """
        Trigger an emergency key rotation for a component.
        
        Args:
            component_id: Component to rotate keys for
            
        Returns:
            True if emergency rotation was scheduled
        """
        if component_id not in self.rotation_schedules:
            return False
        
        self.emergency_rotation_triggers.add(component_id)
        self.logger.warning(f"Emergency key rotation triggered for component {component_id}")
        return True
    
    def pause_rotation(self, component_id: int) -> bool:
        """
        Pause key rotation for a component.
        
        Args:
            component_id: Component to pause rotation for
            
        Returns:
            True if pause successful
        """
        if component_id not in self.rotation_schedules:
            return False
        
        self.rotation_schedules[component_id].is_active = False
        self.logger.info(f"Paused key rotation for component {component_id}")
        return True
    
    def resume_rotation(self, component_id: int) -> bool:
        """
        Resume key rotation for a component.
        
        Args:
            component_id: Component to resume rotation for
            
        Returns:
            True if resume successful
        """
        if component_id not in self.rotation_schedules:
            return False
        
        schedule = self.rotation_schedules[component_id]
        schedule.is_active = True
        
        # Update next rotation time
        current_time = time.time()
        schedule.next_rotation = current_time + schedule.rotation_interval
        
        self.logger.info(f"Resumed key rotation for component {component_id}")
        return True
    
    def update_rotation_interval(self, component_id: int, new_interval: int) -> bool:
        """
        Update rotation interval for a component.
        
        Args:
            component_id: Component to update
            new_interval: New rotation interval in seconds
            
        Returns:
            True if update successful
        """
        if component_id not in self.rotation_schedules:
            return False
        
        schedule = self.rotation_schedules[component_id]
        old_interval = schedule.rotation_interval
        schedule.rotation_interval = new_interval
        
        # Update next rotation time
        current_time = time.time()
        time_since_last = current_time - schedule.last_rotation
        remaining_time = max(0, new_interval - time_since_last)
        schedule.next_rotation = current_time + remaining_time
        
        self.logger.info(f"Updated rotation interval for component {component_id}: {old_interval}s -> {new_interval}s")
        return True
    
    def get_rotation_status(self, component_id: int) -> Optional[Dict[str, any]]:
        """
        Get rotation status for a component.
        
        Args:
            component_id: Component to check
            
        Returns:
            Dictionary with rotation status information
        """
        if component_id not in self.rotation_schedules:
            return None
        
        schedule = self.rotation_schedules[component_id]
        current_time = time.time()
        
        # Find current ephemeral key
        current_keys = [k for k in self.key_manager.keys.values() 
                       if k.key_type == KeyType.EPHEMERAL and k.component_id == component_id]
        
        current_key_id = current_keys[0].key_id if current_keys else None
        key_age = current_time - current_keys[0].created_at if current_keys else 0
        
        # Find recent rotation events
        recent_rotations = [e for e in self.rotation_events.values() 
                          if e.component_id == component_id and 
                          current_time - e.initiated_at < 3600]  # Last hour
        
        return {
            'component_id': component_id,
            'is_active': schedule.is_active,
            'rotation_interval': schedule.rotation_interval,
            'last_rotation': schedule.last_rotation,
            'next_rotation': schedule.next_rotation,
            'seconds_until_rotation': max(0, schedule.next_rotation - current_time),
            'current_key_id': current_key_id,
            'key_age_seconds': key_age,
            'emergency_pending': component_id in self.emergency_rotation_triggers,
            'recent_rotations': len(recent_rotations)
        }
    
    def get_system_status(self) -> Dict[str, any]:
        """Get overall rotation system status."""
        current_time = time.time()
        
        active_components = sum(1 for s in self.rotation_schedules.values() if s.is_active)
        overdue_rotations = sum(1 for s in self.rotation_schedules.values() 
                               if s.is_active and current_time > s.next_rotation)
        
        return {
            'is_running': self.is_running,
            'total_components': len(self.rotation_schedules),
            'active_components': active_components,
            'overdue_rotations': overdue_rotations,
            'emergency_rotations_pending': len(self.emergency_rotation_triggers),
            'active_rotation_events': len([e for e in self.rotation_events.values() 
                                         if e.status == RotationStatus.IN_PROGRESS]),
            'statistics': self.rotation_stats.copy()
        }
    
    def _generate_rotation_id(self) -> str:
        """Generate a unique rotation ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"rot_{timestamp}_{random_suffix}"
    
    def _cleanup_rotation_events(self) -> None:
        """Clean up old rotation events."""
        current_time = time.time()
        cutoff_time = current_time - 86400  # Keep events for 24 hours
        
        events_to_remove = [
            rotation_id for rotation_id, event in self.rotation_events.items()
            if event.initiated_at < cutoff_time
        ]
        
        for rotation_id in events_to_remove:
            del self.rotation_events[rotation_id]
        
        if events_to_remove:
            self.logger.debug(f"Cleaned up {len(events_to_remove)} old rotation events")


class SecureKeyDistribution:
    """
    Handles secure distribution of rotated keys to components.
    
    Provides encrypted key delivery and verification mechanisms for
    distributing new ephemeral keys during rotation.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the key distribution system.
        
        Args:
            key_manager: Cryptographic key manager
        """
        self.logger = get_component_logger("key_distribution")
        self.key_manager = key_manager
        
        # Pending key distributions
        self.pending_distributions: Dict[str, Dict[str, any]] = {}
        
        # Distribution statistics
        self.distribution_stats = {
            'total_distributions': 0,
            'successful_distributions': 0,
            'failed_distributions': 0
        }
    
    async def distribute_key(self, 
                           component_id: int, 
                           key_id: str,
                           delivery_callback: Callable[[int, bytes], bool]) -> bool:
        """
        Distribute a key to a component securely.
        
        Args:
            component_id: Target component
            key_id: Key to distribute
            delivery_callback: Function to deliver encrypted key
            
        Returns:
            True if distribution successful
        """
        try:
            # Get the key to distribute
            key = self.key_manager.get_key(key_id)
            if not key:
                self.logger.error(f"Key {key_id} not found for distribution")
                self.distribution_stats['total_distributions'] += 1
                self.distribution_stats['failed_distributions'] += 1
                return False
            
            # Encrypt key for secure transport
            encrypted_key = self._encrypt_key_for_transport(key.key_data, component_id)
            
            # Create distribution record
            distribution_id = f"dist_{int(time.time())}_{secrets.token_hex(4)}"
            self.pending_distributions[distribution_id] = {
                'component_id': component_id,
                'key_id': key_id,
                'initiated_at': time.time(),
                'status': 'pending'
            }
            
            # Attempt delivery
            success = await delivery_callback(component_id, encrypted_key)
            
            # Update statistics and status
            self.distribution_stats['total_distributions'] += 1
            if success:
                self.distribution_stats['successful_distributions'] += 1
                self.pending_distributions[distribution_id]['status'] = 'completed'
                self.logger.info(f"Successfully distributed key {key_id} to component {component_id}")
            else:
                self.distribution_stats['failed_distributions'] += 1
                self.pending_distributions[distribution_id]['status'] = 'failed'
                self.logger.error(f"Failed to distribute key {key_id} to component {component_id}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Key distribution error: {e}")
            self.distribution_stats['total_distributions'] += 1
            self.distribution_stats['failed_distributions'] += 1
            return False
    
    def _encrypt_key_for_transport(self, key_data: bytes, component_id: int) -> bytes:
        """
        Encrypt key data for secure transport.
        
        Args:
            key_data: Key to encrypt
            component_id: Target component
            
        Returns:
            Encrypted key data
        """
        # In a real implementation, this would use the component's public key
        # For now, use a simple XOR with a derived transport key
        transport_seed = f"transport_key_{component_id}".encode('utf-8')
        transport_key = hashlib.sha256(transport_seed).digest()
        
        # XOR encryption (placeholder for proper asymmetric encryption)
        encrypted = bytes(a ^ b for a, b in zip(key_data, transport_key[:len(key_data)]))
        
        return encrypted
    
    def get_distribution_statistics(self) -> Dict[str, int]:
        """Get key distribution statistics."""
        return self.distribution_stats.copy()