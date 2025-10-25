"""
Energy efficiency validation tests.

This module validates energy efficiency improvements and resource optimization claims
made in the requirements document.
"""

import time
import pytest
import numpy as np
from typing import Dict, List, Any, Tuple
from unittest.mock import Mock, patch

from obsidian_os.core.config import SystemConfig
from obsidian_os.core.adaptive_fidelity import AdaptiveFidelitySystem
from obsidian_os.interfaces.relay_network import RelayNetwork
from obsidian_os.utils.system_monitor import SystemMonitor
from obsidian_os.utils.caching import MultiTierCacheSystem


class EnergyEfficiencyValidator:
    """Validates energy efficiency improvements and resource optimization."""
    
    def __init__(self):
        self.config = SystemConfig()
        self.setup_system()
        
    def setup_system(self):
        """Set up system components for energy testing."""
        self.adaptive_fidelity = AdaptiveFidelitySystem(self.config)
        self.relay_network = RelayNetwork(self.config)
        self.monitor = SystemMonitor(self.config)
        self.cache = MultiTierCacheSystem(self.config)
        
    def measure_baseline_energy(self, workload: List[Dict]) -> Dict[str, float]:
        """Measure baseline energy consumption without optimizations."""
        # Disable all optimizations
        self.adaptive_fidelity.disable_all_optimizations()
        self.cache.disable_optimizations()
        
        # Measure energy consumption
        start_energy = self.monitor.get_total_energy_consumption()
        start_time = time.time()
        
        # Process workload
        for task in workload:
            self.process_task_baseline(task)
            
        end_time = time.time()
        end_energy = self.monitor.get_total_energy_consumption()
        
        duration = end_time - start_time
        energy_consumed = end_energy - start_energy
        
        return {
            "total_energy_joules": energy_consumed,
            "duration_seconds": duration,
            "energy_per_second": energy_consumed / duration,
            "energy_per_task": energy_consumed / len(workload)
        }
        
    def measure_optimized_energy(self, workload: List[Dict]) -> Dict[str, float]:
        """Measure energy consumption with all optimizations enabled."""
        # Enable all optimizations
        self.adaptive_fidelity.enable_all_optimizations()
        self.cache.enable_optimizations()
        
        # Measure energy consumption
        start_energy = self.monitor.get_total_energy_consumption()
        start_time = time.time()
        
        # Process workload
        for task in workload:
            self.process_task_optimized(task)
            
        end_time = time.time()
        end_energy = self.monitor.get_total_energy_consumption()
        
        duration = end_time - start_time
        energy_consumed = end_energy - start_energy
        
        return {
            "total_energy_joules": energy_consumed,
            "duration_seconds": duration,
            "energy_per_second": energy_consumed / duration,
            "energy_per_task": energy_consumed / len(workload)
        }
        
    def process_task_baseline(self, task: Dict) -> Dict:
        """Process task without optimizations."""
        # Use full precision, no early exit, no MoE routing
        result = {
            "task_id": task["id"],
            "processing_mode": "baseline",
            "precision": "full",
            "early_exit": False,
            "moe_routing": False,
            "cache_hit": False
        }
        
        # Simulate processing time based on complexity
        processing_time = task.get("complexity", 0.5) * 0.1  # Base processing time
        time.sleep(processing_time)
        
        return result
        
    def process_task_optimized(self, task: Dict) -> Dict:
        """Process task with all optimizations enabled."""
        result = {
            "task_id": task["id"],
            "processing_mode": "optimized"
        }
        
        # Check cache first
        cache_result = self.cache.get(f"task_{task['id']}")
        if cache_result:
            result["cache_hit"] = True
            result["processing_time"] = 0.001  # Minimal cache lookup time
            return result
            
        # Use adaptive fidelity
        fidelity_config = self.adaptive_fidelity.determine_optimal_fidelity(task)
        result.update(fidelity_config)
        
        # Apply optimizations
        processing_time = task.get("complexity", 0.5) * 0.1
        
        # Early exit optimization
        if fidelity_config.get("early_exit", False):
            processing_time *= 0.6  # 40% reduction
            
        # MoE routing optimization
        if fidelity_config.get("moe_routing", False):
            processing_time *= 0.7  # 30% reduction
            
        # Variable precision optimization
        precision_factor = fidelity_config.get("precision_factor", 1.0)
        processing_time *= precision_factor
        
        time.sleep(processing_time)
        result["processing_time"] = processing_time
        
        # Cache result for future use
        self.cache.set(f"task_{task['id']}", result)
        
        return result
        
    def generate_test_workload(self, workload_type: str, size: int) -> List[Dict]:
        """Generate different types of test workloads."""
        workload = []
        
        if workload_type == "mixed":
            # Mixed complexity workload
            for i in range(size):
                complexity = np.random.choice([0.2, 0.5, 0.8], p=[0.5, 0.3, 0.2])
                workload.append({
                    "id": i,
                    "type": "mixed",
                    "complexity": complexity,
                    "priority": np.random.choice(["low", "medium", "high"])
                })
                
        elif workload_type == "simple":
            # Simple tasks that benefit from early exit
            for i in range(size):
                workload.append({
                    "id": i,
                    "type": "simple",
                    "complexity": 0.2,
                    "confidence_threshold": 0.8
                })
                
        elif workload_type == "complex":
            # Complex tasks requiring full processing
            for i in range(size):
                workload.append({
                    "id": i,
                    "type": "complex",
                    "complexity": 0.9,
                    "requires_full_precision": True
                })
                
        elif workload_type == "repetitive":
            # Repetitive tasks that benefit from caching
            unique_tasks = 10
            for i in range(size):
                task_template = i % unique_tasks
                workload.append({
                    "id": i,
                    "template_id": task_template,
                    "type": "repetitive",
                    "complexity": 0.5
                })
                
        return workload
        
    def validate_energy_efficiency_claims(self) -> Dict[str, Any]:
        """Validate all energy efficiency claims from requirements."""
        validation_results = {}
        
        # Test different workload types
        workload_types = ["mixed", "simple", "complex", "repetitive"]
        workload_size = 50
        
        for workload_type in workload_types:
            workload = self.generate_test_workload(workload_type, workload_size)
            
            # Measure baseline and optimized energy
            baseline_energy = self.measure_baseline_energy(workload)
            optimized_energy = self.measure_optimized_energy(workload)
            
            # Calculate improvements
            energy_reduction = (baseline_energy["energy_per_task"] - optimized_energy["energy_per_task"]) / baseline_energy["energy_per_task"]
            time_reduction = (baseline_energy["duration_seconds"] - optimized_energy["duration_seconds"]) / baseline_energy["duration_seconds"]
            
            validation_results[workload_type] = {
                "baseline_energy": baseline_energy,
                "optimized_energy": optimized_energy,
                "energy_reduction_percent": energy_reduction * 100,
                "time_reduction_percent": time_reduction * 100,
                "efficiency_improvement": energy_reduction >= 0.1  # 10% minimum improvement
            }
            
        return validation_results
        
    def validate_adaptive_fidelity_efficiency(self) -> Dict[str, Any]:
        """Validate adaptive fidelity energy efficiency."""
        results = {}
        
        # Test MoE routing efficiency
        moe_tasks = [
            {"id": "moe_1", "type": "text", "complexity": 0.3},
            {"id": "moe_2", "type": "image", "complexity": 0.7},
            {"id": "moe_3", "type": "audio", "complexity": 0.5}
        ]
        
        moe_efficiency = []
        for task in moe_tasks:
            routing_result = self.adaptive_fidelity.route_to_expert(task)
            efficiency_score = routing_result.get("efficiency_score", 0)
            moe_efficiency.append(efficiency_score)
            
        results["moe_routing"] = {
            "average_efficiency": np.mean(moe_efficiency),
            "min_efficiency": np.min(moe_efficiency),
            "efficiency_threshold_met": np.mean(moe_efficiency) >= 0.8
        }
        
        # Test early exit efficiency
        early_exit_tasks = [
            {"id": "exit_1", "complexity": 0.2, "confidence_threshold": 0.9},
            {"id": "exit_2", "complexity": 0.3, "confidence_threshold": 0.85},
            {"id": "exit_3", "complexity": 0.4, "confidence_threshold": 0.8}
        ]
        
        early_exit_savings = []
        for task in early_exit_tasks:
            exit_result = self.adaptive_fidelity.check_early_exit_savings(task)
            savings = exit_result.get("energy_savings_percent", 0)
            early_exit_savings.append(savings)
            
        results["early_exit"] = {
            "average_savings": np.mean(early_exit_savings),
            "max_savings": np.max(early_exit_savings),
            "savings_threshold_met": np.mean(early_exit_savings) >= 20.0  # 20% minimum savings
        }
        
        # Test variable precision efficiency
        precision_tasks = [
            {"id": "prec_1", "precision_requirement": "low"},
            {"id": "prec_2", "precision_requirement": "medium"},
            {"id": "prec_3", "precision_requirement": "high"}
        ]
        
        precision_efficiency = []
        for task in precision_tasks:
            precision_result = self.adaptive_fidelity.optimize_precision(task)
            efficiency = precision_result.get("efficiency_gain", 0)
            precision_efficiency.append(efficiency)
            
        results["variable_precision"] = {
            "average_efficiency_gain": np.mean(precision_efficiency),
            "efficiency_threshold_met": np.mean(precision_efficiency) >= 0.15  # 15% minimum gain
        }
        
        return results
        
    def validate_caching_efficiency(self) -> Dict[str, Any]:
        """Validate caching system energy efficiency."""
        results = {}
        
        # Test cache hit rate impact on energy
        cache_test_workload = self.generate_test_workload("repetitive", 100)
        
        # First pass - populate cache
        for task in cache_test_workload[:50]:
            self.process_task_optimized(task)
            
        # Second pass - measure cache benefits
        cache_energy_start = self.monitor.get_total_energy_consumption()
        cache_time_start = time.time()
        
        cache_hits = 0
        for task in cache_test_workload[50:]:
            result = self.process_task_optimized(task)
            if result.get("cache_hit", False):
                cache_hits += 1
                
        cache_time_end = time.time()
        cache_energy_end = self.monitor.get_total_energy_consumption()
        
        cache_hit_rate = cache_hits / 50
        cache_energy_per_task = (cache_energy_end - cache_energy_start) / 50
        
        results["cache_performance"] = {
            "hit_rate": cache_hit_rate,
            "energy_per_task": cache_energy_per_task,
            "hit_rate_threshold_met": cache_hit_rate >= 0.3,  # 30% minimum hit rate
            "energy_efficiency": cache_energy_per_task < 0.1  # Low energy per cached task
        }
        
        # Test prefetch efficiency
        prefetch_stats = self.cache.get_prefetch_statistics()
        prefetch_hit_rate = prefetch_stats.get("hit_rate", 0)
        prefetch_waste_rate = prefetch_stats.get("waste_rate", 1)
        
        results["prefetch_performance"] = {
            "hit_rate": prefetch_hit_rate,
            "waste_rate": prefetch_waste_rate,
            "efficiency_score": prefetch_hit_rate / (1 + prefetch_waste_rate),
            "efficiency_threshold_met": prefetch_hit_rate >= 0.2 and prefetch_waste_rate <= 0.5
        }
        
        return results
        
    def validate_hardware_optimization_efficiency(self) -> Dict[str, Any]:
        """Validate hardware-aware optimization efficiency."""
        results = {}
        
        # Test DVFS (Dynamic Voltage and Frequency Scaling) efficiency
        dvfs_test_workload = self.generate_test_workload("mixed", 30)
        
        # Measure energy with DVFS disabled
        self.monitor.disable_dvfs()
        dvfs_disabled_energy = self.measure_optimized_energy(dvfs_test_workload)
        
        # Measure energy with DVFS enabled
        self.monitor.enable_dvfs()
        dvfs_enabled_energy = self.measure_optimized_energy(dvfs_test_workload)
        
        dvfs_energy_savings = (dvfs_disabled_energy["energy_per_task"] - dvfs_enabled_energy["energy_per_task"]) / dvfs_disabled_energy["energy_per_task"]
        
        results["dvfs_optimization"] = {
            "energy_savings_percent": dvfs_energy_savings * 100,
            "disabled_energy_per_task": dvfs_disabled_energy["energy_per_task"],
            "enabled_energy_per_task": dvfs_enabled_energy["energy_per_task"],
            "savings_threshold_met": dvfs_energy_savings >= 0.05  # 5% minimum savings
        }
        
        # Test accelerator routing efficiency
        accelerator_tasks = [
            {"id": "acc_1", "type": "matrix_multiply", "size": "large"},
            {"id": "acc_2", "type": "convolution", "size": "medium"},
            {"id": "acc_3", "type": "attention", "size": "small"}
        ]
        
        accelerator_efficiency = []
        for task in accelerator_tasks:
            routing_result = self.adaptive_fidelity.route_to_accelerator(task)
            efficiency = routing_result.get("efficiency_improvement", 0)
            accelerator_efficiency.append(efficiency)
            
        results["accelerator_routing"] = {
            "average_efficiency_improvement": np.mean(accelerator_efficiency),
            "min_efficiency_improvement": np.min(accelerator_efficiency),
            "efficiency_threshold_met": np.mean(accelerator_efficiency) >= 0.25  # 25% minimum improvement
        }
        
        return results


