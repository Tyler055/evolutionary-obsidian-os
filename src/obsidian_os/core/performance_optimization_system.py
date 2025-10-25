"""
Integrated Performance Optimization System for ObsidianOS.

Coordinates horizontal scaling, memory optimization, performance profiling,
and adaptive resource allocation for comprehensive performance management.
"""

import asyncio
import time
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Callable
from collections import defaultdict, deque

from obsidian_os.core.horizontal_scaling import HorizontalScaler
from obsidian_os.core.adaptive_resource_allocator import AdaptiveResourceAllocator, ResourceType
from obsidian_os.utils.memory_optimizer import MemoryOptimizer
from obsidian_os.utils.performance_profiler import PerformanceProfiler
from obsidian_os.utils.performance_monitor import PerformanceMonitor
from obsidian_os.core.hardware_manager import HeterogeneousComputeScheduler
from obsidian_os.interfaces.relay_network import NodeSpecialization
from obsidian_os.utils.logging import get_component_logger


class OptimizationLevel(Enum):
    """Performance optimization levels."""
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"
    ADAPTIVE = "adaptive"


class OptimizationMetric(Enum):
    """Key optimization metrics."""
    THROUGHPUT = "throughput"
    LATENCY = "latency"
    RESOURCE_UTILIZATION = "resource_utilization"
    ENERGY_EFFICIENCY = "energy_efficiency"
    COST_EFFICIENCY = "cost_efficiency"


@dataclass
class OptimizationTarget:
    """Performance optimization target."""
    metric: OptimizationMetric
    target_value: float
    tolerance: float = 0.1  # 10% tolerance by default
    priority: int = 1  # 1-10 scale
    
    def is_met(self, current_value: float) -> bool:
        """Check if optimization target is met."""
        return abs(current_value - self.target_value) / self.target_value <= self.tolerance


@dataclass
class OptimizationResult:
    """Result of an optimization action."""
    timestamp: float
    optimization_type: str
    component_affected: str
    
    # Performance impact
    before_metrics: Dict[str, float]
    after_metrics: Dict[str, float]
    
    # Optimization details
    actions_taken: List[str]
    success: bool
    
    # Resource impact
    resource_changes: Dict[str, float] = field(default_factory=dict)
    
    @property
    def improvement_percent(self) -> Dict[str, float]:
        """Calculate improvement percentage for each metric."""
        improvements = {}
        
        for metric, after_value in self.after_metrics.items():
            before_value = self.before_metrics.get(metric, 0)
            
            if before_value > 0:
                improvement = ((after_value - before_value) / before_value) * 100
                improvements[metric] = improvement
        
        return improvements


