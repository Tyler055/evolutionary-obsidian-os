"""
Tests for Performance Optimization and Scalability Improvements.

Tests horizontal scaling, memory optimization, performance profiling,
and adaptive resource allocation components.
"""

import pytest
import asyncio
import time
import numpy as np
from unittest.mock import Mock, patch, AsyncMock

from obsidian_os.core.horizontal_scaling import (
    HorizontalScaler, LoadBalancer, NodeInstance, ScalingMetrics,
    NodeStatus, NodeSpecialization, ScalingAction
)
from obsidian_os.core.adaptive_resource_allocator import (
    AdaptiveResourceAllocator, ResourceDemand, ResourceType, AllocationStrategy
)
from obsidian_os.utils.memory_optimizer import (
    MemoryOptimizer, MemoryTracker, GarbageCollectionOptimizer, MemoryPoolManager
)
from obsidian_os.utils.performance_profiler import (
    PerformanceProfiler, BottleneckDetector, AsyncProfiler, ProfilerType
)
from obsidian_os.core.performance_optimization_system import (
    PerformanceOptimizationSystem, OptimizationLevel, OptimizationTarget, OptimizationMetric
)


class TestHorizontalScaling:
    """Test horizontal scaling capabilities."""
    
    @pytest.fixture
    def mock_performance_monitor(self):
        """Mock performance monitor."""
        monitor = Mock()
        monitor.latency_profiler = Mock()
        monitor.latency_profiler.get_latency_percentiles.return_value = {
            'p95_ms': 150.0,
            'count': 100
        }
        monitor.prefetch_analyzer = Mock()
        monitor.prefetch_analyzer.get_hit_rate_analysis.return_value = {
            'overall_hit_rate': 0.8
        }
        return monitor
    
    @pytest.fixture
    def load_balancer(self):
        """Create load balancer instance."""
        return LoadBalancer()
    
    @pytest.fixture
    def horizontal_scaler(self, mock_performance_monitor):
        """Create horizontal scaler instance."""
        return HorizontalScaler(mock_performance_monitor)
    
    def test_load_balancer_round_robin(self, load_balancer):
        """Test round robin load balancing."""
        # Create mock node instances
        nodes = []
        for i in range(3):
            node = NodeInstance(
                instance_id=f"node_{i}",
                specialization=NodeSpecialization.INTENT_ANALYZER,
                node=Mock(),
                status=NodeStatus.ACTIVE,
                created_at=time.time(),
                last_health_check=time.time()
            )
            nodes.append(node)
        
        # Test round robin selection
        selected_nodes = []
        for _ in range(6):
            selected = load_balancer.select_node(nodes)
            selected_nodes.append(selected.instance_id)
        
        # Should cycle through nodes
        expected_pattern = ['node_0', 'node_1', 'node_2', 'node_0', 'node_1', 'node_2']
        assert selected_nodes == expected_pattern
    
    def test_load_balancer_resource_aware(self, load_balancer):
        """Test resource-aware load balancing."""
        load_balancer.current_algorithm = 'resource_aware'
        
        # Create nodes with different resource usage
        nodes = []
        cpu_usages = [0.2, 0.8, 0.5]  # Low, high, medium
        
        for i, cpu_usage in enumerate(cpu_usages):
            node = NodeInstance(
                instance_id=f"node_{i}",
                specialization=NodeSpecialization.INTENT_ANALYZER,
                node=Mock(),
                status=NodeStatus.ACTIVE,
                created_at=time.time(),
                last_health_check=time.time()
            )
            node.cpu_usage = cpu_usage
            node.memory_usage_mb = 1000
            node.requests_handled = 10
            node.total_response_time = 1.0
            node.error_count = 0
            nodes.append(node)
        
        # Should prefer node with lowest CPU usage (node_0)
        selected = load_balancer.select_node(nodes)
        assert selected.instance_id == 'node_0'
    
    def test_scaling_metrics_evaluation(self):
        """Test scaling metrics evaluation."""
        # High load scenario - should scale up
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
        
        assert high_load_metrics.should_scale_up(thresholds)
        
        # Low load scenario - should scale down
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
        
        assert low_load_metrics.should_scale_down(scale_down_thresholds)
    
    @pytest.mark.asyncio
    async def test_horizontal_scaler_initialization(self, horizontal_scaler):
        """Test horizontal scaler initialization."""
        with patch.object(horizontal_scaler, '_provision_node', new_callable=AsyncMock) as mock_provision:
            mock_provision.return_value = Mock()
            
            success = await horizontal_scaler.initialize()
            assert success
            
            # Should provision one node for each specialization
            assert mock_provision.call_count == len(NodeSpecialization)