@pytest.fixture
def energy_validator():
    """Fixture for energy efficiency validator."""
    return EnergyEfficiencyValidator()


class TestEnergyEfficiencyValidation:
    """Test energy efficiency validation."""
    
    def test_overall_energy_efficiency_claims(self, energy_validator):
        """Test overall energy efficiency improvement claims."""
        validation_results = energy_validator.validate_energy_efficiency_claims()
        
        # All workload types should show energy efficiency improvements
        for workload_type, results in validation_results.items():
            assert results["efficiency_improvement"], f"Energy efficiency not improved for {workload_type} workload"
            assert results["energy_reduction_percent"] >= 10.0, f"Energy reduction {results['energy_reduction_percent']:.1f}% below 10% threshold for {workload_type}"
            
    def test_adaptive_fidelity_efficiency(self, energy_validator):
        """Test adaptive fidelity energy efficiency."""
        results = energy_validator.validate_adaptive_fidelity_efficiency()
        
        # MoE routing should be efficient
        assert results["moe_routing"]["efficiency_threshold_met"], f"MoE routing efficiency {results['moe_routing']['average_efficiency']:.2f} below 0.8 threshold"
        
        # Early exit should provide significant savings
        assert results["early_exit"]["savings_threshold_met"], f"Early exit savings {results['early_exit']['average_savings']:.1f}% below 20% threshold"
        
        # Variable precision should improve efficiency
        assert results["variable_precision"]["efficiency_threshold_met"], f"Variable precision efficiency {results['variable_precision']['average_efficiency_gain']:.2f} below 0.15 threshold"
        
    def test_caching_energy_efficiency(self, energy_validator):
        """Test caching system energy efficiency."""
        results = energy_validator.validate_caching_efficiency()
        
        # Cache hit rate should meet threshold
        assert results["cache_performance"]["hit_rate_threshold_met"], f"Cache hit rate {results['cache_performance']['hit_rate']:.2f} below 0.3 threshold"
        
        # Cached tasks should be energy efficient
        assert results["cache_performance"]["energy_efficiency"], f"Cache energy efficiency not met"
        
        # Prefetch should be efficient
        assert results["prefetch_performance"]["efficiency_threshold_met"], f"Prefetch efficiency not met"
        
    def test_hardware_optimization_efficiency(self, energy_validator):
        """Test hardware-aware optimization efficiency."""
        results = energy_validator.validate_hardware_optimization_efficiency()
        
        # DVFS should provide energy savings
        assert results["dvfs_optimization"]["savings_threshold_met"], f"DVFS energy savings {results['dvfs_optimization']['energy_savings_percent']:.1f}% below 5% threshold"
        
        # Accelerator routing should improve efficiency
        assert results["accelerator_routing"]["efficiency_threshold_met"], f"Accelerator routing efficiency {results['accelerator_routing']['average_efficiency_improvement']:.2f} below 0.25 threshold"
        
    def test_energy_consumption_per_component(self, energy_validator):
        """Test energy consumption tracking per component."""
        # Generate test workload
        workload = energy_validator.generate_test_workload("mixed", 20)
        
        # Process workload and measure component energy
        for task in workload:
            energy_validator.process_task_optimized(task)
            
        # Get component energy breakdown
        component_energy = energy_validator.monitor.get_component_energy_breakdown()
        
        # Should have energy data for all major components
        expected_components = ["Persona", "Relay_AI", "Bridger", "Super_AI"]
        for component in expected_components:
            assert component in component_energy, f"Energy data missing for {component}"
            assert component_energy[component] > 0, f"No energy consumption recorded for {component}"
            
    def test_energy_efficiency_under_load(self, energy_validator):
        """Test energy efficiency maintenance under load."""
        # Generate high load workload
        high_load_workload = energy_validator.generate_test_workload("mixed", 100)
        
        # Measure energy efficiency under load
        load_energy_results = energy_validator.measure_optimized_energy(high_load_workload)
        
        # Energy per task should remain efficient even under load
        energy_per_task = load_energy_results["energy_per_task"]
        assert energy_per_task <= 1.0, f"Energy per task {energy_per_task:.2f}J exceeds 1J threshold under load"
        
        # System should maintain optimization effectiveness
        optimization_effectiveness = energy_validator.adaptive_fidelity.get_optimization_effectiveness()
        assert optimization_effectiveness >= 0.8, f"Optimization effectiveness {optimization_effectiveness:.2f} below 0.8 threshold under load"


