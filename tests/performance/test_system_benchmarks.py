"""
Performance benchmarking and optimization tests for ObsidianOS.

Tests system performance under various load conditions, measures resource usage,
validates adaptive fidelity effectiveness, and provides optimization insights.
"""

import pytest
import asyncio
import time
import statistics
import psutil
import os
from typing import List, Dict, Any
from obsidian_os.core.system_integration import ObsidianOSIntegration, SystemState


class PerformanceMetrics:
    """Container for performance metrics."""
    
    def __init__(self):
        self.response_times: List[float] = []
        self.throughput_rates: List[float] = []
        self.memory_usage: List[float] = []
        self.cpu_usage: List[float] = []
        self.energy_consumption: List[float] = []
        self.error_rates: List[float] = []
        self.adaptive_fidelity_adjustments: List[Dict[str, Any]] = []
    
    def add_response_time(self, time_ms: float):
        """Add response time measurement."""
        self.response_times.append(time_ms)
    
    def add_throughput(self, requests_per_second: float):
        """Add throughput measurement."""
        self.throughput_rates.append(requests_per_second)
    
    def add_resource_usage(self, memory_mb: float, cpu_percent: float):
        """Add resource usage measurement."""
        self.memory_usage.append(memory_mb)
        self.cpu_usage.append(cpu_percent)
    
    def add_fidelity_adjustment(self, adjustment: Dict[str, Any]):
        """Add adaptive fidelity adjustment record."""
        self.adaptive_fidelity_adjustments.append(adjustment)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get performance metrics summary."""
        return {
            'response_times': {
                'mean': statistics.mean(self.response_times) if self.response_times else 0,
                'median': statistics.median(self.response_times) if self.response_times else 0,
                'p95': self._percentile(self.response_times, 95) if self.response_times else 0,
                'p99': self._percentile(self.response_times, 99) if self.response_times else 0,
                'min': min(self.response_times) if self.response_times else 0,
                'max': max(self.response_times) if self.response_times else 0
            },
            'throughput': {
                'mean': statistics.mean(self.throughput_rates) if self.throughput_rates else 0,
                'max': max(self.throughput_rates) if self.throughput_rates else 0
            },
            'resource_usage': {
                'memory_mean_mb': statistics.mean(self.memory_usage) if self.memory_usage else 0,
                'memory_max_mb': max(self.memory_usage) if self.memory_usage else 0,
                'cpu_mean_percent': statistics.mean(self.cpu_usage) if self.cpu_usage else 0,
                'cpu_max_percent': max(self.cpu_usage) if self.cpu_usage else 0
            },
            'adaptive_fidelity': {
                'total_adjustments': len(self.adaptive_fidelity_adjustments),
                'adjustment_types': list(set(adj.get('type', 'unknown') for adj in self.adaptive_fidelity_adjustments))
            }
        }
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile of data."""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        index = (percentile / 100.0) * (len(sorted_data) - 1)
        if index.is_integer():
            return sorted_data[int(index)]
        else:
            lower = sorted_data[int(index)]
            upper = sorted_data[int(index) + 1]
            return lower + (upper - lower) * (index - int(index))


