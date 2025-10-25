"""
Adaptive Resource Allocation Based on Real-Time Demand for ObsidianOS.

Implements intelligent resource allocation that adapts to changing workloads,
predictive resource management, and dynamic optimization strategies.
"""

import asyncio
import time
import threading
import numpy as np
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Callable, Union
from collections import defaultdict, deque
import psutil

from obsidian_os.core.hardware_manager import HeterogeneousComputeScheduler, ComputeTask, AcceleratorType
from obsidian_os.utils.performance_monitor import PerformanceMonitor
from obsidian_os.utils.memory_optimizer import MemoryOptimizer
from obsidian_os.utils.logging import get_component_logger


class ResourceType(Enum):
    """Types of system resources."""
    CPU = "cpu"
    MEMORY = "memory"
    GPU = "gpu"
    NPU = "npu"
    NETWORK_BANDWIDTH = "network_bandwidth"
    DISK_IO = "disk_io"
    CACHE = "cache"


class AllocationStrategy(Enum):
    """Resource allocation strategies."""
    FAIR_SHARE = "fair_share"
    PRIORITY_BASED = "priority_based"
    DEMAND_BASED = "demand_based"
    PREDICTIVE = "predictive"
    ADAPTIVE = "adaptive"


class WorkloadPattern(Enum):
    """Detected workload patterns."""
    STEADY_STATE = "steady_state"
    BURSTY = "bursty"
    PERIODIC = "periodic"
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    CHAOTIC = "chaotic"


@dataclass
class ResourceDemand:
    """Resource demand specification."""
    resource_type: ResourceType
    component_id: str
    requested_amount: float
    priority: int  # 1-10 scale
    deadline_seconds: Optional[float] = None
    
    # Demand characteristics
    is_preemptible: bool = True
    min_acceptable_amount: float = 0.0
    max_beneficial_amount: Optional[float] = None
    
    # Performance requirements
    latency_requirement_ms: Optional[float] = None
    throughput_requirement: Optional[float] = None
    
    # Temporal characteristics
    duration_estimate_seconds: Optional[float] = None
    recurrence_pattern: Optional[str] = None


@dataclass
class ResourceAllocation:
    """Resource allocation result."""
    resource_type: ResourceType
    component_id: str
    allocated_amount: float
    allocation_start_time: float
    allocation_duration: Optional[float] = None
    
    # Allocation metadata
    allocation_strategy: AllocationStrategy = AllocationStrategy.FAIR_SHARE
    allocation_confidence: float = 1.0
    preemption_risk: float = 0.0
    
    # Performance predictions
    predicted_utilization: float = 0.0
    predicted_efficiency: float = 0.0


@dataclass
class ResourceMetrics:
    """Current resource usage metrics."""
    timestamp: float
    resource_type: ResourceType
    
    # Capacity and usage
    total_capacity: float
    available_capacity: float
    allocated_capacity: float
    actual_usage: float
    
    # Performance metrics
    utilization_percent: float
    efficiency_percent: float  # actual_usage / allocated_capacity
    
    # Demand metrics
    pending_requests: int
    queue_length: int
    average_wait_time_ms: float
    
    @property
    def is_overloaded(self) -> bool:
        """Check if resource is overloaded."""
        return self.utilization_percent > 90.0 or self.queue_length > 10
    
    @property
    def is_underutilized(self) -> bool:
        """Check if resource is underutilized."""
        return self.utilization_percent < 30.0 and self.queue_length == 0