class TestResourceOptimizationClaims:
    """Test resource optimization claims validation."""
    
    def test_computational_load_reduction(self, energy_validator):
        """Test computational load reduction claims."""
        # Test with different complexity tasks
        complexities = [0.2, 0.5, 0.8]
        load_reductions = []
        
        for complexity in complexities:
            task = {"id": f"load_test_{complexity}", "complexity": complexity}
            
            # Measure baseline computational load
            baseline_load = energy_validator.adaptive_fidelity.measure_computational_load(task, optimized=False)
            
            # Measure optimized computational load
            optimized_load = energy_validator.adaptive_fidelity.measure_computational_load(task, optimized=True)
            
            # Calculate load reduction
            load_reduction = (baseline_load - optimized_load) / baseline_load
            load_reductions.append(load_reduction)
            
        # Average load reduction should meet threshold
        avg_load_reduction = np.mean(load_reductions)
        assert avg_load_reduction >= 0.15, f"Average computational load reduction {avg_load_reduction:.2f} below 15% threshold"
        
    def test_accuracy_maintenance_claim(self, energy_validator):
        """Test accuracy maintenance within 5% of baseline claim."""
        # Generate test workload with ground truth
        test_workload = [
            {"id": i, "complexity": 0.5, "ground_truth": f"expected_output_{i}"}
            for i in range(50)
        ]
        
        # Measure baseline accuracy
        baseline_accuracy = energy_validator.measure_baseline_accuracy(test_workload)
        
        # Measure optimized accuracy
        optimized_accuracy = energy_validator.measure_optimized_accuracy(test_workload)
        
        # Accuracy should be within 5% of baseline
        accuracy_difference = abs(baseline_accuracy - optimized_accuracy)
        assert accuracy_difference <= 0.05, f"Accuracy difference {accuracy_difference:.3f} exceeds 5% threshold"
        
    def test_resource_utilization_optimization(self, energy_validator):
        """Test resource utilization optimization claims."""
        # Measure resource utilization before optimization
        baseline_utilization = energy_validator.monitor.get_resource_utilization(optimized=False)
        
        # Measure resource utilization with optimization
        optimized_utilization = energy_validator.monitor.get_resource_utilization(optimized=True)
        
        # CPU utilization should be more efficient
        cpu_efficiency_improvement = (baseline_utilization["cpu_efficiency"] - optimized_utilization["cpu_efficiency"]) / baseline_utilization["cpu_efficiency"]
        assert cpu_efficiency_improvement >= 0.1, f"CPU efficiency improvement {cpu_efficiency_improvement:.2f} below 10% threshold"
        
        # Memory utilization should be optimized
        memory_efficiency_improvement = (baseline_utilization["memory_efficiency"] - optimized_utilization["memory_efficiency"]) / baseline_utilization["memory_efficiency"]
        assert memory_efficiency_improvement >= 0.05, f"Memory efficiency improvement {memory_efficiency_improvement:.2f} below 5% threshold"


