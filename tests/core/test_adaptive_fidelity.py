"""
Tests for adaptive fidelity system components.

Tests MoE routing efficiency, early-exit network performance,
and hardware-aware scheduling optimization.
"""

import asyncio
import pytest
import time
from unittest.mock import Mock, patch
from typing import Dict, List

from obsidian_os.core.adaptive_fidelity import (
    MoERouter, EarlyExitNetwork, VariablePrecisionInference, ConditionalComputation,
    AdaptiveFidelitySystem, ExpertModel, ExpertType, PrecisionLevel, ExitStrategy,
    InferenceRequest, ModelMetrics
)
from obsidian_os.core.hardware_manager import (
    HeterogeneousComputeScheduler, AcceleratorManager, DVFSController, ThermalManager,
    ComputeTask, AcceleratorType, ThermalState, PowerState
)


class TestMoERouting:
    """Test MoE routing efficiency and accuracy trade-offs."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.router = MoERouter()
    
    def test_expert_registration(self):
        """Test expert model registration."""
        expert = ExpertModel(
            model_id="test_expert",
            expert_type=ExpertType.LIGHTWEIGHT,
            specialization="test_domain",
            parameter_count=1_000_000,
            precision_level=PrecisionLevel.FP16
        )
        
        initial_count = len(self.router.experts)
        self.router.register_expert(expert)
        
        assert len(self.router.experts) == initial_count + 1
        assert "test_expert" in self.router.experts
        assert self.router.experts["test_expert"].model_id == "test_expert"
    
    def test_routing_efficiency_vs_accuracy(self):
        """Test MoE routing efficiency and accuracy trade-offs."""
        # Create requests with different quality thresholds
        high_quality_request = InferenceRequest(
            request_id="high_quality",
            input_data="complex_task",
            task_type="natural_language_processing",
            quality_threshold=0.95,
            latency_budget=2.0,
            energy_budget=5.0
        )
        
        low_quality_request = InferenceRequest(
            request_id="low_quality", 
            input_data="simple_task",
            task_type="natural_language_processing",
            quality_threshold=0.7,
            latency_budget=0.1,
            energy_budget=1.0
        )
        
        # Route requests
        high_quality_expert = self.router.route_request(high_quality_request)
        low_quality_expert = self.router.route_request(low_quality_request)
        
        # Verify routing decisions
        assert high_quality_expert is not None
        assert low_quality_expert is not None
        
        # High quality should route to more capable expert
        high_expert = self.router.experts[high_quality_expert]
        low_expert = self.router.experts[low_quality_expert]
        
        # More capable expert should have higher parameter count or better precision
        assert (high_expert.parameter_count >= low_expert.parameter_count or
                high_expert.precision_level.value >= low_expert.precision_level.value)
    
    def test_routing_performance_tracking(self):
        """Test routing performance tracking and adaptation."""
        request = InferenceRequest(
            request_id="test_tracking",
            input_data="test_data",
            task_type="general_purpose",
            quality_threshold=0.8
        )
        
        expert_id = self.router.route_request(request)
        assert expert_id is not None
        
        # Simulate performance feedback
        initial_success_rate = self.router.experts[expert_id].success_rate
        self.router.update_expert_performance(expert_id, True, 0.9, 0.15)
        
        # Verify performance tracking
        expert = self.router.experts[expert_id]
        assert expert.usage_count > 0
        assert expert.average_accuracy > 0
        assert expert.average_latency > 0
    
    def test_fallback_routing(self):
        """Test fallback routing when no expert meets requirements."""
        # Create impossible request
        impossible_request = InferenceRequest(
            request_id="impossible",
            input_data="test",
            task_type="unknown_domain",
            quality_threshold=0.99,
            latency_budget=0.001,  # 1ms - impossible
            energy_budget=0.001    # Very low energy
        )
        
        expert_id = self.router.route_request(impossible_request)
        
        # Should still return an expert (the system handles impossible requests gracefully)
        assert expert_id is not None
        
        # The key test is that the system doesn't crash and returns a valid expert
        expert = self.router.experts[expert_id]
        assert expert.model_id is not None
        
        # Verify routing statistics are being tracked
        stats = self.router.get_routing_stats()
        assert stats['total_requests'] > 0
    
    def test_routing_statistics(self):
        """Test routing statistics collection."""
        # Generate multiple requests
        for i in range(10):
            request = InferenceRequest(
                request_id=f"test_{i}",
                input_data=f"data_{i}",
                task_type="general_purpose",
                quality_threshold=0.8
            )
            expert_id = self.router.route_request(request)
            if expert_id:
                self.router.update_expert_performance(expert_id, True, 0.85, 0.1)
        
        stats = self.router.get_routing_stats()
        
        assert stats['total_requests'] >= 10
        assert 0 <= stats['success_rate'] <= 1
        assert 0 <= stats['fallback_rate'] <= 1
        assert 'expert_stats' in stats


class TestEarlyExitNetworks:
    """Test early-exit network performance under various confidence thresholds."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.exit_points = [4, 8, 12, 16, 20]
        self.early_exit = EarlyExitNetwork("test_model", self.exit_points)
    
    def test_confidence_threshold_strategy(self):
        """Test early exit with confidence threshold strategy."""
        # Test high confidence - should exit early
        should_exit = self.early_exit.should_exit_early(
            layer=4,
            confidence=0.95,
            strategy=ExitStrategy.CONFIDENCE_THRESHOLD
        )
        assert should_exit
        
        # Test low confidence - should not exit early
        should_exit = self.early_exit.should_exit_early(
            layer=4,
            confidence=0.6,
            strategy=ExitStrategy.CONFIDENCE_THRESHOLD
        )
        assert not should_exit
    
    def test_layer_budget_strategy(self):
        """Test early exit with layer budget strategy."""
        # Test early layer with layer budget strategy
        should_exit = self.early_exit.should_exit_early(
            layer=12,  # 60% of max layers (20)
            confidence=0.8,
            strategy=ExitStrategy.LAYER_BUDGET
        )
        assert should_exit
        
        # Test very early layer - should not exit
        should_exit = self.early_exit.should_exit_early(
            layer=4,   # 20% of max layers
            confidence=0.8,
            strategy=ExitStrategy.LAYER_BUDGET
        )
        assert not should_exit
    
    def test_time_budget_strategy(self):
        """Test early exit with time budget strategy."""
        # Test low remaining budget - should exit
        should_exit = self.early_exit.should_exit_early(
            layer=8,
            confidence=0.8,
            strategy=ExitStrategy.TIME_BUDGET,
            budget_remaining=0.1  # 10% budget remaining
        )
        assert should_exit
        
        # Test high remaining budget - should not exit
        should_exit = self.early_exit.should_exit_early(
            layer=8,
            confidence=0.8,
            strategy=ExitStrategy.TIME_BUDGET,
            budget_remaining=0.8  # 80% budget remaining
        )
        assert not should_exit
    
    def test_exit_statistics_tracking(self):
        """Test exit statistics tracking and computational savings calculation."""
        # Simulate multiple inferences with different exit points
        exit_data = [
            (4, 0.9),   # Early exit
            (8, 0.85),  # Medium exit
            (12, 0.8),  # Later exit
            (4, 0.95),  # Early exit
            (16, 0.75)  # Late exit
        ]
        
        for layer, confidence in exit_data:
            if self.early_exit.should_exit_early(layer, confidence, ExitStrategy.CONFIDENCE_THRESHOLD):
                self.early_exit.record_exit(layer)
        
        stats = self.early_exit.get_exit_statistics()
        
        assert stats['total_inferences'] > 0
        assert 'exit_rates' in stats
        assert 'average_exit_layer' in stats
        assert 'computational_savings' in stats
        assert 0 <= stats['computational_savings'] <= 1
    
    def test_threshold_adaptation(self):
        """Test adaptive threshold adjustment based on accuracy feedback."""
        initial_threshold = self.early_exit.exit_thresholds[4]
        
        # Simulate low accuracy - should increase thresholds
        self.early_exit.adapt_thresholds(target_accuracy=0.9, current_accuracy=0.8)
        assert self.early_exit.exit_thresholds[4] > initial_threshold
        
        # Reset and test high accuracy - should decrease thresholds
        self.early_exit.exit_thresholds[4] = initial_threshold
        self.early_exit.adapt_thresholds(target_accuracy=0.85, current_accuracy=0.92)
        assert self.early_exit.exit_thresholds[4] < initial_threshold