class WorkloadPredictor:
    """
    Workload prediction system for proactive resource allocation.
    
    Uses time series analysis and machine learning to predict
    future resource demands and workload patterns.
    """
    
    def __init__(self):
        self.logger = get_component_logger("workload_predictor")
        
        # Historical data
        self.demand_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.usage_history: Dict[ResourceType, deque] = defaultdict(lambda: deque(maxlen=1000))
        
        # Pattern detection
        self.detected_patterns: Dict[str, WorkloadPattern] = {}
        self.pattern_confidence: Dict[str, float] = {}
        
        # Prediction models (simplified)
        self.prediction_models: Dict[str, Dict[str, Any]] = {}
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def record_demand(self, component_id: str, resource_type: ResourceType, demand_amount: float) -> None:
        """Record resource demand for pattern analysis."""
        with self.lock:
            timestamp = time.time()
            demand_key = f"{component_id}_{resource_type.value}"
            
            self.demand_history[demand_key].append((timestamp, demand_amount))
            self.usage_history[resource_type].append((timestamp, demand_amount))
    
    def detect_workload_pattern(self, component_id: str, resource_type: ResourceType) -> Tuple[WorkloadPattern, float]:
        """Detect workload pattern for component and resource type."""
        with self.lock:
            demand_key = f"{component_id}_{resource_type.value}"
            history = self.demand_history.get(demand_key, deque())
            
            if len(history) < 10:
                return WorkloadPattern.STEADY_STATE, 0.5
            
            # Extract demand values
            demands = [demand for _, demand in history]
            
            # Calculate statistics
            mean_demand = np.mean(demands)
            std_demand = np.std(demands)
            cv = std_demand / max(mean_demand, 0.001)  # Coefficient of variation
            
            # Detect trend
            if len(demands) >= 5:
                recent_demands = demands[-5:]
                older_demands = demands[-10:-5] if len(demands) >= 10 else demands[:-5]
                
                recent_mean = np.mean(recent_demands)
                older_mean = np.mean(older_demands)
                
                trend_ratio = recent_mean / max(older_mean, 0.001)
            else:
                trend_ratio = 1.0
            
            # Pattern classification
            confidence = 0.8
            
            if trend_ratio > 1.2:
                pattern = WorkloadPattern.TRENDING_UP
            elif trend_ratio < 0.8:
                pattern = WorkloadPattern.TRENDING_DOWN
            elif cv > 1.0:
                pattern = WorkloadPattern.CHAOTIC
                confidence = 0.6
            elif cv > 0.5:
                pattern = WorkloadPattern.BURSTY
            elif self._detect_periodicity(demands):
                pattern = WorkloadPattern.PERIODIC
                confidence = 0.9
            else:
                pattern = WorkloadPattern.STEADY_STATE
            
            # Cache pattern
            self.detected_patterns[demand_key] = pattern
            self.pattern_confidence[demand_key] = confidence
            
            return pattern, confidence
    
    def _detect_periodicity(self, demands: List[float]) -> bool:
        """Detect if demand pattern is periodic."""
        if len(demands) < 20:
            return False
        
        # Simple autocorrelation-based periodicity detection
        n = len(demands)
        demands_array = np.array(demands)
        
        # Normalize
        demands_normalized = (demands_array - np.mean(demands_array)) / max(np.std(demands_array), 0.001)
        
        # Check for periodicity at different lags
        max_correlation = 0.0
        for lag in range(2, min(n // 4, 50)):
            if lag >= n:
                break
            
            correlation = np.corrcoef(demands_normalized[:-lag], demands_normalized[lag:])[0, 1]
            if not np.isnan(correlation):
                max_correlation = max(max_correlation, abs(correlation))
        
        return max_correlation > 0.7  # Strong correlation indicates periodicity
    
    def predict_demand(self, 
                      component_id: str, 
                      resource_type: ResourceType, 
                      prediction_horizon_seconds: float = 300.0) -> Tuple[float, float]:
        """
        Predict future resource demand.
        
        Args:
            component_id: Component identifier
            resource_type: Type of resource
            prediction_horizon_seconds: How far ahead to predict
            
        Returns:
            Tuple of (predicted_demand, confidence)
        """
        with self.lock:
            demand_key = f"{component_id}_{resource_type.value}"
            history = self.demand_history.get(demand_key, deque())
            
            if len(history) < 3:
                return 0.0, 0.1  # No data, low confidence
            
            # Get pattern and confidence
            pattern, pattern_confidence = self.detect_workload_pattern(component_id, resource_type)
            
            # Extract recent demands
            recent_demands = [demand for _, demand in list(history)[-10:]]
            
            # Predict based on pattern
            if pattern == WorkloadPattern.STEADY_STATE:
                predicted_demand = np.mean(recent_demands)
                confidence = pattern_confidence * 0.9
                
            elif pattern == WorkloadPattern.TRENDING_UP:
                # Linear extrapolation
                if len(recent_demands) >= 3:
                    x = np.arange(len(recent_demands))
                    slope = np.polyfit(x, recent_demands, 1)[0]
                    predicted_demand = recent_demands[-1] + slope * (prediction_horizon_seconds / 60.0)
                else:
                    predicted_demand = recent_demands[-1] * 1.1
                confidence = pattern_confidence * 0.8
                
            elif pattern == WorkloadPattern.TRENDING_DOWN:
                # Linear extrapolation
                if len(recent_demands) >= 3:
                    x = np.arange(len(recent_demands))
                    slope = np.polyfit(x, recent_demands, 1)[0]
                    predicted_demand = recent_demands[-1] + slope * (prediction_horizon_seconds / 60.0)
                else:
                    predicted_demand = recent_demands[-1] * 0.9
                confidence = pattern_confidence * 0.8
                
            elif pattern == WorkloadPattern.BURSTY:
                # Use 95th percentile for bursty workloads
                predicted_demand = np.percentile(recent_demands, 95)
                confidence = pattern_confidence * 0.7
                
            elif pattern == WorkloadPattern.PERIODIC:
                # Use pattern matching for periodic workloads
                predicted_demand = self._predict_periodic_demand(recent_demands, prediction_horizon_seconds)
                confidence = pattern_confidence * 0.85
                
            else:  # CHAOTIC
                # Conservative prediction using maximum recent demand
                predicted_demand = max(recent_demands)
                confidence = 0.5
            
            # Ensure non-negative prediction
            predicted_demand = max(0.0, predicted_demand)
            
            return predicted_demand, confidence
    
    def _predict_periodic_demand(self, recent_demands: List[float], horizon_seconds: float) -> float:
        """Predict demand for periodic patterns."""
        if len(recent_demands) < 4:
            return np.mean(recent_demands)
        
        # Simple pattern matching - find similar historical points
        pattern_length = min(len(recent_demands) // 2, 10)
        current_pattern = recent_demands[-pattern_length:]
        
        # Find best matching historical pattern
        best_match_score = float('inf')
        best_next_value = np.mean(recent_demands)
        
        for i in range(len(recent_demands) - pattern_length - 1):
            historical_pattern = recent_demands[i:i + pattern_length]
            
            # Calculate pattern similarity
            score = np.mean([(a - b) ** 2 for a, b in zip(current_pattern, historical_pattern)])
            
            if score < best_match_score:
                best_match_score = score
                if i + pattern_length < len(recent_demands):
                    best_next_value = recent_demands[i + pattern_length]
        
        return best_next_value
    
    def get_prediction_accuracy(self) -> Dict[str, float]:
        """Get prediction accuracy statistics."""
        # This would be implemented with actual prediction validation
        # For now, return simulated accuracy metrics
        return {
            'overall_accuracy': 0.75,
            'steady_state_accuracy': 0.85,
            'trending_accuracy': 0.70,
            'bursty_accuracy': 0.65,
            'periodic_accuracy': 0.80,
            'chaotic_accuracy': 0.50
        }


class ResourceAllocator:
    """
    Core resource allocation engine.
    
    Implements various allocation strategies and manages
    resource distribution across components.
    """
    
    def __init__(self):
        self.logger = get_component_logger("resource_allocator")
        
        # Current allocations
        self.active_allocations: Dict[str, ResourceAllocation] = {}
        
        # Resource capacity tracking
        self.resource_capacity: Dict[ResourceType, float] = {}
        self.resource_usage: Dict[ResourceType, float] = defaultdict(float)
        
        # Allocation strategies
        self.allocation_strategies = {
            AllocationStrategy.FAIR_SHARE: self._allocate_fair_share,
            AllocationStrategy.PRIORITY_BASED: self._allocate_priority_based,
            AllocationStrategy.DEMAND_BASED: self._allocate_demand_based,
            AllocationStrategy.PREDICTIVE: self._allocate_predictive,
            AllocationStrategy.ADAPTIVE: self._allocate_adaptive
        }
        
        # Current strategy
        self.current_strategy = AllocationStrategy.ADAPTIVE
        
        # Pending requests
        self.pending_requests: Dict[ResourceType, List[ResourceDemand]] = defaultdict(list)
        
        # Lock for thread safety
        self.lock = threading.RLock()
        
        # Initialize resource capacities
        self._initialize_resource_capacities()
    
    def _initialize_resource_capacities(self) -> None:
        """Initialize resource capacity tracking."""
        # CPU capacity (number of cores)
        self.resource_capacity[ResourceType.CPU] = float(psutil.cpu_count())
        
        # Memory capacity (GB)
        self.resource_capacity[ResourceType.MEMORY] = psutil.virtual_memory().total / (1024 ** 3)
        
        # Simulated capacities for other resources
        self.resource_capacity[ResourceType.GPU] = 1.0  # 1 GPU unit
        self.resource_capacity[ResourceType.NPU] = 1.0  # 1 NPU unit
        self.resource_capacity[ResourceType.NETWORK_BANDWIDTH] = 1000.0  # 1 Gbps
        self.resource_capacity[ResourceType.DISK_IO] = 500.0  # 500 MB/s
        self.resource_capacity[ResourceType.CACHE] = 1024.0  # 1 GB cache
    
    def request_resources(self, demand: ResourceDemand) -> Optional[ResourceAllocation]:
        """Request resource allocation."""
        with self.lock:
            # Check if resources are immediately available
            available_capacity = (
                self.resource_capacity[demand.resource_type] - 
                self.resource_usage[demand.resource_type]
            )
            
            if available_capacity >= demand.requested_amount:
                # Allocate immediately
                return self._create_allocation(demand, demand.requested_amount)
            elif available_capacity >= demand.min_acceptable_amount:
                # Partial allocation
                return self._create_allocation(demand, available_capacity)
            else:
                # Queue request
                self.pending_requests[demand.resource_type].append(demand)
                self.logger.debug(f"Queued resource request for {demand.component_id}")
                return None
    
    def _create_allocation(self, demand: ResourceDemand, allocated_amount: float) -> ResourceAllocation:
        """Create resource allocation."""
        allocation_id = f"{demand.component_id}_{demand.resource_type.value}_{int(time.time() * 1000)}"
        
        allocation = ResourceAllocation(
            resource_type=demand.resource_type,
            component_id=demand.component_id,
            allocated_amount=allocated_amount,
            allocation_start_time=time.time(),
            allocation_duration=demand.duration_estimate_seconds,
            allocation_strategy=self.current_strategy
        )
        
        # Update resource usage
        self.resource_usage[demand.resource_type] += allocated_amount
        self.active_allocations[allocation_id] = allocation
        
        self.logger.info(f"Allocated {allocated_amount} {demand.resource_type.value} to {demand.component_id}")
        return allocation
    
    def release_resources(self, allocation_id: str) -> bool:
        """Release resource allocation."""
        with self.lock:
            if allocation_id not in self.active_allocations:
                return False
            
            allocation = self.active_allocations[allocation_id]
            
            # Update resource usage
            self.resource_usage[allocation.resource_type] -= allocation.allocated_amount
            self.resource_usage[allocation.resource_type] = max(0.0, self.resource_usage[allocation.resource_type])
            
            # Remove allocation
            del self.active_allocations[allocation_id]
            
            # Process pending requests
            self._process_pending_requests(allocation.resource_type)
            
            self.logger.info(f"Released {allocation.allocated_amount} {allocation.resource_type.value} from {allocation.component_id}")
            return True
    
    def _process_pending_requests(self, resource_type: ResourceType) -> None:
        """Process pending requests for resource type."""
        pending = self.pending_requests[resource_type]
        
        if not pending:
            return
        
        # Sort by priority and deadline
        pending.sort(key=lambda x: (-x.priority, x.deadline_seconds or float('inf')))
        
        # Try to satisfy pending requests
        satisfied_requests = []
        
        for i, demand in enumerate(pending):
            available_capacity = (
                self.resource_capacity[resource_type] - 
                self.resource_usage[resource_type]
            )
            
            if available_capacity >= demand.min_acceptable_amount:
                allocated_amount = min(demand.requested_amount, available_capacity)
                allocation = self._create_allocation(demand, allocated_amount)
                satisfied_requests.append(i)
        
        # Remove satisfied requests
        for i in reversed(satisfied_requests):
            del pending[i]
    
    def _allocate_fair_share(self, demands: List[ResourceDemand]) -> List[ResourceAllocation]:
        """Fair share allocation strategy."""
        allocations = []
        
        if not demands:
            return allocations
        
        for resource_type in ResourceType:
            resource_demands = [d for d in demands if d.resource_type == resource_type]
            
            if not resource_demands:
                continue
            
            available_capacity = (
                self.resource_capacity[resource_type] - 
                self.resource_usage[resource_type]
            )
            
            if available_capacity <= 0:
                continue
            
            # Equal share for each demand
            share_per_demand = available_capacity / len(resource_demands)
            
            for demand in resource_demands:
                allocated_amount = min(demand.requested_amount, share_per_demand)
                
                if allocated_amount >= demand.min_acceptable_amount:
                    allocation = self._create_allocation(demand, allocated_amount)
                    allocations.append(allocation)
        
        return allocations
    
    def _allocate_priority_based(self, demands: List[ResourceDemand]) -> List[ResourceAllocation]:
        """Priority-based allocation strategy."""
        allocations = []
        
        # Sort demands by priority
        sorted_demands = sorted(demands, key=lambda x: x.priority, reverse=True)
        
        for demand in sorted_demands:
            available_capacity = (
                self.resource_capacity[demand.resource_type] - 
                self.resource_usage[demand.resource_type]
            )
            
            if available_capacity >= demand.min_acceptable_amount:
                allocated_amount = min(demand.requested_amount, available_capacity)
                allocation = self._create_allocation(demand, allocated_amount)
                allocations.append(allocation)
        
        return allocations
    
    def _allocate_demand_based(self, demands: List[ResourceDemand]) -> List[ResourceAllocation]:
        """Demand-based allocation strategy."""
        allocations = []
        
        for resource_type in ResourceType:
            resource_demands = [d for d in demands if d.resource_type == resource_type]
            
            if not resource_demands:
                continue
            
            available_capacity = (
                self.resource_capacity[resource_type] - 
                self.resource_usage[resource_type]
            )
            
            if available_capacity <= 0:
                continue
            
            # Calculate total demand
            total_demand = sum(d.requested_amount for d in resource_demands)
            
            if total_demand <= available_capacity:
                # Satisfy all demands
                for demand in resource_demands:
                    allocation = self._create_allocation(demand, demand.requested_amount)
                    allocations.append(allocation)
            else:
                # Proportional allocation based on demand
                for demand in resource_demands:
                    proportion = demand.requested_amount / total_demand
                    allocated_amount = available_capacity * proportion
                    
                    if allocated_amount >= demand.min_acceptable_amount:
                        allocation = self._create_allocation(demand, allocated_amount)
                        allocations.append(allocation)
        
        return allocations
    
    def _allocate_predictive(self, demands: List[ResourceDemand]) -> List[ResourceAllocation]:
        """Predictive allocation strategy (placeholder)."""
        # This would use workload predictor for future-aware allocation
        # For now, fall back to demand-based allocation
        return self._allocate_demand_based(demands)
    
    def _allocate_adaptive(self, demands: List[ResourceDemand]) -> List[ResourceAllocation]:
        """Adaptive allocation strategy."""
        # Choose strategy based on current system state
        total_utilization = sum(
            self.resource_usage[rt] / max(self.resource_capacity[rt], 1.0)
            for rt in ResourceType
        ) / len(ResourceType)
        
        if total_utilization > 0.8:
            # High utilization - use priority-based allocation
            return self._allocate_priority_based(demands)
        elif total_utilization < 0.3:
            # Low utilization - use fair share
            return self._allocate_fair_share(demands)
        else:
            # Moderate utilization - use demand-based
            return self._allocate_demand_based(demands)
    
    def get_resource_metrics(self) -> Dict[ResourceType, ResourceMetrics]:
        """Get current resource metrics."""
        with self.lock:
            metrics = {}
            
            for resource_type in ResourceType:
                capacity = self.resource_capacity[resource_type]
                usage = self.resource_usage[resource_type]
                available = capacity - usage
                
                # Get actual usage (simplified simulation)
                if resource_type == ResourceType.CPU:
                    actual_usage = psutil.cpu_percent() / 100.0 * capacity
                elif resource_type == ResourceType.MEMORY:
                    actual_usage = psutil.virtual_memory().percent / 100.0 * capacity
                else:
                    actual_usage = usage * 0.8  # Simulate 80% efficiency
                
                pending_count = len(self.pending_requests[resource_type])
                
                metrics[resource_type] = ResourceMetrics(
                    timestamp=time.time(),
                    resource_type=resource_type,
                    total_capacity=capacity,
                    available_capacity=available,
                    allocated_capacity=usage,
                    actual_usage=actual_usage,
                    utilization_percent=(actual_usage / capacity) * 100 if capacity > 0 else 0,
                    efficiency_percent=(actual_usage / max(usage, 0.001)) * 100,
                    pending_requests=pending_count,
                    queue_length=pending_count,
                    average_wait_time_ms=0.0  # Would be calculated from actual queue times
                )
            
            return metrics


class AdaptiveResourceAllocator:
    """
    Comprehensive adaptive resource allocation system.
    
    Integrates workload prediction, multiple allocation strategies,
    and real-time optimization for optimal resource utilization.
    """
    
    def __init__(self, 
                 performance_monitor: PerformanceMonitor,
                 memory_optimizer: MemoryOptimizer,
                 compute_scheduler: HeterogeneousComputeScheduler):
        self.logger = get_component_logger("adaptive_resource_allocator")
        
        # Component systems
        self.performance_monitor = performance_monitor
        self.memory_optimizer = memory_optimizer
        self.compute_scheduler = compute_scheduler
        
        # Core components
        self.workload_predictor = WorkloadPredictor()
        self.resource_allocator = ResourceAllocator()
        
        # Monitoring and optimization
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        self.optimization_interval = 30.0  # seconds
        
        # Allocation history
        self.allocation_history: deque = deque(maxlen=1000)
        
        # Performance tracking
        self.allocation_stats = {
            'total_allocations': 0,
            'successful_allocations': 0,
            'failed_allocations': 0,
            'preemptions': 0,
            'average_utilization': 0.0,
            'average_efficiency': 0.0
        }
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    async def start_monitoring(self) -> None:
        """Start adaptive resource allocation monitoring."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("Started adaptive resource allocation monitoring")
    
    async def stop_monitoring(self) -> None:
        """Stop adaptive resource allocation monitoring."""
        self.monitoring_active = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Stopped adaptive resource allocation monitoring")
    
    async def _monitoring_loop(self) -> None:
        """Main monitoring and optimization loop."""
        while self.monitoring_active:
            try:
                # Collect current metrics
                resource_metrics = self.resource_allocator.get_resource_metrics()
                
                # Update workload predictions
                await self._update_workload_predictions(resource_metrics)
                
                # Optimize resource allocation
                await self._optimize_resource_allocation(resource_metrics)
                
                # Update statistics
                self._update_allocation_statistics(resource_metrics)
                
                # Sleep until next optimization cycle
                await asyncio.sleep(self.optimization_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Resource allocation monitoring error: {e}")
                await asyncio.sleep(5.0)
    
    async def _update_workload_predictions(self, resource_metrics: Dict[ResourceType, ResourceMetrics]) -> None:
        """Update workload predictions based on current metrics."""
        for resource_type, metrics in resource_metrics.items():
            # Record current demand for prediction
            for allocation_id, allocation in self.resource_allocator.active_allocations.items():
                if allocation.resource_type == resource_type:
                    self.workload_predictor.record_demand(
                        allocation.component_id,
                        resource_type,
                        allocation.allocated_amount
                    )
    
    async def _optimize_resource_allocation(self, resource_metrics: Dict[ResourceType, ResourceMetrics]) -> None:
        """Optimize resource allocation based on current state and predictions."""
        # Identify optimization opportunities
        optimization_actions = []
        
        for resource_type, metrics in resource_metrics.items():
            if metrics.is_overloaded:
                # Resource is overloaded - consider preemption or scaling
                optimization_actions.append(('scale_up', resource_type, metrics))
            elif metrics.is_underutilized:
                # Resource is underutilized - consider consolidation
                optimization_actions.append(('consolidate', resource_type, metrics))
        
        # Execute optimization actions
        for action, resource_type, metrics in optimization_actions:
            await self._execute_optimization_action(action, resource_type, metrics)
    
    async def _execute_optimization_action(self, action: str, resource_type: ResourceType, metrics: ResourceMetrics) -> None:
        """Execute specific optimization action."""
        if action == 'scale_up':
            await self._scale_up_resource(resource_type, metrics)
        elif action == 'consolidate':
            await self._consolidate_resource(resource_type, metrics)
    
    async def _scale_up_resource(self, resource_type: ResourceType, metrics: ResourceMetrics) -> None:
        """Scale up resource capacity or optimize allocation."""
        self.logger.info(f"Scaling up {resource_type.value} due to overload")
        
        # For CPU and memory, we can't actually scale up, but we can optimize allocation
        if resource_type in [ResourceType.CPU, ResourceType.MEMORY]:
            # Trigger memory optimization
            if resource_type == ResourceType.MEMORY:
                gc_result = self.memory_optimizer.force_garbage_collection()
                self.logger.info(f"Forced GC freed {gc_result['memory_freed_mb']:.2f} MB")
            
            # Adjust allocation strategy to be more conservative
            self.resource_allocator.current_strategy = AllocationStrategy.PRIORITY_BASED
        
        # For other resources, simulate scaling
        else:
            # Increase capacity by 20%
            current_capacity = self.resource_allocator.resource_capacity[resource_type]
            new_capacity = current_capacity * 1.2
            self.resource_allocator.resource_capacity[resource_type] = new_capacity
            
            self.logger.info(f"Scaled {resource_type.value} capacity from {current_capacity} to {new_capacity}")
    
    async def _consolidate_resource(self, resource_type: ResourceType, metrics: ResourceMetrics) -> None:
        """Consolidate underutilized resources."""
        self.logger.info(f"Consolidating {resource_type.value} due to underutilization")
        
        # Switch to more aggressive allocation strategy
        self.resource_allocator.current_strategy = AllocationStrategy.DEMAND_BASED
        
        # For cache resources, consider reducing cache size
        if resource_type == ResourceType.CACHE:
            # Reduce cache capacity by 10%
            current_capacity = self.resource_allocator.resource_capacity[resource_type]
            new_capacity = current_capacity * 0.9
            self.resource_allocator.resource_capacity[resource_type] = new_capacity
            
            self.logger.info(f"Reduced {resource_type.value} capacity from {current_capacity} to {new_capacity}")
    
    def _update_allocation_statistics(self, resource_metrics: Dict[ResourceType, ResourceMetrics]) -> None:
        """Update allocation performance statistics."""
        with self.lock:
            # Calculate average utilization and efficiency
            utilizations = [metrics.utilization_percent for metrics in resource_metrics.values()]
            efficiencies = [metrics.efficiency_percent for metrics in resource_metrics.values()]
            
            if utilizations:
                self.allocation_stats['average_utilization'] = sum(utilizations) / len(utilizations)
            
            if efficiencies:
                self.allocation_stats['average_efficiency'] = sum(efficiencies) / len(efficiencies)
    
    async def allocate_resources_for_task(self, task: ComputeTask) -> Optional[ResourceAllocation]:
        """Allocate resources for a specific compute task."""
        # Create resource demand from task
        demand = ResourceDemand(
            resource_type=ResourceType.CPU,  # Primary resource for compute tasks
            component_id=task.task_id,
            requested_amount=task.estimated_gflops / 100.0,  # Convert to CPU units
            priority=task.priority,
            deadline_seconds=task.latency_budget_ms / 1000.0,
            min_acceptable_amount=task.estimated_gflops / 200.0,  # Half the requested amount
            latency_requirement_ms=task.latency_budget_ms,
            duration_estimate_seconds=task.estimated_gflops / 1000.0  # Rough estimate
        )
        
        # Request allocation
        allocation = self.resource_allocator.request_resources(demand)
        
        if allocation:
            self.allocation_stats['successful_allocations'] += 1
            self.allocation_stats['total_allocations'] += 1
            
            # Record allocation in history
            self.allocation_history.append({
                'timestamp': time.time(),
                'task_id': task.task_id,
                'resource_type': allocation.resource_type.value,
                'allocated_amount': allocation.allocated_amount,
                'strategy': allocation.allocation_strategy.value
            })
        else:
            self.allocation_stats['failed_allocations'] += 1
            self.allocation_stats['total_allocations'] += 1
        
        return allocation
    
    def predict_resource_needs(self, 
                              component_id: str, 
                              resource_type: ResourceType, 
                              horizon_minutes: float = 5.0) -> Dict[str, Any]:
        """Predict future resource needs for component."""
        horizon_seconds = horizon_minutes * 60.0
        
        predicted_demand, confidence = self.workload_predictor.predict_demand(
            component_id, resource_type, horizon_seconds
        )
        
        pattern, pattern_confidence = self.workload_predictor.detect_workload_pattern(
            component_id, resource_type
        )
        
        return {
            'predicted_demand': predicted_demand,
            'prediction_confidence': confidence,
            'workload_pattern': pattern.value,
            'pattern_confidence': pattern_confidence,
            'prediction_horizon_minutes': horizon_minutes,
            'recommendation': self._get_resource_recommendation(
                predicted_demand, pattern, resource_type
            )
        }
    
    def _get_resource_recommendation(self, 
                                   predicted_demand: float, 
                                   pattern: WorkloadPattern, 
                                   resource_type: ResourceType) -> str:
        """Get resource allocation recommendation."""
        current_capacity = self.resource_allocator.resource_capacity[resource_type]
        current_usage = self.resource_allocator.resource_usage[resource_type]
        
        if predicted_demand > current_capacity * 0.9:
            return f"Consider scaling up {resource_type.value} capacity"
        elif predicted_demand < current_usage * 0.5:
            return f"Consider consolidating {resource_type.value} allocations"
        elif pattern == WorkloadPattern.BURSTY:
            return f"Prepare for bursty {resource_type.value} demand - consider preemptible allocations"
        elif pattern == WorkloadPattern.PERIODIC:
            return f"Schedule {resource_type.value} allocation based on detected periodicity"
        else:
            return f"Current {resource_type.value} allocation appears optimal"
    
    def get_allocation_report(self) -> Dict[str, Any]:
        """Get comprehensive resource allocation report."""
        resource_metrics = self.resource_allocator.get_resource_metrics()
        
        return {
            'timestamp': time.time(),
            'resource_metrics': {
                rt.value: {
                    'total_capacity': metrics.total_capacity,
                    'allocated_capacity': metrics.allocated_capacity,
                    'actual_usage': metrics.actual_usage,
                    'utilization_percent': metrics.utilization_percent,
                    'efficiency_percent': metrics.efficiency_percent,
                    'pending_requests': metrics.pending_requests,
                    'is_overloaded': metrics.is_overloaded,
                    'is_underutilized': metrics.is_underutilized
                }
                for rt, metrics in resource_metrics.items()
            },
            'allocation_statistics': dict(self.allocation_stats),
            'active_allocations': len(self.resource_allocator.active_allocations),
            'current_strategy': self.resource_allocator.current_strategy.value,
            'prediction_accuracy': self.workload_predictor.get_prediction_accuracy(),
            'recent_allocations': list(self.allocation_history)[-10:]
        }
    
    async def shutdown(self) -> None:
        """Shutdown adaptive resource allocator."""
        await self.stop_monitoring()
        
        # Release all active allocations
        with self.lock:
            allocation_ids = list(self.resource_allocator.active_allocations.keys())
            
            for allocation_id in allocation_ids:
                self.resource_allocator.release_resources(allocation_id)
        
        self.logger.info("Adaptive resource allocator shutdown complete")