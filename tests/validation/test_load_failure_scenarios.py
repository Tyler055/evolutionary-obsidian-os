"""
Load and failure scenario testing for system validation.

This module tests system behavior under various load conditions and failure scenarios
to validate robustness and resilience requirements.
"""

import asyncio
import time
import threading
import pytest
import numpy as np
from typing import Dict, List, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from unittest.mock import Mock, patch

from obsidian_os.core.config import SystemConfig
from obsidian_os.core.super_ai_alpha import SuperAIAlpha
from obsidian_os.core.super_ai_omega import SuperAIOmega
from obsidian_os.core.bridger import BridgerCluster
from obsidian_os.core.adaptive_fidelity import AdaptiveFidelitySystem
from obsidian_os.interfaces.persona import Persona
from obsidian_os.interfaces.relay_network import RelayNetwork
from obsidian_os.components.sentinel import SentinelComponent
from obsidian_os.components.warden import WardenComponent
from obsidian_os.utils.system_monitor import SystemMonitor
from obsidian_os.utils.caching import MultiTierCacheSystem


class LoadTestingFramework:
    """Framework for conducting load testing scenarios."""
    
    def __init__(self):
        self.config = SystemConfig()
        self.setup_system()
        
    def setup_system(self):
        """Set up system components for testing."""
        self.alpha = SuperAIAlpha(self.config)
        self.omega = SuperAIOmega(self.config)
        self.bridger = BridgerCluster(self.config)
        self.persona = Persona(self.config)
        self.relay_network = RelayNetwork(self.config)
        self.sentinel = SentinelComponent(self.config)
        self.warden = WardenComponent(self.config)
        self.monitor = SystemMonitor(self.config)
        self.cache = MultiTierCacheSystem(self.config)
        self.adaptive_fidelity = AdaptiveFidelitySystem(self.config)
        
    def generate_load_pattern(self, pattern_type: str, duration: int, intensity: float) -> List[Dict]:
        """Generate different load patterns for testing."""
        requests = []
        
        if pattern_type == "constant":
            # Constant load
            request_interval = 1.0 / intensity  # requests per second
            for i in range(int(duration * intensity)):
                requests.append({
                    "id": i,
                    "timestamp": i * request_interval,
                    "query": f"constant_load_query_{i}",
                    "complexity": 0.5
                })
                
        elif pattern_type == "spike":
            # Spike load pattern
            base_intensity = intensity * 0.2
            spike_intensity = intensity * 2.0
            spike_duration = duration * 0.1
            
            # Base load
            for i in range(int(duration * base_intensity)):
                requests.append({
                    "id": i,
                    "timestamp": i / base_intensity,
                    "query": f"base_load_query_{i}",
                    "complexity": 0.3
                })
                
            # Spike load
            spike_start = duration * 0.5
            for i in range(int(spike_duration * spike_intensity)):
                requests.append({
                    "id": f"spike_{i}",
                    "timestamp": spike_start + (i / spike_intensity),
                    "query": f"spike_load_query_{i}",
                    "complexity": 0.8
                })
                
        elif pattern_type == "gradual":
            # Gradually increasing load
            for i in range(int(duration * intensity)):
                current_intensity = (i / (duration * intensity)) * intensity
                requests.append({
                    "id": i,
                    "timestamp": i / current_intensity if current_intensity > 0 else i,
                    "query": f"gradual_load_query_{i}",
                    "complexity": 0.4 + (current_intensity / intensity) * 0.4
                })
                
        return sorted(requests, key=lambda x: x["timestamp"])
        
    def execute_load_test(self, requests: List[Dict]) -> Dict[str, Any]:
        """Execute load test with given requests."""
        results = {
            "start_time": time.time(),
            "request_count": len(requests),
            "response_times": [],
            "errors": [],
            "resource_usage": [],
            "cache_performance": []
        }
        
        def process_request(request):
            """Process a single request and measure performance."""
            start_time = time.time()
            try:
                # Process through persona interface
                response = self.persona.process_request(request)
                end_time = time.time()
                
                return {
                    "request_id": request["id"],
                    "response_time": end_time - start_time,
                    "success": True,
                    "response": response
                }
            except Exception as e:
                end_time = time.time()
                return {
                    "request_id": request["id"],
                    "response_time": end_time - start_time,
                    "success": False,
                    "error": str(e)
                }
                
        # Execute requests with thread pool
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = []
            
            for request in requests:
                # Wait until request timestamp
                current_time = time.time() - results["start_time"]
                if request["timestamp"] > current_time:
                    time.sleep(request["timestamp"] - current_time)
                    
                # Submit request
                future = executor.submit(process_request, request)
                futures.append(future)
                
                # Collect resource usage
                resource_usage = self.monitor.get_current_resource_usage()
                results["resource_usage"].append({
                    "timestamp": time.time() - results["start_time"],
                    "cpu_usage": resource_usage.get("cpu_percent", 0),
                    "memory_usage": resource_usage.get("memory_percent", 0),
                    "active_threads": resource_usage.get("thread_count", 0)
                })
                
                # Collect cache performance
                cache_stats = self.cache.get_current_statistics()
                results["cache_performance"].append({
                    "timestamp": time.time() - results["start_time"],
                    "hit_rate": cache_stats.get("hit_rate", 0),
                    "cache_size": cache_stats.get("total_size", 0)
                })
                
            # Collect results
            for future in as_completed(futures):
                result = future.result()
                results["response_times"].append(result["response_time"])
                
                if not result["success"]:
                    results["errors"].append(result["error"])
                    
        results["end_time"] = time.time()
        results["total_duration"] = results["end_time"] - results["start_time"]
        
        return results
        
    def analyze_performance(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze performance results from load test."""
        response_times = results["response_times"]
        
        analysis = {
            "throughput": len(response_times) / results["total_duration"],
            "avg_response_time": np.mean(response_times),
            "p50_response_time": np.percentile(response_times, 50),
            "p95_response_time": np.percentile(response_times, 95),
            "p99_response_time": np.percentile(response_times, 99),
            "error_rate": len(results["errors"]) / results["request_count"],
            "max_cpu_usage": max(r["cpu_usage"] for r in results["resource_usage"]),
            "max_memory_usage": max(r["memory_usage"] for r in results["resource_usage"]),
            "avg_cache_hit_rate": np.mean([r["hit_rate"] for r in results["cache_performance"]])
        }
        
        return analysis


class FailureTestingFramework:
    """Framework for conducting failure scenario testing."""
    
    def __init__(self):
        self.config = SystemConfig()
        self.setup_system()
        
    def setup_system(self):
        """Set up system components for testing."""
        self.alpha = SuperAIAlpha(self.config)
        self.omega = SuperAIOmega(self.config)
        self.bridger = BridgerCluster(self.config)
        self.persona = Persona(self.config)
        self.sentinel = SentinelComponent(self.config)
        self.warden = WardenComponent(self.config)
        self.monitor = SystemMonitor(self.config)
        
    def inject_component_failure(self, component_name: str, failure_type: str) -> Dict[str, Any]:
        """Inject failure into specified component."""
        component = getattr(self, component_name.lower())
        
        failure_result = {
            "component": component_name,
            "failure_type": failure_type,
            "injection_time": time.time(),
            "pre_failure_health": component.get_health_status()
        }
        
        if failure_type == "crash":
            component.simulate_crash()
        elif failure_type == "hang":
            component.simulate_hang()
        elif failure_type == "corruption":
            component.simulate_corruption()
        elif failure_type == "network_partition":
            component.simulate_network_partition()
        elif failure_type == "resource_exhaustion":
            component.simulate_resource_exhaustion()
            
        failure_result["post_failure_health"] = component.get_health_status()
        return failure_result
        
    def measure_recovery_time(self, component_name: str) -> Dict[str, Any]:
        """Measure time for component to recover from failure."""
        component = getattr(self, component_name.lower())
        
        recovery_start = time.time()
        recovery_initiated = False
        recovery_completed = False
        
        # Monitor recovery process
        while time.time() - recovery_start < 60:  # 60 second timeout
            health_status = component.get_health_status()
            
            if not recovery_initiated and health_status.get("recovery_active", False):
                recovery_initiated = True
                recovery_initiation_time = time.time() - recovery_start
                
            if health_status.get("status") == "healthy":
                recovery_completed = True
                recovery_completion_time = time.time() - recovery_start
                break
                
            time.sleep(0.1)
            
        return {
            "recovery_initiated": recovery_initiated,
            "recovery_completed": recovery_completed,
            "initiation_time": recovery_initiation_time if recovery_initiated else None,
            "completion_time": recovery_completion_time if recovery_completed else None,
            "total_recovery_time": recovery_completion_time if recovery_completed else 60
        }
        
    def test_cascade_failure_prevention(self) -> Dict[str, Any]:
        """Test system's ability to prevent cascade failures."""
        # Inject failure in sentinel
        sentinel_failure = self.inject_component_failure("sentinel", "crash")
        
        # Monitor other components for cascade effects
        cascade_results = {}
        components_to_monitor = ["alpha", "omega", "bridger", "persona", "warden"]
        
        for component_name in components_to_monitor:
            component = getattr(self, component_name.lower())
            initial_health = component.get_health_status()
            
            # Wait and check if component is affected
            time.sleep(2)
            current_health = component.get_health_status()
            
            cascade_results[component_name] = {
                "initial_health": initial_health,
                "current_health": current_health,
                "affected": current_health.get("status") != "healthy"
            }
            
        return {
            "primary_failure": sentinel_failure,
            "cascade_effects": cascade_results,
            "cascade_prevented": not any(r["affected"] for r in cascade_results.values())
        }


@pytest.fixture
def load_tester():
    """Fixture for load testing framework."""
    return LoadTestingFramework()


@pytest.fixture
def failure_tester():
    """Fixture for failure testing framework."""
    return FailureTestingFramework()


class TestLoadScenarios:
    """Test various load scenarios."""
    
    def test_constant_load_performance(self, load_tester):
        """Test system performance under constant load."""
        # Generate constant load: 10 requests/second for 30 seconds
        requests = load_tester.generate_load_pattern("constant", 30, 10)
        
        # Execute load test
        results = load_tester.execute_load_test(requests)
        analysis = load_tester.analyze_performance(results)
        
        # Validate performance requirements
        assert analysis["throughput"] >= 8.0, f"Throughput {analysis['throughput']:.1f} req/s below 8 req/s threshold"
        assert analysis["p95_response_time"] <= 2.0, f"P95 response time {analysis['p95_response_time']:.2f}s exceeds 2s threshold"
        assert analysis["error_rate"] <= 0.01, f"Error rate {analysis['error_rate']:.3f} exceeds 1% threshold"
        
    def test_spike_load_handling(self, load_tester):
        """Test system handling of traffic spikes."""
        # Generate spike load pattern
        requests = load_tester.generate_load_pattern("spike", 60, 20)
        
        # Execute load test
        results = load_tester.execute_load_test(requests)
        analysis = load_tester.analyze_performance(results)
        
        # System should handle spikes gracefully
        assert analysis["p99_response_time"] <= 5.0, f"P99 response time {analysis['p99_response_time']:.2f}s exceeds 5s threshold during spike"
        assert analysis["error_rate"] <= 0.05, f"Error rate {analysis['error_rate']:.3f} exceeds 5% threshold during spike"
        assert analysis["max_cpu_usage"] <= 90.0, f"CPU usage {analysis['max_cpu_usage']:.1f}% exceeds 90% threshold"
        
    def test_gradual_load_increase(self, load_tester):
        """Test system adaptation to gradually increasing load."""
        # Generate gradual load increase
        requests = load_tester.generate_load_pattern("gradual", 120, 15)
        
        # Execute load test
        results = load_tester.execute_load_test(requests)
        analysis = load_tester.analyze_performance(results)
        
        # System should adapt and maintain performance
        assert analysis["avg_response_time"] <= 1.5, f"Average response time {analysis['avg_response_time']:.2f}s exceeds 1.5s threshold"
        assert analysis["avg_cache_hit_rate"] >= 0.3, f"Cache hit rate {analysis['avg_cache_hit_rate']:.2f} below 30% threshold"
        
    def test_memory_pressure_under_load(self, load_tester):
        """Test system behavior under memory pressure during load."""
        # Simulate memory pressure
        load_tester.monitor.simulate_memory_pressure(0.85)
        
        # Generate moderate load
        requests = load_tester.generate_load_pattern("constant", 60, 8)
        
        # Execute load test
        results = load_tester.execute_load_test(requests)
        analysis = load_tester.analyze_performance(results)
        
        # System should maintain functionality under memory pressure
        assert analysis["error_rate"] <= 0.02, f"Error rate {analysis['error_rate']:.3f} exceeds 2% threshold under memory pressure"
        assert analysis["throughput"] >= 6.0, f"Throughput {analysis['throughput']:.1f} req/s below 6 req/s threshold under memory pressure"


class TestFailureScenarios:
    """Test various failure scenarios."""
    
    def test_single_component_failure_recovery(self, failure_tester):
        """Test recovery from single component failure."""
        # Test each critical component
        components = ["sentinel", "alpha", "omega", "bridger"]
        
        for component_name in components:
            # Inject crash failure
            failure_result = failure_tester.inject_component_failure(component_name, "crash")
            
            # Measure recovery
            recovery_result = failure_tester.measure_recovery_time(component_name)
            
            # Validate recovery requirements
            assert recovery_result["recovery_initiated"], f"{component_name} recovery not initiated"
            assert recovery_result["recovery_completed"], f"{component_name} recovery not completed"
            assert recovery_result["completion_time"] <= 30, f"{component_name} recovery took {recovery_result['completion_time']:.1f}s, exceeds 30s threshold"
            
    def test_byzantine_failure_handling(self, failure_tester):
        """Test handling of Byzantine failures in consensus."""
        # Inject Byzantine failure in bridger
        failure_result = failure_tester.inject_component_failure("bridger", "corruption")
        
        # System should detect and isolate Byzantine component
        byzantine_detected = failure_tester.monitor.detect_byzantine_behavior("bridger")
        assert byzantine_detected, "Byzantine behavior not detected"
        
        # Consensus should continue with remaining nodes
        consensus_active = failure_tester.bridger.is_consensus_active()
        assert consensus_active, "Consensus not maintained after Byzantine failure"
        
    def test_network_partition_resilience(self, failure_tester):
        """Test system resilience to network partitions."""
        # Simulate network partition
        failure_result = failure_tester.inject_component_failure("bridger", "network_partition")
        
        # System should detect partition
        partition_detected = failure_tester.monitor.detect_network_partition()
        assert partition_detected, "Network partition not detected"
        
        # System should maintain local operations
        local_operations_active = failure_tester.alpha.are_local_operations_active()
        assert local_operations_active, "Local operations not maintained during partition"
        
    def test_cascade_failure_prevention(self, failure_tester):
        """Test prevention of cascade failures."""
        cascade_result = failure_tester.test_cascade_failure_prevention()
        
        # Cascade should be prevented
        assert cascade_result["cascade_prevented"], "Cascade failure not prevented"
        
        # Critical components should remain healthy
        critical_components = ["alpha", "omega", "bridger"]
        for component in critical_components:
            component_health = cascade_result["cascade_effects"][component]["current_health"]
            assert component_health.get("status") == "healthy", f"{component} affected by cascade failure"
            
    def test_resource_exhaustion_handling(self, failure_tester):
        """Test handling of resource exhaustion scenarios."""
        # Inject resource exhaustion
        failure_result = failure_tester.inject_component_failure("alpha", "resource_exhaustion")
        
        # System should detect resource exhaustion
        exhaustion_detected = failure_tester.monitor.detect_resource_exhaustion("alpha")
        assert exhaustion_detected, "Resource exhaustion not detected"
        
        # System should activate resource optimization
        optimization_active = failure_tester.alpha.is_resource_optimization_active()
        assert optimization_active, "Resource optimization not activated"
        
        # System should maintain basic functionality
        basic_functionality = failure_tester.alpha.test_basic_functionality()
        assert basic_functionality, "Basic functionality not maintained during resource exhaustion"


class TestSystemResilience:
    """Test overall system resilience and robustness."""
    
    def test_concurrent_load_and_failures(self, load_tester, failure_tester):
        """Test system behavior under concurrent load and failures."""
        # Start load test in background
        requests = load_tester.generate_load_pattern("constant", 120, 5)
        
        def run_load_test():
            return load_tester.execute_load_test(requests)
            
        # Start load test
        load_thread = threading.Thread(target=run_load_test)
        load_thread.start()
        
        # Wait for load to stabilize
        time.sleep(10)
        
        # Inject failures during load
        failure_results = []
        components = ["sentinel", "alpha"]
        
        for component in components:
            failure_result = failure_tester.inject_component_failure(component, "crash")
            failure_results.append(failure_result)
            time.sleep(20)  # Wait between failures
            
        # Wait for load test to complete
        load_thread.join()
        
        # Validate that system maintained functionality
        for component in components:
            recovery_result = failure_tester.measure_recovery_time(component)
            assert recovery_result["recovery_completed"], f"{component} did not recover during concurrent load"
            
    def test_stress_test_limits(self, load_tester):
        """Test system limits under extreme stress."""
        # Generate extreme load
        requests = load_tester.generate_load_pattern("spike", 60, 50)
        
        # Execute stress test
        results = load_tester.execute_load_test(requests)
        analysis = load_tester.analyze_performance(results)
        
        # System should degrade gracefully, not crash
        assert analysis["error_rate"] <= 0.20, f"Error rate {analysis['error_rate']:.3f} exceeds 20% threshold under extreme stress"
        
        # System should recover after stress
        time.sleep(30)
        recovery_health = load_tester.monitor.get_system_health()
        assert recovery_health.get("status") == "healthy", "System did not recover after stress test"
        
    def test_long_running_stability(self, load_tester):
        """Test system stability over extended periods."""
        # Run moderate load for extended period
        requests = load_tester.generate_load_pattern("constant", 300, 3)  # 5 minutes
        
        # Execute extended test
        results = load_tester.execute_load_test(requests)
        analysis = load_tester.analyze_performance(results)
        
        # Performance should remain stable
        assert analysis["error_rate"] <= 0.005, f"Error rate {analysis['error_rate']:.4f} exceeds 0.5% threshold in long run"
        
        # Memory usage should not grow unbounded
        memory_usage_trend = [r["memory_usage"] for r in results["resource_usage"]]
        memory_growth = memory_usage_trend[-1] - memory_usage_trend[0]
        assert memory_growth <= 10.0, f"Memory usage grew by {memory_growth:.1f}% over extended period"


if __name__ == "__main__":
    # Run load and failure scenario tests
    print("=== Load and Failure Scenario Testing ===")
    
    # Load testing
    load_tester = LoadTestingFramework()
    
    print("\n--- Constant Load Test ---")
    requests = load_tester.generate_load_pattern("constant", 30, 10)
    results = load_tester.execute_load_test(requests)
    analysis = load_tester.analyze_performance(results)
    
    print(f"Throughput: {analysis['throughput']:.1f} req/s")
    print(f"P95 Response Time: {analysis['p95_response_time']:.2f}s")
    print(f"Error Rate: {analysis['error_rate']:.3f}")
    
    # Failure testing
    failure_tester = FailureTestingFramework()
    
    print("\n--- Component Failure Test ---")
    failure_result = failure_tester.inject_component_failure("sentinel", "crash")
    recovery_result = failure_tester.measure_recovery_time("sentinel")
    
    print(f"Recovery Initiated: {recovery_result['recovery_initiated']}")
    print(f"Recovery Completed: {recovery_result['recovery_completed']}")
    print(f"Recovery Time: {recovery_result['completion_time']:.1f}s")
    
    print("\n--- Cascade Failure Prevention Test ---")
    cascade_result = failure_tester.test_cascade_failure_prevention()
    print(f"Cascade Prevented: {cascade_result['cascade_prevented']}")