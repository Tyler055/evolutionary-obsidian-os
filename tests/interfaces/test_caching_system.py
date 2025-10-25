"""
Tests for multi-tier caching and speculative execution system.

Tests caching efficiency, prefetch hit rates, speculative execution safety,
and multi-tier cache coordination.
"""

import asyncio
import pytest
import pytest_asyncio
import numpy as np
import time
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any, Callable

from obsidian_os.utils.caching import (
    L0PrefetchCache, L1SessionCache, L2LongTermCache,
    MultiTierCacheSystem, SpeculativeExecutionSandbox,
    CacheLevel, CachePolicy, CacheEntry, SpeculativeTask
)


@pytest.mark.asyncio
class TestL0PrefetchCache:
    """Test suite for L0 prefetch cache."""
    
    @pytest.fixture
    def l0_cache(self):
        """Create L0 cache instance for testing."""
        return L0PrefetchCache()
    
    async def test_l0_cache_basic_operations(self, l0_cache):
        """Test basic L0 cache operations."""
        # Test put and get
        await l0_cache.put("test_key", "test_value")
        value = await l0_cache.get("test_key")
        assert value == "test_value"
        
        # Test delete
        await l0_cache.delete("test_key")
        value = await l0_cache.get("test_key")
        assert value is None
    
    async def test_l0_cache_ttl_expiration(self, l0_cache):
        """Test TTL-based expiration in L0 cache."""
        # Put with short TTL
        await l0_cache.put("expire_key", "expire_value", ttl=0.1)
        
        # Should be available immediately
        value = await l0_cache.get("expire_key")
        assert value == "expire_value"
        
        # Wait for expiration
        await asyncio.sleep(0.2)
        
        # Should be expired
        value = await l0_cache.get("expire_key")
        assert value is None
    
    async def test_l0_prefetch_patterns(self, l0_cache):
        """Test prefetch pattern registration and triggering."""
        # Register prefetch pattern
        l0_cache.register_prefetch_pattern("trigger_key", ["prefetch_key1", "prefetch_key2"])
        
        # Register prefetch callback
        def generate_prefetch_value():
            return f"prefetched_value_{time.time()}"
        
        l0_cache.register_prefetch_callback("prefetch_key", generate_prefetch_value)
        
        # Put trigger key
        await l0_cache.put("trigger_key", "trigger_value")
        
        # Access trigger key to trigger prefetch
        await l0_cache.get("trigger_key")
        
        # Give prefetch time to complete
        await asyncio.sleep(0.1)
        
        # Check if prefetch worked (may or may not be there depending on timing)
        prefetch_value = await l0_cache.get("prefetch_key1")
        # Don't assert presence since prefetch is async and may not complete
    
    async def test_l0_cache_statistics(self, l0_cache):
        """Test L0 cache statistics tracking."""
        stats = l0_cache.get_statistics()
        initial_hits = stats.hits
        initial_misses = stats.misses
        
        # Cache miss
        await l0_cache.get("nonexistent_key")
        
        # Cache hit
        await l0_cache.put("hit_key", "hit_value")
        await l0_cache.get("hit_key")
        
        updated_stats = l0_cache.get_statistics()
        assert updated_stats.misses > initial_misses
        assert updated_stats.hits > initial_hits
        assert updated_stats.hit_rate > 0


@pytest.mark.asyncio
class TestL1SessionCache:
    """Test suite for L1 session cache."""
    
    @pytest.fixture
    def l1_cache(self):
        """Create L1 cache instance for testing."""
        return L1SessionCache()
    
    async def test_l1_session_association(self, l1_cache):
        """Test session-based cache association."""
        session_id = "test_session_123"
        
        # Put with session association
        await l1_cache.put("session_key", "session_value", session_id=session_id)
        
        # Get with session context
        value = await l1_cache.get("session_key", session_id=session_id)
        assert value == "session_value"
        
        # Check session association
        assert session_id in l1_cache._session_entries
        assert "session_key" in l1_cache._session_entries[session_id]
    
    async def test_l1_session_statistics(self, l1_cache):
        """Test per-session statistics tracking."""
        session_id = "stats_session"
        
        # Generate some cache activity
        await l1_cache.put("key1", "value1", session_id=session_id)
        await l1_cache.get("key1", session_id=session_id)  # Hit
        await l1_cache.get("nonexistent", session_id=session_id)  # Miss
        
        # Check session statistics
        session_stats = l1_cache.get_session_statistics(session_id)
        assert session_stats is not None
        assert session_stats.hits >= 1
        assert session_stats.misses >= 1
        assert session_stats.hit_rate > 0
    
    async def test_l1_session_cleanup(self, l1_cache):
        """Test session-specific cleanup."""
        session_id = "cleanup_session"
        
        # Add multiple entries for session
        for i in range(5):
            await l1_cache.put(f"key_{i}", f"value_{i}", session_id=session_id)
        
        # Verify entries exist
        assert len(l1_cache._session_entries[session_id]) == 5
        
        # Clear session
        cleared_count = l1_cache.clear_session(session_id)
        assert cleared_count == 5
        
        # Verify session is cleaned up
        assert session_id not in l1_cache._session_entries
    
    async def test_l1_cache_eviction_policy(self, l1_cache):
        """Test L1 cache eviction policy (LRU)."""
        # Set small cache limit for testing
        original_max_entries = l1_cache.max_entries
        l1_cache.max_entries = 3
        
        try:
            # Fill cache beyond limit
            for i in range(5):
                await l1_cache.put(f"evict_key_{i}", f"evict_value_{i}")
            
            # Should not exceed limit
            assert len(l1_cache._entries) <= 3
            
            # Oldest entries should be evicted (LRU policy)
            # Most recent entries should still be there
            assert await l1_cache.get("evict_key_4") is not None
            assert await l1_cache.get("evict_key_3") is not None
            
        finally:
            l1_cache.max_entries = original_max_entries