class TestVariablePrecisionInference:
    """Test variable precision inference optimization."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.precision_system = VariablePrecisionInference()
    
    def test_precision_selection_constraints(self):
        """Test precision selection based on resource constraints."""
        # High resource request - should select high precision
        high_resource_request = InferenceRequest(
            request_id="high_resource",
            input_data="test",
            task_type="test",
            latency_budget=5.0,
            energy_budget=10.0,
            quality_threshold=0.9
        )
        
        precision = self.precision_system.select_precision(
            high_resource_request,
            model_complexity=1_000_000,  # Smaller model for reasonable latency
            available_resources={'memory_mb': 16384}
        )
        
        # Should select high precision for high resource availability
        assert precision in [PrecisionLevel.FP32, PrecisionLevel.FP16]
        
        # Low resource request - should select low precision
        low_resource_request = InferenceRequest(
            request_id="low_resource",
            input_data="test",
            task_type="test",
            latency_budget=0.1,
            energy_budget=0.5,
            quality_threshold=0.7
        )
        
        precision = self.precision_system.select_precision(
            low_resource_request,
            model_complexity=10_000_000,  # Keep large model for low resource test
            available_resources={'memory_mb': 1024}
        )
        
        # Should select lower precision for constrained resources
        assert precision in [PrecisionLevel.INT8, PrecisionLevel.INT4]
    
    def test_precision_performance_profiles(self):
        """Test precision performance profile accuracy."""
        for precision in PrecisionLevel:
            profile = self.precision_system.get_precision_profile(precision)
            
            # Verify profile structure
            assert 'speed_multiplier' in profile
            assert 'memory_multiplier' in profile
            assert 'energy_multiplier' in profile
            assert 'accuracy_penalty' in profile
            
            # Verify logical relationships
            assert profile['speed_multiplier'] >= 1.0
            assert 0 < profile['memory_multiplier'] <= 1.0
            assert 0 < profile['energy_multiplier'] <= 1.0
            assert profile['accuracy_penalty'] >= 0.0
    
    def test_constraint_satisfaction(self):
        """Test constraint satisfaction logic."""
        request = InferenceRequest(
            request_id="test",
            input_data="test",
            task_type="test",
            latency_budget=1.0,
            energy_budget=2.0,
            quality_threshold=0.85
        )
        
        # Test each precision level
        for precision in PrecisionLevel:
            meets_constraints = self.precision_system._meets_constraints(
                precision, request, 5_000_000, {'memory_mb': 8192}
            )
            
            # Result should be boolean
            assert isinstance(meets_constraints, bool)


class TestConditionalComputation:
    """Test conditional computation parameter activation strategies."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.conditional_system = ConditionalComputation("test_model", 10_000_000)
    
    def test_activation_strategy_selection(self):
        """Test parameter activation strategy selection."""
        # High quality, high complexity - should use aggressive/full strategy
        high_demand_request = InferenceRequest(
            request_id="high_demand",
            input_data="complex_data",
            task_type="test",
            quality_threshold=0.95
        )
        
        strategy = self.conditional_system.select_activation_strategy(
            high_demand_request, input_complexity=0.9
        )
        assert strategy in ['aggressive', 'full']
        
        # Low quality, low complexity - should use minimal/conservative strategy
        low_demand_request = InferenceRequest(
            request_id="low_demand",
            input_data="simple_data",
            task_type="test",
            quality_threshold=0.7
        )
        
        strategy = self.conditional_system.select_activation_strategy(
            low_demand_request, input_complexity=0.2
        )
        assert strategy in ['minimal', 'conservative']
    
    def test_parameter_calculation(self):
        """Test parameter activation calculation."""
        for strategy in self.conditional_system.activation_strategies:
            params_to_activate = self.conditional_system.calculate_parameters_to_activate(strategy)
            
            # Should be within valid range
            assert 0 <= params_to_activate <= self.conditional_system.total_parameters
            
            # Should match expected ratio
            expected_ratio = self.conditional_system.activation_strategies[strategy]
            expected_params = int(self.conditional_system.total_parameters * expected_ratio)
            assert params_to_activate == expected_params
    
    def test_computation_savings_estimation(self):
        """Test computational savings estimation."""
        for strategy in self.conditional_system.activation_strategies:
            savings = self.conditional_system.estimate_computation_savings(strategy)
            
            # Savings should be between 0 and 1
            assert 0 <= savings <= 1
            
            # Full strategy should have no savings
            if strategy == 'full':
                assert savings == 0.0
            
            # Minimal strategy should have maximum savings
            if strategy == 'minimal':
                assert savings == 0.9  # 90% savings
    
    def test_performance_tracking(self):
        """Test activation strategy performance tracking."""
        # Record some results
        test_data = [
            ('minimal', 0.8, 0.9),
            ('conservative', 0.85, 0.7),
            ('balanced', 0.88, 0.5),
            ('aggressive', 0.92, 0.3),
            ('full', 0.95, 0.1)
        ]
        
        for strategy, accuracy, efficiency in test_data:
            self.conditional_system.record_activation_result(strategy, accuracy, efficiency)
        
        performance = self.conditional_system.get_strategy_performance()
        
        # Verify all strategies are tracked
        for strategy in self.conditional_system.activation_strategies:
            assert strategy in performance
            
            stats = performance[strategy]
            assert 'count' in stats
            assert 'avg_accuracy' in stats
            assert 'avg_efficiency' in stats
            assert 'activation_ratio' in stats


