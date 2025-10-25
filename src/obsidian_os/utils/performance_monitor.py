"""
Energy and Performance Monitoring for ObsidianOS.

Implements comprehensive monitoring of energy consumption, latency metrics,
prefetch hit-rates, and model drift tracking for the adaptive fidelity system.
"""

import time
import threading
import asyncio
import statistics
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Callable
from collections import deque, defaultdict
import numpy as np

from obsidian_os.core.config import get_config
from obsidian_os.utils.logging import get_component_logger


class MetricType(Enum):
    """Types of performance metrics."""
    ENERGY_CONSUMPTION = "energy_consumption"
    LATENCY = "latency"
    PREFETCH_HIT_RATE = "prefetch_hit_rate"
    MODEL_DRIFT = "model_drift"
    ACCURACY = "accuracy"
    THROUGHPUT = "throughput"
    MEMORY_USAGE = "memory_usage"


@dataclass
class PerformanceMetric:
    """Individual performance metric measurement."""
    metric_type: MetricType
    component_id: str
    timestamp: float
    value: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def age_seconds(self) -> float:
        """Get age of metric in seconds."""
        return time.time() - self.timestamp


@dataclass
class EnergyMeasurement:
    """Energy consumption measurement for a component."""
    component_id: str
    operation_id: str
    start_time: float
    end_time: float
    energy_joules: float
    operation_type: str
    
    @property
    def duration_seconds(self) -> float:
        """Get operation duration in seconds."""
        return self.end_time - self.start_time
    
    @property
    def power_watts(self) -> float:
        """Calculate average power consumption in watts."""
        if self.duration_seconds > 0:
            return self.energy_joules / self.duration_seconds
        return 0.0


@dataclass
class LatencyMeasurement:
    """Latency measurement for operations."""
    operation_id: str
    component_id: str
    operation_type: str
    start_time: float
    end_time: float
    success: bool
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def latency_ms(self) -> float:
        """Get latency in milliseconds."""
        return (self.end_time - self.start_time) * 1000.0