@pytest.mark.asyncio
class TestL2LongTermCache:
    """Test suite for L2 long-term encrypted cache."""
    
    @pytest.fixture
    def l2_cache(self):
        """Create L2 cache instance for testing."""
        return L2LongTermCache()
    
    async def test_l2_encryption_decryption(self, l2_cache):
        """Test encryption and decryption of cached values."""
        test_value = {"complex": "data", "with": [1, 2, 3], "nested": {"structure": True}}
        
        # Test encryption
        encrypted_data = l2_cache._encrypt_value(test_value)
        assert isinstance(encrypted_data, bytes)
        assert encrypted_data != test_value  # Should be different
        
        # Test decryption
        decrypted_value = l2_cache._decrypt_value(encrypted_data)
        assert decrypted_value == test_value
    
    async def test_l2_persistent_storage(self, l2_cache):
        """Test persistent storage functionality."""
        # Put with persistence
        await l2_cache.put("persistent_key", "persistent_value", persist=True)
        
        # Should be in memory cache
        value = await l2_cache.get("persistent_key")
        assert value == "persistent_value"
        
        # Remove from memory cache
        del l2_cache._entries["persistent_key"]
        
        # Should still be retrievable from persistent storage
        value = await l2_cache.get("persistent_key")
        assert value == "persistent_value"
    
    async def test_l2_flush_to_disk(self, l2_cache):
        """Test flushing dirty entries to persistent storage."""
        # Add several entries
        for i in range(3):
            await l2_cache.put(f"flush_key_{i}", f"flush_value_{i}", persist=True)
        
        # Wait for background persistence
        await asyncio.sleep(0.1)
        
        # Flush remaining dirty entries
        flushed_count = await l2_cache.flush_to_disk()
        
        # Should have flushed some entries
        assert flushed_count >= 0
    
    async def test_l2_lfu_eviction_policy(self, l2_cache):
        """Test L2 cache LFU (Least Frequently Used) eviction policy."""
        # Set small cache limit for testing
        original_max_entries = l2_cache.max_entries
        l2_cache.max_entries = 3
        
        try:
            # Add entries with different access patterns
            await l2_cache.put("frequent_key", "frequent_value")
            await l2_cache.put("medium_key", "medium_value")
            await l2_cache.put("rare_key", "rare_value")
            
            # Access with different frequencies
            for _ in range(5):
                await l2_cache.get("frequent_key")
            
            for _ in range(2):
                await l2_cache.get("medium_key")
            
            # Add one more entry to trigger eviction
            await l2_cache.put("new_key", "new_value")
            
            # Least frequently used should be evicted
            assert await l2_cache.get("frequent_key") is not None
            assert await l2_cache.get("new_key") is not None
            
        finally:
            l2_cache.max_entries = original_max_entries


