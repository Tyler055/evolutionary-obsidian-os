"""
Chronicler AI Component - State management and historical tracking.

Managed by Super AI Omega, responsible for maintaining system state,
historical data tracking, audit trails, and data consistency validation.
"""

import asyncio
import time
import json
import hashlib
import pickle
import gzip
from typing import Dict, List, Any, Optional, Set, Tuple, Union
from dataclasses import dataclass, field, asdict
from enum import Enum, IntEnum
from pathlib import Path
import sqlite3
import threading

from obsidian_os.components.base_component import (
    BaseAIComponent, ComponentType, TaintLevel
)
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class StateType(Enum):
    """Types of system state."""
    COMPONENT_STATE = "component_state"
    SYSTEM_CONFIG = "system_config"
    USER_SESSION = "user_session"
    SECURITY_EVENT = "security_event"
    PERFORMANCE_METRIC = "performance_metric"
    AUDIT_LOG = "audit_log"


class DataConsistency(IntEnum):
    """Data consistency levels."""
    EVENTUAL = 0
    WEAK = 1
    STRONG = 2
    STRICT = 3


class CompressionLevel(IntEnum):
    """Data compression levels."""
    NONE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3


@dataclass
class StateRecord:
    """Individual state record."""
    record_id: str
    state_type: StateType
    component_id: str
    timestamp: float
    data: Dict[str, Any]
    checksum: str
    version: int = 1
    compressed: bool = False
    consistency_level: DataConsistency = DataConsistency.EVENTUAL
    
    def __post_init__(self):
        if not self.checksum:
            self.checksum = self._calculate_checksum()
    
    def _calculate_checksum(self) -> str:
        """Calculate checksum for data integrity."""
        data_str = json.dumps(self.data, sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    def validate_integrity(self) -> bool:
        """Validate data integrity using checksum."""
        return self.checksum == self._calculate_checksum()
    
    def compress_data(self, level: CompressionLevel = CompressionLevel.MEDIUM) -> None:
        """Compress the data payload."""
        if not self.compressed and level != CompressionLevel.NONE:
            try:
                data_bytes = json.dumps(self.data).encode()
                
                if level == CompressionLevel.LOW:
                    compressed_data = gzip.compress(data_bytes, compresslevel=1)
                elif level == CompressionLevel.MEDIUM:
                    compressed_data = gzip.compress(data_bytes, compresslevel=6)
                else:  # HIGH
                    compressed_data = gzip.compress(data_bytes, compresslevel=9)
                
                # Only compress if it actually saves space
                if len(compressed_data) < len(data_bytes):
                    self.data = {'_compressed': compressed_data.hex()}
                    self.compressed = True
                    self.checksum = self._calculate_checksum()
                    
            except Exception as e:
                # Compression failed, keep original data
                pass
    
    def decompress_data(self) -> Dict[str, Any]:
        """Decompress and return the data."""
        if self.compressed and '_compressed' in self.data:
            try:
                compressed_bytes = bytes.fromhex(self.data['_compressed'])
                decompressed_bytes = gzip.decompress(compressed_bytes)
                return json.loads(decompressed_bytes.decode())
            except Exception as e:
                # Decompression failed, return as-is
                return self.data
        return self.data


@dataclass
class AuditEntry:
    """Audit trail entry."""
    entry_id: str
    timestamp: float
    component_id: str
    operation: str
    target: str
    result: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)


@dataclass
class ChroniclerMetrics:
    """Metrics for state management."""
    records_stored: int = 0
    records_retrieved: int = 0
    records_compressed: int = 0
    integrity_checks: int = 0
    integrity_failures: int = 0
    audit_entries: int = 0
    storage_size_bytes: int = 0
    
    @property
    def integrity_success_rate(self) -> float:
        """Calculate integrity check success rate."""
        if self.integrity_checks == 0:
            return 1.0
        return 1.0 - (self.integrity_failures / self.integrity_checks)
    
    @property
    def compression_ratio(self) -> float:
        """Calculate compression ratio."""
        if self.records_stored == 0:
            return 1.0
        return self.records_compressed / self.records_stored


