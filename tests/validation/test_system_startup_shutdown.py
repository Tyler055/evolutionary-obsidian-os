"""
System startup and shutdown validation test.

Tests the complete system startup and shutdown sequences to ensure
all components initialize and terminate properly.
"""

import pytest
import asyncio
import time
from obsidian_os.core.system_integration import ObsidianOSIntegration, SystemState


class TestSystemStartupShutdown:
    """Test system startup and shutdown sequences."""
    
    @pytest.mark.asyncio
    async def test_complete_startup_sequence(self):
        """Test complete system startup sequence."""
        system = ObsidianOSIntegration()
        
        # Verify initial state
        assert system.system_state == SystemState.UNINITIALIZED
        assert system.startup_time is None
        
        # Start the system
        startup_success = await system.startup_system()
        
        # Verify startup success
        assert startup_success is True
        assert system.system_state == SystemState.RUNNING
        assert system.startup_time is not None
        
        # Verify all critical components are running
        health_status = await system.get_system_health()
        assert health_status.system_state == SystemState.RUNNING
        assert health_status.overall_health_score > 0.8
        
        # Verify component health
        expected_components = [
            'super_ai_alpha', 'super_ai_omega', 'sentinel', 'interpreter',
            'architect', 'warden', 'chronicler', 'umbra', 'persona'
        ]
        
        for component_name in expected_components:
            assert component_name in health_status.component_health
            assert health_status.component_health[component_name] > 0.7
        
        # Shutdown the system
        shutdown_success = await system.shutdown_system()
        assert shutdown_success is True
        assert system.system_state == SystemState.SHUTDOWN
    
    @pytest.mark.asyncio
    async def test_startup_timing_performance(self):
        """Test system startup timing performance."""
        system = ObsidianOSIntegration()
        
        start_time = time.time()
        startup_success = await system.startup_system()
        startup_duration = time.time() - start_time
        
        # Verify startup completed successfully
        assert startup_success is True
        
        # Verify startup completed within reasonable time (should be under 5 seconds)
        assert startup_duration < 5.0
        
        # Verify system is operational
        health_status = await system.get_system_health()
        assert health_status.system_state == SystemState.RUNNING
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_graceful_shutdown_sequence(self):
        """Test graceful shutdown sequence."""
        system = ObsidianOSIntegration()
        
        # Start system
        await system.startup_system()
        assert system.system_state == SystemState.RUNNING
        
        # Perform some operations to ensure system is active
        health_status = await system.get_system_health()
        assert health_status.system_state == SystemState.RUNNING
        
        # Test graceful shutdown
        start_shutdown = time.time()
        shutdown_success = await system.shutdown_system()
        shutdown_duration = time.time() - start_shutdown
        
        # Verify shutdown completed successfully
        assert shutdown_success is True
        assert system.system_state == SystemState.SHUTDOWN
        
        # Verify shutdown completed within reasonable time
        assert shutdown_duration < 3.0
    
    @pytest.mark.asyncio
    async def test_multiple_startup_shutdown_cycles(self):
        """Test multiple startup/shutdown cycles for stability."""
        system = ObsidianOSIntegration()
        
        for cycle in range(3):
            # Startup
            startup_success = await system.startup_system()
            assert startup_success is True
            assert system.system_state == SystemState.RUNNING
            
            # Verify system health
            health_status = await system.get_system_health()
            assert health_status.system_state == SystemState.RUNNING
            assert health_status.overall_health_score > 0.7
            
            # Brief operation
            await asyncio.sleep(0.1)
            
            # Shutdown
            shutdown_success = await system.shutdown_system()
            assert shutdown_success is True
            assert system.system_state == SystemState.SHUTDOWN
            
            # Brief pause between cycles
            await asyncio.sleep(0.1)


class TestEndToEndUserFlow:
    """Test complete end-to-end user interaction flow."""
    
    @pytest.mark.asyncio
    async def test_complete_user_interaction_flow(self):
        """Test complete user interaction from system start to finish."""
        system = ObsidianOSIntegration()
        
        # Start system
        startup_success = await system.startup_system()
        assert startup_success is True
        
        # Test user request processing
        test_requests = [
            {
                'id': 'e2e_test_001',
                'type': 'greeting',
                'input': 'Hello, system status please',
                'user_id': 'e2e_test_user'
            },
            {
                'id': 'e2e_test_002',
                'type': 'query',
                'input': 'What is the current system performance?',
                'user_id': 'e2e_test_user'
            },
            {
                'id': 'e2e_test_003',
                'type': 'analysis',
                'input': 'Analyze component health status',
                'user_id': 'e2e_test_user'
            }
        ]
        
        responses = []
        for request in test_requests:
            response = await system.process_user_request(request)
            responses.append(response)
            
            # Verify response structure
            assert 'response' in response
            assert 'session_id' in response
            assert 'metadata' in response
            assert 'processing_time' in response
            assert 'system_metadata' in response
            
            # Verify response content
            assert len(response['response']) > 0
            assert response['processing_time'] >= 0
            assert response['system_metadata']['system_state'] == 'running'
        
        # Verify all requests were processed
        assert len(responses) == 3
        
        # Verify system remained healthy throughout
        final_health = await system.get_system_health()
        assert final_health.system_state == SystemState.RUNNING
        assert final_health.overall_health_score > 0.7
        
        # Shutdown system
        shutdown_success = await system.shutdown_system()
        assert shutdown_success is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])