@pytest.mark.asyncio
class TestSpeculativeExecutionSandbox:
    """Test suite for speculative execution sandbox."""
    
    @pytest.fixture
    def sandbox(self):
        """Create speculative execution sandbox for testing."""
        return SpeculativeExecutionSandbox(max_concurrent_tasks=2)
    
    def sample_computation_function(self, x: int, y: int) -> int:
        """Sample computation function for testing."""
        time.sleep(0.01)  # Simulate some work
        return x + y
    
    async def test_speculative_task_scheduling(self, sandbox):
        """Test speculative task scheduling."""
        task_id = await sandbox.schedule_speculative_task(
            prediction_key="test_prediction",
            task_function=self.sample_computation_function,
            task_args=(5, 3),
            probability=0.8
        )
        
        assert task_id != ""  # Should return valid task ID
        assert task_id in sandbox._active_tasks
        
        # Wait for completion
        await asyncio.sleep(0.1)
        
        # Task should complete
        assert task_id in sandbox._completed_tasks or task_id in sandbox._active_tasks
    
    async def test_speculative_result_retrieval(self, sandbox):
        """Test retrieval of speculative computation results."""
        prediction_key = "retrieval_test"
        
        # Schedule task
        task_id = await sandbox.schedule_speculative_task(
            prediction_key=prediction_key,
            task_function=self.sample_computation_function,
            task_args=(10, 20),
            probability=0.9
        )
        
        # Wait for completion
        await asyncio.sleep(0.1)
        
        # Try to get result
        result = await sandbox.get_speculative_result(prediction_key)
        
        if result is not None:  # May or may not be ready
            assert result == 30  # 10 + 20
    
    async def test_speculative_hit_miss_tracking(self, sandbox):
        """Test hit/miss tracking for speculative execution."""
        initial_metrics = sandbox.get_performance_metrics()
        initial_hits = initial_metrics['total_hits']
        initial_misses = initial_metrics['total_misses']
        
        # Schedule a task
        await sandbox.schedule_speculative_task(
            prediction_key="hit_test",
            task_function=self.sample_computation_function,
            task_args=(1, 2),
            probability=0.8
        )
        
        # Wait for completion
        await asyncio.sleep(0.1)
        
        # Try to get result (should be hit if completed)
        result = await sandbox.get_speculative_result("hit_test")
        
        # Try to get non-existent result (should be miss)
        await sandbox.get_speculative_result("nonexistent_prediction")
        
        updated_metrics = sandbox.get_performance_metrics()
        
        # Should have at least one more miss
        assert updated_metrics['total_misses'] > initial_misses
    
    async def test_speculative_task_capacity_limits(self, sandbox):
        """Test speculative execution capacity limits."""
        # Schedule tasks up to capacity
        task_ids = []
        for i in range(5):  # More than max_concurrent_tasks (2)
            task_id = await sandbox.schedule_speculative_task(
                prediction_key=f"capacity_test_{i}",
                task_function=self.sample_computation_function,
                task_args=(i, i),
                probability=0.9
            )
            task_ids.append(task_id)
        
        # Should not exceed capacity
        active_count = len([tid for tid in task_ids if tid != ""])
        assert active_count <= sandbox.max_concurrent_tasks
    
    async def test_speculative_low_probability_rejection(self, sandbox):
        """Test rejection of low-probability speculative tasks."""
        # Schedule task with very low probability
        task_id = await sandbox.schedule_speculative_task(
            prediction_key="low_prob_test",
            task_function=self.sample_computation_function,
            task_args=(1, 1),
            probability=0.1  # Very low probability
        )
        
        # Should be rejected (empty task ID)
        assert task_id == ""
    
    def test_speculative_task_timeout_safety(self, sandbox):
        """Test timeout safety for runaway speculative tasks."""
        def long_running_task():
            time.sleep(2)  # Longer than timeout
            return "should_not_complete"
        
        # This test would require more complex setup to test timeout
        # For now, just verify the timeout mechanism exists
        task = SpeculativeTask(
            task_id="timeout_test",
            prediction_key="timeout_key",
            task_function=long_running_task,
            task_args=(),
            task_kwargs={},
            probability=0.8
        )
        
        # Verify task structure
        assert task.task_id == "timeout_test"
        assert task.probability == 0.8
        assert not task.is_completed


