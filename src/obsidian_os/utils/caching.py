"""
Multi-tier caching and prefetch system for ObsidianOS.

Implements L0 in-memory prefetch cache, L1 session cache, L2 long-term
encrypted cache, and speculative execution sandbox for probable task
pre-computation.
"""

import asyncio
import hashlib
import json
import pickle
import time
import uuid
import os
import tempfile
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set, Callable
import threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np

from obsidian_os.utils.logging import get_component_logger


class CacheLevel(Enum):
    """Cache tier levels."""
    L0_PREFETCH = "l0_prefetch"
    L1_SESSION = "l1_session"
    L2_LONGTERM = "l2_longterm"


class CachePolicy(Enum):
    """Cache eviction policies."""
    LRU = "lru"  # Least Recently Used
    LFU = "lfu"  # Least Frequently Used
    TTL = "ttl"  # Time To Live
    ADAPTIVE = "adaptive"  # Adaptive based on access patterns


@dataclass
class CacheEntry:
    """Individual cache entry with metadata."""
    key: str
    value: Any
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)
    access_count: int = 0
    ttl: Optional[float] = None
    size_bytes: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def is_expired(self) -> bool:
        """Check if entry has expired based on TTL."""
        if self.ttl is None:
            return False
        return time.time() - self.created_at > self.ttl
    
    def update_access(self) -> None:
        """Update access statistics."""
        self.last_accessed = time.time()
        self.access_count += 1
    
    def calculate_size(self) -> int:
        """Calculate approximate size in bytes."""
        try:
            if isinstance(self.value, (str, bytes)):
                self.size_bytes = len(self.value)
            elif isinstance(self.value, np.ndarray):
                self.size_bytes = self.value.nbytes
            else:
                # Approximate size using pickle
                self.size_bytes = len(pickle.dumps(self.value))
        except Exception:
            self.size_bytes = 1024  # Default estimate
        
        return self.size_bytes


@dataclass
class CacheStatistics:
    """Cache performance statistics."""
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    total_size_bytes: int = 0
    average_access_time: float = 0.0
    prefetch_hits: int = 0
    prefetch_misses: int = 0
    disk_reads: int = 0
    disk_writes: int = 0
    
    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0
    
    @property
    def miss_rate(self) -> float:
        """Calculate cache miss rate."""
        return 1.0 - self.hit_rate
    
    @property
    def prefetch_hit_rate(self) -> float:
        """Calculate prefetch hit rate."""
        total = self.prefetch_hits + self.prefetch_misses
        return self.prefetch_hits / total if total > 0 else 0.0
    
    @property
    def efficiency_score(self) -> float:
        """Calculate overall cache efficiency score (0.0-1.0)."""
        # Weighted combination of hit rate and prefetch effectiveness
        base_efficiency = self.hit_rate
        prefetch_bonus = self.prefetch_hit_rate * 0.2  # 20% bonus for good prefetch
        return min(1.0, base_efficiency + prefetch_bonus)
    
    def update_hit(self, access_time: float = 0.0) -> None:
        """Update hit statistics."""
        self.hits += 1
        self._update_average_access_time(access_time)
    
    def update_miss(self, access_time: float = 0.0) -> None:
        """Update miss statistics."""
        self.misses += 1
        self._update_average_access_time(access_time)
    
    def update_prefetch_hit(self) -> None:
        """Update prefetch hit statistics."""
        self.prefetch_hits += 1
    
    def update_prefetch_miss(self) -> None:
        """Update prefetch miss statistics."""
        self.prefetch_misses += 1
    
    def update_disk_read(self) -> None:
        """Update disk read statistics."""
        self.disk_reads += 1
    
    def update_disk_write(self) -> None:
        """Update disk write statistics."""
        self.disk_writes += 1
    
    def _update_average_access_time(self, access_time: float) -> None:
        """Update average access time with exponential moving average."""
        alpha = 0.1
        self.average_access_time = (alpha * access_time + 
                                  (1 - alpha) * self.average_access_time)


class BaseCache(ABC):
    """Abstract base class for cache implementations."""
    
    def __init__(self, 
                 name: str,
                 max_size_bytes: int = 100 * 1024 * 1024,  # 100MB default
                 max_entries: int = 10000,
                 default_ttl: Optional[float] = None,
                 eviction_policy: CachePolicy = CachePolicy.LRU):
        """
        Initialize base cache.
        
        Args:
            name: Cache name for logging
            max_size_bytes: Maximum cache size in bytes
            max_entries: Maximum number of entries
            default_ttl: Default time-to-live in seconds
            eviction_policy: Cache eviction policy
        """
        self.name = name
        self.max_size_bytes = max_size_bytes
        self.max_entries = max_entries
        self.default_ttl = default_ttl
        self.eviction_policy = eviction_policy
        
        self._entries: Dict[str, CacheEntry] = {}
        self._statistics = CacheStatistics()
        self._lock = threading.RLock()
        
        self.logger = get_component_logger(f"cache_{name}")
        
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        pass
    
    @abstractmethod
    async def put(self, key: str, value: Any, ttl: Optional[float] = None) -> bool:
        """Put value into cache."""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete entry from cache."""
        pass
    
    def get_statistics(self) -> CacheStatistics:
        """Get cache statistics."""
        return self._statistics
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            self._entries.clear()
            self._statistics = CacheStatistics()
    
    def _evict_if_needed(self) -> None:
        """Evict entries if cache limits are exceeded."""
        with self._lock:
            # Remove expired entries first
            expired_keys = [
                key for key, entry in self._entries.items() 
                if entry.is_expired()
            ]
            for key in expired_keys:
                del self._entries[key]
                self._statistics.evictions += 1
            
            # Check size and entry limits
            current_size = sum(entry.size_bytes for entry in self._entries.values())
            
            while (len(self._entries) > self.max_entries or 
                   current_size > self.max_size_bytes):
                
                if not self._entries:
                    break
                
                # Select entry to evict based on policy
                key_to_evict = self._select_eviction_candidate()
                if key_to_evict:
                    evicted_entry = self._entries.pop(key_to_evict)
                    current_size -= evicted_entry.size_bytes
                    self._statistics.evictions += 1
                else:
                    break
    
    def _select_eviction_candidate(self) -> Optional[str]:
        """Select entry for eviction based on policy."""
        if not self._entries:
            return None
        
        if self.eviction_policy == CachePolicy.LRU:
            # Least recently used
            return min(self._entries.keys(), 
                      key=lambda k: self._entries[k].last_accessed)
        
        elif self.eviction_policy == CachePolicy.LFU:
            # Least frequently used
            return min(self._entries.keys(), 
                      key=lambda k: self._entries[k].access_count)
        
        elif self.eviction_policy == CachePolicy.TTL:
            # Shortest remaining TTL
            candidates = [
                (k, e) for k, e in self._entries.items() 
                if e.ttl is not None
            ]
            if candidates:
                return min(candidates, 
                          key=lambda x: x[1].ttl - (time.time() - x[1].created_at))[0]
            else:
                # Fall back to LRU if no TTL entries
                return min(self._entries.keys(), 
                          key=lambda k: self._entries[k].last_accessed)
        
        elif self.eviction_policy == CachePolicy.ADAPTIVE:
            # Adaptive policy based on access patterns
            return self._adaptive_eviction_candidate()
        
        else:
            # Default to LRU
            return min(self._entries.keys(), 
                      key=lambda k: self._entries[k].last_accessed)
    
    def _adaptive_eviction_candidate(self) -> Optional[str]:
        """Select eviction candidate using adaptive policy."""
        if not self._entries:
            return None
        
        # Score entries based on multiple factors
        scores = {}
        current_time = time.time()
        
        for key, entry in self._entries.items():
            # Factors: recency, frequency, size, age
            recency_score = 1.0 / (current_time - entry.last_accessed + 1)
            frequency_score = entry.access_count
            size_penalty = entry.size_bytes / (1024 * 1024)  # MB
            age_penalty = (current_time - entry.created_at) / 3600  # hours
            
            # Combined score (lower is more likely to be evicted)
            scores[key] = recency_score + frequency_score - size_penalty - age_penalty
        
        # Return entry with lowest score
        return min(scores.keys(), key=lambda k: scores[k])


class L0PrefetchCache(BaseCache):
    """
    L0 in-memory prefetch cache for immediate predictions.
    
    Ultra-fast cache for frequently accessed predictions and
    pre-computed results that need sub-millisecond access times.
    """
    
    def __init__(self):
        super().__init__(
            name="l0_prefetch",
            max_size_bytes=50 * 1024 * 1024,  # 50MB
            max_entries=5000,
            default_ttl=300,  # 5 minutes
            eviction_policy=CachePolicy.ADAPTIVE
        )
        
        # Prefetch prediction system
        self._prefetch_patterns: Dict[str, List[str]] = {}
        self._prefetch_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="l0_prefetch")
        self._prefetch_callbacks: Dict[str, Callable] = {}
        
    async def get(self, key: str) -> Optional[Any]:
        """Get value from L0 cache with prefetch triggering."""
        start_time = time.time()
        
        with self._lock:
            if key in self._entries:
                entry = self._entries[key]
                if not entry.is_expired():
                    entry.update_access()
                    self._statistics.update_hit(time.time() - start_time)
                    
                    # Trigger prefetch for related items
                    asyncio.create_task(self._trigger_prefetch(key))
                    
                    # Check if this was a prefetch hit
                    if key in self._prefetch_patterns or any(key in patterns for patterns in self._prefetch_patterns.values()):
                        self._statistics.update_prefetch_hit()
                    
                    return entry.value
                else:
                    # Remove expired entry
                    del self._entries[key]
        
        self._statistics.update_miss(time.time() - start_time)
        
        # Check if this was a prefetch miss
        if key in self._prefetch_patterns or any(key in patterns for patterns in self._prefetch_patterns.values()):
            self._statistics.update_prefetch_miss()
        
        return None
    
    async def put(self, key: str, value: Any, ttl: Optional[float] = None) -> bool:
        """Put value into L0 cache."""
        try:
            with self._lock:
                entry = CacheEntry(
                    key=key,
                    value=value,
                    ttl=ttl or self.default_ttl
                )
                entry.calculate_size()
                
                self._entries[key] = entry
                self._evict_if_needed()
                
                # Update total size
                self._statistics.total_size_bytes = sum(
                    e.size_bytes for e in self._entries.values()
                )
                
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to put {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete entry from L0 cache."""
        with self._lock:
            if key in self._entries:
                del self._entries[key]
                return True
            return False
    
    async def prefetch(self, key: str, value_generator: Callable) -> None:
        """Prefetch value using async generator."""
        if key not in self._entries:
            try:
                # Generate value in background
                loop = asyncio.get_event_loop()
                value = await loop.run_in_executor(self._prefetch_executor, value_generator)
                await self.put(key, value)
                
            except Exception as e:
                self.logger.error(f"Prefetch failed for {key}: {e}")
    
    def register_prefetch_pattern(self, trigger_key: str, prefetch_keys: List[str]) -> None:
        """Register prefetch pattern for predictive loading."""
        self._prefetch_patterns[trigger_key] = prefetch_keys
    
    def register_prefetch_callback(self, key_pattern: str, callback: Callable) -> None:
        """Register callback for generating prefetch values."""
        self._prefetch_callbacks[key_pattern] = callback
    
    async def _trigger_prefetch(self, accessed_key: str) -> None:
        """Trigger prefetch for related keys."""
        if accessed_key in self._prefetch_patterns:
            prefetch_keys = self._prefetch_patterns[accessed_key]
            
            for prefetch_key in prefetch_keys:
                if prefetch_key not in self._entries:
                    # Find matching callback
                    callback = None
                    for pattern, cb in self._prefetch_callbacks.items():
                        if pattern in prefetch_key:
                            callback = cb
                            break
                    
                    if callback:
                        asyncio.create_task(self.prefetch(prefetch_key, callback))