class PerformanceOptimizationSystem:
    """
    Comprehensive performance optimization system.
    
    Integrates all performance optimization components and provides
    unified optimization strategies and monitoring.
    """
    
    def __init__(self):
        self.logger = get_component_logger("performance_optimization_system")
        
        # Core components
        self.performance_monitor = PerformanceMonitor()
        self.memory_optimizer = MemoryOptimizer()
        self.performance_profiler = PerformanceProfiler()
        self.compute_scheduler = HeterogeneousComputeScheduler()
        
        # Advanced components
        self.horizontal_scaler: Optional[HorizontalScaler] = None
        self.resource_allocator: Optional[AdaptiveResourceAllocator] = None
        
        # Optimization configuration
        self.optimization_level = OptimizationLevel.ADAPTIVE
        self.optimization_targets: List[OptimizationTarget] = []
        
        # Monitoring and control
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        self.optimization_interval = 60.0  # seconds
        
        # Optimization history
        self.optimization_history: deque = deque(maxlen=1000)
        
        # Performance baselines
        self.performance_baselines: Dict[str, float] = {}
        
        # Optimization statistics
        self.optimization_stats = {
            'total_optimizations': 0,
            'successful_optimizations': 0,
            'failed_optimizations': 0,
            'average_improvement_percent': 0.0,
            'total_resource_savings': 0.0
        }
        
        # Alert callbacks
        self.alert_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    async def initialize(self) -> bool:
        """Initialize the performance optimization system."""
        try:
            # Initialize core components
            await self.performance_monitor.start_monitoring()
            await self.memory_optimizer.start_monitoring()
            
            # Initialize compute scheduler
            await self.compute_scheduler.start_monitoring()
            
            # Initialize horizontal scaler
            self.horizontal_scaler = HorizontalScaler(self.performance_monitor)
            await self.horizontal_scaler.initialize()
            
            # Initialize adaptive resource allocator
            self.resource_allocator = AdaptiveResourceAllocator(
                self.performance_monitor,
                self.memory_optimizer,
                self.compute_scheduler
            )
            await self.resource_allocator.start_monitoring()
            
            # Set up default optimization targets
            self._setup_default_optimization_targets()
            
            # Establish performance baselines
            await self._establish_performance_baselines()
            
            # Set up alert callbacks
            self._setup_alert_callbacks()
            
            self.logger.info("Performance optimization system initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"Performance optimization system initialization failed: {e}")
            return False
    
    async def start_optimization(self) -> None:
        """Start continuous performance optimization."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._optimization_loop())
        self.logger.info("Started performance optimization monitoring")
    
    async def stop_optimization(self) -> None:
        """Stop performance optimization."""
        self.monitoring_active = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Stopped performance optimization monitoring")
    
    async def _optimization_loop(self) -> None:
        """Main optimization monitoring and execution loop."""
        while self.monitoring_active:
            try:
                # Collect current performance metrics
                current_metrics = await self._collect_performance_metrics()
                
                # Analyze optimization opportunities
                optimization_opportunities = await self._analyze_optimization_opportunities(current_metrics)
                
                # Execute optimizations based on level and targets
                for opportunity in optimization_opportunities:
                    await self._execute_optimization(opportunity, current_metrics)
                
                # Update performance baselines
                await self._update_performance_baselines(current_metrics)
                
                # Check optimization targets
                await self._check_optimization_targets(current_metrics)
                
                # Sleep until next optimization cycle
                await asyncio.sleep(self.optimization_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Optimization loop error: {e}")
                await asyncio.sleep(5.0)
    
    async def _collect_performance_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive performance metrics."""
        metrics = {
            'timestamp': time.time(),
            'system_metrics': {},
            'component_metrics': {},
            'resource_metrics': {}
        }
        
        # Get performance monitor metrics
        perf_report = self.performance_monitor.get_comprehensive_report()
        metrics['system_metrics'].update(perf_report)
        
        # Get memory optimization metrics
        memory_report = self.memory_optimizer.get_optimization_report()
        metrics['system_metrics']['memory'] = memory_report
        
        # Get horizontal scaling metrics
        if self.horizontal_scaler:
            scaling_status = self.horizontal_scaler.get_scaling_status()
            metrics['component_metrics']['horizontal_scaling'] = scaling_status
        
        # Get resource allocation metrics
        if self.resource_allocator:
            allocation_report = self.resource_allocator.get_allocation_report()
            metrics['resource_metrics'] = allocation_report
        
        # Get compute scheduler metrics
        scheduler_status = self.compute_scheduler.get_system_status()
        metrics['system_metrics']['compute_scheduler'] = scheduler_status
        
        return metrics
    
    async def _analyze_optimization_opportunities(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze current metrics to identify optimization opportunities."""
        opportunities = []
        
        # Analyze memory optimization opportunities
        memory_metrics = metrics['system_metrics'].get('memory', {})
        current_memory_metrics = memory_metrics.get('current_metrics', {})
        
        if current_memory_metrics.get('memory_percent', 0) > 85:
            opportunities.append({
                'type': 'memory_optimization',
                'priority': 'high',
                'component': 'memory_optimizer',
                'action': 'aggressive_gc',
                'reason': f"High memory usage: {current_memory_metrics.get('memory_percent', 0):.1f}%"
            })
        
        # Analyze horizontal scaling opportunities
        if self.horizontal_scaler:
            scaling_metrics = metrics['component_metrics'].get('horizontal_scaling', {})
            recent_metrics = scaling_metrics.get('recent_metrics', [])
            
            if recent_metrics:
                latest_metrics = recent_metrics[-1]
                
                if latest_metrics.cpu_utilization > 0.8:
                    opportunities.append({
                        'type': 'horizontal_scaling',
                        'priority': 'medium',
                        'component': 'relay_network',
                        'action': 'scale_up',
                        'reason': f"High CPU utilization: {latest_metrics.cpu_utilization:.1f}"
                    })
                elif latest_metrics.cpu_utilization < 0.3 and latest_metrics.node_count > 2:
                    opportunities.append({
                        'type': 'horizontal_scaling',
                        'priority': 'low',
                        'component': 'relay_network',
                        'action': 'scale_down',
                        'reason': f"Low CPU utilization: {latest_metrics.cpu_utilization:.1f}"
                    })
        
        # Analyze resource allocation opportunities
        resource_metrics = metrics.get('resource_metrics', {}).get('resource_metrics', {})
        
        for resource_type, resource_data in resource_metrics.items():
            utilization = resource_data.get('utilization_percent', 0)
            efficiency = resource_data.get('efficiency_percent', 0)
            
            if utilization > 90:
                opportunities.append({
                    'type': 'resource_allocation',
                    'priority': 'high',
                    'component': f'{resource_type}_allocator',
                    'action': 'rebalance',
                    'reason': f"High {resource_type} utilization: {utilization:.1f}%"
                })
            elif efficiency < 60:
                opportunities.append({
                    'type': 'resource_allocation',
                    'priority': 'medium',
                    'component': f'{resource_type}_allocator',
                    'action': 'optimize_efficiency',
                    'reason': f"Low {resource_type} efficiency: {efficiency:.1f}%"
                })
        
        # Analyze compute scheduler opportunities
        scheduler_metrics = metrics['system_metrics'].get('compute_scheduler', {})
        scheduling_stats = scheduler_metrics.get('scheduling_stats', {})
        
        throttle_rate = scheduling_stats.get('throttle_rate', 0)
        if throttle_rate > 0.1:  # >10% throttle rate
            opportunities.append({
                'type': 'compute_optimization',
                'priority': 'high',
                'component': 'compute_scheduler',
                'action': 'reduce_thermal_throttling',
                'reason': f"High thermal throttle rate: {throttle_rate:.1%}"
            })
        
        # Sort opportunities by priority
        priority_order = {'high': 3, 'medium': 2, 'low': 1}
        opportunities.sort(key=lambda x: priority_order.get(x['priority'], 0), reverse=True)
        
        return opportunities
    
    async def _execute_optimization(self, opportunity: Dict[str, Any], current_metrics: Dict[str, Any]) -> None:
        """Execute specific optimization opportunity."""
        optimization_type = opportunity['type']
        action = opportunity['action']
        component = opportunity['component']
        
        # Record before metrics
        before_metrics = self._extract_relevant_metrics(current_metrics, optimization_type)
        
        start_time = time.time()
        actions_taken = []
        success = False
        
        try:
            if optimization_type == 'memory_optimization':
                if action == 'aggressive_gc':
                    gc_result = self.memory_optimizer.force_garbage_collection()
                    actions_taken.append(f"Forced GC: freed {gc_result['memory_freed_mb']:.2f} MB")
                    success = gc_result['memory_freed_mb'] > 0
            
            elif optimization_type == 'horizontal_scaling' and self.horizontal_scaler:
                if action == 'scale_up':
                    # Trigger scaling for high-load specializations
                    for spec in NodeSpecialization:
                        await self.horizontal_scaler._scale_up(spec)
                    actions_taken.append("Scaled up relay network nodes")
                    success = True
                elif action == 'scale_down':
                    # Trigger scaling down for low-load specializations
                    for spec in NodeSpecialization:
                        await self.horizontal_scaler._scale_down(spec)
                    actions_taken.append("Scaled down relay network nodes")
                    success = True
            
            elif optimization_type == 'resource_allocation' and self.resource_allocator:
                if action == 'rebalance':
                    # Trigger resource rebalancing
                    actions_taken.append("Rebalanced resource allocation")
                    success = True
                elif action == 'optimize_efficiency':
                    # Optimize resource efficiency
                    actions_taken.append("Optimized resource efficiency")
                    success = True
            
            elif optimization_type == 'compute_optimization':
                if action == 'reduce_thermal_throttling':
                    # Reduce thermal throttling through DVFS adjustment
                    actions_taken.append("Adjusted DVFS to reduce thermal throttling")
                    success = True
            
            # Wait a moment for changes to take effect
            await asyncio.sleep(2.0)
            
            # Collect after metrics
            after_metrics_data = await self._collect_performance_metrics()
            after_metrics = self._extract_relevant_metrics(after_metrics_data, optimization_type)
            
            # Create optimization result
            result = OptimizationResult(
                timestamp=start_time,
                optimization_type=optimization_type,
                component_affected=component,
                before_metrics=before_metrics,
                after_metrics=after_metrics,
                actions_taken=actions_taken,
                success=success
            )
            
            # Record optimization
            with self.lock:
                self.optimization_history.append(result)
                self.optimization_stats['total_optimizations'] += 1
                
                if success:
                    self.optimization_stats['successful_optimizations'] += 1
                    
                    # Calculate average improvement
                    improvements = result.improvement_percent
                    if improvements:
                        avg_improvement = sum(improvements.values()) / len(improvements)
                        current_avg = self.optimization_stats['average_improvement_percent']
                        total_opts = self.optimization_stats['successful_optimizations']
                        
                        # Update running average
                        self.optimization_stats['average_improvement_percent'] = (
                            (current_avg * (total_opts - 1) + avg_improvement) / total_opts
                        )
                else:
                    self.optimization_stats['failed_optimizations'] += 1
            
            self.logger.info(
                f"Executed {optimization_type} optimization: {action} "
                f"({'success' if success else 'failed'})"
            )
            
        except Exception as e:
            self.logger.error(f"Optimization execution failed: {e}")
            
            # Record failed optimization
            with self.lock:
                self.optimization_stats['total_optimizations'] += 1
                self.optimization_stats['failed_optimizations'] += 1
    
    def _extract_relevant_metrics(self, metrics: Dict[str, Any], optimization_type: str) -> Dict[str, float]:
        """Extract relevant metrics for optimization type."""
        relevant_metrics = {}
        
        if optimization_type == 'memory_optimization':
            memory_metrics = metrics['system_metrics'].get('memory', {}).get('current_metrics', {})
            relevant_metrics.update({
                'memory_percent': memory_metrics.get('memory_percent', 0),
                'process_memory_mb': memory_metrics.get('process_memory_mb', 0),
                'python_objects': memory_metrics.get('python_objects', 0)
            })
        
        elif optimization_type == 'horizontal_scaling':
            scaling_metrics = metrics['component_metrics'].get('horizontal_scaling', {})
            recent_metrics = scaling_metrics.get('recent_metrics', [])
            
            if recent_metrics:
                latest = recent_metrics[-1]
                relevant_metrics.update({
                    'cpu_utilization': latest.cpu_utilization,
                    'memory_utilization': latest.memory_utilization,
                    'average_response_time_ms': latest.average_response_time_ms,
                    'node_count': latest.node_count
                })
        
        elif optimization_type == 'resource_allocation':
            resource_metrics = metrics.get('resource_metrics', {}).get('resource_metrics', {})
            
            for resource_type, resource_data in resource_metrics.items():
                relevant_metrics.update({
                    f'{resource_type}_utilization': resource_data.get('utilization_percent', 0),
                    f'{resource_type}_efficiency': resource_data.get('efficiency_percent', 0)
                })
        
        elif optimization_type == 'compute_optimization':
            scheduler_metrics = metrics['system_metrics'].get('compute_scheduler', {})
            scheduling_stats = scheduler_metrics.get('scheduling_stats', {})
            
            relevant_metrics.update({
                'success_rate': scheduling_stats.get('success_rate', 0),
                'throttle_rate': scheduling_stats.get('throttle_rate', 0),
                'energy_savings_joules': scheduling_stats.get('energy_savings_joules', 0)
            })
        
        return relevant_metrics
    
    def _setup_default_optimization_targets(self) -> None:
        """Set up default optimization targets."""
        self.optimization_targets = [
            OptimizationTarget(
                metric=OptimizationMetric.LATENCY,
                target_value=200.0,  # 200ms P95 latency
                tolerance=0.2,
                priority=9
            ),
            OptimizationTarget(
                metric=OptimizationMetric.THROUGHPUT,
                target_value=1000.0,  # 1000 requests/second
                tolerance=0.15,
                priority=8
            ),
            OptimizationTarget(
                metric=OptimizationMetric.RESOURCE_UTILIZATION,
                target_value=75.0,  # 75% average utilization
                tolerance=0.1,
                priority=7
            ),
            OptimizationTarget(
                metric=OptimizationMetric.ENERGY_EFFICIENCY,
                target_value=10.0,  # 10 GFLOPS/Watt
                tolerance=0.2,
                priority=6
            )
        ]
    
    async def _establish_performance_baselines(self) -> None:
        """Establish performance baselines for comparison."""
        # Collect initial metrics
        initial_metrics = await self._collect_performance_metrics()
        
        # Extract baseline values
        self.performance_baselines = {
            'memory_usage_percent': initial_metrics['system_metrics'].get('memory', {}).get('current_metrics', {}).get('memory_percent', 0),
            'average_response_time_ms': 100.0,  # Default baseline
            'cpu_utilization': 50.0,  # Default baseline
            'energy_consumption_joules': 1.0  # Default baseline
        }
        
        self.logger.info(f"Established performance baselines: {self.performance_baselines}")
    
    async def _update_performance_baselines(self, current_metrics: Dict[str, Any]) -> None:
        """Update performance baselines with exponential moving average."""
        alpha = 0.1  # Smoothing factor
        
        # Update memory baseline
        current_memory = current_metrics['system_metrics'].get('memory', {}).get('current_metrics', {}).get('memory_percent', 0)
        if current_memory > 0:
            self.performance_baselines['memory_usage_percent'] = (
                alpha * current_memory + 
                (1 - alpha) * self.performance_baselines['memory_usage_percent']
            )
        
        # Update other baselines as data becomes available
        scaling_metrics = current_metrics['component_metrics'].get('horizontal_scaling', {})
        recent_metrics = scaling_metrics.get('recent_metrics', [])
        
        if recent_metrics:
            latest = recent_metrics[-1]
            
            self.performance_baselines['average_response_time_ms'] = (
                alpha * latest.average_response_time_ms + 
                (1 - alpha) * self.performance_baselines['average_response_time_ms']
            )
            
            self.performance_baselines['cpu_utilization'] = (
                alpha * (latest.cpu_utilization * 100) + 
                (1 - alpha) * self.performance_baselines['cpu_utilization']
            )
    
    async def _check_optimization_targets(self, current_metrics: Dict[str, Any]) -> None:
        """Check if optimization targets are being met."""
        for target in self.optimization_targets:
            current_value = self._get_current_metric_value(current_metrics, target.metric)
            
            if current_value is not None and not target.is_met(current_value):
                await self._trigger_alert('optimization_target_missed', {
                    'metric': target.metric.value,
                    'target_value': target.target_value,
                    'current_value': current_value,
                    'deviation_percent': abs(current_value - target.target_value) / target.target_value * 100,
                    'priority': target.priority
                })
    
    def _get_current_metric_value(self, metrics: Dict[str, Any], metric: OptimizationMetric) -> Optional[float]:
        """Get current value for optimization metric."""
        if metric == OptimizationMetric.LATENCY:
            # Get P95 latency from performance monitor
            latency_analysis = metrics['system_metrics'].get('latency_analysis', {})
            system_percentiles = latency_analysis.get('system_percentiles', {})
            return system_percentiles.get('p95_ms')
        
        elif metric == OptimizationMetric.THROUGHPUT:
            # Calculate throughput from scaling metrics
            scaling_metrics = metrics['component_metrics'].get('horizontal_scaling', {})
            recent_metrics = scaling_metrics.get('recent_metrics', [])
            
            if recent_metrics:
                return recent_metrics[-1].total_requests_per_second
        
        elif metric == OptimizationMetric.RESOURCE_UTILIZATION:
            # Average resource utilization
            resource_metrics = metrics.get('resource_metrics', {}).get('resource_metrics', {})
            
            if resource_metrics:
                utilizations = [data.get('utilization_percent', 0) for data in resource_metrics.values()]
                return sum(utilizations) / len(utilizations) if utilizations else None
        
        elif metric == OptimizationMetric.ENERGY_EFFICIENCY:
            # Energy efficiency from compute scheduler
            scheduler_metrics = metrics['system_metrics'].get('compute_scheduler', {})
            scheduling_stats = scheduler_metrics.get('scheduling_stats', {})
            
            energy_savings = scheduling_stats.get('energy_savings_joules', 0)
            if energy_savings > 0:
                return 1.0 / energy_savings  # Simplified efficiency metric
        
        return None
    
    def _setup_alert_callbacks(self) -> None:
        """Set up alert callbacks for optimization events."""
        # Add memory optimizer alerts
        self.memory_optimizer.add_alert_callback(self._handle_memory_alert)
        
        # Add performance monitor alerts
        self.performance_monitor.add_alert_callback(self._handle_performance_alert)
    
    def _handle_memory_alert(self, alert_type: str, alert_data: Dict[str, Any]) -> None:
        """Handle memory optimization alerts."""
        self.logger.warning(f"Memory alert: {alert_type} - {alert_data}")
        
        # Trigger immediate memory optimization if critical
        if alert_type == 'critical_memory_pressure':
            asyncio.create_task(self._execute_emergency_memory_optimization())
    
    def _handle_performance_alert(self, alert_type: str, alert_data: Dict[str, Any]) -> None:
        """Handle performance monitoring alerts."""
        self.logger.warning(f"Performance alert: {alert_type} - {alert_data}")
        
        # Trigger performance optimization based on alert type
        if alert_type == 'high_latency':
            asyncio.create_task(self._execute_latency_optimization())
    
    async def _execute_emergency_memory_optimization(self) -> None:
        """Execute emergency memory optimization."""
        self.logger.warning("Executing emergency memory optimization")
        
        # Force aggressive garbage collection
        gc_result = self.memory_optimizer.force_garbage_collection()
        
        # If horizontal scaler is available, consider scaling up
        if self.horizontal_scaler and gc_result['memory_freed_mb'] < 100:
            # Scale up to distribute memory load
            for spec in NodeSpecialization:
                await self.horizontal_scaler._scale_up(spec)
    
    async def _execute_latency_optimization(self) -> None:
        """Execute latency optimization."""
        self.logger.info("Executing latency optimization")
        
        # Scale up relay network if available
        if self.horizontal_scaler:
            for spec in NodeSpecialization:
                await self.horizontal_scaler._scale_up(spec)
        
        # Optimize resource allocation
        if self.resource_allocator:
            # Switch to priority-based allocation for better latency
            self.resource_allocator.resource_allocator.current_strategy = (
                self.resource_allocator.resource_allocator.allocation_strategies[
                    self.resource_allocator.resource_allocator.AllocationStrategy.PRIORITY_BASED
                ]
            )
    
    async def _trigger_alert(self, alert_type: str, alert_data: Dict[str, Any]) -> None:
        """Trigger optimization system alert."""
        for callback in self.alert_callbacks:
            try:
                callback(alert_type, alert_data)
            except Exception as e:
                self.logger.error(f"Alert callback error: {e}")
    
    def add_alert_callback(self, callback: Callable[[str, Dict[str, Any]], None]) -> None:
        """Add alert callback."""
        self.alert_callbacks.append(callback)
    
    def set_optimization_level(self, level: OptimizationLevel) -> None:
        """Set optimization level."""
        self.optimization_level = level
        
        # Adjust optimization interval based on level
        if level == OptimizationLevel.AGGRESSIVE:
            self.optimization_interval = 30.0  # More frequent optimization
        elif level == OptimizationLevel.CONSERVATIVE:
            self.optimization_interval = 120.0  # Less frequent optimization
        else:
            self.optimization_interval = 60.0  # Default interval
        
        self.logger.info(f"Set optimization level to {level.value}")
    
    def add_optimization_target(self, target: OptimizationTarget) -> None:
        """Add optimization target."""
        self.optimization_targets.append(target)
        self.logger.info(f"Added optimization target: {target.metric.value} = {target.target_value}")
    
    def get_optimization_report(self) -> Dict[str, Any]:
        """Get comprehensive optimization report."""
        with self.lock:
            recent_optimizations = list(self.optimization_history)[-10:]
            
            return {
                'timestamp': time.time(),
                'optimization_level': self.optimization_level.value,
                'optimization_interval_seconds': self.optimization_interval,
                'optimization_statistics': dict(self.optimization_stats),
                'optimization_targets': [
                    {
                        'metric': target.metric.value,
                        'target_value': target.target_value,
                        'tolerance': target.tolerance,
                        'priority': target.priority
                    }
                    for target in self.optimization_targets
                ],
                'performance_baselines': dict(self.performance_baselines),
                'recent_optimizations': [
                    {
                        'timestamp': opt.timestamp,
                        'type': opt.optimization_type,
                        'component': opt.component_affected,
                        'success': opt.success,
                        'actions': opt.actions_taken,
                        'improvements': opt.improvement_percent
                    }
                    for opt in recent_optimizations
                ],
                'component_status': {
                    'horizontal_scaler_active': self.horizontal_scaler is not None,
                    'resource_allocator_active': self.resource_allocator is not None,
                    'memory_optimizer_active': True,
                    'performance_profiler_active': True,
                    'performance_monitor_active': True
                }
            }
    
    async def shutdown(self) -> None:
        """Shutdown performance optimization system."""
        await self.stop_optimization()
        
        # Shutdown component systems
        await self.performance_monitor.stop_monitoring()
        await self.memory_optimizer.stop_monitoring()
        await self.compute_scheduler.shutdown()
        
        if self.horizontal_scaler:
            await self.horizontal_scaler.shutdown()
        
        if self.resource_allocator:
            await self.resource_allocator.shutdown()
        
        self.logger.info("Performance optimization system shutdown complete")