class TestMemoryOptimization:
    """Test memory optimization capabilities."""
    
    @pytest.fixture
    def memory_tracker(self):
        """Create memory tracker instance."""
        return MemoryTracker()
    
    @pytest.fixture
    def gc_optimizer(self):
        """Create GC optimizer instance."""
        return GarbageCollectionOptimizer()
    
    @pytest.fixture
    def memory_pool_manager(self):
        """Create memory pool manager instance."""
        return MemoryPoolManager()
    
    @pytest.fixture
    def memory_optimizer(self):
        """Create memory optimizer instance."""
        return MemoryOptimizer()
    
    def test_memory_tracker_allocation_tracking(self, memory_tracker):
        """Test memory allocation tracking."""
        component_id = "test_component"
        
        # Track some allocations
        memory_tracker.track_allocation(component_id, 1024)
        memory_tracker.track_allocation(component_id, 2048)
        memory_tracker.track_allocation(component_id, 512)
        
        # Get statistics
        stats = memory_tracker.get_component_memory_stats(component_id)
        
        assert stats[component_id]['current_usage_mb'] == (1024 + 2048 + 512) / 1024 / 1024
        assert stats[component_id]['allocation_count'] == 3
    
    def test_memory_leak_detection(self, memory_tracker):
        """Test memory leak detection."""
        component_id = "leaky_component"
        
        # Simulate increasing memory allocations over time
        base_time = time.time() - 3600  # 1 hour ago
        
        with patch('time.time', side_effect=lambda: base_time + len(memory_tracker._component_allocations[component_id]) * 60):
            # Simulate gradual memory increase
            for i in range(20):
                allocation_size = 1000 + i * 100  # Increasing allocation size
                memory_tracker.track_allocation(component_id, allocation_size)
        
        # Detect leaks
        leak_report = memory_tracker.detect_memory_leaks(3600.0)
        
        # Should detect the leak
        assert component_id in leak_report
        assert leak_report[component_id]['allocation_trend_bytes_per_second'] > 0
    
    def test_gc_optimizer_strategy_adaptation(self, gc_optimizer):
        """Test GC strategy adaptation."""
        from obsidian_os.utils.memory_optimizer import MemoryMetrics, MemoryPressure
        
        # Test critical memory pressure
        critical_metrics = MemoryMetrics(
            timestamp=time.time(),
            total_memory_mb=8192,
            used_memory_mb=7800,  # 95% usage
            available_memory_mb=392,
            memory_percent=95.0,
            process_memory_mb=4000,
            process_memory_percent=50.0,
            python_objects_count=100000,
            gc_collections=(100, 10, 1)
        )
        
        initial_strategy = gc_optimizer.gc_strategy
        gc_optimizer.optimize_for_memory_pressure(critical_metrics)
        
        # Should switch to aggressive strategy
        from obsidian_os.utils.memory_optimizer import GCStrategy
        assert gc_optimizer.gc_strategy == GCStrategy.AGGRESSIVE
    
    def test_memory_pool_allocation(self, memory_pool_manager):
        """Test memory pool allocation and deallocation."""
        pool_id = 'test_pool'
        
        # Create a pool
        success = memory_pool_manager.create_pool(
            pool_id=pool_id,
            object_type=dict,
            max_size=10
        )
        assert success
        
        # Allocate objects
        obj1 = memory_pool_manager.allocate_from_pool(pool_id)
        obj2 = memory_pool_manager.allocate_from_pool(pool_id)
        
        assert obj1 is not None
        assert obj2 is not None
        assert isinstance(obj1, dict)
        assert isinstance(obj2, dict)
        
        # Return objects to pool
        success1 = memory_pool_manager.return_to_pool(pool_id, obj1)
        success2 = memory_pool_manager.return_to_pool(pool_id, obj2)
        
        assert success1
        assert success2
        
        # Allocate again - should reuse objects
        obj3 = memory_pool_manager.allocate_from_pool(pool_id)
        assert obj3 is not None
    
    @pytest.mark.asyncio
    async def test_memory_optimizer_monitoring(self, memory_optimizer):
        """Test memory optimizer monitoring loop."""
        # Start monitoring briefly
        await memory_optimizer.start_monitoring()
        
        # Let it run for a short time
        await asyncio.sleep(0.1)
        
        # Stop monitoring
        await memory_optimizer.stop_monitoring()
        
        # Should have collected some metrics
        assert len(memory_optimizer.metrics_history) > 0


