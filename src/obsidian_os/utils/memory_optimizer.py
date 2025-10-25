"""
Memory Usage Optimization and Garbage Collection for ObsidianOS.

Implements advanced memory management, garbage collection optimization,
memory leak detection, and resource cleanup for long-running processes.
"""

import gc
import sys
import time
import threading
import asyncio
import psutil
import weakref
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set, Callable, Union
from collections import defaultdict, deque
import numpy as np

from obsidian_os.utils.logging import get_component_logger


class MemoryPressure(Enum):
    """Memory pressure levels."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class GCStrategy(Enum):
    """Garbage collection strategies."""
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"
    ADAPTIVE = "adaptive"


@dataclass
class MemoryMetrics:
    """Memory usage metrics."""
    timestamp: float
    total_memory_mb: int
    used_memory_mb: int
    available_memory_mb: int
    memory_percent: float
    
    # Process-specific metrics
    process_memory_mb: int
    process_memory_percent: float
    
    # Python-specific metrics
    python_objects_count: int
    gc_collections: Tuple[int, int, int]  # Generation 0, 1, 2 collections
    
    # Component memory tracking
    component_memory_usage: Dict[str, int] = field(default_factory=dict)
    
    @property
    def memory_pressure(self) -> MemoryPressure:
        """Determine memory pressure level."""
        if self.memory_percent >= 95.0:
            return MemoryPressure.CRITICAL
        elif self.memory_percent >= 85.0:
            return MemoryPressure.HIGH
        elif self.memory_percent >= 70.0:
            return MemoryPressure.MODERATE
        else:
            return MemoryPressure.LOW


@dataclass
class MemoryPool:
    """Memory pool for efficient object allocation."""
    pool_id: str
    object_type: type
    max_size: int
    current_size: int = 0
    
    # Pool storage
    _available_objects: deque = field(default_factory=deque)
    _allocated_objects: Set[int] = field(default_factory=set)
    
    # Statistics
    allocations: int = 0
    deallocations: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    
    def allocate(self) -> Any:
        """Allocate object from pool."""
        self.allocations += 1
        
        if self._available_objects:
            obj = self._available_objects.popleft()
            self._allocated_objects.add(id(obj))
            self.cache_hits += 1
            return obj
        else:
            # Create new object
            obj = self.object_type()
            self._allocated_objects.add(id(obj))
            self.current_size += 1
            self.cache_misses += 1
            return obj
    
    def deallocate(self, obj: Any) -> bool:
        """Return object to pool."""
        obj_id = id(obj)
        
        if obj_id not in self._allocated_objects:
            return False
        
        self._allocated_objects.remove(obj_id)
        self.deallocations += 1
        
        # Reset object state if possible
        if hasattr(obj, 'reset'):
            obj.reset()
        
        # Add back to pool if not at capacity
        if len(self._available_objects) < self.max_size:
            self._available_objects.append(obj)
        else:
            self.current_size -= 1
        
        return True
    
    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total_requests = self.cache_hits + self.cache_misses
        return self.cache_hits / max(total_requests, 1)
    
    @property
    def utilization(self) -> float:
        """Calculate pool utilization."""
        return len(self._allocated_objects) / max(self.current_size, 1)


class MemoryTracker:
    """
    Component-level memory usage tracking.
    
    Tracks memory allocation and deallocation per component
    to identify memory leaks and optimization opportunities.
    """
    
    def __init__(self):
        self.logger = get_component_logger("memory_tracker")
        
        # Component memory tracking
        self._component_allocations: Dict[str, List[Tuple[float, int]]] = defaultdict(list)
        self._component_peak_usage: Dict[str, int] = {}
        self._component_current_usage: Dict[str, int] = defaultdict(int)
        
        # Memory leak detection
        self._allocation_history: deque = deque(maxlen=1000)
        self._leak_candidates: Dict[str, List[Tuple[float, int]]] = defaultdict(list)
        
        # Weak references for object tracking
        self._tracked_objects: Dict[str, List[weakref.ref]] = defaultdict(list)
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def track_allocation(self, component_id: str, size_bytes: int, obj: Optional[Any] = None) -> None:
        """Track memory allocation for component."""
        with self.lock:
            timestamp = time.time()
            
            # Update component usage
            self._component_current_usage[component_id] += size_bytes
            self._component_allocations[component_id].append((timestamp, size_bytes))
            
            # Update peak usage
            current_usage = self._component_current_usage[component_id]
            if current_usage > self._component_peak_usage.get(component_id, 0):
                self._component_peak_usage[component_id] = current_usage
            
            # Track object if provided
            if obj is not None:
                weak_ref = weakref.ref(obj, lambda ref: self._on_object_deleted(component_id, size_bytes))
                self._tracked_objects[component_id].append(weak_ref)
            
            # Add to allocation history for leak detection
            self._allocation_history.append((timestamp, component_id, size_bytes))
            
            # Clean old allocations
            self._cleanup_old_allocations(component_id)
    
    def track_deallocation(self, component_id: str, size_bytes: int) -> None:
        """Track memory deallocation for component."""
        with self.lock:
            self._component_current_usage[component_id] = max(
                0, self._component_current_usage[component_id] - size_bytes
            )
    
    def _on_object_deleted(self, component_id: str, size_bytes: int) -> None:
        """Callback when tracked object is garbage collected."""
        self.track_deallocation(component_id, size_bytes)
    
    def _cleanup_old_allocations(self, component_id: str) -> None:
        """Clean up old allocation records."""
        cutoff_time = time.time() - 3600.0  # Keep 1 hour of history
        
        allocations = self._component_allocations[component_id]
        self._component_allocations[component_id] = [
            (timestamp, size) for timestamp, size in allocations
            if timestamp >= cutoff_time
        ]
    
    def detect_memory_leaks(self, time_window_seconds: float = 3600.0) -> Dict[str, Dict[str, Any]]:
        """Detect potential memory leaks in components."""
        with self.lock:
            leak_report = {}
            cutoff_time = time.time() - time_window_seconds
            
            for component_id, allocations in self._component_allocations.items():
                # Filter recent allocations
                recent_allocations = [
                    (timestamp, size) for timestamp, size in allocations
                    if timestamp >= cutoff_time
                ]
                
                if len(recent_allocations) < 10:  # Need sufficient data
                    continue
                
                # Calculate allocation trend
                timestamps = [t for t, _ in recent_allocations]
                sizes = [s for _, s in recent_allocations]
                
                # Simple linear regression for trend
                n = len(timestamps)
                sum_t = sum(timestamps)
                sum_s = sum(sizes)
                sum_ts = sum(t * s for t, s in zip(timestamps, sizes))
                sum_t2 = sum(t * t for t in timestamps)
                
                # Calculate slope (trend)
                denominator = n * sum_t2 - sum_t * sum_t
                if denominator != 0:
                    slope = (n * sum_ts - sum_t * sum_s) / denominator
                else:
                    slope = 0
                
                # Detect leak if positive trend and high current usage
                current_usage = self._component_current_usage[component_id]
                peak_usage = self._component_peak_usage.get(component_id, 0)
                
                is_leak_candidate = (
                    slope > 0 and  # Increasing memory usage
                    current_usage > peak_usage * 0.8 and  # Near peak usage
                    len(recent_allocations) > 50  # Frequent allocations
                )
                
                if is_leak_candidate:
                    leak_report[component_id] = {
                        'current_usage_mb': current_usage / 1024 / 1024,
                        'peak_usage_mb': peak_usage / 1024 / 1024,
                        'allocation_trend_bytes_per_second': slope,
                        'recent_allocations_count': len(recent_allocations),
                        'total_allocated_mb': sum(sizes) / 1024 / 1024,
                        'leak_severity': self._calculate_leak_severity(slope, current_usage, peak_usage)
                    }
            
            return leak_report
    
    def _calculate_leak_severity(self, slope: float, current_usage: int, peak_usage: int) -> str:
        """Calculate leak severity level."""
        usage_ratio = current_usage / max(peak_usage, 1)
        
        if slope > 1000000 and usage_ratio > 0.9:  # 1MB/s trend, near peak
            return "critical"
        elif slope > 100000 and usage_ratio > 0.8:  # 100KB/s trend
            return "high"
        elif slope > 10000 and usage_ratio > 0.7:  # 10KB/s trend
            return "moderate"
        else:
            return "low"
    
    def get_component_memory_stats(self, component_id: Optional[str] = None) -> Dict[str, Any]:
        """Get memory statistics for component(s)."""
        with self.lock:
            if component_id:
                components = {component_id: self._component_current_usage.get(component_id, 0)}
            else:
                components = dict(self._component_current_usage)
            
            stats = {}
            for comp_id, current_usage in components.items():
                peak_usage = self._component_peak_usage.get(comp_id, 0)
                allocations = self._component_allocations.get(comp_id, [])
                tracked_objects = len(self._tracked_objects.get(comp_id, []))
                
                stats[comp_id] = {
                    'current_usage_mb': current_usage / 1024 / 1024,
                    'peak_usage_mb': peak_usage / 1024 / 1024,
                    'allocation_count': len(allocations),
                    'tracked_objects': tracked_objects,
                    'usage_trend': self._calculate_usage_trend(allocations)
                }
            
            return stats
    
    def _calculate_usage_trend(self, allocations: List[Tuple[float, int]]) -> str:
        """Calculate usage trend for allocations."""
        if len(allocations) < 5:
            return "insufficient_data"
        
        recent_allocations = allocations[-10:]  # Last 10 allocations
        older_allocations = allocations[-20:-10] if len(allocations) >= 20 else []
        
        if not older_allocations:
            return "insufficient_data"
        
        recent_avg = sum(size for _, size in recent_allocations) / len(recent_allocations)
        older_avg = sum(size for _, size in older_allocations) / len(older_allocations)
        
        if recent_avg > older_avg * 1.2:
            return "increasing"
        elif recent_avg < older_avg * 0.8:
            return "decreasing"
        else:
            return "stable"


class GarbageCollectionOptimizer:
    """
    Garbage collection optimization for long-running processes.
    
    Implements adaptive GC strategies, memory pressure monitoring,
    and intelligent collection scheduling.
    """
    
    def __init__(self):
        self.logger = get_component_logger("gc_optimizer")
        
        # GC configuration
        self.gc_strategy = GCStrategy.ADAPTIVE
        self.gc_thresholds = {
            GCStrategy.CONSERVATIVE: (700, 10, 10),
            GCStrategy.BALANCED: (500, 8, 8),
            GCStrategy.AGGRESSIVE: (300, 5, 5),
            GCStrategy.ADAPTIVE: (500, 8, 8)  # Starting point
        }
        
        # GC statistics
        self.gc_stats = {
            'collections_triggered': 0,
            'objects_collected': 0,
            'memory_freed_mb': 0.0,
            'total_gc_time_seconds': 0.0
        }
        
        # Adaptive parameters
        self.adaptive_params = {
            'memory_pressure_threshold': 0.8,
            'gc_frequency_multiplier': 1.0,
            'last_adjustment_time': time.time()
        }
        
        # Memory pressure history
        self.pressure_history: deque = deque(maxlen=100)
        
        # Lock for thread safety
        self.lock = threading.RLock()
        
        # Set initial GC thresholds
        self._apply_gc_thresholds()
    
    def _apply_gc_thresholds(self) -> None:
        """Apply current GC thresholds."""
        thresholds = self.gc_thresholds[self.gc_strategy]
        gc.set_threshold(*thresholds)
        self.logger.debug(f"Applied GC thresholds: {thresholds}")
    
    def optimize_for_memory_pressure(self, memory_metrics: MemoryMetrics) -> None:
        """Optimize GC based on current memory pressure."""
        with self.lock:
            pressure = memory_metrics.memory_pressure
            self.pressure_history.append((time.time(), pressure))
            
            # Adjust strategy based on pressure
            if pressure == MemoryPressure.CRITICAL:
                self._set_strategy(GCStrategy.AGGRESSIVE)
                self._trigger_emergency_collection()
            elif pressure == MemoryPressure.HIGH:
                self._set_strategy(GCStrategy.AGGRESSIVE)
            elif pressure == MemoryPressure.MODERATE:
                self._set_strategy(GCStrategy.BALANCED)
            else:
                if self.gc_strategy == GCStrategy.ADAPTIVE:
                    self._adapt_strategy(memory_metrics)
                else:
                    self._set_strategy(GCStrategy.CONSERVATIVE)
    
    def _set_strategy(self, strategy: GCStrategy) -> None:
        """Set GC strategy."""
        if self.gc_strategy != strategy:
            self.gc_strategy = strategy
            self._apply_gc_thresholds()
            self.logger.info(f"Changed GC strategy to {strategy.value}")
    
    def _adapt_strategy(self, memory_metrics: MemoryMetrics) -> None:
        """Adapt GC strategy based on performance metrics."""
        current_time = time.time()
        
        # Only adapt every 5 minutes
        if current_time - self.adaptive_params['last_adjustment_time'] < 300:
            return
        
        # Analyze recent pressure history
        recent_pressure = [p for t, p in self.pressure_history if current_time - t < 600]  # Last 10 minutes
        
        if not recent_pressure:
            return
        
        # Count high pressure occurrences
        high_pressure_count = sum(1 for p in recent_pressure if p in [MemoryPressure.HIGH, MemoryPressure.CRITICAL])
        high_pressure_ratio = high_pressure_count / len(recent_pressure)
        
        # Adjust thresholds based on pressure patterns
        current_thresholds = list(self.gc_thresholds[GCStrategy.ADAPTIVE])
        
        if high_pressure_ratio > 0.3:  # Frequent high pressure
            # Make GC more aggressive
            self.adaptive_params['gc_frequency_multiplier'] *= 0.9
            current_thresholds = [int(t * 0.9) for t in current_thresholds]
        elif high_pressure_ratio < 0.1:  # Rare high pressure
            # Make GC less aggressive
            self.adaptive_params['gc_frequency_multiplier'] *= 1.1
            current_thresholds = [int(t * 1.1) for t in current_thresholds]
        
        # Clamp thresholds to reasonable ranges
        current_thresholds[0] = max(100, min(1000, current_thresholds[0]))
        current_thresholds[1] = max(5, min(20, current_thresholds[1]))
        current_thresholds[2] = max(5, min(20, current_thresholds[2]))
        
        # Update adaptive thresholds
        self.gc_thresholds[GCStrategy.ADAPTIVE] = tuple(current_thresholds)
        self._apply_gc_thresholds()
        
        self.adaptive_params['last_adjustment_time'] = current_time
        self.logger.debug(f"Adapted GC thresholds to {current_thresholds}")
    
    def _trigger_emergency_collection(self) -> None:
        """Trigger emergency garbage collection."""
        start_time = time.time()
        
        # Get pre-collection stats
        pre_objects = len(gc.get_objects())
        
        # Force collection of all generations
        collected = 0
        for generation in range(3):
            collected += gc.collect(generation)
        
        # Get post-collection stats
        post_objects = len(gc.get_objects())
        collection_time = time.time() - start_time
        
        # Update statistics
        with self.lock:
            self.gc_stats['collections_triggered'] += 1
            self.gc_stats['objects_collected'] += collected
            self.gc_stats['total_gc_time_seconds'] += collection_time
        
        self.logger.warning(
            f"Emergency GC: collected {collected} objects, "
            f"reduced from {pre_objects} to {post_objects} objects "
            f"in {collection_time:.3f}s"
        )
    
    def schedule_collection(self, target_generation: int = 2) -> None:
        """Schedule garbage collection for specific generation."""
        start_time = time.time()
        
        collected = gc.collect(target_generation)
        collection_time = time.time() - start_time
        
        with self.lock:
            self.gc_stats['collections_triggered'] += 1
            self.gc_stats['objects_collected'] += collected
            self.gc_stats['total_gc_time_seconds'] += collection_time
        
        self.logger.debug(f"Scheduled GC gen {target_generation}: collected {collected} objects in {collection_time:.3f}s")
    
    def get_gc_statistics(self) -> Dict[str, Any]:
        """Get garbage collection statistics."""
        with self.lock:
            # Get current GC stats
            gc_counts = gc.get_count()
            gc_stats_builtin = gc.get_stats()
            
            return {
                'strategy': self.gc_strategy.value,
                'current_thresholds': gc.get_threshold(),
                'current_counts': gc_counts,
                'builtin_stats': gc_stats_builtin,
                'optimizer_stats': dict(self.gc_stats),
                'adaptive_params': dict(self.adaptive_params),
                'pressure_history_length': len(self.pressure_history)
            }


class MemoryPoolManager:
    """
    Memory pool management for efficient object allocation.
    
    Manages pools of commonly used objects to reduce allocation
    overhead and garbage collection pressure.
    """
    
    def __init__(self):
        self.logger = get_component_logger("memory_pool_manager")
        
        # Memory pools by type
        self.pools: Dict[str, MemoryPool] = {}
        
        # Pool configuration
        self.pool_configs = {
            'numpy_arrays': {'max_size': 100, 'object_type': lambda: np.zeros(1024)},
            'dict_objects': {'max_size': 200, 'object_type': dict},
            'list_objects': {'max_size': 200, 'object_type': list},
            'binary_frames': {'max_size': 50, 'object_type': lambda: bytearray(64)}
        }
        
        # Lock for thread safety
        self.lock = threading.RLock()
        
        # Initialize default pools
        self._initialize_default_pools()
    
    def _initialize_default_pools(self) -> None:
        """Initialize default memory pools."""
        for pool_id, config in self.pool_configs.items():
            self.create_pool(
                pool_id=pool_id,
                object_type=config['object_type'],
                max_size=config['max_size']
            )
    
    def create_pool(self, pool_id: str, object_type: Union[type, Callable], max_size: int) -> bool:
        """Create new memory pool."""
        with self.lock:
            if pool_id in self.pools:
                self.logger.warning(f"Pool {pool_id} already exists")
                return False
            
            # Handle callable object types
            if callable(object_type) and not isinstance(object_type, type):
                actual_type = object_type
            else:
                actual_type = object_type
            
            pool = MemoryPool(
                pool_id=pool_id,
                object_type=actual_type,
                max_size=max_size
            )
            
            self.pools[pool_id] = pool
            self.logger.info(f"Created memory pool {pool_id} with max size {max_size}")
            return True
    
    def allocate_from_pool(self, pool_id: str) -> Optional[Any]:
        """Allocate object from specified pool."""
        with self.lock:
            pool = self.pools.get(pool_id)
            if not pool:
                self.logger.error(f"Pool {pool_id} not found")
                return None
            
            return pool.allocate()
    
    def return_to_pool(self, pool_id: str, obj: Any) -> bool:
        """Return object to specified pool."""
        with self.lock:
            pool = self.pools.get(pool_id)
            if not pool:
                return False
            
            return pool.deallocate(obj)
    
    def optimize_pools(self, memory_metrics: MemoryMetrics) -> None:
        """Optimize pool sizes based on memory pressure."""
        with self.lock:
            pressure = memory_metrics.memory_pressure
            
            for pool_id, pool in self.pools.items():
                if pressure == MemoryPressure.CRITICAL:
                    # Shrink pools aggressively
                    self._shrink_pool(pool, 0.5)
                elif pressure == MemoryPressure.HIGH:
                    # Moderate shrinking
                    self._shrink_pool(pool, 0.7)
                elif pressure == MemoryPressure.LOW:
                    # Allow pools to grow if hit rate is high
                    if pool.hit_rate > 0.8 and pool.utilization > 0.7:
                        self._grow_pool(pool, 1.2)
    
    def _shrink_pool(self, pool: MemoryPool, factor: float) -> None:
        """Shrink pool by factor."""
        new_max_size = max(1, int(pool.max_size * factor))
        
        # Remove excess objects
        while len(pool._available_objects) > new_max_size:
            pool._available_objects.pop()
            pool.current_size -= 1
        
        pool.max_size = new_max_size
        self.logger.debug(f"Shrunk pool {pool.pool_id} to max size {new_max_size}")
    
    def _grow_pool(self, pool: MemoryPool, factor: float) -> None:
        """Grow pool by factor."""
        new_max_size = min(1000, int(pool.max_size * factor))  # Cap at 1000
        pool.max_size = new_max_size
        self.logger.debug(f"Grew pool {pool.pool_id} to max size {new_max_size}")
    
    def get_pool_statistics(self) -> Dict[str, Any]:
        """Get statistics for all memory pools."""
        with self.lock:
            stats = {}
            
            for pool_id, pool in self.pools.items():
                stats[pool_id] = {
                    'max_size': pool.max_size,
                    'current_size': pool.current_size,
                    'available_objects': len(pool._available_objects),
                    'allocated_objects': len(pool._allocated_objects),
                    'allocations': pool.allocations,
                    'deallocations': pool.deallocations,
                    'hit_rate': pool.hit_rate,
                    'utilization': pool.utilization
                }
            
            return stats


class MemoryOptimizer:
    """
    Comprehensive memory optimization system.
    
    Integrates memory tracking, garbage collection optimization,
    and memory pool management for optimal memory usage.
    """
    
    def __init__(self):
        self.logger = get_component_logger("memory_optimizer")
        
        # Component systems
        self.memory_tracker = MemoryTracker()
        self.gc_optimizer = GarbageCollectionOptimizer()
        self.pool_manager = MemoryPoolManager()
        
        # Monitoring
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        self.monitoring_interval = 60.0  # seconds
        
        # Metrics history
        self.metrics_history: deque = deque(maxlen=1000)
        
        # Alert callbacks
        self.alert_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        
        # Optimization statistics
        self.optimization_stats = {
            'memory_freed_mb': 0.0,
            'gc_optimizations': 0,
            'pool_optimizations': 0,
            'leak_detections': 0
        }
    
    async def start_monitoring(self) -> None:
        """Start memory optimization monitoring."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("Started memory optimization monitoring")
    
    async def stop_monitoring(self) -> None:
        """Stop memory optimization monitoring."""
        self.monitoring_active = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Stopped memory optimization monitoring")
    
    async def _monitoring_loop(self) -> None:
        """Main memory optimization monitoring loop."""
        while self.monitoring_active:
            try:
                # Collect memory metrics
                metrics = self._collect_memory_metrics()
                self.metrics_history.append(metrics)
                
                # Optimize based on metrics
                await self._optimize_memory_usage(metrics)
                
                # Check for memory leaks
                await self._check_memory_leaks()
                
                # Sleep until next monitoring cycle
                await asyncio.sleep(self.monitoring_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Memory monitoring loop error: {e}")
                await asyncio.sleep(5.0)
    
    def _collect_memory_metrics(self) -> MemoryMetrics:
        """Collect current memory metrics."""
        # System memory
        memory_info = psutil.virtual_memory()
        
        # Process memory
        process = psutil.Process()
        process_memory = process.memory_info()
        
        # Python GC stats
        gc_counts = gc.get_count()
        
        # Component memory usage
        component_usage = self.memory_tracker.get_component_memory_stats()
        component_memory = {
            comp_id: int(stats['current_usage_mb'] * 1024 * 1024)
            for comp_id, stats in component_usage.items()
        }
        
        return MemoryMetrics(
            timestamp=time.time(),
            total_memory_mb=int(memory_info.total / 1024 / 1024),
            used_memory_mb=int(memory_info.used / 1024 / 1024),
            available_memory_mb=int(memory_info.available / 1024 / 1024),
            memory_percent=memory_info.percent,
            process_memory_mb=int(process_memory.rss / 1024 / 1024),
            process_memory_percent=process.memory_percent(),
            python_objects_count=len(gc.get_objects()),
            gc_collections=gc_counts,
            component_memory_usage=component_memory
        )
    
    async def _optimize_memory_usage(self, metrics: MemoryMetrics) -> None:
        """Optimize memory usage based on current metrics."""
        # Optimize garbage collection
        self.gc_optimizer.optimize_for_memory_pressure(metrics)
        self.optimization_stats['gc_optimizations'] += 1
        
        # Optimize memory pools
        self.pool_manager.optimize_pools(metrics)
        self.optimization_stats['pool_optimizations'] += 1
        
        # Trigger alerts if needed
        await self._check_memory_alerts(metrics)
    
    async def _check_memory_leaks(self) -> None:
        """Check for memory leaks and trigger alerts."""
        leak_report = self.memory_tracker.detect_memory_leaks()
        
        if leak_report:
            self.optimization_stats['leak_detections'] += 1
            
            # Trigger leak alerts
            for component_id, leak_info in leak_report.items():
                alert_data = {
                    'component_id': component_id,
                    'leak_info': leak_info,
                    'timestamp': time.time()
                }
                
                await self._trigger_alert('memory_leak', alert_data)
    
    async def _check_memory_alerts(self, metrics: MemoryMetrics) -> None:
        """Check for memory-related alerts."""
        # Critical memory pressure
        if metrics.memory_pressure == MemoryPressure.CRITICAL:
            await self._trigger_alert('critical_memory_pressure', {
                'memory_percent': metrics.memory_percent,
                'available_mb': metrics.available_memory_mb,
                'process_memory_mb': metrics.process_memory_mb
            })
        
        # High process memory usage
        if metrics.process_memory_percent > 50.0:  # Process using >50% of system memory
            await self._trigger_alert('high_process_memory', {
                'process_memory_percent': metrics.process_memory_percent,
                'process_memory_mb': metrics.process_memory_mb
            })
        
        # Rapid object growth
        if len(self.metrics_history) >= 2:
            prev_metrics = self.metrics_history[-2]
            object_growth_rate = (
                (metrics.python_objects_count - prev_metrics.python_objects_count) /
                max(metrics.timestamp - prev_metrics.timestamp, 1)
            )
            
            if object_growth_rate > 1000:  # >1000 objects per second
                await self._trigger_alert('rapid_object_growth', {
                    'growth_rate_per_second': object_growth_rate,
                    'current_objects': metrics.python_objects_count
                })
    
    async def _trigger_alert(self, alert_type: str, alert_data: Dict[str, Any]) -> None:
        """Trigger memory optimization alert."""
        for callback in self.alert_callbacks:
            try:
                callback(alert_type, alert_data)
            except Exception as e:
                self.logger.error(f"Alert callback error: {e}")
    
    def add_alert_callback(self, callback: Callable[[str, Dict[str, Any]], None]) -> None:
        """Add alert callback."""
        self.alert_callbacks.append(callback)
    
    def track_component_allocation(self, component_id: str, size_bytes: int, obj: Optional[Any] = None) -> None:
        """Track memory allocation for component."""
        self.memory_tracker.track_allocation(component_id, size_bytes, obj)
    
    def track_component_deallocation(self, component_id: str, size_bytes: int) -> None:
        """Track memory deallocation for component."""
        self.memory_tracker.track_deallocation(component_id, size_bytes)
    
    def allocate_from_pool(self, pool_id: str) -> Optional[Any]:
        """Allocate object from memory pool."""
        return self.pool_manager.allocate_from_pool(pool_id)
    
    def return_to_pool(self, pool_id: str, obj: Any) -> bool:
        """Return object to memory pool."""
        return self.pool_manager.return_to_pool(pool_id, obj)
    
    def force_garbage_collection(self) -> Dict[str, Any]:
        """Force garbage collection and return statistics."""
        start_time = time.time()
        
        # Get pre-collection stats
        pre_objects = len(gc.get_objects())
        pre_memory = psutil.Process().memory_info().rss
        
        # Force collection
        collected = sum(gc.collect(gen) for gen in range(3))
        
        # Get post-collection stats
        post_objects = len(gc.get_objects())
        post_memory = psutil.Process().memory_info().rss
        
        collection_time = time.time() - start_time
        memory_freed = max(0, pre_memory - post_memory)
        
        # Update statistics
        self.optimization_stats['memory_freed_mb'] += memory_freed / 1024 / 1024
        
        return {
            'objects_collected': collected,
            'objects_before': pre_objects,
            'objects_after': post_objects,
            'memory_freed_mb': memory_freed / 1024 / 1024,
            'collection_time_seconds': collection_time
        }
    
    def get_optimization_report(self) -> Dict[str, Any]:
        """Get comprehensive memory optimization report."""
        current_metrics = self._collect_memory_metrics()
        
        return {
            'timestamp': time.time(),
            'current_metrics': {
                'memory_pressure': current_metrics.memory_pressure.value,
                'memory_percent': current_metrics.memory_percent,
                'process_memory_mb': current_metrics.process_memory_mb,
                'python_objects': current_metrics.python_objects_count
            },
            'component_memory': self.memory_tracker.get_component_memory_stats(),
            'memory_leaks': self.memory_tracker.detect_memory_leaks(),
            'gc_statistics': self.gc_optimizer.get_gc_statistics(),
            'pool_statistics': self.pool_manager.get_pool_statistics(),
            'optimization_stats': dict(self.optimization_stats),
            'metrics_history_length': len(self.metrics_history)
        }