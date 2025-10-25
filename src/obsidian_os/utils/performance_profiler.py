"""
Performance Profiling and Bottleneck Identification Tools for ObsidianOS.

Implements comprehensive performance profiling, bottleneck detection,
call graph analysis, and optimization recommendations.
"""

import cProfile
import pstats
import time
import threading
import asyncio
import sys
import traceback
import functools
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Callable, Set, Union
from collections import defaultdict, deque
import numpy as np

from obsidian_os.utils.logging import get_component_logger


class ProfilerType(Enum):
    """Types of profilers available."""
    CPROFILE = "cprofile"
    LINE_PROFILER = "line_profiler"
    MEMORY_PROFILER = "memory_profiler"
    ASYNC_PROFILER = "async_profiler"
    CUSTOM_PROFILER = "custom_profiler"


class BottleneckType(Enum):
    """Types of performance bottlenecks."""
    CPU_BOUND = "cpu_bound"
    IO_BOUND = "io_bound"
    MEMORY_BOUND = "memory_bound"
    LOCK_CONTENTION = "lock_contention"
    ASYNC_OVERHEAD = "async_overhead"
    FUNCTION_CALL_OVERHEAD = "function_call_overhead"


@dataclass
class ProfileResult:
    """Result of a profiling session."""
    profiler_type: ProfilerType
    component_id: str
    start_time: float
    end_time: float
    total_time: float
    
    # Function statistics
    function_stats: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    # Call graph information
    call_graph: Dict[str, List[str]] = field(default_factory=dict)
    
    # Bottleneck analysis
    bottlenecks: List[Dict[str, Any]] = field(default_factory=list)
    
    # Memory usage during profiling
    memory_usage: List[Tuple[float, int]] = field(default_factory=list)
    
    @property
    def duration_seconds(self) -> float:
        """Get profiling duration in seconds."""
        return self.end_time - self.start_time


@dataclass
class FunctionProfile:
    """Profile information for a specific function."""
    function_name: str
    module_name: str
    filename: str
    line_number: int
    
    # Timing statistics
    total_time: float = 0.0
    cumulative_time: float = 0.0
    call_count: int = 0
    
    # Per-call statistics
    avg_time_per_call: float = 0.0
    min_time: float = float('inf')
    max_time: float = 0.0
    
    # Memory statistics
    memory_usage: int = 0
    memory_allocations: int = 0
    
    # Call relationships
    callers: Set[str] = field(default_factory=set)
    callees: Set[str] = field(default_factory=set)
    
    def update_timing(self, execution_time: float) -> None:
        """Update timing statistics with new execution."""
        self.call_count += 1
        self.total_time += execution_time
        self.min_time = min(self.min_time, execution_time)
        self.max_time = max(self.max_time, execution_time)
        self.avg_time_per_call = self.total_time / self.call_count
    
    @property
    def time_per_call_ms(self) -> float:
        """Get average time per call in milliseconds."""
        return self.avg_time_per_call * 1000
    
    @property
    def is_bottleneck(self) -> bool:
        """Determine if this function is a performance bottleneck."""
        return (
            self.total_time > 0.1 and  # Takes significant time
            (self.call_count > 1000 or self.avg_time_per_call > 0.01)  # Called frequently or slow
        )