if __name__ == "__main__":
    # Run energy efficiency validation
    print("=== Energy Efficiency Validation ===")
    
    validator = EnergyEfficiencyValidator()
    
    print("\n--- Overall Energy Efficiency Claims ---")
    efficiency_results = validator.validate_energy_efficiency_claims()
    
    for workload_type, results in efficiency_results.items():
        print(f"{workload_type.capitalize()} Workload:")
        print(f"  Energy Reduction: {results['energy_reduction_percent']:.1f}%")
        print(f"  Time Reduction: {results['time_reduction_percent']:.1f}%")
        print(f"  Efficiency Improved: {results['efficiency_improvement']}")
        
    print("\n--- Adaptive Fidelity Efficiency ---")
    fidelity_results = validator.validate_adaptive_fidelity_efficiency()
    
    print(f"MoE Routing Efficiency: {fidelity_results['moe_routing']['average_efficiency']:.2f}")
    print(f"Early Exit Savings: {fidelity_results['early_exit']['average_savings']:.1f}%")
    print(f"Variable Precision Gain: {fidelity_results['variable_precision']['average_efficiency_gain']:.2f}")
    
    print("\n--- Caching Efficiency ---")
    caching_results = validator.validate_caching_efficiency()
    
    print(f"Cache Hit Rate: {caching_results['cache_performance']['hit_rate']:.2f}")
    print(f"Prefetch Efficiency: {caching_results['prefetch_performance']['efficiency_score']:.2f}")
    
    print("\n--- Hardware Optimization ---")
    hardware_results = validator.validate_hardware_optimization_efficiency()
    
    print(f"DVFS Energy Savings: {hardware_results['dvfs_optimization']['energy_savings_percent']:.1f}%")
    print(f"Accelerator Efficiency: {hardware_results['accelerator_routing']['average_efficiency_improvement']:.2f}")