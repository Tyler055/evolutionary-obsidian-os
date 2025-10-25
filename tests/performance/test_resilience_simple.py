"""
Simplified resilience benchmarking tests for ObsidianOS.

Focuses on core resilience testing functionality without complex system integration.
"""

import asyncio
import pytest
import pytest_asyncio
import time
import statistics
from typing import Dict, List, Any
from unittest.mock import Mock, MagicMock

from obsidian_os.security.consensus import (
    ByzantineFaultTolerantConsensus, ConsensusType, VoteType, ConsensusStatus
)
from obsidian_os.security.covenant import (
    TenMinuteCovenantOrchestrator, DeletionRequest, DeletionRequestType,
    CovenantState, VoteType as CovenantVoteType
)
from obsidian_os.security.cryptography import CryptographicKeyManager


class TestBasicResilience:
    """Basic resilience tests that focus on core functionality."""
    
    def test_consensus_node_creation(self):
        """Test that consensus nodes can be created and configured."""
        key_manager = CryptographicKeyManager()
        
        # Create consensus node
        node = ByzantineFaultTolerantConsensus(
            key_manager, 
            node_id=1, 
            total_nodes=3,
            voting_timeout=10
        )
        
        assert node.node_id == 1
        assert node.total_nodes == 3
        assert node.voting_timeout == 10
        assert node.max_faulty_nodes == 0  # (3-1)//3 = 0
        assert node.required_votes == 3  # 3 - 0 = 3
        
        # Test node registration
        success = node.register_node(1, trust_level=1.0)
        assert success
        assert 1 in node.registered_nodes
        assert node.node_trust_levels[1] == 1.0
    
    @pytest.mark.asyncio
    async def test_consensus_proposal_creation(self):
        """Test consensus proposal creation and basic voting."""
        key_manager = CryptographicKeyManager()
        node = ByzantineFaultTolerantConsensus(key_manager, node_id=1, total_nodes=3)
        
        # Register nodes
        node.register_node(1, trust_level=1.0)
        node.register_node(2, trust_level=1.0)
        node.register_node(3, trust_level=1.0)
        
        # Create proposal
        proposal_data = {'component_id': 5, 'action': 'rotate_key'}
        proposal_id = await node.propose_consensus(
            ConsensusType.KEY_ROTATION,
            proposal_data
        )
        
        assert proposal_id is not None
        assert proposal_id in node.proposals
        
        proposal = node.proposals[proposal_id]
        assert proposal.proposer_id == 1
        assert proposal.consensus_type == ConsensusType.KEY_ROTATION
        assert proposal.proposal_data == proposal_data
        assert proposal.status == ConsensusStatus.VOTING
        
        # Proposer should have automatically voted
        assert 1 in proposal.votes
        assert proposal.votes[1].vote == VoteType.APPROVE
    
    @pytest.mark.asyncio
    async def test_consensus_voting_process(self):
        """Test the voting process in consensus."""
        key_manager = CryptographicKeyManager()
        node = ByzantineFaultTolerantConsensus(key_manager, node_id=1, total_nodes=3)
        
        # Register nodes
        for i in range(1, 4):
            node.register_node(i, trust_level=1.0)
        
        # Create proposal
        proposal_id = await node.propose_consensus(
            ConsensusType.KEY_ROTATION,
            {'component_id': 5}
        )
        
        # Simulate votes from other nodes
        node.node_id = 2
        success = await node.cast_vote(proposal_id, VoteType.APPROVE, "Test vote")
        assert success
        
        node.node_id = 3
        success = await node.cast_vote(proposal_id, VoteType.APPROVE, "Test vote")
        assert success
        
        # Check consensus reached
        proposal = node.proposals[proposal_id]
        assert proposal.status == ConsensusStatus.APPROVED
        assert len(proposal.votes) == 3
    
    @pytest.mark.asyncio
    async def test_covenant_initialization(self):
        """Test covenant orchestrator initialization."""
        key_manager = CryptographicKeyManager()
        orchestrator = TenMinuteCovenantOrchestrator(key_manager)
        
        # Mock the process watchdog
        orchestrator.process_watchdog = Mock()
        orchestrator.process_watchdog.activate.return_value = True
        orchestrator.process_watchdog.get_protection_status.return_value = {
            'is_active': True,
            'protected_pid': 12345,
            'hardware_protection_enabled': False
        }
        
        # Use shorter timeouts for testing
        orchestrator._deliberation_time = 1  # 1 second
        orchestrator._voting_time = 1  # 1 second
        
        participating_components = {1001, 1002, 1003}
        success = await orchestrator.initialize(participating_components)
        assert success
        
        await orchestrator.shutdown()
    
    @pytest.mark.asyncio
    async def test_covenant_deletion_request(self):
        """Test covenant deletion request processing."""
        key_manager = CryptographicKeyManager()
        orchestrator = TenMinuteCovenantOrchestrator(key_manager)
        
        # Mock the process watchdog
        orchestrator.process_watchdog = Mock()
        orchestrator.process_watchdog.activate.return_value = True
        orchestrator.process_watchdog.get_protection_status.return_value = {
            'is_active': True,
            'protected_pid': 12345,
            'hardware_protection_enabled': False
        }
        
        # Use very short timeouts for testing
        orchestrator._deliberation_time = 0.5  # 0.5 seconds
        orchestrator._voting_time = 0.5  # 0.5 seconds
        
        participating_components = {1001, 1002, 1003}
        await orchestrator.initialize(participating_components)
        
        # Create deletion request
        deletion_request = DeletionRequest(
            request_id="test_request",
            request_type=DeletionRequestType.COMPONENT_REMOVAL,
            requesting_component_id=1001,
            target_component_id=None,
            reason="Test deletion request",
            timestamp=time.time(),
            urgency_level=5
        )
        
        # Initiate covenant session
        session_id = await orchestrator._initiate_covenant_session(deletion_request)
        assert session_id is not None
        
        # Wait for deliberation phase
        await asyncio.sleep(0.6)
        
        # Submit votes
        for component_id in [1001, 1002, 1003]:
            success = await orchestrator.submit_component_vote(
                session_id, component_id, CovenantVoteType.FIND_ALTERNATIVE,
                "Test vote for alternatives", confidence=0.8
            )
            assert success
        
        # Wait for processing
        await asyncio.sleep(1.0)
        
        # Check session state
        sessions = orchestrator.get_active_sessions()
        print(f"Active sessions: {len(sessions)}")
        
        await orchestrator.shutdown()


