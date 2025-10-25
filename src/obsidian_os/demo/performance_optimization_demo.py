"""
Performance Optimization System Demonstration.

Demonstrates the key features of the performance optimization system
including horizontal scaling, memory optimization, and adaptive resource allocation.
"""

import asyncio
import time
import random
from typing import Dict, Any

from obsidian_os.core.horizontal_scaling import HorizontalScaler, ScalingMetrics, NodeSpecialization
from obsidian_os.utils.memory_optimizer import MemoryOptimizer, MemoryTracker
from obsidian_os.utils.performance_profiler import PerformanceProfiler
from obsidian_os.core.adaptive_resource_allocator import (
    AdaptiveResourceAllocator, ResourceDemand, ResourceType
)
from obsidian_os.core.performance_optimization_system import (
    PerformanceOptimizationSystem, OptimizationLevel, OptimizationTarget, OptimizationMetric
)
from obsidian_os.utils.performance_monitor import PerformanceMonitor
from obsidian_os.core.hardware_manager import HeterogeneousComputeScheduler
from obsidian_os.utils.logging import get_component_logger


class PerformanceOptimizationDemo:
    """Demonstration of performance optimization capabilities."""
    
    def __init__(self):
        self.logger = get_component_logger("performance_demo")
    
    async def demonstrate_horizontal_scaling(self):
        """Demonstrate horizontal scaling capabilities."""
        self.logger.info("=== Horizontal Scaling Demonstration ===")
        
        # Create mock performance monitor
        class MockPerformanceMonitor:
            def __init__(self):
                self.latency_profiler = self
                self.prefetch_analyzer = self
            
            def get_latency_percentiles(self):
                return {'p95_ms': 150.0, 'count': 100}
            
            def get_hit_rate_analysis(self):
                return {'overall_hit_rate': 0.8}
        
        performance_monitor = MockPerformanceMonitor()
        
        # Create horizontal scaler
        scaler = HorizontalScaler(performance_monitor)
        
        # Simulate scaling metrics that trigger scale-up
        high_load_metrics = ScalingMetrics(
            timestamp=time.time(),
            node_count=2,
            total_requests_per_second=1000.0,
            average_response_time_ms=300.0,
            cpu_utilization=0.9,
            memory_utilization=0.85,
            error_rate=0.02,
            load_imbalance_ratio=0.4,
            p95_latency_ms=600.0,
            cache_hit_rate=0.7
        )
        
        thresholds = {
            'max_cpu_utilization': 0.8,
            'max_memory_utilization': 0.8,
            'max_p95_latency_ms': 500.0,
            'max_error_rate': 0.05,
            'max_load_imbalance': 0.3
        }
        
        should_scale_up = high_load_metrics.should_scale_up(thresholds)
        self.logger.info(f"High load scenario - Should scale up: {should_scale_up}")
        
        # Simulate low load metrics that trigger scale-down
        low_load_metrics = ScalingMetrics(
            timestamp=time.time(),
            node_count=5,
            total_requests_per_second=100.0,
            average_response_time_ms=50.0,
            cpu_utilization=0.2,
            memory_utilization=0.25,
            error_rate=0.005,
            load_imbalance_ratio=0.1,
            p95_latency_ms=100.0,
            cache_hit_rate=0.9
        )
        
        scale_down_thresholds = {
            'min_cpu_utilization': 0.3,
            'min_memory_utilization': 0.3,
            'target_p95_latency_ms': 200.0,
            'target_error_rate': 0.01,
            'min_nodes': 2
        }
        
        should_scale_down = low_load_metrics.should_scale_down(scale_down_thresholds)
        self.logger.info(f"Low load scenario - Should scale down: {should_scale_down}")
        
        self.logger.info("Horizontal scaling demonstration completed\n")
    
    async def demonstrate_memory_optimization(self):
        """Demonstrate memory optimization capabilities."""
        self.logger.info("=== Memory Optimization Demonstration ===")
        
        # Create memory optimizer
        memory_optimizer = MemoryOptimizer()
        
        # Simulate component memory allocations
        component_id = "demo_component"
        
        # Track memory allocations
        for i in range(10):
            allocation_size = 1024 * (i + 1)  # Increasing allocations
            memory_optimizer.track_component_allocation(component_id, allocation_size)
        
        # Get memory statistics
        memory_report = memory_optimizer.get_optimization_report()
        current_metrics = memory_report['current_metrics']
        
        self.logger.info(f"Memory usage: {current_metrics['memory_percent']:.1f}%")
        self.logger.info(f"Process memory: {current_metrics['process_memory_mb']:.1f} MB")
        
        # Demonstrate garbage collection
        gc_result = memory_optimizer.force_garbage_collection()
        self.logger.info(f"Forced GC freed: {gc_result['memory_freed_mb']:.2f} MB")
        
        # Demonstrate memory pool usage
        pool_obj = memory_optimizer.allocate_from_pool('dict_objects')
        if pool_obj is not None:
            self.logger.info("Successfully allocated object from memory pool")
            success = memory_optimizer.return_to_pool('dict_objects', pool_obj)
            self.logger.info(f"Returned object to pool: {success}")
        
        self.logger.info("Memory optimization demonstration completed\n")
    
    async def demonstrate_performance_profiling(self):
        """Demonstrate performance profiling capabilities."""
        self.logger.info("=== Performance Profiling Demonstration ===")
        
        # Create performance profiler
        profiler = PerformanceProfiler()
        
        # Profile a test function
        @profiler.profile_function
        def cpu_intensive_task(n):
            """Simulate CPU-intensive work."""
            result = 0
            for i in range(n):
                result += i * i
            return result
        
        # Execute profiled function multiple times
        for i in range(5):
            result = cpu_intensive_task(10000)
        
        # Get profiling report
        report = profiler.get_function_performance_report(top_n=5)
        
        self.logger.info(f"Tracked {report['total_functions_tracked']} functions")
        
        if report['top_functions']:
            top_func = report['top_functions'][0]
            self.logger.info(f"Top function: {top_func['function_name']}")
            self.logger.info(f"Total time: {top_func['total_time_seconds']:.4f}s")
            self.logger.info(f"Call count: {top_func['call_count']}")
            self.logger.info(f"Avg time per call: {top_func['avg_time_per_call_ms']:.2f}ms")
        
        # Generate optimization recommendations
        recommendations = profiler.generate_optimization_recommendations()
        
        if recommendations:
            self.logger.info("Optimization recommendations:")
            for rec in recommendations[:3]:  # Show top 3
                self.logger.info(f"- {rec['type']}: {rec['recommendation']}")
        
        self.logger.info("Performance profiling demonstration completed\n")
    
    async def demonstrate_adaptive_resource_allocation(self):
        """Demonstrate adaptive resource allocation capabilities."""
        self.logger.info("=== Adaptive Resource Allocation Demonstration ===")
        
        # Create mock dependencies
        class MockPerformanceMonitor:
            def __init__(self):
                self.latency_profiler = self
                self.prefetch_analyzer = self
            
            def get_latency_percentiles(self):
                return {'p95_ms': 150.0}
            
            def get_hit_rate_analysis(self):
                return {'overall_hit_rate': 0.8}
        
        class MockMemoryOptimizer:
            def force_garbage_collection(self):
                return {'memory_freed_mb': 50.0}
        
        class MockComputeScheduler:
            def get_system_status(self):
                return {
                    'scheduling_stats': {
                        'success_rate': 0.95,
                        'throttle_rate': 0.05
                    }
                }
        
        # Create resource allocator
        resource_allocator = AdaptiveResourceAllocator(
            MockPerformanceMonitor(),
            MockMemoryOptimizer(),
            MockComputeScheduler()
        )
        
        # Create resource demands
        cpu_demand = ResourceDemand(
            resource_type=ResourceType.CPU,
            component_id="demo_component_1",
            requested_amount=2.0,
            priority=8,
            min_acceptable_amount=1.0,
            latency_requirement_ms=100.0
        )
        
        memory_demand = ResourceDemand(
            resource_type=ResourceType.MEMORY,
            component_id="demo_component_2",
            requested_amount=1.5,
            priority=6,
            min_acceptable_amount=1.0
        )
        
        # Request resource allocations
        cpu_allocation = resource_allocator.resource_allocator.request_resources(cpu_demand)
        memory_allocation = resource_allocator.resource_allocator.request_resources(memory_demand)
        
        if cpu_allocation:
            self.logger.info(f"CPU allocation: {cpu_allocation.allocated_amount} units")
        
        if memory_allocation:
            self.logger.info(f"Memory allocation: {memory_allocation.allocated_amount} GB")
        
        # Predict future resource needs
        prediction = resource_allocator.predict_resource_needs(
            "demo_component_1", ResourceType.CPU, horizon_minutes=5.0
        )
        
        self.logger.info(f"Predicted CPU demand: {prediction['predicted_demand']:.2f}")
        self.logger.info(f"Workload pattern: {prediction['workload_pattern']}")
        self.logger.info(f"Recommendation: {prediction['recommendation']}")
        
        # Get allocation report
        allocation_report = resource_allocator.get_allocation_report()
        self.logger.info(f"Active allocations: {allocation_report['active_allocations']}")
        
        self.logger.info("Adaptive resource allocation demonstration completed\n")
    
    async def demonstrate_integrated_optimization_system(self):
        """Demonstrate the integrated performance optimization system."""
        self.logger.info("=== Integrated Performance Optimization System ===")
        
        # Create optimization system
        optimization_system = PerformanceOptimizationSystem()
        
        # Set optimization level
        optimization_system.set_optimization_level(OptimizationLevel.BALANCED)
        self.logger.info(f"Optimization level: {optimization_system.optimization_level.value}")
        
        # Add optimization targets
        latency_target = OptimizationTarget(
            metric=OptimizationMetric.LATENCY,
            target_value=200.0,  # 200ms P95 latency
            tolerance=0.1,
            priority=9
        )
        
        throughput_target = OptimizationTarget(
            metric=OptimizationMetric.THROUGHPUT,
            target_value=1000.0,  # 1000 requests/second
            tolerance=0.15,
            priority=8
        )
        
        optimization_system.add_optimization_target(latency_target)
        optimization_system.add_optimization_target(throughput_target)
        
        # Test target evaluation
        self.logger.info(f"Latency target met at 190ms: {latency_target.is_met(190.0)}")
        self.logger.info(f"Latency target met at 250ms: {latency_target.is_met(250.0)}")
        
        # Get optimization report
        report = optimization_system.get_optimization_report()
        
        self.logger.info(f"Optimization targets: {len(report['optimization_targets'])}")
        self.logger.info(f"Optimization statistics: {report['optimization_statistics']}")
        
        # Demonstrate alert system
        alerts_received = []
        
        def alert_callback(alert_type: str, alert_data: dict):
            alerts_received.append((alert_type, alert_data))
            self.logger.info(f"Alert received: {alert_type}")
        
        optimization_system.add_alert_callback(alert_callback)
        
        # Trigger a test alert
        await optimization_system._trigger_alert('test_alert', {'message': 'Test alert data'})
        
        self.logger.info(f"Alerts received: {len(alerts_received)}")
        
        self.logger.info("Integrated optimization system demonstration completed\n")
    
    async def run_full_demonstration(self):
        """Run the complete performance optimization demonstration."""
        self.logger.info("Starting Performance Optimization System Demonstration")
        self.logger.info("=" * 60)
        
        try:
            await self.demonstrate_horizontal_scaling()
            await self.demonstrate_memory_optimization()
            await self.demonstrate_performance_profiling()
            await self.demonstrate_adaptive_resource_allocation()
            await self.demonstrate_integrated_optimization_system()
            
            self.logger.info("=" * 60)
            self.logger.info("Performance Optimization System Demonstration Completed Successfully!")
            
        except Exception as e:
            self.logger.error(f"Demonstration failed: {e}")
            raise


async def main():
    """Main demonstration function."""
    demo = PerformanceOptimizationDemo()
    await demo.run_full_demonstration()


if __name__ == "__main__":
    asyncio.run(main())