class AsyncProfiler:
    """
    Async-aware profiler for coroutines and async operations.
    
    Tracks async function execution, await times, and async overhead.
    """
    
    def __init__(self):
        self.logger = get_component_logger("async_profiler")
        
        # Async function tracking
        self.async_functions: Dict[str, FunctionProfile] = {}
        self.active_coroutines: Dict[int, Tuple[str, float]] = {}
        
        # Await time tracking
        self.await_times: Dict[str, List[float]] = defaultdict(list)
        
        # Event loop monitoring
        self.loop_metrics = {
            'task_count': 0,
            'pending_tasks': 0,
            'blocked_time': 0.0,
            'context_switches': 0
        }
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def profile_async_function(self, func: Callable) -> Callable:
        """Decorator to profile async functions."""
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            function_name = f"{func.__module__}.{func.__qualname__}"
            start_time = time.time()
            
            # Track coroutine start
            coro_id = id(asyncio.current_task())
            with self.lock:
                self.active_coroutines[coro_id] = (function_name, start_time)
            
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                end_time = time.time()
                execution_time = end_time - start_time
                
                # Update function profile
                self._update_async_function_profile(function_name, execution_time, func)
                
                # Remove from active coroutines
                with self.lock:
                    if coro_id in self.active_coroutines:
                        del self.active_coroutines[coro_id]
        
        return wrapper
    
    def _update_async_function_profile(self, function_name: str, execution_time: float, func: Callable) -> None:
        """Update profile for async function."""
        with self.lock:
            if function_name not in self.async_functions:
                self.async_functions[function_name] = FunctionProfile(
                    function_name=func.__name__,
                    module_name=func.__module__,
                    filename=func.__code__.co_filename,
                    line_number=func.__code__.co_firstlineno
                )
            
            profile = self.async_functions[function_name]
            profile.update_timing(execution_time)
    
    def track_await_time(self, awaitable_name: str, await_time: float) -> None:
        """Track time spent waiting on awaitables."""
        with self.lock:
            self.await_times[awaitable_name].append(await_time)
            
            # Keep only recent measurements
            if len(self.await_times[awaitable_name]) > 1000:
                self.await_times[awaitable_name] = self.await_times[awaitable_name][-500:]
    
    def get_async_profile_report(self) -> Dict[str, Any]:
        """Get comprehensive async profiling report."""
        with self.lock:
            # Analyze async functions
            function_reports = {}
            for func_name, profile in self.async_functions.items():
                function_reports[func_name] = {
                    'total_time_seconds': profile.total_time,
                    'call_count': profile.call_count,
                    'avg_time_per_call_ms': profile.time_per_call_ms,
                    'min_time_ms': profile.min_time * 1000,
                    'max_time_ms': profile.max_time * 1000,
                    'is_bottleneck': profile.is_bottleneck
                }
            
            # Analyze await times
            await_analysis = {}
            for awaitable_name, times in self.await_times.items():
                if times:
                    await_analysis[awaitable_name] = {
                        'count': len(times),
                        'total_time_seconds': sum(times),
                        'avg_time_ms': (sum(times) / len(times)) * 1000,
                        'min_time_ms': min(times) * 1000,
                        'max_time_ms': max(times) * 1000
                    }
            
            return {
                'async_functions': function_reports,
                'await_analysis': await_analysis,
                'active_coroutines': len(self.active_coroutines),
                'loop_metrics': dict(self.loop_metrics)
            }