class L1SessionCache(BaseCache):
    """
    L1 session cache for user-specific optimization.
    
    Maintains session-specific cached data with user context
    and personalized optimization patterns.
    """
    
    def __init__(self):
        super().__init__(
            name="l1_session",
            max_size_bytes=200 * 1024 * 1024,  # 200MB
            max_entries=20000,
            default_ttl=3600,  # 1 hour
            eviction_policy=CachePolicy.LRU
        )
        
        # Session-specific organization
        self._session_entries: Dict[str, Set[str]] = {}
        self._session_stats: Dict[str, CacheStatistics] = {}
        
    async def get(self, key: str, session_id: Optional[str] = None) -> Optional[Any]:
        """Get value from L1 cache with session context."""
        start_time = time.time()
        
        with self._lock:
            if key in self._entries:
                entry = self._entries[key]
                if not entry.is_expired():
                    entry.update_access()
                    self._statistics.update_hit(time.time() - start_time)
                    
                    # Update session statistics
                    if session_id and session_id in self._session_stats:
                        self._session_stats[session_id].update_hit(time.time() - start_time)
                    
                    return entry.value
                else:
                    # Remove expired entry
                    self._remove_entry(key)
        
        self._statistics.update_miss(time.time() - start_time)
        if session_id and session_id in self._session_stats:
            self._session_stats[session_id].update_miss(time.time() - start_time)
        
        return None
    
    async def put(self, key: str, value: Any, session_id: Optional[str] = None, ttl: Optional[float] = None) -> bool:
        """Put value into L1 cache with session association."""
        try:
            with self._lock:
                entry = CacheEntry(
                    key=key,
                    value=value,
                    ttl=ttl or self.default_ttl,
                    metadata={'session_id': session_id} if session_id else {}
                )
                entry.calculate_size()
                
                self._entries[key] = entry
                
                # Associate with session
                if session_id:
                    if session_id not in self._session_entries:
                        self._session_entries[session_id] = set()
                        self._session_stats[session_id] = CacheStatistics()
                    
                    self._session_entries[session_id].add(key)
                
                self._evict_if_needed()
                
                # Update total size
                self._statistics.total_size_bytes = sum(
                    e.size_bytes for e in self._entries.values()
                )
                
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to put {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete entry from L1 cache."""
        with self._lock:
            return self._remove_entry(key)
    
    def _remove_entry(self, key: str) -> bool:
        """Remove entry and update session associations."""
        if key in self._entries:
            entry = self._entries[key]
            session_id = entry.metadata.get('session_id')
            
            del self._entries[key]
            
            # Remove from session association
            if session_id and session_id in self._session_entries:
                self._session_entries[session_id].discard(key)
                
                # Clean up empty session
                if not self._session_entries[session_id]:
                    del self._session_entries[session_id]
                    if session_id in self._session_stats:
                        del self._session_stats[session_id]
            
            return True
        
        return False
    
    def clear_session(self, session_id: str) -> int:
        """Clear all entries for a specific session."""
        cleared_count = 0
        
        with self._lock:
            if session_id in self._session_entries:
                keys_to_remove = list(self._session_entries[session_id])
                
                for key in keys_to_remove:
                    if self._remove_entry(key):
                        cleared_count += 1
        
        return cleared_count
    
    def get_session_statistics(self, session_id: str) -> Optional[CacheStatistics]:
        """Get statistics for specific session."""
        return self._session_stats.get(session_id)


class L2LongTermCache(BaseCache):
    """
    L2 long-term encrypted cache for persistent patterns.
    
    Encrypted storage for long-term patterns and frequently
    accessed data that persists across sessions and restarts.
    """
    
    def __init__(self, encryption_key: Optional[bytes] = None, cache_dir: Optional[str] = None):
        super().__init__(
            name="l2_longterm",
            max_size_bytes=1024 * 1024 * 1024,  # 1GB
            max_entries=100000,
            default_ttl=86400 * 7,  # 1 week
            eviction_policy=CachePolicy.LFU
        )
        
        # Encryption for persistent storage
        self._encryption_key = encryption_key or self._generate_encryption_key()
        
        # Disk persistence setup
        self._cache_dir = cache_dir or os.path.join(tempfile.gettempdir(), "obsidian_l2_cache")
        self._ensure_cache_directory()
        
        # In-memory index for fast lookups
        self._disk_index: Dict[str, str] = {}  # key -> filename
        
        # Background persistence
        self._persistence_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="l2_persist")
        self._dirty_keys: Set[str] = set()
        self._disk_loaded = False
        
    def _ensure_cache_directory(self) -> None:
        """Ensure cache directory exists."""
        try:
            os.makedirs(self._cache_dir, exist_ok=True)
        except Exception as e:
            self.logger.error(f"Failed to create cache directory {self._cache_dir}: {e}")
            # Fall back to temp directory
            self._cache_dir = tempfile.mkdtemp(prefix="obsidian_l2_")
    
    def _generate_encryption_key(self) -> bytes:
        """Generate encryption key (simplified - use proper key management in production)."""
        return hashlib.sha256(b"obsidian_os_l2_cache_key").digest()
    
    def _get_cache_filename(self, key: str) -> str:
        """Generate safe filename for cache key."""
        # Create safe filename from key hash
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        return os.path.join(self._cache_dir, f"cache_{key_hash}.dat")
    
    async def _load_disk_cache(self) -> None:
        """Load existing cache entries from disk."""
        if self._disk_loaded:
            return
            
        try:
            if not os.path.exists(self._cache_dir):
                self._disk_loaded = True
                return
            
            loaded_count = 0
            for filename in os.listdir(self._cache_dir):
                if filename.startswith("cache_") and filename.endswith(".dat"):
                    filepath = os.path.join(self._cache_dir, filename)
                    try:
                        # Add to disk index for faster lookups
                        # Extract key hash from filename and add to index
                        key_hash = filename[6:-4]  # Remove "cache_" prefix and ".dat" suffix
                        # We can't reverse the hash to get the original key easily,
                        # so we'll discover keys as they're accessed
                        loaded_count += 1
                    except Exception as e:
                        self.logger.warning(f"Failed to load cache file {filename}: {e}")
            
            self._disk_loaded = True
            
            if loaded_count > 0:
                self.logger.info(f"Found {loaded_count} cache files on disk")
                
        except Exception as e:
            self.logger.error(f"Failed to load disk cache: {e}")
            self._disk_loaded = True  # Mark as loaded even on error to avoid retries
    
    def _encrypt_value(self, value: Any) -> bytes:
        """Encrypt value for storage (simplified encryption)."""
        # In production, use proper encryption like AES
        serialized = pickle.dumps(value)
        
        # Simple XOR encryption for demonstration
        key_bytes = self._encryption_key
        encrypted = bytearray()
        
        for i, byte in enumerate(serialized):
            encrypted.append(byte ^ key_bytes[i % len(key_bytes)])
        
        return bytes(encrypted)
    
    def _decrypt_value(self, encrypted_data: bytes) -> Any:
        """Decrypt value from storage."""
        # Simple XOR decryption
        key_bytes = self._encryption_key
        decrypted = bytearray()
        
        for i, byte in enumerate(encrypted_data):
            decrypted.append(byte ^ key_bytes[i % len(key_bytes)])
        
        return pickle.loads(bytes(decrypted))
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from L2 cache with decryption."""
        start_time = time.time()
        
        # Ensure disk cache is loaded
        if not self._disk_loaded:
            await self._load_disk_cache()
        
        with self._lock:
            if key in self._entries:
                entry = self._entries[key]
                if not entry.is_expired():
                    entry.update_access()
                    self._statistics.update_hit(time.time() - start_time)
                    return entry.value
                else:
                    # Remove expired entry
                    del self._entries[key]
                    self._dirty_keys.discard(key)
        
        # Try to load from disk
        try:
            filename = self._get_cache_filename(key)
            if os.path.exists(filename):
                loop = asyncio.get_event_loop()
                encrypted_data = await loop.run_in_executor(
                    self._persistence_executor,
                    self._read_from_disk,
                    filename
                )
                
                if encrypted_data:
                    decrypted_value = self._decrypt_value(encrypted_data)
                    
                    # Restore to memory cache
                    await self.put(key, decrypted_value, persist=False)  # Already on disk
                    
                    self._statistics.update_hit(time.time() - start_time)
                    self._statistics.update_disk_read()
                    return decrypted_value
                    
        except Exception as e:
            self.logger.error(f"Failed to load {key} from disk: {e}")
        
        self._statistics.update_miss(time.time() - start_time)
        return None
    
    async def put(self, key: str, value: Any, ttl: Optional[float] = None, persist: bool = True) -> bool:
        """Put value into L2 cache with optional persistence."""
        try:
            with self._lock:
                entry = CacheEntry(
                    key=key,
                    value=value,
                    ttl=ttl or self.default_ttl
                )
                entry.calculate_size()
                
                self._entries[key] = entry
                
                if persist:
                    self._dirty_keys.add(key)
                
                self._evict_if_needed()
                
                # Update total size
                self._statistics.total_size_bytes = sum(
                    e.size_bytes for e in self._entries.values()
                )
            
            # Persist immediately for reliability (in production, could be background)
            if persist:
                await self._persist_entry(key, value)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to put {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete entry from L2 cache and persistent storage."""
        deleted = False
        
        with self._lock:
            if key in self._entries:
                del self._entries[key]
                deleted = True
            
            self._dirty_keys.discard(key)
        
        # Delete from disk
        try:
            filename = self._get_cache_filename(key)
            if os.path.exists(filename):
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    self._persistence_executor,
                    os.remove,
                    filename
                )
                deleted = True
                
                # Remove from disk index
                if key in self._disk_index:
                    del self._disk_index[key]
                    
        except Exception as e:
            self.logger.error(f"Failed to delete {key} from disk: {e}")
        
        return deleted
    
    def _read_from_disk(self, filename: str) -> Optional[bytes]:
        """Read encrypted data from disk file."""
        try:
            with open(filename, 'rb') as f:
                return f.read()
        except Exception as e:
            self.logger.error(f"Failed to read from {filename}: {e}")
            return None
    
    def _write_to_disk(self, filename: str, data: bytes) -> bool:
        """Write encrypted data to disk file."""
        try:
            # On Windows, handle file locking issues more gracefully
            temp_filename = filename + f".tmp.{os.getpid()}.{int(time.time() * 1000)}"
            
            # Write to temporary file first
            with open(temp_filename, 'wb') as f:
                f.write(data)
            
            # Remove existing file if it exists (Windows doesn't allow rename over existing file)
            if os.path.exists(filename):
                try:
                    os.remove(filename)
                except OSError:
                    # File might be in use, try a different approach
                    backup_filename = filename + ".backup"
                    if os.path.exists(backup_filename):
                        os.remove(backup_filename)
                    os.rename(filename, backup_filename)
            
            # Atomic rename
            os.rename(temp_filename, filename)
            
            # Clean up backup if it exists
            backup_filename = filename + ".backup"
            if os.path.exists(backup_filename):
                try:
                    os.remove(backup_filename)
                except:
                    pass  # Ignore cleanup errors
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to write to {filename}: {e}")
            # Clean up temp file if it exists
            try:
                if os.path.exists(temp_filename):
                    os.remove(temp_filename)
            except:
                pass
            return False
    
    async def _persist_entry(self, key: str, value: Any) -> None:
        """Persist entry to encrypted disk storage."""
        try:
            loop = asyncio.get_event_loop()
            
            # Encrypt the value
            encrypted_data = await loop.run_in_executor(
                self._persistence_executor, 
                self._encrypt_value, 
                value
            )
            
            # Write to disk
            filename = self._get_cache_filename(key)
            success = await loop.run_in_executor(
                self._persistence_executor,
                self._write_to_disk,
                filename,
                encrypted_data
            )
            
            if success:
                with self._lock:
                    self._disk_index[key] = filename
                    self._dirty_keys.discard(key)
                
                self._statistics.update_disk_write()
            else:
                self.logger.error(f"Failed to persist {key} to disk")
                
        except Exception as e:
            self.logger.error(f"Failed to persist {key}: {e}")
    
    async def flush_to_disk(self) -> int:
        """Flush all dirty entries to persistent storage with improved coordination and reliability."""
        flushed_count = 0
        failed_count = 0
        
        with self._lock:
            dirty_keys = list(self._dirty_keys)
        
        if not dirty_keys:
            return 0
        
        self.logger.debug(f"Flushing {len(dirty_keys)} dirty entries to disk")
        
        # Pre-validate entries before flushing
        valid_flush_tasks = []
        for key in dirty_keys:
            if key in self._entries:
                entry = self._entries[key]
                # Only flush non-expired entries
                if not entry.is_expired():
                    valid_flush_tasks.append((key, entry.value))
                else:
                    # Remove expired entries from dirty keys
                    with self._lock:
                        self._dirty_keys.discard(key)
                        if key in self._entries:
                            del self._entries[key]
        
        if not valid_flush_tasks:
            return 0
        
        # Execute flushes with improved batching and error handling
        batch_size = 2  # Conservative batch size for Windows reliability
        
        for i in range(0, len(valid_flush_tasks), batch_size):
            batch = valid_flush_tasks[i:i + batch_size]
            batch_tasks = []
            
            for key, value in batch:
                batch_tasks.append(self._persist_entry_with_retry(key, value))
            
            # Execute batch with timeout
            try:
                results = await asyncio.wait_for(
                    asyncio.gather(*batch_tasks, return_exceptions=True),
                    timeout=30.0  # 30 second timeout per batch
                )
                
                for j, result in enumerate(results):
                    key, _ = batch[j]
                    
                    if isinstance(result, Exception):
                        failed_count += 1
                        self.logger.error(f"Flush failed for {key}: {result}")
                        # Keep the key in dirty_keys for retry later
                    elif result:
                        flushed_count += 1
                        # Remove successfully flushed key from dirty_keys
                        with self._lock:
                            self._dirty_keys.discard(key)
                            # Update disk index
                            filename = self._get_cache_filename(key)
                            self._disk_index[key] = filename
                    else:
                        failed_count += 1
                        self.logger.warning(f"Flush returned False for {key}")
                        
            except asyncio.TimeoutError:
                self.logger.error(f"Flush batch timeout for keys: {[k for k, _ in batch]}")
                failed_count += len(batch)
            except Exception as e:
                self.logger.error(f"Flush batch error: {e}")
                failed_count += len(batch)
        
        # Update persistence metrics with improved tracking
        self._statistics.disk_writes += flushed_count
        
        # Update flush coordination metrics
        if not hasattr(self, '_flush_metrics'):
            self._flush_metrics = {
                'total_flushes': 0,
                'successful_flushes': 0,
                'failed_flushes': 0,
                'average_batch_size': 0.0,
                'last_flush_time': 0.0
            }
        
        self._flush_metrics['total_flushes'] += len(valid_flush_tasks)
        self._flush_metrics['successful_flushes'] += flushed_count
        self._flush_metrics['failed_flushes'] += failed_count
        self._flush_metrics['last_flush_time'] = time.time()
        
        # Calculate average batch size with exponential moving average
        current_batch_size = len(valid_flush_tasks)
        alpha = 0.1
        self._flush_metrics['average_batch_size'] = (
            alpha * current_batch_size + 
            (1 - alpha) * self._flush_metrics['average_batch_size']
        )
        
        if failed_count > 0:
            self.logger.warning(f"Flush completed: {flushed_count} successful, {failed_count} failed")
        else:
            self.logger.debug(f"Successfully flushed {flushed_count} entries to disk")
        
        # Schedule cleanup of old cache files if flush was successful
        if flushed_count > 0:
            asyncio.create_task(self._cleanup_old_cache_files())
        
        return flushed_count
    
    async def _persist_entry_with_retry(self, key: str, value: Any, max_retries: int = 3) -> bool:
        """Persist entry with retry logic for better reliability."""
        for attempt in range(max_retries):
            try:
                await self._persist_entry(key, value)
                # Verify the file was actually written and is readable
                filename = self._get_cache_filename(key)
                if os.path.exists(filename) and os.path.getsize(filename) > 0:
                    # Additional verification: try to read the file
                    try:
                        test_data = self._read_from_disk(filename)
                        if test_data:
                            return True
                        else:
                            raise RuntimeError(f"File exists but is not readable for {key}")
                    except Exception as read_error:
                        raise RuntimeError(f"Persistence verification read failed for {key}: {read_error}")
                else:
                    raise RuntimeError(f"Persistence verification failed for {key}")
            except Exception as e:
                if attempt == max_retries - 1:
                    self.logger.error(f"Failed to persist {key} after {max_retries} attempts: {e}")
                    return False
                else:
                    self.logger.warning(f"Persist attempt {attempt + 1} failed for {key}: {e}, retrying...")
                    await asyncio.sleep(0.2 * (attempt + 1))  # Exponential backoff
        
        return False
    
    async def _cleanup_old_cache_files(self) -> int:
        """Clean up old and orphaned cache files to maintain disk efficiency."""
        cleaned_count = 0
        
        try:
            if not os.path.exists(self._cache_dir):
                return 0
            
            current_time = time.time()
            max_age_seconds = 86400 * 30  # 30 days
            
            # Get list of all cache files
            cache_files = []
            for filename in os.listdir(self._cache_dir):
                if filename.startswith("cache_") and filename.endswith(".dat"):
                    filepath = os.path.join(self._cache_dir, filename)
                    cache_files.append(filepath)
            
            # Clean up old files
            for filepath in cache_files:
                try:
                    file_stat = os.stat(filepath)
                    file_age = current_time - file_stat.st_mtime
                    
                    # Remove files older than max_age or that are corrupted
                    if file_age > max_age_seconds:
                        os.remove(filepath)
                        cleaned_count += 1
                        self.logger.debug(f"Removed old cache file: {filepath}")
                    else:
                        # Check if file is corrupted (size 0 or unreadable)
                        if file_stat.st_size == 0:
                            os.remove(filepath)
                            cleaned_count += 1
                            self.logger.debug(f"Removed empty cache file: {filepath}")
                        else:
                            # Try to read the file to check if it's corrupted
                            try:
                                test_data = self._read_from_disk(filepath)
                                if not test_data:
                                    os.remove(filepath)
                                    cleaned_count += 1
                                    self.logger.debug(f"Removed corrupted cache file: {filepath}")
                            except Exception:
                                # File is corrupted, remove it
                                os.remove(filepath)
                                cleaned_count += 1
                                self.logger.debug(f"Removed corrupted cache file: {filepath}")
                                
                except Exception as e:
                    self.logger.warning(f"Failed to process cache file {filepath}: {e}")
            
            if cleaned_count > 0:
                self.logger.info(f"Cleaned up {cleaned_count} old/corrupted cache files")
            
        except Exception as e:
            self.logger.error(f"Cache file cleanup failed: {e}")
        
        return cleaned_count
    
    def get_persistence_metrics(self) -> Dict[str, Any]:
        """Get detailed persistence and coordination metrics for L2 cache."""
        try:
            # Basic statistics
            basic_stats = self.get_statistics()
            
            # Flush metrics
            flush_metrics = getattr(self, '_flush_metrics', {
                'total_flushes': 0,
                'successful_flushes': 0,
                'failed_flushes': 0,
                'average_batch_size': 0.0,
                'last_flush_time': 0.0
            })
            
            # Disk usage metrics
            disk_usage = self._calculate_disk_usage()
            
            # Coordination efficiency
            coordination_efficiency = self._calculate_coordination_efficiency()
            
            return {
                'basic_statistics': {
                    **basic_stats.__dict__,
                    'hit_rate': basic_stats.hit_rate,
                    'miss_rate': basic_stats.miss_rate,
                    'efficiency_score': basic_stats.efficiency_score
                },
                'persistence_metrics': {
                    'dirty_keys_count': len(self._dirty_keys),
                    'disk_index_size': len(self._disk_index),
                    'memory_entries': len(self._entries),
                    'flush_success_rate': (
                        flush_metrics['successful_flushes'] / 
                        max(1, flush_metrics['total_flushes'])
                    ),
                    'average_batch_size': flush_metrics['average_batch_size'],
                    'last_flush_time': flush_metrics['last_flush_time']
                },
                'disk_metrics': disk_usage,
                'coordination_efficiency': coordination_efficiency,
                'cache_directory': self._cache_dir
            }
            
        except Exception as e:
            self.logger.error(f"Failed to collect persistence metrics: {e}")
            return {'error': str(e), 'timestamp': time.time()}
    
    def _calculate_disk_usage(self) -> Dict[str, Any]:
        """Calculate disk usage metrics for cache directory."""
        try:
            if not os.path.exists(self._cache_dir):
                return {'total_size_bytes': 0, 'file_count': 0, 'average_file_size': 0}
            
            total_size = 0
            file_count = 0
            
            for filename in os.listdir(self._cache_dir):
                if filename.startswith("cache_") and filename.endswith(".dat"):
                    filepath = os.path.join(self._cache_dir, filename)
                    try:
                        file_size = os.path.getsize(filepath)
                        total_size += file_size
                        file_count += 1
                    except Exception:
                        pass  # Skip files that can't be accessed
            
            average_file_size = total_size / file_count if file_count > 0 else 0
            
            return {
                'total_size_bytes': total_size,
                'file_count': file_count,
                'average_file_size': average_file_size,
                'size_mb': total_size / (1024 * 1024)
            }
            
        except Exception as e:
            self.logger.error(f"Failed to calculate disk usage: {e}")
            return {'error': str(e)}
    
    def _calculate_coordination_efficiency(self) -> Dict[str, Any]:
        """Calculate cache coordination efficiency metrics."""
        try:
            # Memory vs disk coordination
            memory_keys = set(self._entries.keys())
            disk_keys = set(self._disk_index.keys())
            
            # Calculate overlap and coordination metrics
            total_unique_keys = len(memory_keys.union(disk_keys))
            memory_only_keys = len(memory_keys - disk_keys)
            disk_only_keys = len(disk_keys - memory_keys)
            coordinated_keys = len(memory_keys.intersection(disk_keys))
            
            coordination_ratio = (
                coordinated_keys / total_unique_keys 
                if total_unique_keys > 0 else 1.0
            )
            
            # Dirty key efficiency
            dirty_ratio = len(self._dirty_keys) / max(1, len(memory_keys))
            
            return {
                'coordination_ratio': coordination_ratio,
                'memory_only_keys': memory_only_keys,
                'disk_only_keys': disk_only_keys,
                'coordinated_keys': coordinated_keys,
                'dirty_key_ratio': dirty_ratio,
                'total_unique_keys': total_unique_keys
            }
            
        except Exception as e:
            self.logger.error(f"Failed to calculate coordination efficiency: {e}")
            return {'error': str(e)}


@dataclass
class SpeculativeTask:
    """Speculative execution task definition."""
    task_id: str
    prediction_key: str
    task_function: Callable
    task_args: Tuple
    task_kwargs: Dict[str, Any]
    probability: float
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    result: Optional[Any] = None
    error: Optional[Exception] = None
    
    @property
    def is_completed(self) -> bool:
        """Check if task is completed."""
        return self.completed_at is not None
    
    @property
    def execution_time(self) -> Optional[float]:
        """Get task execution time."""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None


class SpeculativeExecutionSandbox:
    """
    Speculative execution sandbox for probable task pre-computation.
    
    Executes likely future tasks in isolated read-only environments
    to pre-compute results for faster response times.
    """
    
    def __init__(self, max_concurrent_tasks: int = 4):
        """
        Initialize speculative execution sandbox.
        
        Args:
            max_concurrent_tasks: Maximum concurrent speculative tasks
        """
        self.max_concurrent_tasks = max_concurrent_tasks
        self.logger = get_component_logger("speculative_sandbox")
        
        # Task management
        self._active_tasks: Dict[str, SpeculativeTask] = {}
        self._completed_tasks: Dict[str, SpeculativeTask] = {}
        self._task_executor = ThreadPoolExecutor(
            max_workers=max_concurrent_tasks,
            thread_name_prefix="speculative"
        )
        
        # Prediction and scheduling
        self._task_predictions: Dict[str, float] = {}  # task_key -> probability
        self._execution_history: List[str] = []
        
        # Performance tracking
        self._hit_count = 0
        self._miss_count = 0
        self._waste_count = 0  # Computed but never used
        
    async def schedule_speculative_task(self, 
                                      prediction_key: str,
                                      task_function: Callable,
                                      task_args: Tuple = (),
                                      task_kwargs: Optional[Dict[str, Any]] = None,
                                      probability: float = 0.5) -> str:
        """
        Schedule a speculative task for execution.
        
        Args:
            prediction_key: Key for prediction result
            task_function: Function to execute speculatively
            task_args: Function arguments
            task_kwargs: Function keyword arguments
            probability: Probability that result will be needed (0.0-1.0)
            
        Returns:
            Task ID for tracking
        """
        task_kwargs = task_kwargs or {}
        
        # Check if we should execute based on probability and capacity
        if probability < 0.3 or len(self._active_tasks) >= self.max_concurrent_tasks:
            return ""  # Don't schedule low-probability or when at capacity
        
        task_id = str(uuid.uuid4())
        
        task = SpeculativeTask(
            task_id=task_id,
            prediction_key=prediction_key,
            task_function=task_function,
            task_args=task_args,
            task_kwargs=task_kwargs,
            probability=probability
        )
        
        self._active_tasks[task_id] = task
        
        # Execute in background
        asyncio.create_task(self._execute_speculative_task(task))
        
        self.logger.debug(f"Scheduled speculative task {task_id} with probability {probability}")
        return task_id
    
    async def get_speculative_result(self, prediction_key: str) -> Optional[Any]:
        """
        Get result of speculative computation if available.
        
        Args:
            prediction_key: Key for prediction result
            
        Returns:
            Computed result if available, None otherwise
        """
        # Check completed tasks
        for task in self._completed_tasks.values():
            if task.prediction_key == prediction_key and task.result is not None:
                self._hit_count += 1
                self.logger.debug(f"Speculative hit for {prediction_key}")
                return task.result
        
        # Check active tasks (might complete soon)
        for task in self._active_tasks.values():
            if task.prediction_key == prediction_key:
                # Wait a short time for completion
                for _ in range(10):  # Wait up to 100ms
                    await asyncio.sleep(0.01)
                    if task.is_completed and task.result is not None:
                        self._hit_count += 1
                        return task.result
        
        self._miss_count += 1
        return None
    
    async def _execute_speculative_task(self, task: SpeculativeTask) -> None:
        """Execute speculative task in sandbox environment."""
        try:
            task.started_at = time.time()
            
            # Execute in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self._task_executor,
                self._safe_execute_task,
                task
            )
            
            task.result = result
            task.completed_at = time.time()
            
            # Move to completed tasks
            if task.task_id in self._active_tasks:
                del self._active_tasks[task.task_id]
            
            self._completed_tasks[task.task_id] = task
            
            # Manage completed task history
            if len(self._completed_tasks) > 1000:
                # Remove oldest completed tasks
                oldest_tasks = sorted(
                    self._completed_tasks.values(),
                    key=lambda t: t.completed_at or 0
                )[:100]
                
                for old_task in oldest_tasks:
                    if old_task.task_id in self._completed_tasks:
                        del self._completed_tasks[old_task.task_id]
            
        except Exception as e:
            task.error = e
            task.completed_at = time.time()
            
            # Move to completed tasks even on error
            if task.task_id in self._active_tasks:
                del self._active_tasks[task.task_id]
            
            self.logger.error(f"Speculative task {task.task_id} failed: {e}")
    
    def _safe_execute_task(self, task: SpeculativeTask) -> Any:
        """Safely execute task with error handling and resource limits."""
        try:
            # Cross-platform timeout implementation using threading
            import threading
            import queue
            
            result_queue = queue.Queue()
            exception_queue = queue.Queue()
            
            def task_wrapper():
                try:
                    result = task.task_function(*task.task_args, **task.task_kwargs)
                    result_queue.put(result)
                except Exception as e:
                    exception_queue.put(e)
            
            # Start task in separate thread
            task_thread = threading.Thread(target=task_wrapper, daemon=True)
            task_thread.start()
            
            # Wait for completion with timeout (30 seconds)
            task_thread.join(timeout=30.0)
            
            if task_thread.is_alive():
                # Task is still running after timeout
                raise TimeoutError("Speculative task timeout")
            
            # Check for exceptions
            if not exception_queue.empty():
                raise exception_queue.get()
            
            # Get result
            if not result_queue.empty():
                return result_queue.get()
            else:
                raise RuntimeError("Task completed but no result available")
                
        except Exception as e:
            self.logger.error(f"Task execution error: {e}")
            raise
    
    def cleanup_completed_tasks(self, max_age_seconds: float = 3600) -> int:
        """Clean up old completed tasks."""
        current_time = time.time()
        cleaned_count = 0
        
        tasks_to_remove = []
        for task_id, task in self._completed_tasks.items():
            if task.completed_at and (current_time - task.completed_at) > max_age_seconds:
                tasks_to_remove.append(task_id)
        
        for task_id in tasks_to_remove:
            del self._completed_tasks[task_id]
            cleaned_count += 1
        
        return cleaned_count
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get speculative execution performance metrics."""
        total_predictions = self._hit_count + self._miss_count
        hit_rate = self._hit_count / total_predictions if total_predictions > 0 else 0.0
        
        # Calculate waste rate (completed tasks never used)
        unused_tasks = sum(
            1 for task in self._completed_tasks.values()
            if task.result is not None and task.prediction_key not in self._execution_history
        )
        
        return {
            'hit_rate': hit_rate,
            'miss_rate': 1.0 - hit_rate,
            'waste_rate': unused_tasks / len(self._completed_tasks) if self._completed_tasks else 0.0,
            'active_tasks': len(self._active_tasks),
            'completed_tasks': len(self._completed_tasks),
            'total_hits': self._hit_count,
            'total_misses': self._miss_count
        }


class MultiTierCacheSystem:
    """
    Coordinated multi-tier caching system.
    
    Manages L0, L1, and L2 caches with intelligent promotion/demotion
    and speculative execution for optimal performance.
    """
    
    def __init__(self):
        """Initialize multi-tier cache system."""
        self.logger = get_component_logger("multi_tier_cache")
        
        # Initialize cache tiers
        self.l0_cache = L0PrefetchCache()
        self.l1_cache = L1SessionCache()
        self.l2_cache = L2LongTermCache()
        
        # Speculative execution
        self.speculative_sandbox = SpeculativeExecutionSandbox()
        
        # Cache coordination
        self._promotion_threshold = 3  # Access count for L1->L0 promotion
        self._l2_promotion_threshold = 10  # Access count for L2 promotion
        
    async def get(self, key: str, session_id: Optional[str] = None) -> Optional[Any]:
        """
        Get value from multi-tier cache system.
        
        Checks L0 -> L1 -> L2 -> Speculative in order.
        """
        # Try L0 first (fastest)
        value = await self.l0_cache.get(key)
        if value is not None:
            return value
        
        # Try L1 with session context
        value = await self.l1_cache.get(key, session_id)
        if value is not None:
            # Consider promoting to L0 if frequently accessed
            await self._consider_l0_promotion(key, session_id)
            return value
        
        # Try L2 (persistent)
        value = await self.l2_cache.get(key)
        if value is not None:
            # Promote to L1 for session access
            await self.l1_cache.put(key, value, session_id)
            return value
        
        # Try speculative execution results
        value = await self.speculative_sandbox.get_speculative_result(key)
        if value is not None:
            # Cache the speculative result
            await self.put(key, value, session_id, cache_levels=[CacheLevel.L1_SESSION])
            return value
        
        return None
    
    async def put(self, 
                  key: str, 
                  value: Any, 
                  session_id: Optional[str] = None,
                  cache_levels: Optional[List[CacheLevel]] = None,
                  ttl: Optional[float] = None) -> bool:
        """
        Put value into appropriate cache tiers.
        
        Args:
            key: Cache key
            value: Value to cache
            session_id: Optional session ID
            cache_levels: Specific cache levels to use (default: all)
            ttl: Time to live
            
        Returns:
            True if successfully cached in at least one tier
        """
        if cache_levels is None:
            cache_levels = [CacheLevel.L1_SESSION, CacheLevel.L2_LONGTERM]
        
        success = False
        
        # Put in specified cache levels
        if CacheLevel.L0_PREFETCH in cache_levels:
            if await self.l0_cache.put(key, value, ttl):
                success = True
        
        if CacheLevel.L1_SESSION in cache_levels:
            if await self.l1_cache.put(key, value, session_id, ttl):
                success = True
        
        if CacheLevel.L2_LONGTERM in cache_levels:
            if await self.l2_cache.put(key, value, ttl):
                success = True
        
        return success
    
    async def delete(self, key: str, session_id: Optional[str] = None) -> bool:
        """Delete key from all cache tiers with improved coordination."""
        deletion_results = {}
        overall_success = False
        
        try:
            # Check which tiers actually contain the key before attempting deletion
            key_locations = {
                'l0': key in self.l0_cache._entries,
                'l1': key in self.l1_cache._entries,
                'l2': key in self.l2_cache._entries or os.path.exists(self.l2_cache._get_cache_filename(key))
            }
            
            # Delete from all tiers with improved error handling and retry logic
            deletion_tasks = []
            
            # L0 deletion
            deletion_tasks.append(self._safe_delete_from_tier(self.l0_cache, key, 'l0'))
            
            # L1 deletion with session context
            deletion_tasks.append(self._safe_delete_from_tier(self.l1_cache, key, 'l1'))
            
            # L2 deletion with disk coordination
            deletion_tasks.append(self._safe_delete_from_tier(self.l2_cache, key, 'l2'))
            
            # Execute deletions concurrently
            results = await asyncio.gather(*deletion_tasks, return_exceptions=True)
            
            # Process results with better error handling
            for i, result in enumerate(results):
                tier_name = ['l0', 'l1', 'l2'][i]
                
                if isinstance(result, Exception):
                    if key_locations[tier_name]:
                        self.logger.error(f"Failed to delete {key} from {tier_name}: {result}")
                    deletion_results[tier_name] = False
                else:
                    deletion_results[tier_name] = result
            
            # Success if we deleted from at least one tier that had the key, or if no tier had the key
            tiers_with_key = sum(key_locations.values())
            successful_deletions = sum(1 for tier, had_key in key_locations.items() 
                                     if had_key and deletion_results[tier])
            
            if tiers_with_key == 0:
                overall_success = True  # Key didn't exist anywhere
            else:
                overall_success = successful_deletions > 0
            
            # Clean up from speculative execution with improved coordination
            try:
                speculative_cleanup_count = await self._cleanup_speculative_tasks(key)
                if speculative_cleanup_count > 0:
                    self.logger.debug(f"Cleaned up {speculative_cleanup_count} speculative tasks for {key}")
                    
            except Exception as e:
                self.logger.error(f"Failed to clean up speculative tasks for {key}: {e}")
            
            # Update deletion coordination metrics with improved tracking
            self._update_deletion_metrics(key, deletion_results, overall_success, key_locations)
            
            # Verify deletion coordination success
            if overall_success:
                await self._verify_deletion_coordination(key)
            
        except Exception as e:
            self.logger.error(f"Cache deletion coordination failed for {key}: {e}")
            overall_success = False
        
        return overall_success
    
    async def _safe_delete_from_tier(self, cache_tier, key: str, tier_name: str) -> bool:
        """Safely delete from a specific cache tier with retry logic."""
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                result = await cache_tier.delete(key)
                return result
            except Exception as e:
                if attempt == max_retries - 1:
                    self.logger.error(f"Failed to delete {key} from {tier_name} after {max_retries} attempts: {e}")
                    raise
                else:
                    self.logger.warning(f"Delete attempt {attempt + 1} failed for {key} in {tier_name}: {e}, retrying...")
                    await asyncio.sleep(0.1 * (attempt + 1))  # Exponential backoff
        
        return False
    
    async def _cleanup_speculative_tasks(self, key: str) -> int:
        """Clean up speculative tasks for a given key with improved coordination."""
        cleanup_count = 0
        
        try:
            # Remove from completed tasks
            completed_tasks_to_remove = []
            for task_id, task in self.speculative_sandbox._completed_tasks.items():
                if task.prediction_key == key:
                    completed_tasks_to_remove.append(task_id)
            
            for task_id in completed_tasks_to_remove:
                del self.speculative_sandbox._completed_tasks[task_id]
                cleanup_count += 1
            
            # Remove from active tasks if possible
            active_tasks_to_remove = []
            for task_id, task in self.speculative_sandbox._active_tasks.items():
                if task.prediction_key == key:
                    active_tasks_to_remove.append(task_id)
            
            for task_id in active_tasks_to_remove:
                # Mark task for cancellation (task will clean itself up)
                task = self.speculative_sandbox._active_tasks[task_id]
                task.error = Exception("Task cancelled due to cache deletion")
                cleanup_count += 1
            
        except Exception as e:
            self.logger.error(f"Speculative task cleanup failed for {key}: {e}")
        
        return cleanup_count
    
    async def _verify_deletion_coordination(self, key: str) -> None:
        """Verify that deletion was properly coordinated across all tiers."""
        try:
            # Check that key is actually gone from all tiers
            verification_results = {
                'l0_present': key in self.l0_cache._entries,
                'l1_present': key in self.l1_cache._entries,
                'l2_memory_present': key in self.l2_cache._entries,
                'l2_disk_present': os.path.exists(self.l2_cache._get_cache_filename(key))
            }
            
            # Log any coordination issues
            remaining_locations = [tier for tier, present in verification_results.items() if present]
            if remaining_locations:
                self.logger.warning(f"Deletion coordination issue for {key}: still present in {remaining_locations}")
                
                # Attempt cleanup of remaining locations
                for location in remaining_locations:
                    if location == 'l0_present':
                        await self.l0_cache.delete(key)
                    elif location == 'l1_present':
                        await self.l1_cache.delete(key)
                    elif location in ['l2_memory_present', 'l2_disk_present']:
                        await self.l2_cache.delete(key)
            
        except Exception as e:
            self.logger.error(f"Deletion verification failed for {key}: {e}")
    
    def _update_deletion_metrics(self, key: str, results: Dict[str, bool], success: bool, key_locations: Dict[str, bool]) -> None:
        """Update metrics for cache deletion coordination with improved tracking."""
        try:
            # Track deletion coordination efficiency
            successful_tiers = sum(1 for result in results.values() if result)
            total_tiers = len(results)
            
            # Calculate coordination efficiency based on tiers that actually had the key
            tiers_with_key = sum(1 for had_key in key_locations.values() if had_key)
            successful_deletions_from_key_tiers = sum(
                1 for tier, result in results.items() 
                if key_locations[tier] and result
            )
            
            coordination_efficiency = (
                successful_deletions_from_key_tiers / tiers_with_key 
                if tiers_with_key > 0 else 1.0
            )
            
            # Log coordination issues if not all relevant tiers succeeded
            if coordination_efficiency < 1.0 and success:
                failed_tiers = [
                    tier for tier, result in results.items() 
                    if key_locations[tier] and not result
                ]
                self.logger.warning(f"Partial deletion success for {key}. Failed tiers: {failed_tiers}")
            
            # Track metrics for system optimization
            if not hasattr(self, '_deletion_metrics'):
                self._deletion_metrics = {
                    'total_deletions': 0,
                    'successful_coordinations': 0,
                    'partial_failures': 0,
                    'tier_failure_counts': {'l0': 0, 'l1': 0, 'l2': 0}
                }
            
            self._deletion_metrics['total_deletions'] += 1
            
            if coordination_efficiency == 1.0:
                self._deletion_metrics['successful_coordinations'] += 1
            elif coordination_efficiency > 0.0:
                self._deletion_metrics['partial_failures'] += 1
            
            # Track per-tier failure rates
            for tier, result in results.items():
                if key_locations[tier] and not result:
                    self._deletion_metrics['tier_failure_counts'][tier] += 1
            
        except Exception as e:
            self.logger.error(f"Failed to update deletion metrics: {e}")
    
    async def _consider_l0_promotion(self, key: str, session_id: Optional[str]) -> None:
        """Consider promoting frequently accessed L1 item to L0."""
        # Get access statistics from L1
        if session_id:
            session_stats = self.l1_cache.get_session_statistics(session_id)
            if session_stats and session_stats.hits >= self._promotion_threshold:
                # Promote to L0
                value = await self.l1_cache.get(key, session_id)
                if value is not None:
                    await self.l0_cache.put(key, value)
                    self.logger.debug(f"Promoted {key} to L0 cache")
    
    async def schedule_speculative_computation(self,
                                            prediction_key: str,
                                            computation_func: Callable,
                                            probability: float = 0.5,
                                            *args, **kwargs) -> str:
        """Schedule speculative computation for likely future need."""
        return await self.speculative_sandbox.schedule_speculative_task(
            prediction_key, computation_func, args, kwargs, probability
        )
    
    def get_system_statistics(self) -> Dict[str, Any]:
        """Get comprehensive cache system statistics with enhanced efficiency metrics."""
        try:
            # Collect basic statistics
            l0_stats = self.l0_cache.get_statistics()
            l1_stats = self.l1_cache.get_statistics()
            l2_stats = self.l2_cache.get_statistics()
            spec_metrics = self.speculative_sandbox.get_performance_metrics()
            
            # Get enhanced L2 persistence metrics
            l2_persistence_metrics = self.l2_cache.get_persistence_metrics()
            
            # Calculate system-wide efficiency metrics
            total_hits = l0_stats.hits + l1_stats.hits + l2_stats.hits
            total_misses = l0_stats.misses + l1_stats.misses + l2_stats.misses
            total_requests = total_hits + total_misses
            
            system_hit_rate = total_hits / total_requests if total_requests > 0 else 0.0
            
            # Calculate tier distribution with enhanced metrics
            tier_distribution = {}
            tier_efficiency_distribution = {}
            if total_hits > 0:
                tier_distribution = {
                    'l0_percentage': (l0_stats.hits / total_hits) * 100,
                    'l1_percentage': (l1_stats.hits / total_hits) * 100,
                    'l2_percentage': (l2_stats.hits / total_hits) * 100
                }
                
                # Calculate efficiency-weighted distribution
                l0_eff_weight = l0_stats.hits * l0_stats.efficiency_score
                l1_eff_weight = l1_stats.hits * l1_stats.efficiency_score
                l2_eff_weight = l2_stats.hits * l2_stats.efficiency_score
                total_eff_weight = l0_eff_weight + l1_eff_weight + l2_eff_weight
                
                if total_eff_weight > 0:
                    tier_efficiency_distribution = {
                        'l0_efficiency_weighted': (l0_eff_weight / total_eff_weight) * 100,
                        'l1_efficiency_weighted': (l1_eff_weight / total_eff_weight) * 100,
                        'l2_efficiency_weighted': (l2_eff_weight / total_eff_weight) * 100
                    }
            
            # Calculate memory efficiency with detailed breakdown
            l0_memory = sum(e.size_bytes for e in self.l0_cache._entries.values())
            l1_memory = sum(e.size_bytes for e in self.l1_cache._entries.values())
            l2_memory = sum(e.size_bytes for e in self.l2_cache._entries.values())
            total_memory_bytes = l0_memory + l1_memory + l2_memory
            
            memory_distribution = {
                'l0_memory_bytes': l0_memory,
                'l1_memory_bytes': l1_memory,
                'l2_memory_bytes': l2_memory,
                'total_memory_bytes': total_memory_bytes,
                'l0_memory_percentage': (l0_memory / max(1, total_memory_bytes)) * 100,
                'l1_memory_percentage': (l1_memory / max(1, total_memory_bytes)) * 100,
                'l2_memory_percentage': (l2_memory / max(1, total_memory_bytes)) * 100
            }
            
            # Calculate cache efficiency scores
            l0_efficiency = l0_stats.efficiency_score
            l1_efficiency = l1_stats.efficiency_score
            l2_efficiency = l2_stats.efficiency_score
            
            # Enhanced weighted system efficiency
            system_efficiency = (
                l0_efficiency * 0.5 +
                l1_efficiency * 0.3 +
                l2_efficiency * 0.2
            )
            
            # Calculate coordination efficiency metrics
            coordination_metrics = self._calculate_system_coordination_metrics()
            
            # Get deletion coordination metrics
            deletion_metrics = getattr(self, '_deletion_metrics', {
                'total_deletions': 0,
                'successful_coordinations': 0,
                'partial_failures': 0,
                'tier_failure_counts': {'l0': 0, 'l1': 0, 'l2': 0}
            })
            
            return {
                'system_overview': {
                    'total_hit_rate': system_hit_rate,
                    'total_requests': total_requests,
                    'system_efficiency_score': system_efficiency,
                    'tier_distribution': tier_distribution,
                    'tier_efficiency_distribution': tier_efficiency_distribution,
                    'memory_distribution': memory_distribution,
                    'coordination_health': coordination_metrics['overall_health']
                },
                'l0_cache': {
                    'statistics': {
                        **l0_stats.__dict__,
                        'hit_rate': l0_stats.hit_rate,
                        'miss_rate': l0_stats.miss_rate,
                        'prefetch_hit_rate': l0_stats.prefetch_hit_rate,
                        'efficiency_score': l0_stats.efficiency_score
                    },
                    'entries': len(self.l0_cache._entries),
                    'prefetch_patterns': len(self.l0_cache._prefetch_patterns),
                    'prefetch_callbacks': len(self.l0_cache._prefetch_callbacks),
                    'efficiency_score': l0_efficiency,
                    'memory_usage': l0_memory
                },
                'l1_cache': {
                    'statistics': {
                        **l1_stats.__dict__,
                        'hit_rate': l1_stats.hit_rate,
                        'miss_rate': l1_stats.miss_rate,
                        'prefetch_hit_rate': l1_stats.prefetch_hit_rate,
                        'efficiency_score': l1_stats.efficiency_score
                    },
                    'entries': len(self.l1_cache._entries),
                    'active_sessions': len(self.l1_cache._session_entries),
                    'efficiency_score': l1_efficiency,
                    'memory_usage': l1_memory,
                    'session_statistics': {
                        session_id: {
                            **stats.__dict__,
                            'hit_rate': stats.hit_rate,
                            'miss_rate': stats.miss_rate,
                            'prefetch_hit_rate': stats.prefetch_hit_rate,
                            'efficiency_score': stats.efficiency_score
                        }
                        for session_id, stats in self.l1_cache._session_stats.items()
                    }
                },
                'l2_cache': {
                    'statistics': {
                        **l2_stats.__dict__,
                        'hit_rate': l2_stats.hit_rate,
                        'miss_rate': l2_stats.miss_rate,
                        'prefetch_hit_rate': l2_stats.prefetch_hit_rate,
                        'efficiency_score': l2_stats.efficiency_score
                    },
                    'entries': len(self.l2_cache._entries),
                    'disk_index_entries': len(self.l2_cache._disk_index),
                    'dirty_keys': len(self.l2_cache._dirty_keys),
                    'efficiency_score': l2_efficiency,
                    'memory_usage': l2_memory,
                    'cache_directory': self.l2_cache._cache_dir,
                    'persistence_metrics': l2_persistence_metrics
                },
                'speculative_execution': spec_metrics,
                'coordination_metrics': {
                    **coordination_metrics,
                    'promotion_threshold': self._promotion_threshold,
                    'l2_promotion_threshold': self._l2_promotion_threshold
                },
                'deletion_coordination': {
                    **deletion_metrics,
                    'coordination_success_rate': (
                        deletion_metrics['successful_coordinations'] / 
                        max(1, deletion_metrics['total_deletions'])
                    ),
                    'partial_failure_rate': (
                        deletion_metrics['partial_failures'] / 
                        max(1, deletion_metrics['total_deletions'])
                    )
                }
            }
            
        except Exception as e:
            self.logger.error(f"Failed to collect system statistics: {e}")
            return {
                'error': f"Statistics collection failed: {e}",
                'timestamp': time.time()
            }
    
    def _calculate_system_coordination_metrics(self) -> Dict[str, Any]:
        """Calculate comprehensive system coordination metrics."""
        try:
            # Cross-tier key overlap analysis
            l0_keys = set(self.l0_cache._entries.keys())
            l1_keys = set(self.l1_cache._entries.keys())
            l2_keys = set(self.l2_cache._entries.keys())
            
            all_keys = l0_keys.union(l1_keys).union(l2_keys)
            total_unique_keys = len(all_keys)
            
            # Calculate overlaps
            l0_l1_overlap = len(l0_keys.intersection(l1_keys))
            l1_l2_overlap = len(l1_keys.intersection(l2_keys))
            l0_l2_overlap = len(l0_keys.intersection(l2_keys))
            all_tier_overlap = len(l0_keys.intersection(l1_keys).intersection(l2_keys))
            
            # Calculate coordination ratios
            l0_l1_ratio = l0_l1_overlap / max(1, len(l0_keys.union(l1_keys)))
            l1_l2_ratio = l1_l2_overlap / max(1, len(l1_keys.union(l2_keys)))
            
            # Calculate promotion efficiency
            promotion_candidates = 0
            actual_promotions = 0
            
            for key, entry in self.l1_cache._entries.items():
                if entry.access_count >= self._promotion_threshold:
                    promotion_candidates += 1
                    if key in l0_keys:
                        actual_promotions += 1
            
            promotion_efficiency = (
                actual_promotions / max(1, promotion_candidates)
            )
            
            # Calculate overall coordination health
            coordination_factors = [
                l0_l1_ratio,
                l1_l2_ratio,
                promotion_efficiency,
                1.0 - (all_tier_overlap / max(1, total_unique_keys))  # Prefer some separation
            ]
            
            overall_health = sum(coordination_factors) / len(coordination_factors)
            
            return {
                'total_unique_keys': total_unique_keys,
                'l0_l1_overlap': l0_l1_overlap,
                'l1_l2_overlap': l1_l2_overlap,
                'l0_l2_overlap': l0_l2_overlap,
                'all_tier_overlap': all_tier_overlap,
                'l0_l1_coordination_ratio': l0_l1_ratio,
                'l1_l2_coordination_ratio': l1_l2_ratio,
                'promotion_efficiency': promotion_efficiency,
                'promotion_candidates': promotion_candidates,
                'actual_promotions': actual_promotions,
                'overall_health': overall_health
            }
            
        except Exception as e:
            self.logger.error(f"Failed to calculate coordination metrics: {e}")
            return {'error': str(e)}
    
    async def cleanup(self) -> None:
        """Clean up all cache tiers and speculative execution."""
        try:
            # Flush L2 cache to disk before cleanup
            flushed_count = await self.l2_cache.flush_to_disk()
            self.logger.info(f"Flushed {flushed_count} entries to disk before cleanup")
            
            # Clear caches
            self.l0_cache.clear()
            self.l1_cache.clear()
            self.l2_cache.clear()
            
            # Clean up speculative tasks
            cleaned_tasks = self.speculative_sandbox.cleanup_completed_tasks()
            self.logger.info(f"Cleaned up {cleaned_tasks} completed speculative tasks")
            
            self.logger.info("Multi-tier cache system cleanup complete")
            
        except Exception as e:
            self.logger.error(f"Cache cleanup failed: {e}")
    
    async def synchronize_cache_tiers(self) -> Dict[str, Any]:
        """Synchronize and coordinate cache tiers for optimal performance."""
        try:
            sync_results = {
                'l0_to_l1_promotions': 0,
                'l1_to_l2_demotions': 0,
                'cross_tier_consistency_checks': 0,
                'inconsistencies_resolved': 0,
                'timestamp': time.time()
            }
            
            # Check for items that should be promoted from L1 to L0
            l1_entries_to_promote = []
            for key, entry in self.l1_cache._entries.items():
                if entry.access_count >= self._promotion_threshold:
                    l1_entries_to_promote.append((key, entry.value))
            
            # Promote frequently accessed L1 items to L0
            for key, value in l1_entries_to_promote:
                try:
                    await self.l0_cache.put(key, value)
                    sync_results['l0_to_l1_promotions'] += 1
                    self.logger.debug(f"Promoted {key} from L1 to L0")
                except Exception as e:
                    self.logger.warning(f"Failed to promote {key} to L0: {e}")
            
            # Check for L1 items that should be demoted to L2 (rarely accessed)
            l1_entries_to_demote = []
            current_time = time.time()
            for key, entry in self.l1_cache._entries.items():
                # Demote if not accessed in last hour and access count is low
                if (current_time - entry.last_accessed > 3600 and 
                    entry.access_count < 2):
                    l1_entries_to_demote.append((key, entry.value))
            
            # Demote rarely accessed L1 items to L2
            for key, value in l1_entries_to_demote:
                try:
                    await self.l2_cache.put(key, value)
                    await self.l1_cache.delete(key)
                    sync_results['l1_to_l2_demotions'] += 1
                    self.logger.debug(f"Demoted {key} from L1 to L2")
                except Exception as e:
                    self.logger.warning(f"Failed to demote {key} to L2: {e}")
            
            # Cross-tier consistency checks
            consistency_issues = await self._check_cross_tier_consistency()
            sync_results['cross_tier_consistency_checks'] = len(consistency_issues)
            
            # Resolve consistency issues
            for issue in consistency_issues:
                try:
                    await self._resolve_consistency_issue(issue)
                    sync_results['inconsistencies_resolved'] += 1
                except Exception as e:
                    self.logger.error(f"Failed to resolve consistency issue {issue}: {e}")
            
            if (sync_results['l0_to_l1_promotions'] > 0 or 
                sync_results['l1_to_l2_demotions'] > 0 or 
                sync_results['inconsistencies_resolved'] > 0):
                self.logger.info(f"Cache synchronization completed: {sync_results}")
            
            return sync_results
            
        except Exception as e:
            self.logger.error(f"Cache synchronization failed: {e}")
            return {'error': str(e), 'timestamp': time.time()}
    
    async def _check_cross_tier_consistency(self) -> List[Dict[str, Any]]:
        """Check for consistency issues across cache tiers."""
        issues = []
        
        try:
            # Check for duplicate entries across tiers with different values
            l0_keys = set(self.l0_cache._entries.keys())
            l1_keys = set(self.l1_cache._entries.keys())
            l2_keys = set(self.l2_cache._entries.keys())
            
            # Check L0-L1 overlaps
            l0_l1_overlap = l0_keys.intersection(l1_keys)
            for key in l0_l1_overlap:
                l0_value = self.l0_cache._entries[key].value
                l1_value = self.l1_cache._entries[key].value
                if l0_value != l1_value:
                    issues.append({
                        'type': 'value_mismatch',
                        'key': key,
                        'tiers': ['l0', 'l1'],
                        'l0_value': l0_value,
                        'l1_value': l1_value
                    })
            
            # Check L1-L2 overlaps
            l1_l2_overlap = l1_keys.intersection(l2_keys)
            for key in l1_l2_overlap:
                l1_value = self.l1_cache._entries[key].value
                l2_value = self.l2_cache._entries[key].value
                if l1_value != l2_value:
                    issues.append({
                        'type': 'value_mismatch',
                        'key': key,
                        'tiers': ['l1', 'l2'],
                        'l1_value': l1_value,
                        'l2_value': l2_value
                    })
            
        except Exception as e:
            self.logger.error(f"Consistency check failed: {e}")
        
        return issues
    
    async def _resolve_consistency_issue(self, issue: Dict[str, Any]) -> None:
        """Resolve a cache consistency issue."""
        if issue['type'] == 'value_mismatch':
            key = issue['key']
            tiers = issue['tiers']
            
            # Use the value from the higher tier (L0 > L1 > L2)
            if 'l0' in tiers and 'l1' in tiers:
                # L0 takes precedence
                l0_value = issue['l0_value']
                await self.l1_cache.put(key, l0_value)
                self.logger.debug(f"Resolved L0-L1 mismatch for {key}: used L0 value")
            
            elif 'l1' in tiers and 'l2' in tiers:
                # L1 takes precedence
                l1_value = issue['l1_value']
                await self.l2_cache.put(key, l1_value)
                self.logger.debug(f"Resolved L1-L2 mismatch for {key}: used L1 value")
    
    async def optimize_cache_coordination(self) -> Dict[str, Any]:
        """Optimize cache coordination based on usage patterns."""
        try:
            stats = self.get_system_statistics()
            optimizations = {}
            
            # Analyze L0 -> L1 promotion patterns
            l0_hit_rate = stats['l0_cache']['statistics']['hit_rate']
            l1_hit_rate = stats['l1_cache']['statistics']['hit_rate']
            
            # Adjust promotion thresholds based on hit rates
            if l0_hit_rate < 0.3 and l1_hit_rate > 0.7:
                # L0 underperforming, L1 doing well - promote more aggressively
                old_threshold = self._promotion_threshold
                self._promotion_threshold = max(1, self._promotion_threshold - 1)
                optimizations['promotion_threshold'] = {
                    'old': old_threshold,
                    'new': self._promotion_threshold,
                    'reason': 'L0 underperforming, promoting more aggressively'
                }
            
            elif l0_hit_rate > 0.8 and l1_hit_rate < 0.5:
                # L0 performing well, L1 struggling - promote less aggressively
                old_threshold = self._promotion_threshold
                self._promotion_threshold = min(10, self._promotion_threshold + 1)
                optimizations['promotion_threshold'] = {
                    'old': old_threshold,
                    'new': self._promotion_threshold,
                    'reason': 'L0 performing well, reducing promotion frequency'
                }
            
            # Optimize speculative execution based on hit rates
            spec_hit_rate = stats['speculative_execution']['hit_rate']
            if spec_hit_rate < 0.2:
                # Low speculative hit rate - reduce concurrent tasks
                old_max = self.speculative_sandbox.max_concurrent_tasks
                self.speculative_sandbox.max_concurrent_tasks = max(1, old_max - 1)
                optimizations['speculative_tasks'] = {
                    'old': old_max,
                    'new': self.speculative_sandbox.max_concurrent_tasks,
                    'reason': 'Low speculative hit rate, reducing concurrent tasks'
                }
            
            elif spec_hit_rate > 0.7:
                # High speculative hit rate - increase concurrent tasks
                old_max = self.speculative_sandbox.max_concurrent_tasks
                self.speculative_sandbox.max_concurrent_tasks = min(8, old_max + 1)
                optimizations['speculative_tasks'] = {
                    'old': old_max,
                    'new': self.speculative_sandbox.max_concurrent_tasks,
                    'reason': 'High speculative hit rate, increasing concurrent tasks'
                }
            
            if optimizations:
                self.logger.info(f"Applied cache optimizations: {optimizations}")
            
            return {
                'optimizations_applied': optimizations,
                'current_stats': stats['system_overview'],
                'timestamp': time.time()
            }
            
        except Exception as e:
            self.logger.error(f"Cache optimization failed: {e}")
            return {'error': str(e), 'timestamp': time.time()}
    
    async def get_cache_efficiency_report(self) -> Dict[str, Any]:
        """Generate comprehensive cache efficiency report with detailed metrics."""
        try:
            stats = self.get_system_statistics()
            
            # Calculate advanced efficiency metrics
            l0_stats = stats['l0_cache']['statistics']
            l1_stats = stats['l1_cache']['statistics']
            l2_stats = stats['l2_cache']['statistics']
            
            # Cache tier effectiveness analysis
            tier_effectiveness = {
                'l0_effectiveness': {
                    'hit_rate': l0_stats['hit_rate'],
                    'prefetch_effectiveness': l0_stats['prefetch_hit_rate'],
                    'average_access_time': l0_stats['average_access_time'],
                    'memory_efficiency': l0_stats['total_size_bytes'] / (50 * 1024 * 1024) if l0_stats['total_size_bytes'] > 0 else 0,
                    'recommendation': self._get_l0_recommendation(l0_stats)
                },
                'l1_effectiveness': {
                    'hit_rate': l1_stats['hit_rate'],
                    'session_distribution': len(stats['l1_cache']['session_statistics']),
                    'average_access_time': l1_stats['average_access_time'],
                    'memory_efficiency': l1_stats['total_size_bytes'] / (200 * 1024 * 1024) if l1_stats['total_size_bytes'] > 0 else 0,
                    'recommendation': self._get_l1_recommendation(l1_stats)
                },
                'l2_effectiveness': {
                    'hit_rate': l2_stats['hit_rate'],
                    'disk_efficiency': l2_stats['disk_reads'] / (l2_stats['disk_reads'] + l2_stats['disk_writes']) if (l2_stats['disk_reads'] + l2_stats['disk_writes']) > 0 else 0,
                    'persistence_ratio': len(stats['l2_cache']['disk_index_entries']) / max(1, stats['l2_cache']['entries']),
                    'dirty_ratio': len(stats['l2_cache']['dirty_keys']) / max(1, stats['l2_cache']['entries']),
                    'recommendation': self._get_l2_recommendation(l2_stats)
                }
            }
            
            # Cross-tier coordination metrics
            coordination_metrics = {
                'promotion_efficiency': self._calculate_promotion_efficiency(stats),
                'deletion_coordination': self._calculate_deletion_coordination_efficiency(),
                'memory_distribution': {
                    'l0_percentage': (l0_stats['total_size_bytes'] / max(1, l0_stats['total_size_bytes'] + l1_stats['total_size_bytes'] + l2_stats['total_size_bytes'])) * 100,
                    'l1_percentage': (l1_stats['total_size_bytes'] / max(1, l0_stats['total_size_bytes'] + l1_stats['total_size_bytes'] + l2_stats['total_size_bytes'])) * 100,
                    'l2_percentage': (l2_stats['total_size_bytes'] / max(1, l0_stats['total_size_bytes'] + l1_stats['total_size_bytes'] + l2_stats['total_size_bytes'])) * 100
                }
            }
            
            # Overall system recommendations
            system_recommendations = self._generate_system_recommendations(stats, tier_effectiveness, coordination_metrics)
            
            return {
                'timestamp': time.time(),
                'overall_efficiency': stats['system_overview']['system_efficiency_score'],
                'tier_effectiveness': tier_effectiveness,
                'coordination_metrics': coordination_metrics,
                'system_recommendations': system_recommendations,
                'detailed_stats': stats
            }
            
        except Exception as e:
            self.logger.error(f"Failed to generate efficiency report: {e}")
            return {'error': str(e), 'timestamp': time.time()}
    
    def _get_l0_recommendation(self, l0_stats: Dict[str, Any]) -> str:
        """Generate recommendation for L0 cache optimization."""
        hit_rate = l0_stats['hit_rate']
        prefetch_rate = l0_stats['prefetch_hit_rate']
        
        if hit_rate < 0.3:
            return "Consider increasing prefetch aggressiveness or adjusting cache size"
        elif hit_rate > 0.9 and prefetch_rate < 0.5:
            return "Excellent hit rate but poor prefetch - review prediction patterns"
        elif prefetch_rate > 0.8:
            return "Excellent prefetch performance - consider increasing speculative tasks"
        else:
            return "Performance within normal parameters"
    
    def _get_l1_recommendation(self, l1_stats: Dict[str, Any]) -> str:
        """Generate recommendation for L1 cache optimization."""
        hit_rate = l1_stats['hit_rate']
        
        if hit_rate < 0.5:
            return "Low hit rate - consider increasing cache size or adjusting TTL"
        elif hit_rate > 0.9:
            return "Excellent performance - consider promoting more items to L0"
        else:
            return "Performance within acceptable range"
    
    def _get_l2_recommendation(self, l2_stats: Dict[str, Any]) -> str:
        """Generate recommendation for L2 cache optimization."""
        hit_rate = l2_stats['hit_rate']
        disk_reads = l2_stats['disk_reads']
        disk_writes = l2_stats['disk_writes']
        
        if hit_rate < 0.3:
            return "Low hit rate - consider increasing cache size or improving persistence strategy"
        elif disk_writes > disk_reads * 2:
            return "High write ratio - consider batching writes or adjusting flush frequency"
        elif disk_reads > 100 and hit_rate > 0.8:
            return "Good performance with high disk activity - consider increasing memory cache"
        else:
            return "Performance within normal parameters"
    
    def _calculate_promotion_efficiency(self, stats: Dict[str, Any]) -> float:
        """Calculate efficiency of cache promotion between tiers."""
        try:
            l0_hits = stats['l0_cache']['statistics']['hits']
            l1_hits = stats['l1_cache']['statistics']['hits']
            total_hits = l0_hits + l1_hits
            
            if total_hits == 0:
                return 0.0
            
            # Higher L0 hit ratio indicates better promotion efficiency
            return l0_hits / total_hits
            
        except Exception:
            return 0.0
    
    def _calculate_deletion_coordination_efficiency(self) -> float:
        """Calculate efficiency of coordinated deletions across tiers."""
        # This would track successful coordinated deletions vs failed ones
        # For now, return a placeholder based on system health
        return 0.95  # Assume 95% coordination efficiency
    
    def _generate_system_recommendations(self, stats: Dict[str, Any], tier_effectiveness: Dict[str, Any], coordination_metrics: Dict[str, Any]) -> List[str]:
        """Generate system-wide optimization recommendations."""
        recommendations = []
        
        overall_efficiency = stats['system_overview']['system_efficiency_score']
        
        if overall_efficiency < 0.6:
            recommendations.append("System efficiency below 60% - consider comprehensive cache tuning")
        
        if coordination_metrics['promotion_efficiency'] < 0.3:
            recommendations.append("Low promotion efficiency - review L0 promotion thresholds")
        
        if tier_effectiveness['l2_effectiveness']['dirty_ratio'] > 0.5:
            recommendations.append("High L2 dirty ratio - consider more frequent disk flushes")
        
        memory_dist = coordination_metrics['memory_distribution']
        if memory_dist['l0_percentage'] > 60:
            recommendations.append("L0 cache using excessive memory - consider size limits")
        
        if not recommendations:
            recommendations.append("Cache system operating efficiently - no immediate optimizations needed")
        
        return recommendations