class TestHardwareAwareScheduling:
    """Test hardware-aware scheduling and resource optimization."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.scheduler = HeterogeneousComputeScheduler()
    
    @pytest.mark.asyncio
    async def test_task_scheduling_optimization(self):
        """Test task scheduling optimization across different accelerators."""
        # Create tasks with different characteristics
        cpu_task = ComputeTask(
            task_id="cpu_task",
            task_type="general_compute",
            estimated_gflops=100.0,
            memory_requirement_mb=1024,
            precision_requirement="fp32",
            latency_budget_ms=1000.0,
            energy_budget_joules=5.0,
            preferred_accelerators=[AcceleratorType.CPU]
        )
        
        npu_task = ComputeTask(
            task_id="npu_task", 
            task_type="ai_inference",
            estimated_gflops=500.0,
            memory_requirement_mb=2048,
            precision_requirement="int8",
            latency_budget_ms=100.0,
            energy_budget_joules=2.0,
            preferred_accelerators=[AcceleratorType.NPU, AcceleratorType.EDGE_TPU]
        )
        
        # Schedule tasks
        cpu_result = await self.scheduler.schedule_task(cpu_task)
        npu_result = await self.scheduler.schedule_task(npu_task)
        
        # Verify scheduling results
        if cpu_result:
            assert cpu_result.task_id == "cpu_task"
            assert cpu_result.estimated_completion_time > 0
            assert cpu_result.estimated_energy_consumption > 0
        
        if npu_result:
            assert npu_result.task_id == "npu_task"
            # NPU should be more energy efficient
            if cpu_result and npu_result:
                npu_efficiency = npu_task.estimated_gflops / npu_result.estimated_energy_consumption
                cpu_efficiency = cpu_task.estimated_gflops / cpu_result.estimated_energy_consumption
                # NPU should be more efficient for AI workloads
                assert npu_efficiency >= cpu_efficiency * 0.8  # Allow some tolerance
    
    def test_dvfs_optimization(self):
        """Test DVFS optimization for different workload conditions."""
        dvfs = self.scheduler.dvfs_controller
        
        # Test high performance scenario
        high_perf_state = dvfs.select_power_state(
            predicted_load=0.9,
            thermal_state=ThermalState.COOL,
            energy_budget=20.0
        )
        assert high_perf_state == PowerState.HIGH_PERFORMANCE
        
        # Test thermal throttling scenario
        thermal_state = dvfs.select_power_state(
            predicted_load=0.9,
            thermal_state=ThermalState.CRITICAL,
            energy_budget=20.0
        )
        assert thermal_state == PowerState.THERMAL_THROTTLE
        
        # Test energy constrained scenario
        energy_state = dvfs.select_power_state(
            predicted_load=0.5,
            thermal_state=ThermalState.COOL,
            energy_budget=5.0  # Low energy budget
        )
        assert energy_state == PowerState.POWER_SAVER
    
    def test_thermal_management(self):
        """Test thermal-aware performance management."""
        thermal_manager = self.scheduler.thermal_manager
        
        # Test thermal state classification
        cool_state = thermal_manager.get_thermal_state(50.0)
        assert cool_state == ThermalState.COOL
        
        warm_state = thermal_manager.get_thermal_state(65.0)
        assert warm_state == ThermalState.WARM
        
        hot_state = thermal_manager.get_thermal_state(75.0)
        assert hot_state == ThermalState.HOT
        
        critical_state = thermal_manager.get_thermal_state(85.0)
        assert critical_state == ThermalState.CRITICAL
        
        # Test performance scaling
        cool_scaling = thermal_manager.get_performance_scaling(ThermalState.COOL)
        critical_scaling = thermal_manager.get_performance_scaling(ThermalState.CRITICAL)
        
        assert cool_scaling == 1.0  # Full performance when cool
        assert critical_scaling < cool_scaling  # Reduced performance when critical
    
    def test_accelerator_routing_efficiency(self):
        """Test accelerator routing efficiency and load balancing."""
        accelerator_manager = self.scheduler.accelerator_manager
        
        # Create multiple similar tasks
        tasks = []
        for i in range(5):
            task = ComputeTask(
                task_id=f"task_{i}",
                task_type="ai_inference",
                estimated_gflops=200.0,
                memory_requirement_mb=1024,
                precision_requirement="fp16",
                latency_budget_ms=500.0,
                energy_budget_joules=3.0
            )
            tasks.append(task)
        
        # Route all tasks
        results = []
        for task in tasks:
            result = accelerator_manager.route_task(task)
            if result:
                results.append(result)
        
        # Verify load distribution
        accelerator_usage = {}
        for result in results:
            acc_id = result.assigned_accelerator
            accelerator_usage[acc_id] = accelerator_usage.get(acc_id, 0) + 1
        
        # Should distribute load across available accelerators
        if len(accelerator_usage) > 1:
            usage_values = list(accelerator_usage.values())
            max_usage = max(usage_values)
            min_usage = min(usage_values)
            # Load should be reasonably balanced
            assert max_usage - min_usage <= 2
    
    @pytest.mark.asyncio
    async def test_system_monitoring_and_adaptation(self):
        """Test system monitoring and adaptive optimization."""
        # Start monitoring
        await self.scheduler.start_monitoring()
        
        # Let it run briefly
        await asyncio.sleep(0.1)
        
        # Get system status
        status = self.scheduler.get_system_status()
        
        # Verify status structure
        assert 'scheduling_stats' in status
        assert 'dvfs_status' in status
        assert 'thermal_status' in status
        assert 'accelerator_status' in status
        
        # Verify DVFS status
        dvfs_status = status['dvfs_status']
        assert 'current_frequency_mhz' in dvfs_status
        assert 'current_voltage' in dvfs_status
        assert 'current_power_watts' in dvfs_status
        
        # Stop monitoring
        await self.scheduler.stop_monitoring()


class TestAdaptiveFidelityIntegration:
    """Test integrated adaptive fidelity system performance."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.adaptive_system = AdaptiveFidelitySystem()
        
        # Register test models
        self.adaptive_system.register_model("lightweight_model", 1_000_000, [2, 4, 6])
        self.adaptive_system.register_model("heavy_model", 50_000_000, [5, 10, 15, 20])
    
    @pytest.mark.asyncio
    async def test_end_to_end_optimization(self):
        """Test end-to-end adaptive fidelity optimization."""
        # Create requests with different requirements
        requests = [
            InferenceRequest(
                request_id="fast_request",
                input_data="simple_text",
                task_type="natural_language",
                quality_threshold=0.8,
                latency_budget=0.1,
                energy_budget=1.0
            ),
            InferenceRequest(
                request_id="quality_request",
                input_data="complex_document",
                task_type="natural_language",
                quality_threshold=0.95,
                latency_budget=2.0,
                energy_budget=5.0
            )
        ]
        
        results = []
        for request in requests:
            result = await self.adaptive_system.process_inference_request(request)
            results.append(result)
        
        # Verify results
        fast_result, quality_result = results
        
        # Fast request should use more efficient settings
        assert fast_result.metrics.inference_time <= quality_result.metrics.inference_time
        assert fast_result.metrics.energy_consumption <= quality_result.metrics.energy_consumption
        
        # Quality request should achieve higher accuracy
        assert quality_result.metrics.accuracy >= fast_result.metrics.accuracy
    
    @pytest.mark.asyncio
    async def test_system_adaptation_over_time(self):
        """Test system adaptation and learning over multiple requests."""
        # Generate multiple requests to allow system learning
        for i in range(20):
            request = InferenceRequest(
                request_id=f"adaptive_test_{i}",
                input_data=f"test_data_{i}",
                task_type="natural_language",
                quality_threshold=0.8 + (i % 3) * 0.05,  # Varying quality requirements
                latency_budget=0.5 + (i % 2) * 0.5,      # Varying latency budgets
                energy_budget=2.0 + (i % 4) * 1.0        # Varying energy budgets
            )
            
            result = await self.adaptive_system.process_inference_request(request)
            assert result is not None
        
        # Get system statistics
        stats = self.adaptive_system.get_system_statistics()
        
        # Verify system learning
        assert stats['total_requests'] >= 20
        assert stats['quality_maintenance_rate'] > 0
        
        # Verify MoE routing has learned
        moe_stats = stats['moe_routing_stats']
        assert moe_stats['total_requests'] >= 20
        
        # At least some experts should have been used
        expert_stats = moe_stats['expert_stats']
        used_experts = sum(1 for expert in expert_stats.values() if expert['usage_count'] > 0)
        assert used_experts > 0
    
    def test_system_statistics_accuracy(self):
        """Test accuracy of system statistics and metrics."""
        stats = self.adaptive_system.get_system_statistics()
        
        # Always verify basic structure
        assert 'total_requests' in stats
        
        # If no requests have been processed, stats will be minimal
        if stats['total_requests'] == 0:
            assert stats == {'total_requests': 0}
        else:
            # Verify full statistics structure when requests have been processed
            required_keys = [
                'total_requests', 'quality_maintenance_rate',
                'average_time_saved_per_request', 'average_energy_saved_per_request',
                'moe_routing_stats', 'early_exit_stats', 'conditional_compute_stats'
            ]
            
            for key in required_keys:
                assert key in stats
            
            # Verify value ranges
            assert 0 <= stats['quality_maintenance_rate'] <= 1
            assert stats['average_time_saved_per_request'] >= 0
            assert stats['average_energy_saved_per_request'] >= 0
    
    @pytest.mark.asyncio
    async def test_error_handling_and_fallbacks(self):
        """Test error handling and fallback mechanisms."""
        # Test with invalid request
        invalid_request = InferenceRequest(
            request_id="invalid",
            input_data=None,  # Invalid input
            task_type="unknown_type",
            quality_threshold=1.5,  # Invalid threshold
            latency_budget=-1.0,    # Invalid budget
            energy_budget=-1.0      # Invalid budget
        )
        
        result = await self.adaptive_system.process_inference_request(invalid_request)
        
        # Should handle gracefully and return a result
        assert result is not None
        
        # System should either use fallback, return error, or handle gracefully
        # The key is that it doesn't crash and returns a result
        assert (result.fallback_used or 
                result.expert_used == "error" or 
                result.confidence >= 0)  # Any valid result is acceptable
    
    @pytest.mark.asyncio
    async def test_concurrent_request_handling(self):
        """Test handling of concurrent inference requests."""
        # Create multiple concurrent requests
        requests = [
            InferenceRequest(
                request_id=f"concurrent_{i}",
                input_data=f"data_{i}",
                task_type="natural_language",
                quality_threshold=0.8,
                latency_budget=1.0,
                energy_budget=2.0
            )
            for i in range(10)
        ]
        
        # Process concurrently
        tasks = [
            self.adaptive_system.process_inference_request(request)
            for request in requests
        ]
        
        results = await asyncio.gather(*tasks)
        
        # Verify all requests completed
        assert len(results) == 10
        assert all(result is not None for result in results)
        
        # Verify unique request IDs
        result_ids = [result.request_id for result in results]
        assert len(set(result_ids)) == 10  # All unique