class TestPerformanceProfiling:
    """Test performance profiling capabilities."""
    
    @pytest.fixture
    def performance_profiler(self):
        """Create performance profiler instance."""
        return PerformanceProfiler()
    
    @pytest.fixture
    def bottleneck_detector(self):
        """Create bottleneck detector instance."""
        return BottleneckDetector()
    
    @pytest.fixture
    def async_profiler(self):
        """Create async profiler instance."""
        return AsyncProfiler()
    
    def test_function_profiling_decorator(self, performance_profiler):
        """Test function profiling decorator."""
        @performance_profiler.profile_function
        def test_function(x, y):
            time.sleep(0.01)  # Simulate work
            return x + y
        
        # Call function multiple times
        for i in range(5):
            result = test_function(i, i + 1)
            assert result == i + (i + 1)
        
        # Check that profiling data was collected
        function_name = f"{test_function.__module__}.{test_function.__qualname__}"
        assert function_name in performance_profiler.function_profiles
        
        profile = performance_profiler.function_profiles[function_name]
        assert profile.call_count == 5
        assert profile.total_time > 0.04  # At least 5 * 0.01 seconds
    
    @pytest.mark.asyncio
    async def test_async_function_profiling(self, async_profiler):
        """Test async function profiling."""
        @async_profiler.profile_async_function
        async def async_test_function(delay):
            await asyncio.sleep(delay)
            return delay * 2
        
        # Call async function
        result = await async_test_function(0.01)
        assert result == 0.02
        
        # Check profiling data
        report = async_profiler.get_async_profile_report()
        assert len(report['async_functions']) > 0
    
    def test_bottleneck_detection(self, bottleneck_detector):
        """Test bottleneck detection."""
        from obsidian_os.utils.performance_profiler import ProfileResult, ProfilerType
        
        # Create mock profile result with CPU-bound bottleneck
        profile_result = ProfileResult(
            profiler_type=ProfilerType.CPROFILE,
            component_id="test_component",
            start_time=time.time() - 1.0,
            end_time=time.time(),
            total_time=1.0,
            function_stats={
                'cpu_intensive_function': {
                    'cumulative_time': 0.9,  # 90% of total time
                    'call_count': 1000,
                    'time_per_call': 0.0009
                }
            }
        )
        
        # Analyze bottlenecks
        bottlenecks = bottleneck_detector.analyze_profile(profile_result)
        
        # Should detect CPU-bound bottleneck
        assert len(bottlenecks) > 0
        cpu_bottlenecks = [b for b in bottlenecks if b['type'].value == 'cpu_bound']
        assert len(cpu_bottlenecks) > 0
    
    def test_profiling_session_management(self, performance_profiler):
        """Test profiling session management."""
        session_id = "test_session"
        component_id = "test_component"
        
        # Start profiling session
        success = performance_profiler.start_profiling_session(
            session_id, component_id, ProfilerType.CPROFILE
        )
        assert success
        
        # Simulate some work
        time.sleep(0.01)
        
        # Stop profiling session
        result = performance_profiler.stop_profiling_session(session_id)
        
        assert result is not None
        assert result.component_id == component_id
        assert result.total_time > 0