class BottleneckDetector:
    """
    Intelligent bottleneck detection and analysis system.
    
    Analyzes profiling data to identify performance bottlenecks
    and provides optimization recommendations.
    """
    
    def __init__(self):
        self.logger = get_component_logger("bottleneck_detector")
        
        # Detection thresholds
        self.thresholds = {
            'cpu_bound_threshold': 0.8,  # >80% CPU time
            'io_bound_threshold': 0.5,   # >50% IO wait time
            'memory_bound_threshold': 0.9,  # >90% memory usage
            'lock_contention_threshold': 0.3,  # >30% time waiting for locks
            'function_call_overhead_threshold': 0.1  # >10% time in function calls
        }
        
        # Bottleneck patterns
        self.bottleneck_patterns = {
            BottleneckType.CPU_BOUND: self._detect_cpu_bound,
            BottleneckType.IO_BOUND: self._detect_io_bound,
            BottleneckType.MEMORY_BOUND: self._detect_memory_bound,
            BottleneckType.LOCK_CONTENTION: self._detect_lock_contention,
            BottleneckType.ASYNC_OVERHEAD: self._detect_async_overhead,
            BottleneckType.FUNCTION_CALL_OVERHEAD: self._detect_function_call_overhead
        }
    
    def analyze_profile(self, profile_result: ProfileResult) -> List[Dict[str, Any]]:
        """Analyze profile result and detect bottlenecks."""
        bottlenecks = []
        
        for bottleneck_type, detector_func in self.bottleneck_patterns.items():
            detected_bottlenecks = detector_func(profile_result)
            bottlenecks.extend(detected_bottlenecks)
        
        # Sort bottlenecks by severity
        bottlenecks.sort(key=lambda x: x.get('severity_score', 0), reverse=True)
        
        return bottlenecks
    
    def _detect_cpu_bound(self, profile_result: ProfileResult) -> List[Dict[str, Any]]:
        """Detect CPU-bound bottlenecks."""
        bottlenecks = []
        
        # Find functions with high CPU usage
        for func_name, stats in profile_result.function_stats.items():
            cpu_time = stats.get('cumulative_time', 0)
            total_time = profile_result.total_time
            
            if total_time > 0 and cpu_time / total_time > self.thresholds['cpu_bound_threshold']:
                bottlenecks.append({
                    'type': BottleneckType.CPU_BOUND,
                    'function': func_name,
                    'cpu_usage_percent': (cpu_time / total_time) * 100,
                    'severity_score': cpu_time / total_time,
                    'recommendation': self._get_cpu_bound_recommendation(func_name, stats),
                    'details': {
                        'cpu_time_seconds': cpu_time,
                        'call_count': stats.get('call_count', 0),
                        'time_per_call_ms': stats.get('time_per_call', 0) * 1000
                    }
                })
        
        return bottlenecks
    
    def _detect_io_bound(self, profile_result: ProfileResult) -> List[Dict[str, Any]]:
        """Detect IO-bound bottlenecks."""
        bottlenecks = []
        
        # Look for IO-related function patterns
        io_patterns = ['read', 'write', 'recv', 'send', 'connect', 'accept', 'sleep']
        
        for func_name, stats in profile_result.function_stats.items():
            if any(pattern in func_name.lower() for pattern in io_patterns):
                total_time = stats.get('cumulative_time', 0)
                call_count = stats.get('call_count', 0)
                
                if call_count > 0 and total_time > 0.1:  # Significant IO time
                    bottlenecks.append({
                        'type': BottleneckType.IO_BOUND,
                        'function': func_name,
                        'io_time_seconds': total_time,
                        'severity_score': total_time / profile_result.total_time,
                        'recommendation': self._get_io_bound_recommendation(func_name, stats),
                        'details': {
                            'call_count': call_count,
                            'avg_io_time_ms': (total_time / call_count) * 1000
                        }
                    })
        
        return bottlenecks
    
    def _detect_memory_bound(self, profile_result: ProfileResult) -> List[Dict[str, Any]]:
        """Detect memory-bound bottlenecks."""
        bottlenecks = []
        
        # Analyze memory usage patterns
        if profile_result.memory_usage:
            memory_samples = [usage for _, usage in profile_result.memory_usage]
            
            if memory_samples:
                max_memory = max(memory_samples)
                avg_memory = sum(memory_samples) / len(memory_samples)
                
                # Check for high memory usage
                import psutil
                total_memory = psutil.virtual_memory().total
                memory_usage_ratio = max_memory / total_memory
                
                if memory_usage_ratio > self.thresholds['memory_bound_threshold']:
                    bottlenecks.append({
                        'type': BottleneckType.MEMORY_BOUND,
                        'max_memory_mb': max_memory / 1024 / 1024,
                        'avg_memory_mb': avg_memory / 1024 / 1024,
                        'memory_usage_percent': memory_usage_ratio * 100,
                        'severity_score': memory_usage_ratio,
                        'recommendation': self._get_memory_bound_recommendation(max_memory, avg_memory),
                        'details': {
                            'memory_samples': len(memory_samples),
                            'memory_growth': memory_samples[-1] - memory_samples[0] if len(memory_samples) > 1 else 0
                        }
                    })
        
        return bottlenecks
    
    def _detect_lock_contention(self, profile_result: ProfileResult) -> List[Dict[str, Any]]:
        """Detect lock contention bottlenecks."""
        bottlenecks = []
        
        # Look for lock-related function patterns
        lock_patterns = ['lock', 'acquire', 'wait', 'synchronize', 'mutex', 'semaphore']
        
        for func_name, stats in profile_result.function_stats.items():
            if any(pattern in func_name.lower() for pattern in lock_patterns):
                wait_time = stats.get('cumulative_time', 0)
                call_count = stats.get('call_count', 0)
                
                if call_count > 0 and wait_time > 0.05:  # Significant lock time
                    avg_wait_time = wait_time / call_count
                    
                    if avg_wait_time > 0.001:  # >1ms average wait
                        bottlenecks.append({
                            'type': BottleneckType.LOCK_CONTENTION,
                            'function': func_name,
                            'total_wait_time_seconds': wait_time,
                            'avg_wait_time_ms': avg_wait_time * 1000,
                            'severity_score': wait_time / profile_result.total_time,
                            'recommendation': self._get_lock_contention_recommendation(func_name, stats),
                            'details': {
                                'lock_acquisitions': call_count,
                                'contention_ratio': min(1.0, avg_wait_time / 0.01)  # Normalize to 10ms
                            }
                        })
        
        return bottlenecks
    
    def _detect_async_overhead(self, profile_result: ProfileResult) -> List[Dict[str, Any]]:
        """Detect async overhead bottlenecks."""
        bottlenecks = []
        
        # Look for async-related overhead
        async_patterns = ['asyncio', 'await', 'coroutine', 'task', 'future']
        
        total_async_time = 0
        async_functions = []
        
        for func_name, stats in profile_result.function_stats.items():
            if any(pattern in func_name.lower() for pattern in async_patterns):
                async_time = stats.get('cumulative_time', 0)
                total_async_time += async_time
                
                if async_time > 0.01:  # Significant async time
                    async_functions.append((func_name, stats))
        
        # Check if async overhead is significant
        if total_async_time / profile_result.total_time > 0.2:  # >20% async overhead
            bottlenecks.append({
                'type': BottleneckType.ASYNC_OVERHEAD,
                'total_async_time_seconds': total_async_time,
                'async_overhead_percent': (total_async_time / profile_result.total_time) * 100,
                'severity_score': total_async_time / profile_result.total_time,
                'recommendation': self._get_async_overhead_recommendation(async_functions),
                'details': {
                    'async_functions_count': len(async_functions),
                    'top_async_functions': [func for func, _ in async_functions[:5]]
                }
            })
        
        return bottlenecks
    
    def _detect_function_call_overhead(self, profile_result: ProfileResult) -> List[Dict[str, Any]]:
        """Detect function call overhead bottlenecks."""
        bottlenecks = []
        
        # Find functions with high call counts but low individual time
        high_frequency_functions = []
        
        for func_name, stats in profile_result.function_stats.items():
            call_count = stats.get('call_count', 0)
            total_time = stats.get('cumulative_time', 0)
            
            if call_count > 10000 and total_time > 0:  # High frequency calls
                time_per_call = total_time / call_count
                
                if time_per_call < 0.0001:  # Very fast individual calls
                    high_frequency_functions.append((func_name, stats))
        
        if high_frequency_functions:
            total_overhead = sum(stats.get('cumulative_time', 0) for _, stats in high_frequency_functions)
            
            if total_overhead / profile_result.total_time > self.thresholds['function_call_overhead_threshold']:
                bottlenecks.append({
                    'type': BottleneckType.FUNCTION_CALL_OVERHEAD,
                    'total_overhead_seconds': total_overhead,
                    'overhead_percent': (total_overhead / profile_result.total_time) * 100,
                    'severity_score': total_overhead / profile_result.total_time,
                    'recommendation': self._get_function_call_overhead_recommendation(high_frequency_functions),
                    'details': {
                        'high_frequency_functions': len(high_frequency_functions),
                        'total_calls': sum(stats.get('call_count', 0) for _, stats in high_frequency_functions)
                    }
                })
        
        return bottlenecks
    
    def _get_cpu_bound_recommendation(self, func_name: str, stats: Dict[str, Any]) -> str:
        """Get recommendation for CPU-bound bottleneck."""
        call_count = stats.get('call_count', 0)
        
        if call_count > 1000:
            return f"Consider optimizing algorithm in {func_name} or using caching to reduce call frequency"
        else:
            return f"Profile {func_name} at line level to identify computational hotspots"
    
    def _get_io_bound_recommendation(self, func_name: str, stats: Dict[str, Any]) -> str:
        """Get recommendation for IO-bound bottleneck."""
        return f"Consider async/await patterns, connection pooling, or batching for {func_name}"
    
    def _get_memory_bound_recommendation(self, max_memory: int, avg_memory: int) -> str:
        """Get recommendation for memory-bound bottleneck."""
        return f"Consider memory optimization: use generators, implement object pooling, or increase available memory"
    
    def _get_lock_contention_recommendation(self, func_name: str, stats: Dict[str, Any]) -> str:
        """Get recommendation for lock contention bottleneck."""
        return f"Reduce lock scope in {func_name}, use lock-free data structures, or implement fine-grained locking"
    
    def _get_async_overhead_recommendation(self, async_functions: List[Tuple[str, Dict[str, Any]]]) -> str:
        """Get recommendation for async overhead bottleneck."""
        return "Consider reducing async overhead: batch operations, use sync alternatives for CPU-bound tasks"
    
    def _get_function_call_overhead_recommendation(self, high_freq_functions: List[Tuple[str, Dict[str, Any]]]) -> str:
        """Get recommendation for function call overhead bottleneck."""
        return "Consider inlining frequently called functions or using compiled extensions (Cython, numba)"