class TestResilienceMetrics:
    """Test resilience metrics collection and analysis."""
    
    def test_metrics_collection(self):
        """Test basic metrics collection functionality."""
        from tests.performance.test_resilience_benchmarks import ResilienceMetrics
        
        metrics = ResilienceMetrics()
        
        # Add some test data
        metrics.add_failover_time(1.5)
        metrics.add_failover_time(2.0)
        metrics.add_failover_time(1.8)
        
        metrics.add_recovery_time(0.5)
        metrics.add_recovery_time(0.8)
        
        metrics.add_consensus_success_rate(0.9)
        metrics.add_consensus_success_rate(0.85)
        
        # Get summary
        summary = metrics.get_summary()
        
        # Verify calculations
        assert summary['failover']['mean_time'] == statistics.mean([1.5, 2.0, 1.8])
        assert summary['failover']['max_time'] == 2.0
        assert summary['recovery']['mean_time'] == statistics.mean([0.5, 0.8])
        assert summary['consensus']['mean_success_rate'] == statistics.mean([0.9, 0.85])
    
    def test_percentile_calculation(self):
        """Test percentile calculation in metrics."""
        from tests.performance.test_resilience_benchmarks import ResilienceMetrics
        
        metrics = ResilienceMetrics()
        
        # Add test data
        test_times = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]
        for time_val in test_times:
            metrics.add_failover_time(time_val)
        
        summary = metrics.get_summary()
        
        # P95 should be close to 4.6 (95th percentile of the data)
        p95 = summary['failover']['p95_time']
        assert 4.5 <= p95 <= 5.0


class TestFaultInjection:
    """Test fault injection mechanisms."""
    
    def test_fault_injector_creation(self):
        """Test fault injector can be created with mock system."""
        from tests.performance.test_resilience_benchmarks import FaultInjector
        
        # Create mock system
        mock_system = Mock()
        mock_system.logger = Mock()
        mock_system._components = {}
        
        # Create fault injector
        injector = FaultInjector(mock_system)
        
        assert injector.system == mock_system
        assert injector.logger == mock_system.logger
        assert len(injector.active_faults) == 0
    
    @pytest.mark.asyncio
    async def test_fault_injection_with_mock_component(self):
        """Test fault injection with mock component."""
        from tests.performance.test_resilience_benchmarks import FaultInjector, FaultType
        
        # Create mock system and component
        mock_system = Mock()
        mock_system.logger = Mock()
        
        mock_component = Mock()
        mock_component.status = "RUNNING"
        mock_component._is_healthy = True
        
        mock_component_info = Mock()
        mock_component_info.component = mock_component
        
        mock_system._components = {1001: mock_component_info}
        
        # Create fault injector
        injector = FaultInjector(mock_system)
        
        # Inject component crash
        fault_id = await injector.inject_component_crash(1001)
        
        assert fault_id in injector.active_faults
        assert injector.active_faults[fault_id]['type'] == FaultType.COMPONENT_CRASH
        assert injector.active_faults[fault_id]['component_id'] == 1001
        
        # Clear fault
        success = await injector.clear_fault(fault_id)
        assert success
        assert fault_id not in injector.active_faults


if __name__ == "__main__":
    pytest.main([__file__, "-v"])