class TestAdaptiveResourceAllocation:
    """Test adaptive resource allocation capabilities."""
    
    @pytest.fixture
    def mock_performance_monitor(self):
        """Mock performance monitor."""
        monitor = Mock()
        monitor.latency_profiler = Mock()
        monitor.latency_profiler.get_latency_percentiles.return_value = {'p95_ms': 150.0}
        monitor.prefetch_analyzer = Mock()
        monitor.prefetch_analyzer.get_hit_rate_analysis.return_value = {'overall_hit_rate': 0.8}
        return monitor
    
    @pytest.fixture
    def mock_memory_optimizer(self):
        """Mock memory optimizer."""
        optimizer = Mock()
        optimizer.force_garbage_collection.return_value = {'memory_freed_mb': 50.0}
        return optimizer
    
    @pytest.fixture
    def mock_compute_scheduler(self):
        """Mock compute scheduler."""
        scheduler = Mock()
        scheduler.get_system_status.return_value = {
            'scheduling_stats': {
                'success_rate': 0.95,
                'throttle_rate': 0.05
            }
        }
        return scheduler
    
    @pytest.fixture
    def resource_allocator(self, mock_performance_monitor, mock_memory_optimizer, mock_compute_scheduler):
        """Create adaptive resource allocator instance."""
        return AdaptiveResourceAllocator(
            mock_performance_monitor,
            mock_memory_optimizer,
            mock_compute_scheduler
        )
    
    def test_resource_demand_creation(self):
        """Test resource demand creation."""
        demand = ResourceDemand(
            resource_type=ResourceType.CPU,
            component_id="test_component",
            requested_amount=2.0,
            priority=5,
            min_acceptable_amount=1.0,
            latency_requirement_ms=100.0
        )
        
        assert demand.resource_type == ResourceType.CPU
        assert demand.requested_amount == 2.0
        assert demand.priority == 5
    
    def test_workload_pattern_detection(self, resource_allocator):
        """Test workload pattern detection."""
        predictor = resource_allocator.workload_predictor
        component_id = "test_component"
        resource_type = ResourceType.CPU
        
        # Record steady demand pattern
        for i in range(20):
            predictor.record_demand(component_id, resource_type, 1.0)
        
        pattern, confidence = predictor.detect_workload_pattern(component_id, resource_type)
        
        from obsidian_os.core.adaptive_resource_allocator import WorkloadPattern
        assert pattern == WorkloadPattern.STEADY_STATE
        assert confidence > 0.5
    
    def test_resource_allocation_strategies(self, resource_allocator):
        """Test different resource allocation strategies."""
        allocator = resource_allocator.resource_allocator
        
        # Create test demands
        demands = [
            ResourceDemand(
                resource_type=ResourceType.CPU,
                component_id="component_1",
                requested_amount=1.0,
                priority=8
            ),
            ResourceDemand(
                resource_type=ResourceType.CPU,
                component_id="component_2",
                requested_amount=1.5,
                priority=5
            )
        ]
        
        # Test fair share allocation
        allocations = allocator._allocate_fair_share(demands)
        assert len(allocations) <= len(demands)
        
        # Test priority-based allocation
        allocations = allocator._allocate_priority_based(demands)
        assert len(allocations) <= len(demands)
    
    @pytest.mark.asyncio
    async def test_resource_allocator_monitoring(self, resource_allocator):
        """Test resource allocator monitoring."""
        # Start monitoring briefly
        await resource_allocator.start_monitoring()
        
        # Let it run for a short time
        await asyncio.sleep(0.1)
        
        # Stop monitoring
        await resource_allocator.stop_monitoring()
        
        # Should have some allocation statistics
        report = resource_allocator.get_allocation_report()
        assert 'timestamp' in report
        assert 'resource_metrics' in report