@dataclass
class PrefetchMetrics:
    """Prefetch cache performance metrics."""
    cache_level: str  # L0, L1, L2
    component_id: str
    timestamp: float
    
    # Hit/miss statistics
    total_requests: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    
    # Waste calculation
    prefetched_items: int = 0
    used_prefetched_items: int = 0
    
    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate."""
        if self.total_requests == 0:
            return 0.0
        return self.cache_hits / self.total_requests
    
    @property
    def waste_rate(self) -> float:
        """Calculate prefetch waste rate."""
        if self.prefetched_items == 0:
            return 0.0
        return 1.0 - (self.used_prefetched_items / self.prefetched_items)


@dataclass
class ModelDriftMetrics:
    """Model drift tracking using KL divergence."""
    model_id: str
    baseline_distribution: np.ndarray
    current_distribution: np.ndarray
    timestamp: float
    sample_size: int
    
    @property
    def kl_divergence(self) -> float:
        """Calculate KL divergence from baseline."""
        # Add small epsilon to avoid log(0)
        epsilon = 1e-8
        baseline = self.baseline_distribution + epsilon
        current = self.current_distribution + epsilon
        
        # Normalize distributions
        baseline = baseline / np.sum(baseline)
        current = current / np.sum(current)
        
        # Calculate KL divergence: D_KL(P||Q) = sum(P * log(P/Q))
        return np.sum(current * np.log(current / baseline))


class EnergyTracker:
    """
    Energy consumption tracking per component.
    
    Tracks energy usage in Joules per query for each system component
    and provides detailed energy efficiency analysis.
    """
    
    def __init__(self):
        self.logger = get_component_logger("energy_tracker")
        
        # Energy measurements storage
        self.measurements: List[EnergyMeasurement] = []
        self.active_operations: Dict[str, Tuple[str, float, str]] = {}  # op_id -> (component_id, start_time, op_type)
        
        # Component energy profiles
        self.component_profiles: Dict[str, Dict[str, float]] = {}
        
        # Lock for thread safety
        self.lock = threading.RLock()
        
        # Initialize component profiles
        self._initialize_energy_profiles()
    
    def _initialize_energy_profiles(self) -> None:
        """Initialize energy profiles for different components."""
        # Base energy consumption profiles (Joules per operation)
        self.component_profiles = {
            'persona': {
                'base_power_watts': 2.0,
                'processing_multiplier': 1.0,
                'idle_power_watts': 0.5
            },
            'relay_network': {
                'base_power_watts': 1.5,
                'processing_multiplier': 0.8,
                'idle_power_watts': 0.3
            },
            'super_ai_alpha': {
                'base_power_watts': 5.0,
                'processing_multiplier': 2.0,
                'idle_power_watts': 1.0
            },
            'super_ai_omega': {
                'base_power_watts': 5.0,
                'processing_multiplier': 2.0,
                'idle_power_watts': 1.0
            },
            'bridger': {
                'base_power_watts': 3.0,
                'processing_multiplier': 1.5,
                'idle_power_watts': 0.8
            },
            'sentinel': {
                'base_power_watts': 1.0,
                'processing_multiplier': 0.5,
                'idle_power_watts': 0.2
            },
            'interpreter': {
                'base_power_watts': 2.5,
                'processing_multiplier': 1.2,
                'idle_power_watts': 0.4
            },
            'architect': {
                'base_power_watts': 3.5,
                'processing_multiplier': 1.8,
                'idle_power_watts': 0.6
            },
            'warden': {
                'base_power_watts': 2.0,
                'processing_multiplier': 1.0,
                'idle_power_watts': 0.4
            },
            'chronicler': {
                'base_power_watts': 1.5,
                'processing_multiplier': 0.7,
                'idle_power_watts': 0.3
            },
            'umbra': {
                'base_power_watts': 4.0,
                'processing_multiplier': 2.5,
                'idle_power_watts': 0.8
            }
        }
    
    def start_operation(self, operation_id: str, component_id: str, operation_type: str) -> None:
        """Start tracking energy for an operation."""
        with self.lock:
            start_time = time.time()
            self.active_operations[operation_id] = (component_id, start_time, operation_type)
            self.logger.debug(f"Started energy tracking for {operation_id} on {component_id}")
    
    def end_operation(self, operation_id: str, additional_metadata: Optional[Dict[str, Any]] = None) -> Optional[EnergyMeasurement]:
        """End tracking energy for an operation and calculate consumption."""
        with self.lock:
            if operation_id not in self.active_operations:
                self.logger.warning(f"Operation {operation_id} not found in active operations")
                return None
            
            component_id, start_time, operation_type = self.active_operations[operation_id]
            end_time = time.time()
            
            # Calculate energy consumption
            energy_joules = self._calculate_energy_consumption(
                component_id, operation_type, end_time - start_time, additional_metadata
            )
            
            # Create measurement
            measurement = EnergyMeasurement(
                component_id=component_id,
                operation_id=operation_id,
                start_time=start_time,
                end_time=end_time,
                energy_joules=energy_joules,
                operation_type=operation_type
            )
            
            # Store measurement
            self.measurements.append(measurement)
            
            # Remove from active operations
            del self.active_operations[operation_id]
            
            # Keep measurements bounded
            if len(self.measurements) > 10000:
                self.measurements = self.measurements[-5000:]
            
            self.logger.debug(f"Completed energy tracking for {operation_id}: {energy_joules:.4f}J")
            return measurement
    
    def _calculate_energy_consumption(self, 
                                    component_id: str, 
                                    operation_type: str, 
                                    duration_seconds: float,
                                    metadata: Optional[Dict[str, Any]] = None) -> float:
        """Calculate energy consumption for an operation."""
        profile = self.component_profiles.get(component_id, {
            'base_power_watts': 2.0,
            'processing_multiplier': 1.0,
            'idle_power_watts': 0.5
        })
        
        base_power = profile['base_power_watts']
        processing_multiplier = profile['processing_multiplier']
        
        # Adjust for operation complexity
        complexity_multiplier = 1.0
        if metadata:
            # Adjust based on operation metadata
            if 'model_parameters' in metadata:
                # More parameters = more energy
                params = metadata['model_parameters']
                complexity_multiplier *= (1.0 + params / 10_000_000)  # Scale by 10M parameters
            
            if 'precision_level' in metadata:
                # Lower precision = less energy
                precision_map = {'int4': 0.3, 'int8': 0.6, 'fp16': 0.8, 'fp32': 1.0}
                precision_multiplier = precision_map.get(metadata['precision_level'], 1.0)
                complexity_multiplier *= precision_multiplier
        
        # Calculate total energy
        power_watts = base_power * processing_multiplier * complexity_multiplier
        energy_joules = power_watts * duration_seconds
        
        return energy_joules
    
    def get_component_energy_stats(self, component_id: str, time_window_seconds: Optional[float] = None) -> Dict[str, float]:
        """Get energy statistics for a specific component."""
        with self.lock:
            cutoff_time = time.time() - (time_window_seconds or 3600.0)  # Default 1 hour
            
            component_measurements = [
                m for m in self.measurements 
                if m.component_id == component_id and m.end_time >= cutoff_time
            ]
            
            if not component_measurements:
                return {
                    'total_energy_joules': 0.0,
                    'average_energy_per_operation': 0.0,
                    'operations_count': 0,
                    'average_power_watts': 0.0
                }
            
            total_energy = sum(m.energy_joules for m in component_measurements)
            total_duration = sum(m.duration_seconds for m in component_measurements)
            
            return {
                'total_energy_joules': total_energy,
                'average_energy_per_operation': total_energy / len(component_measurements),
                'operations_count': len(component_measurements),
                'average_power_watts': total_energy / max(total_duration, 0.001)
            }
    
    def get_system_energy_breakdown(self, time_window_seconds: Optional[float] = None) -> Dict[str, Dict[str, float]]:
        """Get energy breakdown for all components."""
        with self.lock:
            breakdown = {}
            
            # Get all unique component IDs
            component_ids = set(m.component_id for m in self.measurements)
            
            for component_id in component_ids:
                breakdown[component_id] = self.get_component_energy_stats(component_id, time_window_seconds)
            
            return breakdown


class LatencyProfiler:
    """
    Latency monitoring with P95/P99 response time calculation.
    
    Tracks response times for all operations and provides detailed
    latency analysis including percentile calculations.
    """
    
    def __init__(self, max_measurements: int = 10000):
        self.logger = get_component_logger("latency_profiler")
        self.max_measurements = max_measurements
        
        # Latency measurements storage
        self.measurements: List[LatencyMeasurement] = []
        self.active_operations: Dict[str, Tuple[str, str, float]] = {}  # op_id -> (component_id, op_type, start_time)
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def start_operation(self, operation_id: str, component_id: str, operation_type: str) -> None:
        """Start tracking latency for an operation."""
        with self.lock:
            start_time = time.time()
            self.active_operations[operation_id] = (component_id, operation_type, start_time)
    
    def end_operation(self, operation_id: str, success: bool = True, metadata: Optional[Dict[str, Any]] = None) -> Optional[LatencyMeasurement]:
        """End tracking latency for an operation."""
        with self.lock:
            if operation_id not in self.active_operations:
                self.logger.warning(f"Operation {operation_id} not found in active operations")
                return None
            
            component_id, operation_type, start_time = self.active_operations[operation_id]
            end_time = time.time()
            
            # Create measurement
            measurement = LatencyMeasurement(
                operation_id=operation_id,
                component_id=component_id,
                operation_type=operation_type,
                start_time=start_time,
                end_time=end_time,
                success=success,
                metadata=metadata or {}
            )
            
            # Store measurement
            self.measurements.append(measurement)
            
            # Remove from active operations
            del self.active_operations[operation_id]
            
            # Keep measurements bounded
            if len(self.measurements) > self.max_measurements:
                self.measurements = self.measurements[-self.max_measurements//2:]
            
            return measurement
    
    def get_latency_percentiles(self, 
                               component_id: Optional[str] = None,
                               operation_type: Optional[str] = None,
                               time_window_seconds: Optional[float] = None,
                               success_only: bool = True) -> Dict[str, float]:
        """Calculate latency percentiles (P50, P95, P99)."""
        with self.lock:
            cutoff_time = time.time() - (time_window_seconds or 3600.0)  # Default 1 hour
            
            # Filter measurements
            filtered_measurements = []
            for m in self.measurements:
                if m.end_time < cutoff_time:
                    continue
                if component_id and m.component_id != component_id:
                    continue
                if operation_type and m.operation_type != operation_type:
                    continue
                if success_only and not m.success:
                    continue
                
                filtered_measurements.append(m)
            
            if not filtered_measurements:
                return {
                    'count': 0,
                    'p50_ms': 0.0,
                    'p95_ms': 0.0,
                    'p99_ms': 0.0,
                    'mean_ms': 0.0,
                    'min_ms': 0.0,
                    'max_ms': 0.0
                }
            
            # Extract latencies
            latencies_ms = [m.latency_ms for m in filtered_measurements]
            latencies_ms.sort()
            
            # Calculate percentiles
            count = len(latencies_ms)
            p50_idx = int(count * 0.50)
            p95_idx = int(count * 0.95)
            p99_idx = int(count * 0.99)
            
            return {
                'count': count,
                'p50_ms': latencies_ms[p50_idx] if p50_idx < count else 0.0,
                'p95_ms': latencies_ms[p95_idx] if p95_idx < count else 0.0,
                'p99_ms': latencies_ms[p99_idx] if p99_idx < count else 0.0,
                'mean_ms': statistics.mean(latencies_ms),
                'min_ms': min(latencies_ms),
                'max_ms': max(latencies_ms)
            }
    
    def get_component_latency_breakdown(self, time_window_seconds: Optional[float] = None) -> Dict[str, Dict[str, float]]:
        """Get latency breakdown by component."""
        with self.lock:
            breakdown = {}
            
            # Get all unique component IDs
            component_ids = set(m.component_id for m in self.measurements)
            
            for component_id in component_ids:
                breakdown[component_id] = self.get_latency_percentiles(
                    component_id=component_id,
                    time_window_seconds=time_window_seconds
                )
            
            return breakdown


class PrefetchAnalyzer:
    """
    Prefetch hit-rate measurement and waste calculation.
    
    Tracks cache performance across multiple tiers (L0, L1, L2)
    and calculates waste from unused prefetched items.
    """
    
    def __init__(self):
        self.logger = get_component_logger("prefetch_analyzer")
        
        # Prefetch metrics storage
        self.metrics: List[PrefetchMetrics] = []
        
        # Current metrics per cache level and component
        self.current_metrics: Dict[Tuple[str, str], PrefetchMetrics] = {}  # (component_id, cache_level) -> metrics
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def record_cache_access(self, component_id: str, cache_level: str, hit: bool) -> None:
        """Record a cache access (hit or miss)."""
        with self.lock:
            key = (component_id, cache_level)
            
            if key not in self.current_metrics:
                self.current_metrics[key] = PrefetchMetrics(
                    cache_level=cache_level,
                    component_id=component_id,
                    timestamp=time.time()
                )
            
            metrics = self.current_metrics[key]
            metrics.total_requests += 1
            
            if hit:
                metrics.cache_hits += 1
            else:
                metrics.cache_misses += 1
    
    def record_prefetch_activity(self, component_id: str, cache_level: str, prefetched: int, used: int) -> None:
        """Record prefetch activity for waste calculation."""
        with self.lock:
            key = (component_id, cache_level)
            
            if key not in self.current_metrics:
                self.current_metrics[key] = PrefetchMetrics(
                    cache_level=cache_level,
                    component_id=component_id,
                    timestamp=time.time()
                )
            
            metrics = self.current_metrics[key]
            metrics.prefetched_items += prefetched
            metrics.used_prefetched_items += used
    
    def snapshot_metrics(self, component_id: Optional[str] = None, cache_level: Optional[str] = None) -> List[PrefetchMetrics]:
        """Take a snapshot of current metrics and reset counters."""
        with self.lock:
            snapshots = []
            
            keys_to_snapshot = []
            for key in self.current_metrics:
                comp_id, cache_lvl = key
                if component_id and comp_id != component_id:
                    continue
                if cache_level and cache_lvl != cache_level:
                    continue
                keys_to_snapshot.append(key)
            
            for key in keys_to_snapshot:
                metrics = self.current_metrics[key]
                
                # Create snapshot
                snapshot = PrefetchMetrics(
                    cache_level=metrics.cache_level,
                    component_id=metrics.component_id,
                    timestamp=time.time(),
                    total_requests=metrics.total_requests,
                    cache_hits=metrics.cache_hits,
                    cache_misses=metrics.cache_misses,
                    prefetched_items=metrics.prefetched_items,
                    used_prefetched_items=metrics.used_prefetched_items
                )
                
                snapshots.append(snapshot)
                self.metrics.append(snapshot)
                
                # Reset current metrics
                self.current_metrics[key] = PrefetchMetrics(
                    cache_level=metrics.cache_level,
                    component_id=metrics.component_id,
                    timestamp=time.time()
                )
            
            # Keep metrics bounded
            if len(self.metrics) > 1000:
                self.metrics = self.metrics[-500:]
            
            return snapshots
    
    def get_hit_rate_analysis(self, 
                             component_id: Optional[str] = None,
                             cache_level: Optional[str] = None,
                             time_window_seconds: Optional[float] = None) -> Dict[str, Any]:
        """Get hit rate analysis for specified filters."""
        with self.lock:
            cutoff_time = time.time() - (time_window_seconds or 3600.0)
            
            # Filter metrics
            filtered_metrics = []
            for m in self.metrics:
                if m.timestamp < cutoff_time:
                    continue
                if component_id and m.component_id != component_id:
                    continue
                if cache_level and m.cache_level != cache_level:
                    continue
                
                filtered_metrics.append(m)
            
            if not filtered_metrics:
                return {
                    'total_requests': 0,
                    'total_hits': 0,
                    'total_misses': 0,
                    'overall_hit_rate': 0.0,
                    'average_hit_rate': 0.0,
                    'hit_rate_std': 0.0
                }
            
            # Aggregate statistics
            total_requests = sum(m.total_requests for m in filtered_metrics)
            total_hits = sum(m.cache_hits for m in filtered_metrics)
            total_misses = sum(m.cache_misses for m in filtered_metrics)
            
            # Calculate hit rates for each metric
            hit_rates = [m.hit_rate for m in filtered_metrics if m.total_requests > 0]
            
            return {
                'total_requests': total_requests,
                'total_hits': total_hits,
                'total_misses': total_misses,
                'overall_hit_rate': total_hits / max(total_requests, 1),
                'average_hit_rate': statistics.mean(hit_rates) if hit_rates else 0.0,
                'hit_rate_std': statistics.stdev(hit_rates) if len(hit_rates) > 1 else 0.0,
                'samples_count': len(filtered_metrics)
            }
    
    def get_waste_analysis(self,
                          component_id: Optional[str] = None,
                          cache_level: Optional[str] = None,
                          time_window_seconds: Optional[float] = None) -> Dict[str, Any]:
        """Get prefetch waste analysis."""
        with self.lock:
            cutoff_time = time.time() - (time_window_seconds or 3600.0)
            
            # Filter metrics
            filtered_metrics = []
            for m in self.metrics:
                if m.timestamp < cutoff_time:
                    continue
                if component_id and m.component_id != component_id:
                    continue
                if cache_level and m.cache_level != cache_level:
                    continue
                
                filtered_metrics.append(m)
            
            if not filtered_metrics:
                return {
                    'total_prefetched': 0,
                    'total_used': 0,
                    'total_wasted': 0,
                    'overall_waste_rate': 0.0,
                    'average_waste_rate': 0.0,
                    'waste_rate_std': 0.0
                }
            
            # Aggregate statistics
            total_prefetched = sum(m.prefetched_items for m in filtered_metrics)
            total_used = sum(m.used_prefetched_items for m in filtered_metrics)
            total_wasted = total_prefetched - total_used
            
            # Calculate waste rates for each metric
            waste_rates = [m.waste_rate for m in filtered_metrics if m.prefetched_items > 0]
            
            return {
                'total_prefetched': total_prefetched,
                'total_used': total_used,
                'total_wasted': total_wasted,
                'overall_waste_rate': total_wasted / max(total_prefetched, 1),
                'average_waste_rate': statistics.mean(waste_rates) if waste_rates else 0.0,
                'waste_rate_std': statistics.stdev(waste_rates) if len(waste_rates) > 1 else 0.0,
                'samples_count': len(filtered_metrics)
            }


class ModelDriftTracker:
    """
    Model drift tracking using KL divergence against baseline models.
    
    Monitors model output distributions and calculates drift metrics
    to detect when models deviate from expected behavior.
    """
    
    def __init__(self):
        self.logger = get_component_logger("model_drift_tracker")
        
        # Baseline distributions for each model
        self.baseline_distributions: Dict[str, np.ndarray] = {}
        
        # Drift measurements
        self.drift_measurements: List[ModelDriftMetrics] = []
        
        # Current sample collections
        self.current_samples: Dict[str, List[np.ndarray]] = defaultdict(list)
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def set_baseline_distribution(self, model_id: str, distribution: np.ndarray) -> None:
        """Set baseline distribution for a model."""
        with self.lock:
            # Normalize distribution
            normalized_dist = distribution / np.sum(distribution)
            self.baseline_distributions[model_id] = normalized_dist
            self.logger.info(f"Set baseline distribution for model {model_id}")
    
    def record_model_output(self, model_id: str, output_distribution: np.ndarray) -> None:
        """Record model output for drift analysis."""
        with self.lock:
            if model_id not in self.baseline_distributions:
                self.logger.warning(f"No baseline distribution for model {model_id}")
                return
            
            # Normalize output distribution
            normalized_output = output_distribution / np.sum(output_distribution)
            self.current_samples[model_id].append(normalized_output)
            
            # Keep sample buffer bounded
            if len(self.current_samples[model_id]) > 1000:
                self.current_samples[model_id] = self.current_samples[model_id][-500:]
    
    def calculate_drift(self, model_id: str, sample_size: Optional[int] = None) -> Optional[ModelDriftMetrics]:
        """Calculate current drift for a model."""
        with self.lock:
            if model_id not in self.baseline_distributions:
                return None
            
            if model_id not in self.current_samples or not self.current_samples[model_id]:
                return None
            
            samples = self.current_samples[model_id]
            if sample_size:
                samples = samples[-sample_size:]
            
            if not samples:
                return None
            
            # Calculate average current distribution
            current_dist = np.mean(samples, axis=0)
            baseline_dist = self.baseline_distributions[model_id]
            
            # Ensure distributions have same shape
            if current_dist.shape != baseline_dist.shape:
                self.logger.error(f"Distribution shape mismatch for model {model_id}")
                return None
            
            # Create drift metrics
            drift_metrics = ModelDriftMetrics(
                model_id=model_id,
                baseline_distribution=baseline_dist,
                current_distribution=current_dist,
                timestamp=time.time(),
                sample_size=len(samples)
            )
            
            # Store measurement
            self.drift_measurements.append(drift_metrics)
            
            # Keep measurements bounded
            if len(self.drift_measurements) > 1000:
                self.drift_measurements = self.drift_measurements[-500:]
            
            return drift_metrics
    
    def get_drift_analysis(self, 
                          model_id: Optional[str] = None,
                          time_window_seconds: Optional[float] = None) -> Dict[str, Any]:
        """Get drift analysis for specified model(s)."""
        with self.lock:
            cutoff_time = time.time() - (time_window_seconds or 3600.0)
            
            # Filter measurements
            filtered_measurements = []
            for m in self.drift_measurements:
                if m.timestamp < cutoff_time:
                    continue
                if model_id and m.model_id != model_id:
                    continue
                
                filtered_measurements.append(m)
            
            if not filtered_measurements:
                return {
                    'measurements_count': 0,
                    'models_tracked': 0,
                    'average_kl_divergence': 0.0,
                    'max_kl_divergence': 0.0,
                    'drift_trend': 0.0
                }
            
            # Calculate statistics
            kl_divergences = [m.kl_divergence for m in filtered_measurements]
            model_ids = set(m.model_id for m in filtered_measurements)
            
            # Calculate trend (simple linear regression on timestamps)
            if len(filtered_measurements) > 1:
                timestamps = [m.timestamp for m in filtered_measurements]
                # Normalize timestamps to start from 0
                min_time = min(timestamps)
                norm_timestamps = [t - min_time for t in timestamps]
                
                # Simple linear regression: slope = cov(x,y) / var(x)
                if len(set(norm_timestamps)) > 1:  # Avoid division by zero
                    mean_time = statistics.mean(norm_timestamps)
                    mean_kl = statistics.mean(kl_divergences)
                    
                    numerator = sum((t - mean_time) * (kl - mean_kl) 
                                  for t, kl in zip(norm_timestamps, kl_divergences))
                    denominator = sum((t - mean_time) ** 2 for t in norm_timestamps)
                    
                    drift_trend = numerator / denominator if denominator > 0 else 0.0
                else:
                    drift_trend = 0.0
            else:
                drift_trend = 0.0
            
            return {
                'measurements_count': len(filtered_measurements),
                'models_tracked': len(model_ids),
                'average_kl_divergence': statistics.mean(kl_divergences),
                'max_kl_divergence': max(kl_divergences),
                'min_kl_divergence': min(kl_divergences),
                'kl_divergence_std': statistics.stdev(kl_divergences) if len(kl_divergences) > 1 else 0.0,
                'drift_trend': drift_trend  # Positive = increasing drift, negative = decreasing drift
            }
    
    def reset_samples(self, model_id: Optional[str] = None) -> None:
        """Reset sample collections for drift calculation."""
        with self.lock:
            if model_id:
                if model_id in self.current_samples:
                    self.current_samples[model_id].clear()
            else:
                self.current_samples.clear()


class PerformanceMonitor:
    """
    Comprehensive performance monitoring system.
    
    Integrates energy tracking, latency profiling, prefetch analysis,
    and model drift tracking into a unified monitoring system.
    """
    
    def __init__(self):
        self.logger = get_component_logger("performance_monitor")
        
        # Component monitors
        self.energy_tracker = EnergyTracker()
        self.latency_profiler = LatencyProfiler()
        self.prefetch_analyzer = PrefetchAnalyzer()
        self.drift_tracker = ModelDriftTracker()
        
        # Monitoring state
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        
        # Performance alerts
        self.alert_thresholds = {
            'max_latency_p99_ms': 1000.0,
            'min_hit_rate': 0.7,
            'max_waste_rate': 0.3,
            'max_kl_divergence': 0.5,
            'max_energy_per_operation': 10.0
        }
        
        # Alert callbacks
        self.alert_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
    
    def add_alert_callback(self, callback: Callable[[str, Dict[str, Any]], None]) -> None:
        """Add callback for performance alerts."""
        self.alert_callbacks.append(callback)
    
    async def start_monitoring(self, interval_seconds: float = 60.0) -> None:
        """Start continuous performance monitoring."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop(interval_seconds))
        self.logger.info("Started performance monitoring")
    
    async def stop_monitoring(self) -> None:
        """Stop performance monitoring."""
        self.monitoring_active = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Stopped performance monitoring")
    
    async def _monitoring_loop(self, interval_seconds: float) -> None:
        """Main monitoring loop."""
        while self.monitoring_active:
            try:
                # Take snapshots and check for alerts
                await self._check_performance_alerts()
                
                # Sleep until next monitoring cycle
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(5.0)  # Brief pause before retry
    
    async def _check_performance_alerts(self) -> None:
        """Check for performance alerts and trigger callbacks."""
        alerts = []
        
        # Check latency alerts
        latency_stats = self.latency_profiler.get_latency_percentiles()
        if latency_stats['p99_ms'] > self.alert_thresholds['max_latency_p99_ms']:
            alerts.append({
                'type': 'high_latency',
                'severity': 'warning',
                'message': f"P99 latency {latency_stats['p99_ms']:.1f}ms exceeds threshold",
                'data': latency_stats
            })
        
        # Check prefetch alerts
        hit_rate_analysis = self.prefetch_analyzer.get_hit_rate_analysis()
        if hit_rate_analysis['overall_hit_rate'] < self.alert_thresholds['min_hit_rate']:
            alerts.append({
                'type': 'low_hit_rate',
                'severity': 'warning',
                'message': f"Hit rate {hit_rate_analysis['overall_hit_rate']:.2f} below threshold",
                'data': hit_rate_analysis
            })
        
        waste_analysis = self.prefetch_analyzer.get_waste_analysis()
        if waste_analysis['overall_waste_rate'] > self.alert_thresholds['max_waste_rate']:
            alerts.append({
                'type': 'high_waste_rate',
                'severity': 'warning',
                'message': f"Waste rate {waste_analysis['overall_waste_rate']:.2f} exceeds threshold",
                'data': waste_analysis
            })
        
        # Check drift alerts
        drift_analysis = self.drift_tracker.get_drift_analysis()
        if drift_analysis['max_kl_divergence'] > self.alert_thresholds['max_kl_divergence']:
            alerts.append({
                'type': 'model_drift',
                'severity': 'critical',
                'message': f"Model drift KL divergence {drift_analysis['max_kl_divergence']:.3f} exceeds threshold",
                'data': drift_analysis
            })
        
        # Trigger alert callbacks
        for alert in alerts:
            for callback in self.alert_callbacks:
                try:
                    callback(alert['type'], alert)
                except Exception as e:
                    self.logger.error(f"Alert callback error: {e}")
    
    def get_comprehensive_report(self, time_window_seconds: Optional[float] = None) -> Dict[str, Any]:
        """Get comprehensive performance report."""
        return {
            'timestamp': time.time(),
            'time_window_seconds': time_window_seconds or 3600.0,
            'energy_analysis': {
                'system_breakdown': self.energy_tracker.get_system_energy_breakdown(time_window_seconds),
                'total_energy_joules': sum(
                    stats['total_energy_joules'] 
                    for stats in self.energy_tracker.get_system_energy_breakdown(time_window_seconds).values()
                )
            },
            'latency_analysis': {
                'system_percentiles': self.latency_profiler.get_latency_percentiles(time_window_seconds=time_window_seconds),
                'component_breakdown': self.latency_profiler.get_component_latency_breakdown(time_window_seconds)
            },
            'prefetch_analysis': {
                'hit_rate_analysis': self.prefetch_analyzer.get_hit_rate_analysis(time_window_seconds=time_window_seconds),
                'waste_analysis': self.prefetch_analyzer.get_waste_analysis(time_window_seconds=time_window_seconds)
            },
            'drift_analysis': self.drift_tracker.get_drift_analysis(time_window_seconds=time_window_seconds),
            'alert_thresholds': self.alert_thresholds
        }
    
    # Convenience methods for easy integration
    
    def start_operation_tracking(self, operation_id: str, component_id: str, operation_type: str) -> None:
        """Start tracking both energy and latency for an operation."""
        self.energy_tracker.start_operation(operation_id, component_id, operation_type)
        self.latency_profiler.start_operation(operation_id, component_id, operation_type)
    
    def end_operation_tracking(self, 
                              operation_id: str, 
                              success: bool = True,
                              metadata: Optional[Dict[str, Any]] = None) -> Tuple[Optional[EnergyMeasurement], Optional[LatencyMeasurement]]:
        """End tracking both energy and latency for an operation."""
        energy_measurement = self.energy_tracker.end_operation(operation_id, metadata)
        latency_measurement = self.latency_profiler.end_operation(operation_id, success, metadata)
        
        return energy_measurement, latency_measurement
    
    def record_cache_hit(self, component_id: str, cache_level: str) -> None:
        """Record a cache hit."""
        self.prefetch_analyzer.record_cache_access(component_id, cache_level, hit=True)
    
    def record_cache_miss(self, component_id: str, cache_level: str) -> None:
        """Record a cache miss."""
        self.prefetch_analyzer.record_cache_access(component_id, cache_level, hit=False)
    
    def record_prefetch_waste(self, component_id: str, cache_level: str, prefetched: int, used: int) -> None:
        """Record prefetch activity for waste calculation."""
        self.prefetch_analyzer.record_prefetch_activity(component_id, cache_level, prefetched, used)
    
    def track_model_output(self, model_id: str, output_distribution: np.ndarray) -> None:
        """Track model output for drift analysis."""
        self.drift_tracker.record_model_output(model_id, output_distribution)
    
    def set_model_baseline(self, model_id: str, baseline_distribution: np.ndarray) -> None:
        """Set baseline distribution for model drift tracking."""
        self.drift_tracker.set_baseline_distribution(model_id, baseline_distribution)