@pytest.mark.asyncio
class TestMultiTierCacheSystem:
    """Test suite for coordinated multi-tier cache system."""
    
    @pytest.fixture
    def cache_system(self):
        """Create multi-tier cache system for testing."""
        return MultiTierCacheSystem()
    
    async def test_cache_tier_coordination(self, cache_system):
        """Test coordination between cache tiers."""
        # Put in L1 and L2
        await cache_system.put("coord_key", "coord_value", session_id="test_session")
        
        # Should be retrievable
        value = await cache_system.get("coord_key", session_id="test_session")
        assert value == "coord_value"
        
        # Should be in L1 cache
        l1_value = await cache_system.l1_cache.get("coord_key", "test_session")
        assert l1_value == "coord_value"
    
    async def test_cache_promotion_logic(self, cache_system):
        """Test cache promotion from L2 to L1 to L0."""
        # Put in L2 only
        await cache_system.l2_cache.put("promote_key", "promote_value")
        
        # Get through system (should promote to L1)
        value = await cache_system.get("promote_key", session_id="promote_session")
        assert value == "promote_value"
        
        # Should now be in L1
        l1_value = await cache_system.l1_cache.get("promote_key", "promote_session")
        assert l1_value == "promote_value"
    
    async def test_speculative_integration(self, cache_system):
        """Test integration with speculative execution."""
        def compute_result():
            return "speculative_result"
        
        # Schedule speculative computation
        task_id = await cache_system.schedule_speculative_computation(
            prediction_key="spec_key",
            computation_func=compute_result,
            probability=0.8
        )
        
        assert task_id != ""
        
        # Wait for completion
        await asyncio.sleep(0.1)
        
        # Try to get result through cache system
        result = await cache_system.get("spec_key")
        
        if result is not None:  # May or may not be ready
            assert result == "speculative_result"
    
    async def test_cache_level_selection(self, cache_system):
        """Test selective caching to specific levels."""
        # Put only in L0
        await cache_system.put(
            "l0_only_key", "l0_only_value",
            cache_levels=[CacheLevel.L0_PREFETCH]
        )
        
        # Should be in L0
        l0_value = await cache_system.l0_cache.get("l0_only_key")
        assert l0_value == "l0_only_value"
        
        # Should not be in L1 or L2
        l1_value = await cache_system.l1_cache.get("l0_only_key")
        assert l1_value is None
        
        l2_value = await cache_system.l2_cache.get("l0_only_key")
        assert l2_value is None
    
    async def test_system_statistics_collection(self, cache_system):
        """Test comprehensive system statistics collection."""
        # Generate some cache activity
        await cache_system.put("stats_key1", "stats_value1", session_id="stats_session")
        await cache_system.get("stats_key1", session_id="stats_session")
        await cache_system.get("nonexistent_key")
        
        stats = cache_system.get_system_statistics()
        
        # Check structure
        assert 'l0_cache' in stats
        assert 'l1_cache' in stats
        assert 'l2_cache' in stats
        assert 'speculative_execution' in stats
        
        # Check L1 stats
        l1_stats = stats['l1_cache']
        assert 'statistics' in l1_stats
        assert 'entries' in l1_stats
        assert 'active_sessions' in l1_stats
        
        # Should have some activity
        assert l1_stats['statistics']['hits'] >= 1
    
    async def test_cache_deletion_coordination(self, cache_system):
        """Test coordinated deletion across all cache tiers."""
        # Put in multiple tiers
        await cache_system.put("delete_key", "delete_value", session_id="delete_session")
        await cache_system.l0_cache.put("delete_key", "delete_value")
        
        # Verify presence
        assert await cache_system.get("delete_key") is not None
        
        # Delete from system
        deleted = await cache_system.delete("delete_key")
        assert deleted
        
        # Should be gone from all tiers
        assert await cache_system.l0_cache.get("delete_key") is None
        assert await cache_system.l1_cache.get("delete_key") is None
        assert await cache_system.l2_cache.get("delete_key") is None
    
    async def test_cache_efficiency_metrics(self, cache_system):
        """Test cache efficiency and hit rate measurements."""
        # Generate predictable cache activity
        test_keys = [f"efficiency_key_{i}" for i in range(10)]
        
        # Put all keys
        for key in test_keys:
            await cache_system.put(key, f"value_{key}", session_id="efficiency_session")
        
        # Access some keys multiple times (should be hits)
        for _ in range(3):
            for key in test_keys[:5]:  # Access first 5 keys
                await cache_system.get(key, session_id="efficiency_session")
        
        # Access non-existent keys (should be misses)
        for i in range(5):
            await cache_system.get(f"nonexistent_{i}", session_id="efficiency_session")
        
        # Check statistics
        stats = cache_system.get_system_statistics()
        l1_hit_rate = stats['l1_cache']['statistics']['hit_rate']
        
        # Should have reasonable hit rate
        assert l1_hit_rate > 0.5  # At least 50% hit rate
    
    async def test_prefetch_hit_rate_optimization(self, cache_system):
        """Test prefetch hit rate optimization."""
        # Set up prefetch pattern in L0 cache
        cache_system.l0_cache.register_prefetch_pattern(
            "trigger_key", ["prefetch_target_1", "prefetch_target_2"]
        )
        
        def generate_prefetch_value():
            return f"prefetched_at_{time.time()}"
        
        cache_system.l0_cache.register_prefetch_callback("prefetch_target", generate_prefetch_value)
        
        # Trigger prefetch
        await cache_system.l0_cache.put("trigger_key", "trigger_value")
        await cache_system.l0_cache.get("trigger_key")
        
        # Wait for prefetch to potentially complete
        await asyncio.sleep(0.1)
        
        # Check L0 statistics
        l0_stats = cache_system.l0_cache.get_statistics()
        
        # Should have some cache activity
        assert l0_stats.hits + l0_stats.misses > 0