class TestPerformanceOptimizationSystem:
    """Test integrated performance optimization system."""
    
    @pytest.fixture
    def optimization_system(self):
        """Create performance optimization system instance."""
        return PerformanceOptimizationSystem()
    
    def test_optimization_target_creation(self):
        """Test optimization target creation."""
        target = OptimizationTarget(
            metric=OptimizationMetric.LATENCY,
            target_value=200.0,
            tolerance=0.1,
            priority=9
        )
        
        assert target.metric == OptimizationMetric.LATENCY
        assert target.target_value == 200.0
        
        # Test target evaluation
        assert target.is_met(190.0)  # Within 10% tolerance
        assert target.is_met(210.0)  # Within 10% tolerance
        assert not target.is_met(250.0)  # Outside tolerance
    
    def test_optimization_level_setting(self, optimization_system):
        """Test optimization level setting."""
        # Test different optimization levels
        optimization_system.set_optimization_level(OptimizationLevel.AGGRESSIVE)
        assert optimization_system.optimization_level == OptimizationLevel.AGGRESSIVE
        assert optimization_system.optimization_interval == 30.0
        
        optimization_system.set_optimization_level(OptimizationLevel.CONSERVATIVE)
        assert optimization_system.optimization_level == OptimizationLevel.CONSERVATIVE
        assert optimization_system.optimization_interval == 120.0
    
    def test_optimization_target_management(self, optimization_system):
        """Test optimization target management."""
        initial_count = len(optimization_system.optimization_targets)
        
        # Add new target
        target = OptimizationTarget(
            metric=OptimizationMetric.THROUGHPUT,
            target_value=1000.0,
            priority=8
        )
        
        optimization_system.add_optimization_target(target)
        assert len(optimization_system.optimization_targets) == initial_count + 1
    
    @pytest.mark.asyncio
    async def test_optimization_system_initialization(self, optimization_system):
        """Test optimization system initialization."""
        with patch.multiple(
            optimization_system,
            performance_monitor=Mock(),
            memory_optimizer=Mock(),
            compute_scheduler=Mock()
        ):
            # Mock async methods
            optimization_system.performance_monitor.start_monitoring = AsyncMock()
            optimization_system.memory_optimizer.start_monitoring = AsyncMock()
            optimization_system.compute_scheduler.start_monitoring = AsyncMock()
            
            success = await optimization_system.initialize()
            assert success
    
    def test_optimization_report_generation(self, optimization_system):
        """Test optimization report generation."""
        report = optimization_system.get_optimization_report()
        
        # Check report structure
        assert 'timestamp' in report
        assert 'optimization_level' in report
        assert 'optimization_statistics' in report
        assert 'optimization_targets' in report
        assert 'performance_baselines' in report
        assert 'component_status' in report
    
    @pytest.mark.asyncio
    async def test_alert_callback_system(self, optimization_system):
        """Test alert callback system."""
        alerts_received = []
        
        def test_callback(alert_type: str, alert_data: dict):
            alerts_received.append((alert_type, alert_data))
        
        optimization_system.add_alert_callback(test_callback)
        
        # Trigger an alert
        await optimization_system._trigger_alert('test_alert', {'test': 'data'})
        
        assert len(alerts_received) == 1
        assert alerts_received[0][0] == 'test_alert'
        assert alerts_received[0][1]['test'] == 'data'


@pytest.mark.integration
class TestPerformanceOptimizationIntegration:
    """Integration tests for performance optimization system."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_optimization_flow(self):
        """Test complete optimization flow."""
        # Create optimization system
        system = PerformanceOptimizationSystem()
        
        # Mock dependencies to avoid actual system calls
        with patch.multiple(
            system,
            performance_monitor=Mock(),
            memory_optimizer=Mock(),
            compute_scheduler=Mock()
        ):
            # Setup mocks
            system.performance_monitor.start_monitoring = AsyncMock()
            system.performance_monitor.get_comprehensive_report = Mock(return_value={
                'energy_analysis': {'total_energy_joules': 100.0},
                'latency_analysis': {'system_percentiles': {'p95_ms': 150.0}},
                'prefetch_analysis': {'hit_rate_analysis': {'overall_hit_rate': 0.8}}
            })
            
            system.memory_optimizer.start_monitoring = AsyncMock()
            system.memory_optimizer.get_optimization_report = Mock(return_value={
                'current_metrics': {'memory_percent': 75.0}
            })
            
            system.compute_scheduler.start_monitoring = AsyncMock()
            system.compute_scheduler.get_system_status = Mock(return_value={
                'scheduling_stats': {'success_rate': 0.95, 'throttle_rate': 0.05}
            })
            
            # Initialize system
            success = await system.initialize()
            assert success
            
            # Start optimization
            await system.start_optimization()
            
            # Let it run briefly
            await asyncio.sleep(0.1)
            
            # Stop optimization
            await system.stop_optimization()
            
            # Get final report
            report = system.get_optimization_report()
            assert report is not None
            assert 'optimization_statistics' in report


if __name__ == "__main__":
    pytest.main([__file__, "-v"])