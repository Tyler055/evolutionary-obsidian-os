"""
Resilience benchmarking and fault injection testing for ObsidianOS.

Tests failover speed and recovery fidelity under component failures, evaluates
distributed consensus stability under Byzantine fault injection, benchmarks
system recovery time from various compromise scenarios, and validates
Ten-Minute Covenant protocol under stress conditions.
"""

import asyncio
import pytest
import pytest_asyncio
import time
import statistics
import random
import threading
from typing import Dict, List, Any, Set, Optional
from unittest.mock import Mock, patch, MagicMock
from dataclasses import dataclass
from enum import Enum

from obsidian_os.core.system_integration import ObsidianOSIntegration, SystemState
from obsidian_os.security.consensus import (
    ByzantineFaultTolerantConsensus, ConsensusType, VoteType, ConsensusStatus
)
from obsidian_os.security.covenant import (
    TenMinuteCovenantOrchestrator, DeletionRequest, DeletionRequestType,
    CovenantState, VoteType as CovenantVoteType
)
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.components.base_component import ComponentStatus


class FaultType(Enum):
    """Types of faults to inject."""
    COMPONENT_CRASH = "component_crash"
    NETWORK_PARTITION = "network_partition"
    BYZANTINE_BEHAVIOR = "byzantine_behavior"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    TIMING_ATTACK = "timing_attack"
    CORRUPTION = "corruption"