class PerformanceProfiler:
    """
    Comprehensive performance profiling system.
    
    Integrates multiple profiling techniques and provides
    detailed performance analysis and optimization recommendations.
    """
    
    def __init__(self):
        self.logger = get_component_logger("performance_profiler")
        
        # Profiler components
        self.async_profiler = AsyncProfiler()
        self.bottleneck_detector = BottleneckDetector()
        
        # Active profiling sessions
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        
        # Profile results history
        self.profile_history: deque = deque(maxlen=100)
        
        # Function profiles
        self.function_profiles: Dict[str, FunctionProfile] = {}
        
        # Profiling configuration
        self.config = {
            'enable_line_profiling': False,
            'enable_memory_profiling': True,
            'enable_async_profiling': True,
            'sampling_interval': 0.01,  # 10ms
            'max_call_stack_depth': 50
        }
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def profile_function(self, func: Callable) -> Callable:
        """Decorator to profile function execution."""
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return self._profile_sync_function(func, args, kwargs)
        
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            return await self._profile_async_function(func, args, kwargs)
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return self.async_profiler.profile_async_function(func)
        else:
            return wrapper
    
    def _profile_sync_function(self, func: Callable, args: Tuple, kwargs: Dict) -> Any:
        """Profile synchronous function execution."""
        function_name = f"{func.__module__}.{func.__qualname__}"
        start_time = time.time()
        
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            end_time = time.time()
            execution_time = end_time - start_time
            
            self._update_function_profile(function_name, execution_time, func)
    
    async def _profile_async_function(self, func: Callable, args: Tuple, kwargs: Dict) -> Any:
        """Profile asynchronous function execution."""
        # Delegate to async profiler
        return await self.async_profiler.profile_async_function(func)(*args, **kwargs)
    
    def _update_function_profile(self, function_name: str, execution_time: float, func: Callable) -> None:
        """Update function profile with execution data."""
        with self.lock:
            if function_name not in self.function_profiles:
                self.function_profiles[function_name] = FunctionProfile(
                    function_name=func.__name__,
                    module_name=func.__module__,
                    filename=func.__code__.co_filename,
                    line_number=func.__code__.co_firstlineno
                )
            
            profile = self.function_profiles[function_name]
            profile.update_timing(execution_time)
    
    def start_profiling_session(self, session_id: str, component_id: str, profiler_type: ProfilerType = ProfilerType.CPROFILE) -> bool:
        """Start a profiling session."""
        with self.lock:
            if session_id in self.active_sessions:
                self.logger.warning(f"Profiling session {session_id} already active")
                return False
            
            session = {
                'session_id': session_id,
                'component_id': component_id,
                'profiler_type': profiler_type,
                'start_time': time.time(),
                'profiler': None,
                'memory_samples': []
            }
            
            # Initialize profiler based on type
            if profiler_type == ProfilerType.CPROFILE:
                profiler = cProfile.Profile()
                profiler.enable()
                session['profiler'] = profiler
            
            self.active_sessions[session_id] = session
            
            # Start memory sampling if enabled
            if self.config['enable_memory_profiling']:
                asyncio.create_task(self._sample_memory(session_id))
            
            self.logger.info(f"Started profiling session {session_id} for {component_id}")
            return True
    
    def stop_profiling_session(self, session_id: str) -> Optional[ProfileResult]:
        """Stop profiling session and return results."""
        with self.lock:
            if session_id not in self.active_sessions:
                self.logger.warning(f"Profiling session {session_id} not found")
                return None
            
            session = self.active_sessions[session_id]
            end_time = time.time()
            
            # Stop profiler
            profiler = session['profiler']
            if profiler and session['profiler_type'] == ProfilerType.CPROFILE:
                profiler.disable()
            
            # Create profile result
            result = ProfileResult(
                profiler_type=session['profiler_type'],
                component_id=session['component_id'],
                start_time=session['start_time'],
                end_time=end_time,
                total_time=end_time - session['start_time'],
                memory_usage=session['memory_samples']
            )
            
            # Extract function statistics
            if profiler and session['profiler_type'] == ProfilerType.CPROFILE:
                result.function_stats = self._extract_cprofile_stats(profiler)
            
            # Analyze bottlenecks
            result.bottlenecks = self.bottleneck_detector.analyze_profile(result)
            
            # Store in history
            self.profile_history.append(result)
            
            # Clean up session
            del self.active_sessions[session_id]
            
            self.logger.info(f"Completed profiling session {session_id}")
            return result
    
    def _extract_cprofile_stats(self, profiler: cProfile.Profile) -> Dict[str, Dict[str, Any]]:
        """Extract statistics from cProfile profiler."""
        stats = pstats.Stats(profiler)
        
        function_stats = {}
        
        for func_key, (call_count, total_calls, total_time, cumulative_time) in stats.stats.items():
            filename, line_number, function_name = func_key
            
            func_id = f"{filename}:{line_number}({function_name})"
            
            function_stats[func_id] = {
                'filename': filename,
                'line_number': line_number,
                'function_name': function_name,
                'call_count': call_count,
                'total_calls': total_calls,
                'total_time': total_time,
                'cumulative_time': cumulative_time,
                'time_per_call': total_time / call_count if call_count > 0 else 0,
                'cumulative_per_call': cumulative_time / call_count if call_count > 0 else 0
            }
        
        return function_stats
    
    async def _sample_memory(self, session_id: str) -> None:
        """Sample memory usage during profiling session."""
        import psutil
        
        while session_id in self.active_sessions:
            try:
                memory_usage = psutil.Process().memory_info().rss
                timestamp = time.time()
                
                with self.lock:
                    if session_id in self.active_sessions:
                        self.active_sessions[session_id]['memory_samples'].append((timestamp, memory_usage))
                
                await asyncio.sleep(self.config['sampling_interval'])
                
            except Exception as e:
                self.logger.error(f"Memory sampling error: {e}")
                break
    
    def profile_code_block(self, code_block: str, globals_dict: Optional[Dict] = None, locals_dict: Optional[Dict] = None) -> ProfileResult:
        """Profile execution of a code block."""
        session_id = f"code_block_{int(time.time() * 1000)}"
        
        # Start profiling
        self.start_profiling_session(session_id, "code_block", ProfilerType.CPROFILE)
        
        try:
            # Execute code block
            exec(code_block, globals_dict, locals_dict)
        except Exception as e:
            self.logger.error(f"Code block execution error: {e}")
        finally:
            # Stop profiling and return results
            return self.stop_profiling_session(session_id)
    
    def get_function_performance_report(self, top_n: int = 20) -> Dict[str, Any]:
        """Get performance report for tracked functions."""
        with self.lock:
            # Sort functions by total time
            sorted_functions = sorted(
                self.function_profiles.items(),
                key=lambda x: x[1].total_time,
                reverse=True
            )
            
            top_functions = []
            for func_name, profile in sorted_functions[:top_n]:
                top_functions.append({
                    'function_name': func_name,
                    'total_time_seconds': profile.total_time,
                    'call_count': profile.call_count,
                    'avg_time_per_call_ms': profile.time_per_call_ms,
                    'min_time_ms': profile.min_time * 1000,
                    'max_time_ms': profile.max_time * 1000,
                    'is_bottleneck': profile.is_bottleneck,
                    'filename': profile.filename,
                    'line_number': profile.line_number
                })
            
            # Get async profiling report
            async_report = self.async_profiler.get_async_profile_report()
            
            return {
                'top_functions': top_functions,
                'total_functions_tracked': len(self.function_profiles),
                'async_profiling': async_report,
                'profiling_sessions_completed': len(self.profile_history)
            }
    
    def get_bottleneck_summary(self) -> Dict[str, Any]:
        """Get summary of detected bottlenecks across all sessions."""
        bottleneck_counts = defaultdict(int)
        bottleneck_details = defaultdict(list)
        
        for profile_result in self.profile_history:
            for bottleneck in profile_result.bottlenecks:
                bottleneck_type = bottleneck['type']
                bottleneck_counts[bottleneck_type.value] += 1
                bottleneck_details[bottleneck_type.value].append({
                    'session_time': profile_result.start_time,
                    'component': profile_result.component_id,
                    'severity': bottleneck.get('severity_score', 0),
                    'recommendation': bottleneck.get('recommendation', '')
                })
        
        return {
            'bottleneck_counts': dict(bottleneck_counts),
            'bottleneck_details': dict(bottleneck_details),
            'total_sessions_analyzed': len(self.profile_history)
        }
    
    def generate_optimization_recommendations(self) -> List[Dict[str, Any]]:
        """Generate optimization recommendations based on profiling data."""
        recommendations = []
        
        # Analyze function profiles for optimization opportunities
        with self.lock:
            for func_name, profile in self.function_profiles.items():
                if profile.is_bottleneck:
                    recommendations.append({
                        'type': 'function_optimization',
                        'priority': 'high' if profile.total_time > 1.0 else 'medium',
                        'function': func_name,
                        'issue': f"Function consumes {profile.total_time:.2f}s total time",
                        'recommendation': self._get_function_optimization_recommendation(profile),
                        'potential_savings': f"{profile.total_time * 0.5:.2f}s"
                    })
        
        # Analyze bottleneck patterns
        bottleneck_summary = self.get_bottleneck_summary()
        for bottleneck_type, count in bottleneck_summary['bottleneck_counts'].items():
            if count > 3:  # Recurring bottleneck
                recommendations.append({
                    'type': 'systemic_optimization',
                    'priority': 'high',
                    'issue': f"Recurring {bottleneck_type} bottlenecks ({count} occurrences)",
                    'recommendation': self._get_systemic_optimization_recommendation(bottleneck_type),
                    'affected_sessions': count
                })
        
        # Sort by priority
        priority_order = {'high': 3, 'medium': 2, 'low': 1}
        recommendations.sort(key=lambda x: priority_order.get(x['priority'], 0), reverse=True)
        
        return recommendations
    
    def _get_function_optimization_recommendation(self, profile: FunctionProfile) -> str:
        """Get optimization recommendation for specific function."""
        if profile.call_count > 10000:
            return "Consider caching results or reducing call frequency"
        elif profile.avg_time_per_call > 0.1:
            return "Profile at line level to identify computational hotspots"
        else:
            return "Consider algorithmic improvements or parallel processing"
    
    def _get_systemic_optimization_recommendation(self, bottleneck_type: str) -> str:
        """Get systemic optimization recommendation for bottleneck type."""
        recommendations = {
            'cpu_bound': "Consider parallel processing, algorithmic optimization, or hardware acceleration",
            'io_bound': "Implement async/await patterns, connection pooling, and request batching",
            'memory_bound': "Optimize memory usage with object pooling and garbage collection tuning",
            'lock_contention': "Redesign locking strategy with fine-grained locks or lock-free algorithms",
            'async_overhead': "Reduce async overhead by batching operations and using sync alternatives",
            'function_call_overhead': "Consider function inlining or compiled extensions"
        }
        
        return recommendations.get(bottleneck_type, "Analyze specific bottleneck patterns for optimization opportunities")
    
    def clear_profiling_data(self) -> None:
        """Clear all profiling data and reset statistics."""
        with self.lock:
            self.function_profiles.clear()
            self.profile_history.clear()
            self.async_profiler.async_functions.clear()
            self.async_profiler.await_times.clear()
        
        self.logger.info("Cleared all profiling data")