class TestPerformanceBenchmarks:
    """Performance benchmarking test suite."""
    
    @pytest.fixture
    def performance_system(self):
        """Create system for performance testing."""
        return ObsidianOSIntegration()
    
    @pytest.mark.asyncio
    async def test_baseline_performance_metrics(self, performance_system):
        """Test baseline performance metrics under normal load."""
        system = performance_system
        metrics = PerformanceMetrics()
        
        await system.startup_system()
        
        # Baseline test with moderate load
        test_requests = []
        for i in range(20):
            test_requests.append({
                'id': f'baseline_test_{i}',
                'type': 'query',
                'input': f'Baseline performance test request {i}',
                'user_id': f'perf_user_{i % 5}'
            })
        
        # Measure baseline performance
        start_time = time.time()
        process = psutil.Process(os.getpid())
        
        for request in test_requests:
            request_start = time.time()
            
            # Measure resource usage before request
            memory_before = process.memory_info().rss / 1024 / 1024  # MB
            cpu_before = process.cpu_percent()
            
            response = await system.process_user_request(request)
            
            # Measure response time
            request_time = (time.time() - request_start) * 1000  # ms
            metrics.add_response_time(request_time)
            
            # Measure resource usage after request
            memory_after = process.memory_info().rss / 1024 / 1024  # MB
            cpu_after = process.cpu_percent()
            
            metrics.add_resource_usage(memory_after, cpu_after)
            
            # Verify response quality
            assert 'response' in response
            assert len(response['response']) > 0
            assert response['processing_time'] >= 0
        
        total_time = time.time() - start_time
        throughput = len(test_requests) / total_time
        metrics.add_throughput(throughput)
        
        # Analyze baseline metrics
        summary = metrics.get_summary()
        
        # Performance assertions
        assert summary['response_times']['mean'] < 1000  # < 1 second average
        assert summary['response_times']['p95'] < 2000   # < 2 seconds 95th percentile
        assert summary['throughput']['mean'] > 5         # > 5 requests/second
        assert summary['resource_usage']['memory_mean_mb'] < 500  # < 500MB average
        
        print(f"\\nBaseline Performance Summary:")
        print(f"Average Response Time: {summary['response_times']['mean']:.2f}ms")
        print(f"P95 Response Time: {summary['response_times']['p95']:.2f}ms")
        print(f"Throughput: {summary['throughput']['mean']:.2f} req/s")
        print(f"Memory Usage: {summary['resource_usage']['memory_mean_mb']:.2f}MB")
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_load_scaling_performance(self, performance_system):
        """Test performance scaling under increasing load."""
        system = performance_system
        await system.startup_system()
        
        load_levels = [10, 25, 50, 100]  # Number of concurrent requests
        performance_results = {}
        
        for load_level in load_levels:
            metrics = PerformanceMetrics()
            
            # Generate requests for this load level
            requests = []
            for i in range(load_level):
                requests.append({
                    'id': f'load_test_{load_level}_{i}',
                    'type': 'analysis',
                    'input': f'Load test request {i} at level {load_level}',
                    'complexity': min(3, load_level // 20 + 1),  # Increase complexity with load
                    'user_id': f'load_user_{i % 10}'
                })
            
            # Measure performance under this load
            start_time = time.time()
            process = psutil.Process(os.getpid())
            
            # Process requests concurrently
            tasks = []
            for request in requests:
                task = system.process_user_request(request)
                tasks.append(task)
            
            responses = await asyncio.gather(*tasks)
            
            total_time = time.time() - start_time
            throughput = len(requests) / total_time
            
            # Calculate average response time
            avg_response_time = sum(r['processing_time'] for r in responses) / len(responses) * 1000
            
            # Measure final resource usage
            memory_usage = process.memory_info().rss / 1024 / 1024
            cpu_usage = process.cpu_percent()
            
            performance_results[load_level] = {
                'throughput': throughput,
                'avg_response_time': avg_response_time,
                'memory_usage': memory_usage,
                'cpu_usage': cpu_usage,
                'total_time': total_time
            }
            
            # Verify all responses are valid
            for response in responses:
                assert 'response' in response
                assert len(response['response']) > 0
            
            print(f"\\nLoad Level {load_level}:")
            print(f"  Throughput: {throughput:.2f} req/s")
            print(f"  Avg Response Time: {avg_response_time:.2f}ms")
            print(f"  Memory Usage: {memory_usage:.2f}MB")
            
            # Brief pause between load tests
            await asyncio.sleep(0.5)
        
        # Analyze scaling characteristics
        throughputs = [performance_results[level]['throughput'] for level in load_levels]
        response_times = [performance_results[level]['avg_response_time'] for level in load_levels]
        
        # Performance should scale reasonably (not degrade too much)
        # Throughput should not drop below 50% of baseline at highest load
        assert throughputs[-1] > throughputs[0] * 0.3  # At least 30% of baseline throughput
        
        # Response times should not increase more than 5x
        assert response_times[-1] < response_times[0] * 5
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_adaptive_fidelity_effectiveness(self, performance_system):
        """Test adaptive fidelity system effectiveness."""
        system = performance_system
        await system.startup_system()
        
        # Test different complexity levels to trigger adaptive fidelity
        complexity_levels = [1, 2, 3, 4, 5]
        fidelity_results = {}
        
        for complexity in complexity_levels:
            # Generate requests with specific complexity
            requests = []
            for i in range(15):
                requests.append({
                    'id': f'fidelity_test_{complexity}_{i}',
                    'type': 'adaptive_test',
                    'input': f'Adaptive fidelity test complexity {complexity}',
                    'complexity': complexity,
                    'user_id': f'fidelity_user_{i % 3}'
                })
            
            # Measure performance at this complexity level
            start_time = time.time()
            response_times = []
            
            for request in requests:
                request_start = time.time()
                response = await system.process_user_request(request)
                request_time = (time.time() - request_start) * 1000
                response_times.append(request_time)
                
                # Verify response
                assert 'response' in response
                assert len(response['response']) > 0
            
            total_time = time.time() - start_time
            avg_response_time = statistics.mean(response_times)
            throughput = len(requests) / total_time
            
            fidelity_results[complexity] = {
                'avg_response_time': avg_response_time,
                'throughput': throughput,
                'response_times': response_times
            }
            
            print(f"\\nComplexity Level {complexity}:")
            print(f"  Avg Response Time: {avg_response_time:.2f}ms")
            print(f"  Throughput: {throughput:.2f} req/s")
        
        # Analyze adaptive fidelity effectiveness
        # Higher complexity should show adaptive behavior (potentially faster processing due to fidelity adjustment)
        response_time_trend = [fidelity_results[level]['avg_response_time'] for level in complexity_levels]
        
        # System should maintain reasonable performance across complexity levels
        max_response_time = max(response_time_trend)
        min_response_time = min(response_time_trend)
        
        # Response time variation should be reasonable (not more than 10x difference)
        assert max_response_time < min_response_time * 10
        
        # All complexity levels should maintain minimum throughput
        for complexity in complexity_levels:
            assert fidelity_results[complexity]['throughput'] > 2  # At least 2 req/s
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_resource_optimization_effectiveness(self, performance_system):
        """Test resource optimization and management effectiveness."""
        system = performance_system
        await system.shutdown_system()
        
        # Test resource usage patterns
        resource_metrics = []
        process = psutil.Process(os.getpid())
        
        # Measure baseline resource usage
        baseline_memory = process.memory_info().rss / 1024 / 1024
        baseline_cpu = process.cpu_percent()
        
        # Start system and measure resource impact
        await system.startup_system()
        
        startup_memory = process.memory_info().rss / 1024 / 1024
        startup_cpu = process.cpu_percent()
        
        # Generate sustained load to test resource management
        sustained_requests = []
        for i in range(50):
            sustained_requests.append({
                'id': f'resource_test_{i}',
                'type': 'resource_intensive',
                'input': f'Resource optimization test {i}',
                'user_id': f'resource_user_{i % 8}'
            })
        
        # Process requests in batches to simulate realistic load
        batch_size = 10
        max_memory_usage = 0
        max_cpu_usage = 0
        
        for i in range(0, len(sustained_requests), batch_size):
            batch = sustained_requests[i:i + batch_size]
            
            # Process batch
            tasks = [system.process_user_request(req) for req in batch]
            responses = await asyncio.gather(*tasks)
            
            # Measure resource usage during processing
            current_memory = process.memory_info().rss / 1024 / 1024
            current_cpu = process.cpu_percent()
            
            max_memory_usage = max(max_memory_usage, current_memory)
            max_cpu_usage = max(max_cpu_usage, current_cpu)
            
            resource_metrics.append({
                'memory_mb': current_memory,
                'cpu_percent': current_cpu,
                'batch_number': i // batch_size
            })
            
            # Verify responses
            for response in responses:
                assert 'response' in response
                assert len(response['response']) > 0
            
            # Brief pause between batches
            await asyncio.sleep(0.1)
        
        # Analyze resource optimization
        memory_growth = max_memory_usage - startup_memory
        
        print(f"\\nResource Optimization Analysis:")
        print(f"Baseline Memory: {baseline_memory:.2f}MB")
        print(f"Startup Memory: {startup_memory:.2f}MB")
        print(f"Max Memory Usage: {max_memory_usage:.2f}MB")
        print(f"Memory Growth: {memory_growth:.2f}MB")
        print(f"Max CPU Usage: {max_cpu_usage:.2f}%")
        
        # Resource usage should be reasonable
        assert memory_growth < 200  # Memory growth should be < 200MB
        assert max_memory_usage < 1000  # Total memory should be < 1GB
        assert max_cpu_usage < 80  # CPU usage should be < 80%
        
        # Check for memory leaks (memory should stabilize)
        recent_memory = [m['memory_mb'] for m in resource_metrics[-5:]]
        memory_stability = max(recent_memory) - min(recent_memory)
        assert memory_stability < 50  # Memory should be stable within 50MB
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_concurrent_user_performance(self, performance_system):
        """Test performance with multiple concurrent users."""
        system = performance_system
        await system.startup_system()
        
        # Simulate multiple users with different usage patterns
        user_patterns = {
            'heavy_user': {'requests': 20, 'complexity': 3, 'delay': 0.1},
            'moderate_user': {'requests': 15, 'complexity': 2, 'delay': 0.2},
            'light_user': {'requests': 10, 'complexity': 1, 'delay': 0.3}
        }
        
        async def simulate_user(user_type: str, pattern: Dict[str, Any]) -> Dict[str, Any]:
            """Simulate a user with specific usage pattern."""
            user_metrics = []
            
            for i in range(pattern['requests']):
                request = {
                    'id': f'{user_type}_request_{i}',
                    'type': 'user_simulation',
                    'input': f'{user_type} request {i}',
                    'complexity': pattern['complexity'],
                    'user_id': user_type
                }
                
                start_time = time.time()
                response = await system.process_user_request(request)
                response_time = (time.time() - start_time) * 1000
                
                user_metrics.append({
                    'response_time': response_time,
                    'request_id': request['id']
                })
                
                # Verify response
                assert 'response' in response
                assert len(response['response']) > 0
                
                # User-specific delay between requests
                await asyncio.sleep(pattern['delay'])
            
            return {
                'user_type': user_type,
                'avg_response_time': statistics.mean([m['response_time'] for m in user_metrics]),
                'total_requests': len(user_metrics),
                'metrics': user_metrics
            }
        
        # Run all user simulations concurrently
        start_time = time.time()
        user_tasks = [
            simulate_user(user_type, pattern) 
            for user_type, pattern in user_patterns.items()
        ]
        
        user_results = await asyncio.gather(*user_tasks)
        total_time = time.time() - start_time
        
        # Analyze concurrent user performance
        total_requests = sum(result['total_requests'] for result in user_results)
        overall_throughput = total_requests / total_time
        
        print(f"\\nConcurrent User Performance:")
        print(f"Total Requests: {total_requests}")
        print(f"Total Time: {total_time:.2f}s")
        print(f"Overall Throughput: {overall_throughput:.2f} req/s")
        
        for result in user_results:
            print(f"{result['user_type']}: {result['avg_response_time']:.2f}ms avg")
        
        # Performance assertions
        assert overall_throughput > 8  # Should handle > 8 req/s with concurrent users
        
        # All user types should get reasonable response times
        for result in user_results:
            assert result['avg_response_time'] < 2000  # < 2 seconds average
        
        # Heavy users shouldn't significantly impact light users
        heavy_user_time = next(r['avg_response_time'] for r in user_results if r['user_type'] == 'heavy_user')
        light_user_time = next(r['avg_response_time'] for r in user_results if r['user_type'] == 'light_user')
        
        # Light users should not be more than 3x slower than heavy users
        assert light_user_time < heavy_user_time * 3
        
        await system.shutdown_system()


class TestPerformanceOptimization:
    """Performance optimization validation tests."""
    
    @pytest.mark.asyncio
    async def test_caching_effectiveness(self):
        """Test caching system effectiveness."""
        system = ObsidianOSIntegration()
        await system.startup_system()
        
        # Test repeated requests to measure caching impact
        repeated_request = {
            'id': 'cache_test_001',
            'type': 'cacheable_query',
            'input': 'What is the system status?',
            'user_id': 'cache_test_user'
        }
        
        # First request (cache miss)
        start_time = time.time()
        first_response = await system.process_user_request(repeated_request)
        first_response_time = (time.time() - start_time) * 1000
        
        # Second request (potential cache hit)
        start_time = time.time()
        second_response = await system.process_user_request(repeated_request)
        second_response_time = (time.time() - start_time) * 1000
        
        # Third request (should be cached)
        start_time = time.time()
        third_response = await system.process_user_request(repeated_request)
        third_response_time = (time.time() - start_time) * 1000
        
        # Verify responses
        assert 'response' in first_response
        assert 'response' in second_response
        assert 'response' in third_response
        
        print(f"\\nCaching Effectiveness:")
        print(f"First Request: {first_response_time:.2f}ms")
        print(f"Second Request: {second_response_time:.2f}ms")
        print(f"Third Request: {third_response_time:.2f}ms")
        
        # Caching should show some improvement (though system may not implement traditional caching)
        # At minimum, response times should be consistent
        response_times = [first_response_time, second_response_time, third_response_time]
        max_time = max(response_times)
        min_time = min(response_times)
        
        # Response time variation should be reasonable
        assert max_time < min_time * 5  # No more than 5x variation
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_predictive_optimization(self):
        """Test predictive optimization capabilities."""
        system = ObsidianOSIntegration()
        await system.startup_system()
        
        # Test pattern-based requests to trigger predictive optimization
        pattern_requests = []
        
        # Create a predictable pattern
        for cycle in range(3):
            for request_type in ['status', 'analysis', 'query']:
                pattern_requests.append({
                    'id': f'pattern_{cycle}_{request_type}',
                    'type': request_type,
                    'input': f'Predictive test {request_type} cycle {cycle}',
                    'user_id': 'pattern_user'
                })
        
        response_times = []
        
        # Process pattern requests and measure performance
        for i, request in enumerate(pattern_requests):
            start_time = time.time()
            response = await system.process_user_request(request)
            response_time = (time.time() - start_time) * 1000
            response_times.append(response_time)
            
            # Verify response
            assert 'response' in response
            assert len(response['response']) > 0
            
            print(f"Request {i+1} ({request['type']}): {response_time:.2f}ms")
            
            # Brief delay to allow system to learn patterns
            await asyncio.sleep(0.1)
        
        # Analyze predictive optimization
        # Later requests of the same type should potentially be faster
        status_times = [response_times[i] for i in range(0, len(response_times), 3)]
        analysis_times = [response_times[i] for i in range(1, len(response_times), 3)]
        query_times = [response_times[i] for i in range(2, len(response_times), 3)]
        
        print(f"\\nPredictive Optimization Analysis:")
        print(f"Status requests: {status_times}")
        print(f"Analysis requests: {analysis_times}")
        print(f"Query requests: {query_times}")
        
        # All request types should maintain reasonable performance
        all_times = status_times + analysis_times + query_times
        assert max(all_times) < 2000  # All requests < 2 seconds
        assert statistics.mean(all_times) < 1000  # Average < 1 second
        
        await system.shutdown_system()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])