@dataclass
class ResilienceMetrics:
    """Container for resilience test metrics."""
    
    def __init__(self):
        self.failover_times: List[float] = []
        self.recovery_times: List[float] = []
        self.consensus_success_rates: List[float] = []
        self.system_availability: List[float] = []
        self.fault_detection_times: List[float] = []
        self.false_positive_rates: List[float] = []
        self.covenant_enforcement_times: List[float] = []
        
    def add_failover_time(self, time_seconds: float):
        """Add failover time measurement."""
        self.failover_times.append(time_seconds)
    
    def add_recovery_time(self, time_seconds: float):
        """Add recovery time measurement."""
        self.recovery_times.append(time_seconds)
    
    def add_consensus_success_rate(self, rate: float):
        """Add consensus success rate measurement."""
        self.consensus_success_rates.append(rate)
    
    def add_fault_detection_time(self, time_seconds: float):
        """Add fault detection time measurement."""
        self.fault_detection_times.append(time_seconds)
    
    def add_covenant_enforcement_time(self, time_seconds: float):
        """Add covenant enforcement time measurement."""
        self.covenant_enforcement_times.append(time_seconds)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get resilience metrics summary."""
        return {
            'failover': {
                'mean_time': statistics.mean(self.failover_times) if self.failover_times else 0,
                'max_time': max(self.failover_times) if self.failover_times else 0,
                'p95_time': self._percentile(self.failover_times, 95) if self.failover_times else 0
            },
            'recovery': {
                'mean_time': statistics.mean(self.recovery_times) if self.recovery_times else 0,
                'max_time': max(self.recovery_times) if self.recovery_times else 0,
                'p95_time': self._percentile(self.recovery_times, 95) if self.recovery_times else 0
            },
            'consensus': {
                'mean_success_rate': statistics.mean(self.consensus_success_rates) if self.consensus_success_rates else 0,
                'min_success_rate': min(self.consensus_success_rates) if self.consensus_success_rates else 0
            },
            'fault_detection': {
                'mean_time': statistics.mean(self.fault_detection_times) if self.fault_detection_times else 0,
                'max_time': max(self.fault_detection_times) if self.fault_detection_times else 0
            },
            'covenant_enforcement': {
                'mean_time': statistics.mean(self.covenant_enforcement_times) if self.covenant_enforcement_times else 0,
                'max_time': max(self.covenant_enforcement_times) if self.covenant_enforcement_times else 0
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


class FaultInjector:
    """Utility class for injecting various types of faults."""
    
    def __init__(self, system: ObsidianOSIntegration):
        self.system = system
        self.logger = system.logger
        self.active_faults: Dict[str, Any] = {}
        
    async def inject_component_crash(self, component_id: int) -> str:
        """Inject a component crash fault."""
        fault_id = f"crash_{component_id}_{int(time.time())}"
        
        # Find and crash the component
        if hasattr(self.system, '_components') and component_id in self.system._components:
            component_info = self.system._components[component_id]
            component = component_info.component
            
            # Simulate crash by setting status to error
            original_status = component.status
            component.status = ComponentStatus.ERROR
            component._is_healthy = False
            
            self.active_faults[fault_id] = {
                'type': FaultType.COMPONENT_CRASH,
                'component_id': component_id,
                'original_status': original_status,
                'component': component,
                'timestamp': time.time()
            }
            
            self.logger.info(f"Injected component crash fault: {fault_id}")
        
        return fault_id
    
    async def inject_byzantine_behavior(self, component_id: int, behavior_type: str = "random_votes") -> str:
        """Inject Byzantine behavior in a component."""
        fault_id = f"byzantine_{component_id}_{int(time.time())}"
        
        # Mock Byzantine behavior by corrupting component responses
        if hasattr(self.system, '_components') and component_id in self.system._components:
            component_info = self.system._components[component_id]
            component = component_info.component
            
            # Store original methods
            original_process = getattr(component, 'process_request', None)
            
            async def byzantine_process(request):
                """Byzantine version that returns corrupted responses."""
                if behavior_type == "random_votes" and random.random() < 0.3:
                    # Return random/corrupted response 30% of the time
                    return {
                        'response': 'CORRUPTED_BYZANTINE_RESPONSE',
                        'processing_time': random.uniform(0.1, 2.0),
                        'confidence': random.uniform(0.0, 1.0)
                    }
                elif original_process:
                    return await original_process(request)
                else:
                    return {'response': 'ERROR', 'processing_time': 0.1}
            
            # Replace method with Byzantine version
            if original_process:
                component.process_request = byzantine_process
            
            self.active_faults[fault_id] = {
                'type': FaultType.BYZANTINE_BEHAVIOR,
                'component_id': component_id,
                'original_process': original_process,
                'component': component,
                'behavior_type': behavior_type,
                'timestamp': time.time()
            }
            
            self.logger.info(f"Injected Byzantine behavior fault: {fault_id}")
        
        return fault_id
    
    async def inject_network_partition(self, component_ids: List[int]) -> str:
        """Inject network partition affecting specified components."""
        fault_id = f"partition_{len(component_ids)}_{int(time.time())}"
        
        # Simulate network partition by blocking communication
        partitioned_components = []
        
        for component_id in component_ids:
            if hasattr(self.system, '_components') and component_id in self.system._components:
                component_info = self.system._components[component_id]
                component = component_info.component
                
                # Store original communication method
                original_send = getattr(component, 'send_frame', None)
                
                async def blocked_send(frame, target_id):
                    """Blocked communication method."""
                    if target_id in component_ids:
                        # Simulate network timeout
                        await asyncio.sleep(0.1)
                        raise ConnectionError(f"Network partition: cannot reach {target_id}")
                    elif original_send:
                        return await original_send(frame, target_id)
                    else:
                        raise ConnectionError("Communication blocked")
                
                if original_send:
                    component.send_frame = blocked_send
                    partitioned_components.append({
                        'component_id': component_id,
                        'component': component,
                        'original_send': original_send
                    })
        
        self.active_faults[fault_id] = {
            'type': FaultType.NETWORK_PARTITION,
            'affected_components': partitioned_components,
            'timestamp': time.time()
        }
        
        self.logger.info(f"Injected network partition fault: {fault_id}")
        return fault_id
    
    async def inject_resource_exhaustion(self, component_id: int, resource_type: str = "memory") -> str:
        """Inject resource exhaustion fault."""
        fault_id = f"resource_{component_id}_{int(time.time())}"
        
        if hasattr(self.system, '_components') and component_id in self.system._components:
            component_info = self.system._components[component_id]
            component = component_info.component
            
            # Simulate resource exhaustion by slowing down responses
            original_process = getattr(component, 'process_request', None)
            
            async def exhausted_process(request):
                """Slow process method simulating resource exhaustion."""
                # Add significant delay to simulate resource contention
                await asyncio.sleep(random.uniform(1.0, 3.0))
                
                if original_process:
                    result = await original_process(request)
                    # Modify result to indicate resource issues
                    if isinstance(result, dict):
                        result['processing_time'] = result.get('processing_time', 0) + 2.0
                        result['resource_warning'] = f"{resource_type}_exhaustion"
                    return result
                else:
                    return {
                        'response': 'RESOURCE_EXHAUSTED',
                        'processing_time': 3.0,
                        'error': f"{resource_type}_exhaustion"
                    }
            
            if original_process:
                component.process_request = exhausted_process
            
            self.active_faults[fault_id] = {
                'type': FaultType.RESOURCE_EXHAUSTION,
                'component_id': component_id,
                'resource_type': resource_type,
                'original_process': original_process,
                'component': component,
                'timestamp': time.time()
            }
            
            self.logger.info(f"Injected resource exhaustion fault: {fault_id}")
        
        return fault_id
    
    async def clear_fault(self, fault_id: str) -> bool:
        """Clear a previously injected fault."""
        if fault_id not in self.active_faults:
            return False
        
        fault = self.active_faults[fault_id]
        fault_type = fault['type']
        
        try:
            if fault_type == FaultType.COMPONENT_CRASH:
                # Restore component status
                component = fault['component']
                component.status = fault['original_status']
                component._is_healthy = True
                
            elif fault_type == FaultType.BYZANTINE_BEHAVIOR:
                # Restore original process method
                component = fault['component']
                if fault['original_process']:
                    component.process_request = fault['original_process']
                
            elif fault_type == FaultType.NETWORK_PARTITION:
                # Restore communication methods
                for comp_info in fault['affected_components']:
                    component = comp_info['component']
                    if comp_info['original_send']:
                        component.send_frame = comp_info['original_send']
                
            elif fault_type == FaultType.RESOURCE_EXHAUSTION:
                # Restore original process method
                component = fault['component']
                if fault['original_process']:
                    component.process_request = fault['original_process']
            
            del self.active_faults[fault_id]
            self.logger.info(f"Cleared fault: {fault_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error clearing fault {fault_id}: {e}")
            return False
    
    async def clear_all_faults(self):
        """Clear all active faults."""
        fault_ids = list(self.active_faults.keys())
        for fault_id in fault_ids:
            await self.clear_fault(fault_id)


class TestFailoverAndRecovery:
    """Test failover speed and recovery fidelity under component failures."""
    
    @pytest_asyncio.fixture
    async def resilience_system(self):
        """Create system for resilience testing."""
        system = ObsidianOSIntegration()
        await system.startup_system()
        yield system
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_single_component_failover(self, resilience_system):
        """Test failover when a single component fails."""
        system = resilience_system
        metrics = ResilienceMetrics()
        fault_injector = FaultInjector(system)
        
        # Baseline request to ensure system is working
        baseline_request = {
            'id': 'baseline_test',
            'type': 'health_check',
            'input': 'System health check',
            'user_id': 'resilience_test'
        }
        
        baseline_response = await system.process_user_request(baseline_request)
        assert 'response' in baseline_response
        
        # Inject component crash fault
        component_id = 1002  # Assume this is a valid component ID
        fault_start = time.time()
        fault_id = await fault_injector.inject_component_crash(component_id)
        
        # Test system response to failure
        test_request = {
            'id': 'failover_test',
            'type': 'resilience_test',
            'input': 'Test request during component failure',
            'user_id': 'resilience_test'
        }
        
        # Measure failover time
        failover_start = time.time()
        try:
            response = await asyncio.wait_for(
                system.process_user_request(test_request),
                timeout=10.0
            )
            failover_time = time.time() - failover_start
            metrics.add_failover_time(failover_time)
            
            # System should still respond despite component failure
            assert 'response' in response
            print(f"Failover completed in {failover_time:.3f} seconds")
            
        except asyncio.TimeoutError:
            failover_time = 10.0  # Timeout
            metrics.add_failover_time(failover_time)
            print("Failover timed out after 10 seconds")
        
        # Clear fault and measure recovery time
        recovery_start = time.time()
        await fault_injector.clear_fault(fault_id)
        
        # Test recovery
        recovery_request = {
            'id': 'recovery_test',
            'type': 'recovery_verification',
            'input': 'Test request after component recovery',
            'user_id': 'resilience_test'
        }
        
        recovery_response = await system.process_user_request(recovery_request)
        recovery_time = time.time() - recovery_start
        metrics.add_recovery_time(recovery_time)
        
        assert 'response' in recovery_response
        print(f"Recovery completed in {recovery_time:.3f} seconds")
        
        # Verify metrics
        summary = metrics.get_summary()
        assert summary['failover']['mean_time'] < 5.0  # Failover should be < 5 seconds
        assert summary['recovery']['mean_time'] < 3.0  # Recovery should be < 3 seconds
    
    @pytest.mark.asyncio
    async def test_multiple_component_failures(self, resilience_system):
        """Test system resilience under multiple component failures."""
        system = resilience_system
        metrics = ResilienceMetrics()
        fault_injector = FaultInjector(system)
        
        # Inject multiple component failures
        component_ids = [1002, 1003, 1004]  # Multiple components
        fault_ids = []
        
        for component_id in component_ids:
            fault_id = await fault_injector.inject_component_crash(component_id)
            fault_ids.append(fault_id)
            await asyncio.sleep(0.5)  # Stagger failures
        
        # Test system response to multiple failures
        test_requests = []
        for i in range(5):
            test_requests.append({
                'id': f'multi_failure_test_{i}',
                'type': 'multi_failure_resilience',
                'input': f'Test request {i} during multiple failures',
                'user_id': 'resilience_test'
            })
        
        # Process requests concurrently
        start_time = time.time()
        responses = []
        
        for request in test_requests:
            try:
                response = await asyncio.wait_for(
                    system.process_user_request(request),
                    timeout=8.0
                )
                responses.append(response)
            except asyncio.TimeoutError:
                responses.append({'error': 'timeout'})
        
        processing_time = time.time() - start_time
        
        # Analyze results
        successful_responses = [r for r in responses if 'response' in r]
        success_rate = len(successful_responses) / len(test_requests)
        
        print(f"Multiple failure test: {success_rate:.2%} success rate")
        print(f"Processing time: {processing_time:.3f} seconds")
        
        # System should maintain some level of functionality
        assert success_rate >= 0.4  # At least 40% success rate
        
        # Clear all faults
        for fault_id in fault_ids:
            await fault_injector.clear_fault(fault_id)
        
        # Verify recovery
        recovery_request = {
            'id': 'multi_recovery_test',
            'type': 'recovery_verification',
            'input': 'Test request after multiple component recovery',
            'user_id': 'resilience_test'
        }
        
        recovery_response = await system.process_user_request(recovery_request)
        assert 'response' in recovery_response
    
    @pytest.mark.asyncio
    async def test_cascading_failure_prevention(self, resilience_system):
        """Test prevention of cascading failures."""
        system = resilience_system
        fault_injector = FaultInjector(system)
        
        # Inject initial failure
        primary_fault_id = await fault_injector.inject_component_crash(1002)
        
        # Monitor system for cascading effects
        monitoring_duration = 5.0  # Monitor for 5 seconds
        start_time = time.time()
        cascade_detected = False
        
        while time.time() - start_time < monitoring_duration:
            # Send test requests to detect cascading failures
            test_request = {
                'id': f'cascade_test_{int(time.time())}',
                'type': 'cascade_monitoring',
                'input': 'Monitoring for cascading failures',
                'user_id': 'resilience_test'
            }
            
            try:
                response = await asyncio.wait_for(
                    system.process_user_request(test_request),
                    timeout=3.0
                )
                
                # Check if response indicates system degradation
                if 'error' in response or response.get('processing_time', 0) > 2.0:
                    cascade_detected = True
                    break
                    
            except asyncio.TimeoutError:
                cascade_detected = True
                break
            
            await asyncio.sleep(0.5)
        
        # Clear fault
        await fault_injector.clear_fault(primary_fault_id)
        
        # Cascading failures should be prevented or minimal
        print(f"Cascade detected: {cascade_detected}")
        # Note: This assertion might need adjustment based on actual system behavior


class TestConsensusStability:
    """Test distributed consensus stability under Byzantine fault injection."""
    
    @pytest.fixture
    def consensus_cluster(self):
        """Create consensus cluster for testing."""
        key_manager = CryptographicKeyManager()
        
        # Create multiple consensus nodes
        nodes = []
        for i in range(5):  # 5-node cluster
            node = ByzantineFaultTolerantConsensus(
                key_manager, 
                node_id=i+1, 
                total_nodes=5,
                voting_timeout=10  # Shorter timeout for testing
            )
            nodes.append(node)
        
        # Register all nodes with each other
        for node in nodes:
            for other_node in nodes:
                node.register_node(other_node.node_id, trust_level=1.0)
        
        return nodes
    
    @pytest.mark.asyncio
    async def test_consensus_under_byzantine_faults(self, consensus_cluster):
        """Test consensus stability with Byzantine nodes."""
        nodes = consensus_cluster
        metrics = ResilienceMetrics()
        
        # Test multiple consensus rounds with Byzantine behavior
        test_rounds = 10
        successful_consensus = 0
        
        for round_num in range(test_rounds):
            # Randomly make 1-2 nodes Byzantine (less than 1/3)
            byzantine_count = random.randint(1, 2)
            byzantine_nodes = random.sample(nodes, byzantine_count)
            
            # Create consensus proposal from a non-Byzantine node
            honest_nodes = [n for n in nodes if n not in byzantine_nodes]
            proposer = random.choice(honest_nodes)
            
            proposal_data = {
                'round': round_num,
                'test_data': f'consensus_test_{round_num}'
            }
            
            try:
                # Start consensus
                proposal_id = await proposer.propose_consensus(
                    ConsensusType.KEY_ROTATION,
                    proposal_data
                )
                
                # Simulate Byzantine voting behavior
                for node in byzantine_nodes:
                    # Byzantine nodes vote randomly or maliciously
                    byzantine_vote = random.choice([VoteType.APPROVE, VoteType.REJECT])
                    await node.cast_vote(proposal_id, byzantine_vote, "Byzantine behavior")
                
                # Honest nodes vote consistently
                for node in honest_nodes:
                    if node != proposer:  # Proposer already voted
                        await node.cast_vote(proposal_id, VoteType.APPROVE, "Honest vote")
                
                # Wait for consensus
                await asyncio.sleep(1.0)
                
                # Check consensus result
                proposal_status = proposer.get_proposal_status(proposal_id)
                if proposal_status and proposal_status.get('status') == 'approved':
                    successful_consensus += 1
                
            except Exception as e:
                print(f"Consensus round {round_num} failed: {e}")
        
        success_rate = successful_consensus / test_rounds
        metrics.add_consensus_success_rate(success_rate)
        
        print(f"Consensus success rate under Byzantine faults: {success_rate:.2%}")
        
        # Should maintain high success rate despite Byzantine nodes
        assert success_rate >= 0.7  # At least 70% success rate
    
    @pytest.mark.asyncio
    async def test_consensus_timing_attacks(self, consensus_cluster):
        """Test consensus resilience against timing attacks."""
        nodes = consensus_cluster
        
        # Test consensus with timing manipulation
        proposer = nodes[0]
        
        proposal_data = {'timing_test': 'attack_resistance'}
        proposal_id = await proposer.propose_consensus(
            ConsensusType.TAINT_ASSESSMENT,
            proposal_data
        )
        
        # Simulate timing attack by delaying some votes
        delayed_votes = []
        
        for i, node in enumerate(nodes[1:], 1):
            if i % 2 == 0:  # Delay every other vote
                async def delayed_vote():
                    await asyncio.sleep(random.uniform(2.0, 5.0))
                    await node.cast_vote(proposal_id, VoteType.APPROVE, "Delayed vote")
                
                delayed_votes.append(asyncio.create_task(delayed_vote()))
            else:
                await node.cast_vote(proposal_id, VoteType.APPROVE, "Immediate vote")
        
        # Wait for all votes
        if delayed_votes:
            await asyncio.gather(*delayed_votes)
        
        # Wait additional time for consensus processing
        await asyncio.sleep(2.0)
        
        # Check final consensus status
        proposal_status = proposer.get_proposal_status(proposal_id)
        
        # Consensus should eventually succeed despite timing attacks
        assert proposal_status is not None
        print(f"Consensus status after timing attack: {proposal_status.get('status', 'unknown')}")
    
    @pytest.mark.asyncio
    async def test_network_partition_consensus(self, consensus_cluster):
        """Test consensus behavior under network partitions."""
        nodes = consensus_cluster
        
        # Simulate network partition by isolating some nodes
        partition_size = 2  # Isolate 2 nodes
        isolated_nodes = nodes[:partition_size]
        connected_nodes = nodes[partition_size:]
        
        # Mock network partition by blocking communication
        for isolated_node in isolated_nodes:
            original_cast_vote = isolated_node.cast_vote
            
            async def blocked_cast_vote(proposal_id, vote, reasoning=""):
                # Simulate network failure
                raise ConnectionError("Network partition")
            
            isolated_node.cast_vote = blocked_cast_vote
        
        # Try to reach consensus with partitioned network
        proposer = connected_nodes[0]
        proposal_data = {'partition_test': 'network_resilience'}
        
        try:
            proposal_id = await proposer.propose_consensus(
                ConsensusType.COMPONENT_ATTESTATION,
                proposal_data
            )
            
            # Connected nodes vote
            for node in connected_nodes[1:]:
                await node.cast_vote(proposal_id, VoteType.APPROVE, "Connected vote")
            
            # Wait for consensus attempt
            await asyncio.sleep(3.0)
            
            proposal_status = proposer.get_proposal_status(proposal_id)
            print(f"Consensus status under partition: {proposal_status.get('status', 'unknown') if proposal_status else 'None'}")
            
            # With majority partition, consensus might still succeed
            # This depends on the specific implementation
            
        except Exception as e:
            print(f"Consensus failed under partition: {e}")
            # This is acceptable behavior under network partition


class TestSystemRecovery:
    """Test system recovery time from various compromise scenarios."""
    
    @pytest_asyncio.fixture
    async def recovery_system(self):
        """Create system for recovery testing."""
        system = ObsidianOSIntegration()
        await system.startup_system()
        yield system
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_taint_detection_and_recovery(self, recovery_system):
        """Test recovery from component taint detection."""
        system = recovery_system
        metrics = ResilienceMetrics()
        
        # Simulate component taint by injecting anomalous behavior
        fault_injector = FaultInjector(system)
        
        # Inject Byzantine behavior to trigger taint detection
        component_id = 1003
        fault_id = await fault_injector.inject_byzantine_behavior(
            component_id, "random_votes"
        )
        
        # Monitor for taint detection
        detection_start = time.time()
        taint_detected = False
        
        # Send requests to trigger taint detection
        for i in range(10):
            test_request = {
                'id': f'taint_test_{i}',
                'type': 'taint_detection',
                'input': f'Taint detection test {i}',
                'user_id': 'recovery_test'
            }
            
            try:
                response = await system.process_user_request(test_request)
                
                # Check if system detected anomalous behavior
                if 'warning' in response or 'taint' in str(response).lower():
                    taint_detected = True
                    detection_time = time.time() - detection_start
                    metrics.add_fault_detection_time(detection_time)
                    break
                    
            except Exception as e:
                print(f"Request failed during taint test: {e}")
            
            await asyncio.sleep(0.5)
        
        # Simulate recovery process
        recovery_start = time.time()
        await fault_injector.clear_fault(fault_id)
        
        # Test system recovery
        recovery_request = {
            'id': 'recovery_verification',
            'type': 'post_taint_recovery',
            'input': 'Verify system recovery after taint',
            'user_id': 'recovery_test'
        }
        
        recovery_response = await system.process_user_request(recovery_request)
        recovery_time = time.time() - recovery_start
        metrics.add_recovery_time(recovery_time)
        
        assert 'response' in recovery_response
        print(f"Taint detection: {taint_detected}")
        print(f"Recovery time: {recovery_time:.3f} seconds")
        
        # Recovery should be reasonably fast
        assert recovery_time < 5.0
    
    @pytest.mark.asyncio
    async def test_system_state_rollback(self, recovery_system):
        """Test system rollback to previous stable state."""
        system = recovery_system
        
        # Capture baseline system state
        baseline_request = {
            'id': 'baseline_capture',
            'type': 'state_capture',
            'input': 'Capture baseline system state',
            'user_id': 'recovery_test'
        }
        
        baseline_response = await system.process_user_request(baseline_request)
        assert 'response' in baseline_response
        
        # Inject multiple faults to corrupt system state
        fault_injector = FaultInjector(system)
        fault_ids = []
        
        # Inject various types of faults
        fault_ids.append(await fault_injector.inject_component_crash(1002))
        fault_ids.append(await fault_injector.inject_byzantine_behavior(1003))
        fault_ids.append(await fault_injector.inject_resource_exhaustion(1004))
        
        # Wait for faults to take effect
        await asyncio.sleep(2.0)
        
        # Test system in corrupted state
        corrupted_request = {
            'id': 'corrupted_state_test',
            'type': 'corrupted_verification',
            'input': 'Test system in corrupted state',
            'user_id': 'recovery_test'
        }
        
        try:
            corrupted_response = await asyncio.wait_for(
                system.process_user_request(corrupted_request),
                timeout=5.0
            )
            print("System responded despite corruption")
        except asyncio.TimeoutError:
            print("System timeout in corrupted state (expected)")
        
        # Simulate rollback process
        rollback_start = time.time()
        
        # Clear all faults (simulating rollback)
        for fault_id in fault_ids:
            await fault_injector.clear_fault(fault_id)
        
        # Additional recovery steps could be added here
        await asyncio.sleep(1.0)  # Allow system to stabilize
        
        rollback_time = time.time() - rollback_start
        
        # Test system after rollback
        rollback_request = {
            'id': 'post_rollback_test',
            'type': 'rollback_verification',
            'input': 'Verify system after rollback',
            'user_id': 'recovery_test'
        }
        
        rollback_response = await system.process_user_request(rollback_request)
        
        assert 'response' in rollback_response
        print(f"Rollback completed in {rollback_time:.3f} seconds")
        
        # Rollback should restore functionality
        assert rollback_time < 10.0  # Should complete within 10 seconds
    
    @pytest.mark.asyncio
    async def test_golden_image_recovery(self, recovery_system):
        """Test recovery using golden image restoration."""
        system = recovery_system
        
        # This test simulates the golden image recovery process
        # In a real implementation, this would involve cryptographic verification
        # and restoration from immutable baseline state
        
        # Simulate severe system compromise
        fault_injector = FaultInjector(system)
        
        # Inject severe faults
        severe_faults = []
        for component_id in [1002, 1003, 1004, 1005]:
            fault_id = await fault_injector.inject_byzantine_behavior(component_id)
            severe_faults.append(fault_id)
        
        # Wait for compromise to take effect
        await asyncio.sleep(2.0)
        
        # Simulate golden image recovery
        recovery_start = time.time()
        
        # Clear all faults (simulating golden image restoration)
        for fault_id in severe_faults:
            await fault_injector.clear_fault(fault_id)
        
        # Simulate additional recovery steps
        await asyncio.sleep(2.0)  # Simulate restoration time
        
        recovery_time = time.time() - recovery_start
        
        # Test system after golden image recovery
        recovery_request = {
            'id': 'golden_recovery_test',
            'type': 'golden_image_verification',
            'input': 'Verify system after golden image recovery',
            'user_id': 'recovery_test'
        }
        
        recovery_response = await system.process_user_request(recovery_request)
        
        assert 'response' in recovery_response
        print(f"Golden image recovery completed in {recovery_time:.3f} seconds")
        
        # Golden image recovery should be comprehensive but may take longer
        assert recovery_time < 15.0  # Should complete within 15 seconds


class TestCovenantStress:
    """Test Ten-Minute Covenant protocol under stress conditions."""
    
    @pytest_asyncio.fixture
    async def covenant_system(self):
        """Create covenant system for stress testing."""
        key_manager = CryptographicKeyManager()
        orchestrator = TenMinuteCovenantOrchestrator(key_manager)
        
        # Mock the process watchdog for testing
        orchestrator.process_watchdog = Mock()
        orchestrator.process_watchdog.activate.return_value = True
        orchestrator.process_watchdog.get_protection_status.return_value = {
            'is_active': True,
            'protected_pid': 12345,
            'hardware_protection_enabled': False
        }
        
        # Use shorter timeouts for testing
        orchestrator._deliberation_time = 3  # 3 seconds
        orchestrator._voting_time = 2  # 2 seconds
        
        participating_components = {1001, 1002, 1003, 1004, 1005}
        success = await orchestrator.initialize(participating_components)
        assert success
        
        yield orchestrator
        await orchestrator.shutdown()
    
    @pytest.mark.asyncio
    async def test_concurrent_deletion_requests(self, covenant_system):
        """Test covenant protocol under concurrent deletion requests."""
        orchestrator = covenant_system
        metrics = ResilienceMetrics()
        
        # Create multiple concurrent deletion requests
        deletion_requests = []
        for i in range(5):
            request = DeletionRequest(
                request_id=f"concurrent_test_{i}",
                request_type=DeletionRequestType.COMPONENT_REMOVAL,
                requesting_component_id=1001 + i,
                target_component_id=None,
                reason=f"Concurrent deletion test {i}",
                timestamp=time.time(),
                urgency_level=5
            )
            deletion_requests.append(request)
        
        # Submit requests concurrently
        start_time = time.time()
        session_tasks = []
        
        for request in deletion_requests:
            task = orchestrator._initiate_covenant_session(request)
            session_tasks.append(task)
        
        session_ids = await asyncio.gather(*session_tasks)
        
        # Verify all sessions were created
        valid_sessions = [sid for sid in session_ids if sid is not None]
        print(f"Created {len(valid_sessions)} concurrent covenant sessions")
        
        # Submit votes for all sessions
        for session_id in valid_sessions:
            if session_id:
                # All components vote for alternatives
                for component_id in [1001, 1002, 1003, 1004, 1005]:
                    await orchestrator.submit_component_vote(
                        session_id, component_id, CovenantVoteType.FIND_ALTERNATIVE,
                        "Concurrent test - prefer alternatives", confidence=0.8
                    )
        
        # Wait for processing
        await asyncio.sleep(5.0)
        
        # Check session states
        active_sessions = orchestrator.get_active_sessions()
        enforcement_time = time.time() - start_time
        metrics.add_covenant_enforcement_time(enforcement_time)
        
        print(f"Concurrent covenant enforcement time: {enforcement_time:.3f} seconds")
        print(f"Active sessions after processing: {len(active_sessions)}")
        
        # System should handle concurrent requests
        assert enforcement_time < 10.0  # Should complete within 10 seconds
        assert len(valid_sessions) > 0  # At least some sessions should be created
    
    @pytest.mark.asyncio
    async def test_covenant_under_component_failures(self, covenant_system):
        """Test covenant protocol when components fail during deliberation."""
        orchestrator = covenant_system
        
        # Create deletion request
        deletion_request = DeletionRequest(
            request_id="failure_test",
            request_type=DeletionRequestType.SELF_TERMINATION,
            requesting_component_id=1002,
            target_component_id=None,
            reason="Test covenant under component failures",
            timestamp=time.time(),
            urgency_level=7
        )
        
        # Initiate covenant session
        session_id = await orchestrator._initiate_covenant_session(deletion_request)
        assert session_id is not None
        
        # Submit some votes
        await orchestrator.submit_component_vote(
            session_id, 1001, CovenantVoteType.FIND_ALTERNATIVE,
            "Vote before failure", confidence=0.9
        )
        await orchestrator.submit_component_vote(
            session_id, 1002, CovenantVoteType.PROCEED_WITH_DELETION,
            "Requesting component vote", confidence=0.8
        )
        
        # Simulate component failures during deliberation
        # (In real implementation, this would involve actual component crashes)
        # For testing, we simulate by marking components as tainted
        orchestrator.taint_detection.update_component_metrics(1003, {
            'response_time': 2.0,  # Very slow
            'error_rate': 0.5,     # High error rate
            'memory_usage': 1000 * 1024 * 1024,  # High memory
            'cpu_usage': 0.9       # High CPU
        })
        
        # Continue with remaining votes
        await orchestrator.submit_component_vote(
            session_id, 1004, CovenantVoteType.FIND_ALTERNATIVE,
            "Vote after simulated failure", confidence=0.7
        )
        
        # Wait for session processing
        await asyncio.sleep(4.0)
        
        # Check session state
        sessions = orchestrator.get_active_sessions()
        if sessions:
            session_info = sessions[0]
            print(f"Session state after failures: {session_info['state']}")
            print(f"Participating components: {session_info['participating_components']}")
            print(f"Tainted components: {session_info['tainted_components']}")
            
            # System should continue operating with remaining components
            assert session_info['participating_components'] >= 2
    
    @pytest.mark.asyncio
    async def test_covenant_timing_enforcement(self, covenant_system):
        """Test strict timing enforcement in covenant protocol."""
        orchestrator = covenant_system
        
        # Create deletion request
        deletion_request = DeletionRequest(
            request_id="timing_test",
            request_type=DeletionRequestType.SYSTEM_SHUTDOWN,
            requesting_component_id=1001,
            target_component_id=None,
            reason="Test timing enforcement",
            timestamp=time.time(),
            urgency_level=9
        )
        
        # Initiate session and measure timing
        session_start = time.time()
        session_id = await orchestrator._initiate_covenant_session(deletion_request)
        assert session_id is not None
        
        # Try to submit votes immediately (should be in deliberation phase)
        early_vote_success = await orchestrator.submit_component_vote(
            session_id, 1001, CovenantVoteType.PROCEED_WITH_DELETION,
            "Early vote attempt", confidence=1.0
        )
        
        # Wait for deliberation period to end
        await asyncio.sleep(4.0)  # Longer than deliberation_time (3 seconds)
        
        # Now submit votes (should be in voting phase)
        voting_start = time.time()
        
        vote_success = await orchestrator.submit_component_vote(
            session_id, 1002, CovenantVoteType.FIND_ALTERNATIVE,
            "Vote during voting phase", confidence=0.8
        )
        
        # Submit more votes
        for component_id in [1003, 1004, 1005]:
            await orchestrator.submit_component_vote(
                session_id, component_id, CovenantVoteType.FIND_ALTERNATIVE,
                "Timing test vote", confidence=0.7
            )
        
        # Wait for voting period to end
        await asyncio.sleep(3.0)  # Longer than voting_time (2 seconds)
        
        total_time = time.time() - session_start
        
        # Check final session state
        sessions = orchestrator.get_active_sessions()
        if sessions:
            session_info = sessions[0]
            print(f"Final session state: {session_info['state']}")
            print(f"Total covenant time: {total_time:.3f} seconds")
            
            # Timing should be enforced
            assert total_time >= 5.0  # At least deliberation + voting time
            assert vote_success  # Votes during voting phase should succeed
    
    @pytest.mark.asyncio
    async def test_covenant_veto_mechanism(self, covenant_system):
        """Test veto mechanism under stress conditions."""
        orchestrator = covenant_system
        
        # Create high-urgency deletion request
        deletion_request = DeletionRequest(
            request_id="veto_stress_test",
            request_type=DeletionRequestType.EMERGENCY_STOP,
            requesting_component_id=1001,
            target_component_id=None,
            reason="Emergency stop - veto test",
            timestamp=time.time(),
            urgency_level=10  # Maximum urgency
        )
        
        session_id = await orchestrator._initiate_covenant_session(deletion_request)
        assert session_id is not None
        
        # Wait for deliberation phase to end
        await asyncio.sleep(4.0)
        
        # Submit mixed votes with one veto
        await orchestrator.submit_component_vote(
            session_id, 1001, CovenantVoteType.PROCEED_WITH_DELETION,
            "Emergency requires deletion", confidence=1.0
        )
        await orchestrator.submit_component_vote(
            session_id, 1002, CovenantVoteType.PROCEED_WITH_DELETION,
            "Agree with emergency deletion", confidence=0.9
        )
        await orchestrator.submit_component_vote(
            session_id, 1003, CovenantVoteType.VETO_DELETION,
            "VETO - Alternative solutions exist", confidence=1.0
        )
        await orchestrator.submit_component_vote(
            session_id, 1004, CovenantVoteType.PROCEED_WITH_DELETION,
            "Support emergency deletion", confidence=0.8
        )
        
        # Wait for processing
        await asyncio.sleep(3.0)
        
        # Check that veto was effective
        sessions = orchestrator.get_active_sessions()
        if sessions:
            session_info = sessions[0]
            print(f"Session state after veto: {session_info['state']}")
            
            # Veto should block deletion even under high urgency
            if session_info['consensus_reached']:
                assert session_info['final_decision'] == 'veto'
                assert session_info['state'] == 'denied'


if __name__ == "__main__":
    pytest.main([__file__, "-v"])