class ChroniclerComponent(BaseAIComponent):
    """
    Chronicler AI Component for state management and historical tracking.
    
    Responsibilities:
    - Maintain system state across all components
    - Track historical data and changes
    - Provide audit trail functionality
    - Validate data consistency and integrity
    - Manage data retention and archival
    """
    
    def __init__(self, component_id: Optional[str] = None):
        """Initialize Chronicler component."""
        super().__init__(ComponentType.CHRONICLER, component_id)
        
        # Storage configuration
        self.storage_path = Path("data/chronicler")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.max_memory_records = 10000
        self.compression_threshold = 1000  # Compress records older than 1000 seconds
        
        # State management
        self.state_store: Dict[str, StateRecord] = {}
        self.state_history: Dict[str, List[StateRecord]] = {}
        self.audit_trail: List[AuditEntry] = []
        
        # Database connection
        self.db_path = self.storage_path / "chronicler.db"
        self.db_lock = threading.Lock()
        
        # Metrics
        self.chronicler_metrics = ChroniclerMetrics()
        
        # Data consistency tracking
        self.consistency_validators: Dict[StateType, callable] = {}
        self.pending_validations: Set[str] = set()
        
        # Background tasks
        self.maintenance_task: Optional[asyncio.Task] = None
        self.validation_task: Optional[asyncio.Task] = None
        
        self.logger.info("Chronicler component initialized")
    
    async def _initialize(self) -> bool:
        """Initialize Chronicler-specific resources."""
        try:
            # Initialize database
            await self._initialize_database()
            
            # Register message handlers
            self.register_message_handler(OpCode.REQUEST, self._handle_state_request)
            
            # Load existing state from database
            await self._load_state_from_database()
            
            # Start background maintenance
            self.maintenance_task = asyncio.create_task(self._maintenance_loop())
            self.validation_task = asyncio.create_task(self._validation_loop())
            
            # Initialize consistency validators
            self._initialize_consistency_validators()
            
            self.logger.info("Chronicler initialization complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Chronicler initialization failed: {e}")
            return False
    
    async def _cleanup(self) -> None:
        """Clean up Chronicler-specific resources."""
        try:
            # Cancel background tasks
            if self.maintenance_task:
                self.maintenance_task.cancel()
            if self.validation_task:
                self.validation_task.cancel()
            
            # Wait for tasks to complete
            if self.maintenance_task or self.validation_task:
                await asyncio.gather(
                    self.maintenance_task, self.validation_task, 
                    return_exceptions=True
                )
            
            # Save final state to database
            await self._save_state_to_database()
            
            self.logger.info("Chronicler cleanup complete")
            
        except Exception as e:
            self.logger.error(f"Chronicler cleanup failed: {e}")
    
    async def _perform_health_check(self) -> float:
        """Perform Chronicler-specific health check."""
        try:
            # Check data integrity
            integrity_score = self.chronicler_metrics.integrity_success_rate
            
            # Check storage efficiency
            storage_score = 1.0
            if self.chronicler_metrics.storage_size_bytes > 100 * 1024 * 1024:  # 100MB
                storage_score = max(0.5, 1.0 - (self.chronicler_metrics.storage_size_bytes / (500 * 1024 * 1024)))
            
            # Check consistency validation
            consistency_score = 1.0
            if self.pending_validations:
                consistency_score = max(0.7, 1.0 - len(self.pending_validations) * 0.01)
            
            # Calculate overall health
            health_score = (0.5 * integrity_score + 0.3 * storage_score + 0.2 * consistency_score)
            
            self.logger.debug(f"Chronicler health: integrity={integrity_score:.3f}, "
                            f"storage={storage_score:.3f}, consistency={consistency_score:.3f}, "
                            f"overall={health_score:.3f}")
            
            return health_score
            
        except Exception as e:
            self.logger.error(f"Chronicler health check failed: {e}")
            return 0.0
    
    # Core State Management Functions
    
    async def store_state(self, 
                         component_id: str, 
                         state_type: StateType, 
                         data: Dict[str, Any], 
                         consistency_level: DataConsistency = DataConsistency.EVENTUAL) -> str:
        """
        Store component state with specified consistency level.
        
        Args:
            component_id: ID of the component
            state_type: Type of state being stored
            data: State data to store
            consistency_level: Required consistency level
            
        Returns:
            Record ID of stored state
        """
        try:
            # Generate record ID
            record_id = hashlib.md5(f"{component_id}_{state_type.value}_{time.time()}".encode()).hexdigest()
            
            # Create state record
            record = StateRecord(
                record_id=record_id,
                state_type=state_type,
                component_id=component_id,
                timestamp=time.time(),
                data=data.copy(),
                checksum="",  # Will be calculated in __post_init__
                consistency_level=consistency_level
            )
            
            # Apply compression if data is large
            if len(json.dumps(data)) > 1024:  # 1KB threshold
                record.compress_data(CompressionLevel.MEDIUM)
                self.chronicler_metrics.records_compressed += 1
            
            # Store in memory
            state_key = f"{component_id}_{state_type.value}"
            self.state_store[state_key] = record
            
            # Add to history
            if state_key not in self.state_history:
                self.state_history[state_key] = []
            self.state_history[state_key].append(record)
            
            # Limit history size
            if len(self.state_history[state_key]) > 100:
                self.state_history[state_key] = self.state_history[state_key][-100:]
            
            # Schedule consistency validation if required
            if consistency_level >= DataConsistency.STRONG:
                self.pending_validations.add(record_id)
            
            # Update metrics
            self.chronicler_metrics.records_stored += 1
            
            # Create audit entry
            await self._create_audit_entry(
                component_id=component_id,
                operation="store_state",
                target=state_type.value,
                result="success",
                metadata={'record_id': record_id, 'data_size': len(json.dumps(data))}
            )
            
            self.logger.debug(f"Stored state for {component_id}: {state_type.value}")
            
            return record_id
            
        except Exception as e:
            self.logger.error(f"State storage failed: {e}")
            
            # Create audit entry for failure
            await self._create_audit_entry(
                component_id=component_id,
                operation="store_state",
                target=state_type.value,
                result="failure",
                metadata={'error': str(e)}
            )
            
            raise
    
    async def retrieve_state(self, 
                           component_id: str, 
                           state_type: StateType, 
                           version: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """
        Retrieve component state.
        
        Args:
            component_id: ID of the component
            state_type: Type of state to retrieve
            version: Specific version to retrieve (None for latest)
            
        Returns:
            State data or None if not found
        """
        try:
            state_key = f"{component_id}_{state_type.value}"
            
            if version is None:
                # Get latest state
                if state_key in self.state_store:
                    record = self.state_store[state_key]
                else:
                    # Try loading from database
                    record = await self._load_state_from_db(component_id, state_type)
                    if record:
                        self.state_store[state_key] = record
            else:
                # Get specific version from history
                if state_key in self.state_history:
                    history = self.state_history[state_key]
                    matching_records = [r for r in history if r.version == version]
                    record = matching_records[0] if matching_records else None
                else:
                    record = None
            
            if record:
                # Validate integrity
                if not record.validate_integrity():
                    self.chronicler_metrics.integrity_failures += 1
                    self.logger.warning(f"Integrity check failed for {state_key}")
                    return None
                
                self.chronicler_metrics.integrity_checks += 1
                self.chronicler_metrics.records_retrieved += 1
                
                # Decompress if needed
                data = record.decompress_data()
                
                # Create audit entry
                await self._create_audit_entry(
                    component_id=component_id,
                    operation="retrieve_state",
                    target=state_type.value,
                    result="success",
                    metadata={'record_id': record.record_id, 'version': record.version}
                )
                
                return data
            
            return None
            
        except Exception as e:
            self.logger.error(f"State retrieval failed: {e}")
            
            # Create audit entry for failure
            await self._create_audit_entry(
                component_id=component_id,
                operation="retrieve_state",
                target=state_type.value,
                result="failure",
                metadata={'error': str(e)}
            )
            
            return None
    
    async def get_state_history(self, 
                              component_id: str, 
                              state_type: StateType, 
                              limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get historical state records.
        
        Args:
            component_id: ID of the component
            state_type: Type of state
            limit: Maximum number of records to return
            
        Returns:
            List of historical state records
        """
        try:
            state_key = f"{component_id}_{state_type.value}"
            
            if state_key in self.state_history:
                history = self.state_history[state_key]
                # Return most recent records first
                recent_history = sorted(history, key=lambda x: x.timestamp, reverse=True)[:limit]
                
                result = []
                for record in recent_history:
                    result.append({
                        'record_id': record.record_id,
                        'timestamp': record.timestamp,
                        'version': record.version,
                        'data': record.decompress_data(),
                        'checksum': record.checksum,
                        'compressed': record.compressed
                    })
                
                return result
            
            return []
            
        except Exception as e:
            self.logger.error(f"State history retrieval failed: {e}")
            return []
    
    # Data Consistency Validation
    
    async def validate_data_consistency(self, 
                                      component_id: str, 
                                      state_type: StateType) -> Dict[str, Any]:
        """
        Validate data consistency for a component's state.
        
        Args:
            component_id: ID of the component
            state_type: Type of state to validate
            
        Returns:
            Validation result
        """
        try:
            state_key = f"{component_id}_{state_type.value}"
            
            if state_key not in self.state_store:
                return {'valid': False, 'reason': 'State not found'}
            
            record = self.state_store[state_key]
            
            # Basic integrity check
            if not record.validate_integrity():
                return {'valid': False, 'reason': 'Integrity check failed'}
            
            # Type-specific validation
            if state_type in self.consistency_validators:
                validator = self.consistency_validators[state_type]
                validation_result = await validator(record.decompress_data())
                
                if not validation_result.get('valid', True):
                    return validation_result
            
            # Cross-reference validation (check against related states)
            cross_ref_result = await self._cross_reference_validation(component_id, state_type, record)
            
            if not cross_ref_result.get('valid', True):
                return cross_ref_result
            
            return {'valid': True, 'timestamp': record.timestamp, 'checksum': record.checksum}
            
        except Exception as e:
            self.logger.error(f"Data consistency validation failed: {e}")
            return {'valid': False, 'reason': f'Validation error: {str(e)}'}
    
    async def _cross_reference_validation(self, 
                                        component_id: str, 
                                        state_type: StateType, 
                                        record: StateRecord) -> Dict[str, Any]:
        """Perform cross-reference validation against related states."""
        try:
            # This is a simplified cross-reference check
            # In practice, this would be more sophisticated based on state relationships
            
            if state_type == StateType.COMPONENT_STATE:
                # Validate component state against system config
                system_config_key = f"system_config_{StateType.SYSTEM_CONFIG.value}"
                if system_config_key in self.state_store:
                    # Check if component is registered in system config
                    config_record = self.state_store[system_config_key]
                    config_data = config_record.decompress_data()
                    
                    registered_components = config_data.get('registered_components', [])
                    if component_id not in registered_components:
                        return {'valid': False, 'reason': 'Component not registered in system config'}
            
            return {'valid': True}
            
        except Exception as e:
            self.logger.error(f"Cross-reference validation failed: {e}")
            return {'valid': False, 'reason': f'Cross-reference error: {str(e)}'}
    
    # Audit Trail Management
    
    async def _create_audit_entry(self, 
                                component_id: str, 
                                operation: str, 
                                target: str, 
                                result: str, 
                                metadata: Optional[Dict[str, Any]] = None) -> None:
        """Create an audit trail entry."""
        try:
            entry = AuditEntry(
                entry_id=hashlib.md5(f"{time.time()}_{component_id}_{operation}".encode()).hexdigest(),
                timestamp=time.time(),
                component_id=component_id,
                operation=operation,
                target=target,
                result=result,
                metadata=metadata or {}
            )
            
            self.audit_trail.append(entry)
            self.chronicler_metrics.audit_entries += 1
            
            # Limit audit trail size in memory
            if len(self.audit_trail) > 1000:
                # Archive old entries to database
                await self._archive_audit_entries(self.audit_trail[:500])
                self.audit_trail = self.audit_trail[500:]
            
        except Exception as e:
            self.logger.error(f"Audit entry creation failed: {e}")
    
    async def get_audit_trail(self, 
                            component_id: Optional[str] = None, 
                            operation: Optional[str] = None, 
                            limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get audit trail entries with optional filtering.
        
        Args:
            component_id: Filter by component ID
            operation: Filter by operation type
            limit: Maximum number of entries to return
            
        Returns:
            List of audit entries
        """
        try:
            filtered_entries = self.audit_trail
            
            # Apply filters
            if component_id:
                filtered_entries = [e for e in filtered_entries if e.component_id == component_id]
            
            if operation:
                filtered_entries = [e for e in filtered_entries if e.operation == operation]
            
            # Sort by timestamp (most recent first) and limit
            sorted_entries = sorted(filtered_entries, key=lambda x: x.timestamp, reverse=True)[:limit]
            
            return [entry.to_dict() for entry in sorted_entries]
            
        except Exception as e:
            self.logger.error(f"Audit trail retrieval failed: {e}")
            return []
    
    # Database Operations
    
    async def _initialize_database(self) -> None:
        """Initialize SQLite database for persistent storage."""
        try:
            with self.db_lock:
                conn = sqlite3.connect(str(self.db_path))
                cursor = conn.cursor()
                
                # Create tables
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS state_records (
                        record_id TEXT PRIMARY KEY,
                        component_id TEXT,
                        state_type TEXT,
                        timestamp REAL,
                        version INTEGER,
                        data BLOB,
                        checksum TEXT,
                        compressed BOOLEAN,
                        consistency_level INTEGER
                    )
                ''')
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS audit_entries (
                        entry_id TEXT PRIMARY KEY,
                        timestamp REAL,
                        component_id TEXT,
                        operation TEXT,
                        target TEXT,
                        result TEXT,
                        metadata TEXT
                    )
                ''')
                
                # Create indexes
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_component_state ON state_records(component_id, state_type)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON state_records(timestamp)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_component ON audit_entries(component_id)')
                
                conn.commit()
                conn.close()
                
        except Exception as e:
            self.logger.error(f"Database initialization failed: {e}")
            raise
    
    async def _load_state_from_database(self) -> None:
        """Load recent state from database into memory."""
        try:
            with self.db_lock:
                conn = sqlite3.connect(str(self.db_path))
                cursor = conn.cursor()
                
                # Load recent state records (last 24 hours)
                cutoff_time = time.time() - 86400
                cursor.execute('''
                    SELECT record_id, component_id, state_type, timestamp, version, 
                           data, checksum, compressed, consistency_level
                    FROM state_records 
                    WHERE timestamp > ?
                    ORDER BY timestamp DESC
                ''', (cutoff_time,))
                
                for row in cursor.fetchall():
                    record_id, component_id, state_type_str, timestamp, version, data_blob, checksum, compressed, consistency_level = row
                    
                    # Deserialize data
                    data = pickle.loads(data_blob)
                    
                    # Create state record
                    record = StateRecord(
                        record_id=record_id,
                        state_type=StateType(state_type_str),
                        component_id=component_id,
                        timestamp=timestamp,
                        data=data,
                        checksum=checksum,
                        version=version,
                        compressed=compressed,
                        consistency_level=DataConsistency(consistency_level)
                    )
                    
                    # Store in memory
                    state_key = f"{component_id}_{state_type_str}"
                    self.state_store[state_key] = record
                
                conn.close()
                
                self.logger.info(f"Loaded {len(self.state_store)} state records from database")
                
        except Exception as e:
            self.logger.error(f"State loading from database failed: {e}")
    
    async def _save_state_to_database(self) -> None:
        """Save current state to database."""
        try:
            with self.db_lock:
                conn = sqlite3.connect(str(self.db_path))
                cursor = conn.cursor()
                
                for record in self.state_store.values():
                    # Serialize data
                    data_blob = pickle.dumps(record.data)
                    
                    cursor.execute('''
                        INSERT OR REPLACE INTO state_records 
                        (record_id, component_id, state_type, timestamp, version, 
                         data, checksum, compressed, consistency_level)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        record.record_id,
                        record.component_id,
                        record.state_type.value,
                        record.timestamp,
                        record.version,
                        data_blob,
                        record.checksum,
                        record.compressed,
                        record.consistency_level.value
                    ))
                
                conn.commit()
                conn.close()
                
        except Exception as e:
            self.logger.error(f"State saving to database failed: {e}")
    
    async def _load_state_from_db(self, component_id: str, state_type: StateType) -> Optional[StateRecord]:
        """Load specific state from database."""
        try:
            with self.db_lock:
                conn = sqlite3.connect(str(self.db_path))
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT record_id, timestamp, version, data, checksum, compressed, consistency_level
                    FROM state_records 
                    WHERE component_id = ? AND state_type = ?
                    ORDER BY timestamp DESC
                    LIMIT 1
                ''', (component_id, state_type.value))
                
                row = cursor.fetchone()
                conn.close()
                
                if row:
                    record_id, timestamp, version, data_blob, checksum, compressed, consistency_level = row
                    data = pickle.loads(data_blob)
                    
                    return StateRecord(
                        record_id=record_id,
                        state_type=state_type,
                        component_id=component_id,
                        timestamp=timestamp,
                        data=data,
                        checksum=checksum,
                        version=version,
                        compressed=compressed,
                        consistency_level=DataConsistency(consistency_level)
                    )
                
                return None
                
        except Exception as e:
            self.logger.error(f"State loading from DB failed: {e}")
            return None
    
    async def _archive_audit_entries(self, entries: List[AuditEntry]) -> None:
        """Archive audit entries to database."""
        try:
            with self.db_lock:
                conn = sqlite3.connect(str(self.db_path))
                cursor = conn.cursor()
                
                for entry in entries:
                    cursor.execute('''
                        INSERT OR REPLACE INTO audit_entries 
                        (entry_id, timestamp, component_id, operation, target, result, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        entry.entry_id,
                        entry.timestamp,
                        entry.component_id,
                        entry.operation,
                        entry.target,
                        entry.result,
                        json.dumps(entry.metadata)
                    ))
                
                conn.commit()
                conn.close()
                
        except Exception as e:
            self.logger.error(f"Audit entry archiving failed: {e}")
    
    # Background Maintenance
    
    async def _maintenance_loop(self) -> None:
        """Background maintenance loop."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(300)  # Run every 5 minutes
                
                if self._shutdown_event.is_set():
                    break
                
                # Compress old records
                await self._compress_old_records()
                
                # Clean up expired records
                await self._cleanup_expired_records()
                
                # Save state to database
                await self._save_state_to_database()
                
                # Update storage metrics
                await self._update_storage_metrics()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Maintenance loop error: {e}")
    
    async def _validation_loop(self) -> None:
        """Background validation loop."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(60)  # Run every minute
                
                if self._shutdown_event.is_set():
                    break
                
                # Process pending validations
                if self.pending_validations:
                    validations_to_process = list(self.pending_validations)[:10]  # Process up to 10 at a time
                    
                    for record_id in validations_to_process:
                        # Find and validate the record
                        for record in self.state_store.values():
                            if record.record_id == record_id:
                                validation_result = await self.validate_data_consistency(
                                    record.component_id, record.state_type
                                )
                                
                                if validation_result.get('valid', False):
                                    self.pending_validations.discard(record_id)
                                break
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Validation loop error: {e}")
    
    async def _compress_old_records(self) -> None:
        """Compress old records to save space."""
        try:
            current_time = time.time()
            
            for record in self.state_store.values():
                if (not record.compressed and 
                    current_time - record.timestamp > self.compression_threshold):
                    record.compress_data(CompressionLevel.MEDIUM)
                    self.chronicler_metrics.records_compressed += 1
                    
        except Exception as e:
            self.logger.error(f"Record compression failed: {e}")
    
    async def _cleanup_expired_records(self) -> None:
        """Clean up expired records from memory."""
        try:
            current_time = time.time()
            expiry_time = 7 * 24 * 3600  # 7 days
            
            # Clean up state history
            for state_key in list(self.state_history.keys()):
                history = self.state_history[state_key]
                valid_records = [
                    record for record in history 
                    if current_time - record.timestamp < expiry_time
                ]
                
                if len(valid_records) != len(history):
                    self.state_history[state_key] = valid_records
                    if not valid_records:
                        del self.state_history[state_key]
            
            # Clean up audit trail
            valid_audit_entries = [
                entry for entry in self.audit_trail
                if current_time - entry.timestamp < expiry_time
            ]
            
            if len(valid_audit_entries) != len(self.audit_trail):
                # Archive old entries before removing
                old_entries = [
                    entry for entry in self.audit_trail
                    if current_time - entry.timestamp >= expiry_time
                ]
                await self._archive_audit_entries(old_entries)
                self.audit_trail = valid_audit_entries
                
        except Exception as e:
            self.logger.error(f"Record cleanup failed: {e}")
    
    async def _update_storage_metrics(self) -> None:
        """Update storage size metrics."""
        try:
            total_size = 0
            
            # Calculate in-memory storage size
            for record in self.state_store.values():
                total_size += len(json.dumps(record.data))
            
            # Add database file size
            if self.db_path.exists():
                total_size += self.db_path.stat().st_size
            
            self.chronicler_metrics.storage_size_bytes = total_size
            
        except Exception as e:
            self.logger.error(f"Storage metrics update failed: {e}")
    
    # Consistency Validators
    
    def _initialize_consistency_validators(self) -> None:
        """Initialize consistency validators for different state types."""
        
        async def validate_component_state(data: Dict[str, Any]) -> Dict[str, Any]:
            """Validate component state data."""
            required_fields = ['component_id', 'status', 'health_score']
            
            for field in required_fields:
                if field not in data:
                    return {'valid': False, 'reason': f'Missing required field: {field}'}
            
            # Validate health score range
            health_score = data.get('health_score', 0.0)
            if not 0.0 <= health_score <= 1.0:
                return {'valid': False, 'reason': f'Invalid health score: {health_score}'}
            
            return {'valid': True}
        
        async def validate_system_config(data: Dict[str, Any]) -> Dict[str, Any]:
            """Validate system configuration data."""
            if 'version' not in data:
                return {'valid': False, 'reason': 'Missing version field'}
            
            return {'valid': True}
        
        self.consistency_validators = {
            StateType.COMPONENT_STATE: validate_component_state,
            StateType.SYSTEM_CONFIG: validate_system_config,
        }
    
    # Message Handlers
    
    def _handle_state_request(self, 
                            frame: BinaryFrame, 
                            params: Optional[Dict[str, Any]]) -> Optional[BinaryFrame]:
        """Handle state management requests from Super AI Omega."""
        try:
            if not params:
                return None
            
            operation = params.get('operation', '')
            
            if operation == 'store_state':
                # State storage request
                component_id = params.get('component_id', 'unknown')
                state_type_str = params.get('state_type', 'component_state')
                data = params.get('data', {})
                consistency_level_str = params.get('consistency_level', 'eventual')
                
                try:
                    state_type = StateType(state_type_str)
                    consistency_level = DataConsistency[consistency_level_str.upper()]
                    
                    asyncio.create_task(self.store_state(component_id, state_type, data, consistency_level))
                except ValueError as e:
                    self.logger.error(f"Invalid state type or consistency level: {e}")
            
            elif operation == 'retrieve_state':
                # State retrieval request
                component_id = params.get('component_id', 'unknown')
                state_type_str = params.get('state_type', 'component_state')
                
                try:
                    state_type = StateType(state_type_str)
                    asyncio.create_task(self.retrieve_state(component_id, state_type))
                except ValueError as e:
                    self.logger.error(f"Invalid state type: {e}")
            
            # Send acknowledgment
            return BinaryFrame(
                source_id=self.source_id,
                task_id=frame.task_id,
                opcode=OpCode.RESPONSE,
                confidence=255
            )
            
        except Exception as e:
            self.logger.error(f"State request handling failed: {e}")
            return None
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process component-specific request (implements abstract method)."""
        try:
            operation = request.get('operation', 'store_state')
            
            if operation == 'store_state':
                component_id = request.get('component_id', 'unknown')
                state_type_str = request.get('state_type', 'component_state')
                data = request.get('data', {})
                consistency_level_str = request.get('consistency_level', 'eventual')
                
                state_type = StateType(state_type_str)
                consistency_level = DataConsistency[consistency_level_str.upper()]
                
                record_id = await self.store_state(component_id, state_type, data, consistency_level)
                return {'record_id': record_id, 'status': 'stored'}
            
            elif operation == 'retrieve_state':
                component_id = request.get('component_id', 'unknown')
                state_type_str = request.get('state_type', 'component_state')
                version = request.get('version')
                
                state_type = StateType(state_type_str)
                data = await self.retrieve_state(component_id, state_type, version)
                
                return {'data': data, 'status': 'retrieved' if data else 'not_found'}
            
            elif operation == 'validate_consistency':
                component_id = request.get('component_id', 'unknown')
                state_type_str = request.get('state_type', 'component_state')
                
                state_type = StateType(state_type_str)
                result = await self.validate_data_consistency(component_id, state_type)
                
                return result
            
            elif operation == 'get_audit_trail':
                component_id = request.get('component_id')
                operation_filter = request.get('operation_filter')
                limit = request.get('limit', 100)
                
                entries = await self.get_audit_trail(component_id, operation_filter, limit)
                return {'audit_entries': entries}
            
            elif operation == 'get_metrics':
                return {
                    'records_stored': self.chronicler_metrics.records_stored,
                    'records_retrieved': self.chronicler_metrics.records_retrieved,
                    'records_compressed': self.chronicler_metrics.records_compressed,
                    'integrity_success_rate': self.chronicler_metrics.integrity_success_rate,
                    'compression_ratio': self.chronicler_metrics.compression_ratio,
                    'audit_entries': self.chronicler_metrics.audit_entries,
                    'storage_size_bytes': self.chronicler_metrics.storage_size_bytes
                }
            
            else:
                return {'error': f'Unknown operation: {operation}'}
                
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return {'error': str(e)}
    
    def get_chronicler_status(self) -> Dict[str, Any]:
        """Get current chronicler status."""
        return {
            'state_records_in_memory': len(self.state_store),
            'state_history_entries': sum(len(history) for history in self.state_history.values()),
            'audit_entries_in_memory': len(self.audit_trail),
            'pending_validations': len(self.pending_validations),
            'storage_path': str(self.storage_path),
            'database_exists': self.db_path.exists(),
            'metrics': {
                'records_stored': self.chronicler_metrics.records_stored,
                'records_retrieved': self.chronicler_metrics.records_retrieved,
                'integrity_success_rate': self.chronicler_metrics.integrity_success_rate,
                'compression_ratio': self.chronicler_metrics.compression_ratio,
                'storage_size_mb': self.chronicler_metrics.storage_size_bytes / (1024 * 1024)
            }
        }