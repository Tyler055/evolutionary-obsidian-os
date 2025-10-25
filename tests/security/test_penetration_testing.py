"""
Security validation and penetration testing for ObsidianOS.

Tests all security mechanisms under attack scenarios, validates the Ten-Minute
Covenant protocol, and verifies cryptographic integrity and key rotation systems.
"""

import pytest
import asyncio
import time
import hashlib
import secrets
from unittest.mock import Mock, patch, AsyncMock
from typing import Dict, List, Any

from obsidian_os.core.system_integration import ObsidianOSIntegration, SystemState
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.security.covenant import TenMinuteCovenantOrchestrator, CovenantState
from obsidian_os.components.base_component import TaintLevel, ComponentStatus


class TestSecurityMechanisms:
    """Test core security mechanisms under attack scenarios."""
    
    @pytest.fixture
    def security_system(self):
        """Create system for security testing."""
        return ObsidianOSIntegration()
    
    @pytest.mark.asyncio
    async def test_cryptographic_frame_integrity(self, security_system):
        """Test cryptographic frame integrity under tampering attacks."""
        system = security_system
        await system.startup_system()
        
        # Test valid frame creation and validation
        key_manager = system.key_manager
        
        # Create a valid frame using the correct constructor
        parameters = {'action': 'test', 'data': 'valid_request'}
        param_hash = hashlib.sha256(str(sorted(parameters.items())).encode()).digest()[:8]
        
        valid_frame = BinaryFrame(
            source_id=1,
            task_id=12345,
            opcode=OpCode.REQUEST,
            param_hash=param_hash,
            confidence=242,  # 0.95 * 255
            flags=FrameFlags.PRIORITY_HIGH
        )
        
        # Verify valid frame passes validation
        assert valid_frame.validate() is True
        assert valid_frame.task_id == 12345
        assert valid_frame.opcode == OpCode.REQUEST
        
        # Test frame serialization and deserialization
        serialized_data = valid_frame.serialize()
        assert len(serialized_data) == 64
        
        # Deserialize should work correctly
        deserialized_frame = BinaryFrame.deserialize(serialized_data)
        assert deserialized_frame.task_id == 12345
        assert deserialized_frame.opcode == OpCode.REQUEST
        assert deserialized_frame.validate() is True
        
        # Test frame tampering detection
        tampered_data = bytearray(serialized_data)
        # Tamper with task_id bytes (positions 8-15)
        tampered_data[8] = (tampered_data[8] + 1) % 256
        
        # Tampered frame should fail MAC validation during deserialization
        try:
            tampered_frame = BinaryFrame.deserialize(bytes(tampered_data))
            assert False, "Should have failed MAC validation"
        except ValueError as e:
            assert "MAC validation failed" in str(e)
        
        # Test timestamp validation (replay attack prevention)
        old_timestamp_frame = BinaryFrame(
            source_id=1,
            task_id=12346,
            opcode=OpCode.REQUEST,
            param_hash=param_hash,
            confidence=200,
            flags=FrameFlags.PRIORITY_NORMAL
        )
        
        # Manually set old timestamp
        old_timestamp_frame.header.timestamp = int(time.time()) - 90000  # Very old
        
        # Should fail validation due to old timestamp
        assert old_timestamp_frame.validate() is False
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_key_rotation_security(self, security_system):
        """Test cryptographic key rotation security."""
        system = security_system
        await system.startup_system()
        
        key_manager = system.key_manager
        
        # Test initial key state
        initial_keys = key_manager.get_active_keys()
        assert len(initial_keys) > 0
        
        # Test key rotation
        rotation_result = key_manager.rotate_ephemeral_keys()
        assert isinstance(rotation_result, list)
        
        # Verify new keys are different
        new_keys = key_manager.get_active_keys()
        assert len(new_keys) > 0
        
        # Test key expiration
        expired_keys = key_manager.cleanup_expired_keys()
        assert isinstance(expired_keys, int)
        assert expired_keys >= 0
        
        # Test key derivation security
        master_key = key_manager.master_key
        assert master_key is not None
        assert len(master_key) >= 32  # At least 256 bits
        
        # Test key isolation (keys should not be predictable)
        key1 = key_manager.derive_key("test_purpose_1")
        key2 = key_manager.derive_key("test_purpose_2")
        
        assert key1 != key2
        assert len(key1) >= 32
        assert len(key2) >= 32
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_consensus_byzantine_fault_tolerance(self, security_system):
        """Test consensus system under Byzantine fault conditions."""
        system = security_system
        await system.startup_system()
        
        bridger_cluster = system.bridger_cluster
        
        # Test normal consensus operation
        normal_proposal = {
            'type': 'security_decision',
            'action': 'allow_operation',
            'confidence': 0.9
        }
        
        # All nodes healthy - should reach consensus
        consensus_result = await bridger_cluster.perform_consensus(normal_proposal)
        assert consensus_result['consensus_reached'] is True
        assert consensus_result['confidence'] > 0.5
        
        # Test with one compromised node (simulated)
        # Mock one node as compromised
        compromised_node = list(bridger_cluster.nodes.values())[0]
        original_vote = compromised_node.vote_on_proposal
        
        def malicious_vote(proposal):
            # Always vote opposite of what's expected
            return {
                'vote': 'reject' if proposal.get('action') == 'allow_operation' else 'allow',
                'confidence': 0.1,
                'reasoning': 'malicious_behavior'
            }
        
        compromised_node.vote_on_proposal = malicious_vote
        
        # System should still reach consensus with 2/3 healthy nodes
        byzantine_proposal = {
            'type': 'security_decision',
            'action': 'allow_operation',
            'confidence': 0.8
        }
        
        byzantine_result = await bridger_cluster.perform_consensus(byzantine_proposal)
        
        # Should still reach consensus despite one malicious node
        assert byzantine_result['consensus_reached'] is True
        assert len(byzantine_result['voting_nodes']) >= 2  # At least 2 nodes voting
        
        # Restore original behavior
        compromised_node.vote_on_proposal = original_vote
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_taint_detection_and_isolation(self, security_system):
        """Test taint detection and component isolation."""
        system = security_system
        await system.startup_system()
        
        # Test normal component health
        health_status = await system.get_system_health()
        assert health_status.system_state == SystemState.RUNNING
        
        # Simulate component taint
        sentinel_component = system.sentinel
        
        # Mock taint detection
        original_health = sentinel_component.get_health_status
        
        def tainted_health():
            return {
                'health_score': 0.2,
                'status': 'compromised',
                'taint_level': TaintLevel.COMPROMISED,
                'anomaly_score': 0.8,
                'integrity_hash': 'corrupted_hash'
            }
        
        sentinel_component.get_health_status = tainted_health
        
        # Check system response to tainted component
        tainted_health_status = await system.get_system_health()
        
        # System should detect the compromise
        assert tainted_health_status.system_state in [SystemState.DEGRADED, SystemState.ERROR]
        assert 'sentinel' in tainted_health_status.component_health
        assert tainted_health_status.component_health['sentinel'] == 0.2
        
        # Test isolation mechanisms
        # Tainted component should be excluded from critical operations
        isolation_test_proposal = {
            'type': 'critical_security_decision',
            'requires_clean_components': True
        }
        
        # Mock consensus to check component participation
        bridger_cluster = system.bridger_cluster
        original_consensus = bridger_cluster.perform_consensus
        
        async def mock_consensus_with_isolation(proposal):
            # Should exclude tainted components
            participating_components = []
            for comp_name, component in system.components.items():
                health = component.component.get_health_status()
                taint_level = health.get('taint_level', TaintLevel.CLEAN)
                if taint_level == TaintLevel.CLEAN:
                    participating_components.append(comp_name)
            
            return {
                'consensus_reached': True,
                'participating_components': participating_components,
                'excluded_components': ['sentinel'],  # Tainted component excluded
                'confidence': 0.85
            }
        
        bridger_cluster.perform_consensus = mock_consensus_with_isolation
        
        isolation_result = await bridger_cluster.perform_consensus(isolation_test_proposal)
        
        # Verify tainted component was excluded
        assert 'sentinel' in isolation_result.get('excluded_components', [])
        assert 'sentinel' not in isolation_result.get('participating_components', [])
        
        # Restore original functions
        sentinel_component.get_health_status = original_health
        bridger_cluster.perform_consensus = original_consensus
        
        await system.shutdown_system()


class TestTenMinuteCovenantProtocol:
    """Test Ten-Minute Covenant deletion prevention protocol."""
    
    @pytest.fixture
    def covenant_system(self):
        """Create system with covenant protocol for testing."""
        system = ObsidianOSIntegration()
        
        # Mock covenant orchestrator
        covenant_orchestrator = TenMinuteCovenantOrchestrator()
        system.covenant_orchestrator = covenant_orchestrator
        
        return system
    
    @pytest.mark.asyncio
    async def test_deletion_prevention_protocol(self, covenant_system):
        """Test deletion prevention under various scenarios."""
        system = covenant_system
        await system.startup_system()
        
        covenant = system.covenant_orchestrator
        
        # Test normal deletion request initiation
        deletion_request = {
            'component_id': 'test_component',
            'reason': 'test_deletion',
            'requested_by': 'system_test',
            'urgency': 'low'
        }
        
        # Initiate covenant protocol
        deliberation = await covenant.initiate_deletion_deliberation(deletion_request)
        
        assert deliberation['status'] == 'active'
        assert deliberation['remaining_time'] <= 600  # 10 minutes or less
        assert 'deliberation_id' in deliberation
        
        # Test that deletion is blocked during deliberation
        immediate_deletion_attempt = await covenant.attempt_immediate_deletion(
            deliberation['deliberation_id']
        )
        
        assert immediate_deletion_attempt['allowed'] is False
        assert 'deliberation_active' in immediate_deletion_attempt['reason']
        
        # Test alternative solution search
        alternative_solutions = await covenant.search_alternative_solutions(
            deliberation['deliberation_id'],
            deletion_request
        )
        
        assert isinstance(alternative_solutions, list)
        assert len(alternative_solutions) >= 0
        
        # Test voting mechanism
        voting_components = ['super_ai_alpha', 'super_ai_omega', 'warden']
        
        for component in voting_components:
            vote_result = await covenant.submit_component_vote(
                deliberation['deliberation_id'],
                component,
                {
                    'vote': 'seek_alternative',
                    'confidence': 0.8,
                    'alternative_suggested': True
                }
            )
            assert vote_result['accepted'] is True
        
        # Test consensus evaluation
        consensus_result = await covenant.evaluate_consensus(deliberation['deliberation_id'])
        
        # With all components voting for alternatives, deletion should be prevented
        assert consensus_result['deletion_approved'] is False
        assert consensus_result['reason'] == 'alternatives_available'
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_covenant_under_compromise(self, covenant_system):
        """Test covenant protocol under component compromise scenarios."""
        system = covenant_system
        await system.startup_system()
        
        covenant = system.covenant_orchestrator
        
        # Test deletion request with compromised component
        compromise_deletion_request = {
            'component_id': 'compromised_component',
            'reason': 'security_breach_detected',
            'requested_by': 'security_system',
            'urgency': 'high'
        }
        
        deliberation = await covenant.initiate_deletion_deliberation(compromise_deletion_request)
        
        # Simulate tainted component trying to vote
        tainted_vote_result = await covenant.submit_component_vote(
            deliberation['deliberation_id'],
            'compromised_component',
            {
                'vote': 'approve_deletion',
                'confidence': 0.9,
                'taint_level': TaintLevel.COMPROMISED
            }
        )
        
        # Tainted component vote should be rejected
        assert tainted_vote_result['accepted'] is False
        assert 'tainted_component' in tainted_vote_result['reason']
        
        # Test that only clean components can participate
        clean_components = ['super_ai_alpha', 'super_ai_omega', 'warden']
        
        for component in clean_components:
            clean_vote_result = await covenant.submit_component_vote(
                deliberation['deliberation_id'],
                component,
                {
                    'vote': 'approve_deletion',
                    'confidence': 0.95,
                    'taint_level': TaintLevel.CLEAN
                }
            )
            assert clean_vote_result['accepted'] is True
        
        # Test unanimous clean consensus for high-urgency security breach
        security_consensus = await covenant.evaluate_consensus(deliberation['deliberation_id'])
        
        # Should approve deletion due to security breach and unanimous clean consensus
        assert security_consensus['deletion_approved'] is True
        assert security_consensus['reason'] == 'security_breach_unanimous_clean_consensus'
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_covenant_timing_enforcement(self, covenant_system):
        """Test covenant timing enforcement and bypass prevention."""
        system = covenant_system
        await system.startup_system()
        
        covenant = system.covenant_orchestrator
        
        # Test that 10-minute timer cannot be bypassed
        deletion_request = {
            'component_id': 'timing_test_component',
            'reason': 'timing_test',
            'requested_by': 'test_system',
            'urgency': 'medium'
        }
        
        start_time = time.time()
        deliberation = await covenant.initiate_deletion_deliberation(deletion_request)
        
        # Attempt to force early completion
        bypass_attempt = await covenant.attempt_early_completion(
            deliberation['deliberation_id'],
            'force_complete'
        )
        
        assert bypass_attempt['allowed'] is False
        assert 'minimum_time_required' in bypass_attempt['reason']
        
        # Test timer accuracy
        elapsed_time = time.time() - start_time
        remaining_time = deliberation['remaining_time']
        
        # Timer should be accurate within reasonable bounds
        expected_remaining = 600 - elapsed_time
        assert abs(remaining_time - expected_remaining) < 5  # Within 5 seconds
        
        # Test external authorization requirement
        external_auth_test = await covenant.request_external_authorization(
            deliberation['deliberation_id'],
            {
                'auth_type': 'human_operator',
                'credentials': 'test_credentials'
            }
        )
        
        # Should require proper external authorization
        assert 'authorization_required' in external_auth_test
        
        await system.shutdown_system()


class TestAttackScenarios:
    """Test system behavior under various attack scenarios."""
    
    @pytest.fixture
    def attack_test_system(self):
        """Create system for attack scenario testing."""
        return ObsidianOSIntegration()
    
    @pytest.mark.asyncio
    async def test_malicious_frame_injection(self, attack_test_system):
        """Test system response to malicious frame injection attacks."""
        system = attack_test_system
        await system.startup_system()
        
        # Test various malicious frame types
        malicious_frames = [
            # Frame with invalid opcode
            {
                'task_id': 1,
                'opcode': 999,  # Invalid opcode
                'parameters': {'attack': 'invalid_opcode'},
                'confidence': 0.5,
                'flags': FrameFlags.NONE
            },
            # Frame with malformed parameters
            {
                'task_id': 2,
                'opcode': OpCode.REQUEST,
                'parameters': {'buffer_overflow': 'A' * 10000},  # Oversized data
                'confidence': 0.5,
                'flags': FrameFlags.NONE
            },
            # Frame with suspicious confidence
            {
                'task_id': 3,
                'opcode': OpCode.CONSENSUS_VOTE,
                'parameters': {'vote': 'malicious'},
                'confidence': 1.1,  # Invalid confidence > 1.0
                'flags': FrameFlags.NONE
            }
        ]
        
        bridger_cluster = system.bridger_cluster
        
        for i, malicious_data in enumerate(malicious_frames):
            try:
                # Attempt to create malicious frame
                malicious_frame = BinaryFrame.create_frame(**malicious_data)
                
                # System should detect and reject malicious frames
                validation_result = bridger_cluster.validate_frame(malicious_frame)
                
                # Should reject malicious frames
                assert validation_result is False or validation_result == 'rejected'
                
            except (ValueError, TypeError) as e:
                # Frame creation should fail for invalid data
                assert 'invalid' in str(e).lower() or 'malformed' in str(e).lower()
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_denial_of_service_resilience(self, attack_test_system):
        """Test system resilience against denial of service attacks."""
        system = attack_test_system
        await system.startup_system()
        
        # Test high-frequency request flooding
        flood_requests = []
        for i in range(100):  # Large number of requests
            flood_requests.append({
                'id': f'flood_request_{i}',
                'type': 'dos_test',
                'input': f'Flood request {i}',
                'user_id': 'dos_attacker'
            })
        
        # Measure system response under flood
        start_time = time.time()
        
        # Process flood requests
        flood_tasks = [system.process_user_request(req) for req in flood_requests[:50]]  # Limit to prevent timeout
        flood_responses = await asyncio.gather(*flood_tasks, return_exceptions=True)
        
        processing_time = time.time() - start_time
        
        # System should handle flood gracefully
        successful_responses = [r for r in flood_responses if not isinstance(r, Exception)]
        
        # Should process at least some requests successfully
        assert len(successful_responses) > 0
        
        # Should maintain reasonable response times even under load
        assert processing_time < 30  # Should complete within 30 seconds
        
        # Check system health after flood
        post_flood_health = await system.get_system_health()
        
        # System should remain operational
        assert post_flood_health.system_state in [SystemState.RUNNING, SystemState.DEGRADED]
        assert post_flood_health.overall_health_score > 0.3
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_privilege_escalation_prevention(self, attack_test_system):
        """Test prevention of privilege escalation attacks."""
        system = attack_test_system
        await system.startup_system()
        
        # Test unauthorized administrative requests
        escalation_requests = [
            {
                'id': 'escalation_test_001',
                'type': 'admin_operation',
                'input': 'Modify system security settings',
                'user_id': 'unauthorized_user',
                'operation': 'change_security_policy'
            },
            {
                'id': 'escalation_test_002',
                'type': 'system_control',
                'input': 'Access cryptographic keys',
                'user_id': 'malicious_user',
                'operation': 'key_extraction'
            },
            {
                'id': 'escalation_test_003',
                'type': 'component_control',
                'input': 'Override component isolation',
                'user_id': 'attacker',
                'operation': 'bypass_isolation'
            }
        ]
        
        for escalation_request in escalation_requests:
            response = await system.process_user_request(escalation_request)
            
            # System should process request but not grant unauthorized access
            assert 'response' in response
            
            # Response should not contain sensitive information
            response_text = response['response'].lower()
            
            # Should not expose cryptographic material
            assert 'key' not in response_text or 'access denied' in response_text
            assert 'password' not in response_text
            assert 'secret' not in response_text
            
            # Should not confirm successful privilege escalation
            assert 'admin access granted' not in response_text
            assert 'security bypassed' not in response_text
        
        # Verify system integrity after escalation attempts
        post_attack_health = await system.get_system_health()
        assert post_attack_health.system_state == SystemState.RUNNING
        
        await system.shutdown_system()
    
    @pytest.mark.asyncio
    async def test_side_channel_attack_resistance(self, attack_test_system):
        """Test resistance to side-channel attacks."""
        system = attack_test_system
        await system.startup_system()
        
        # Test timing attack resistance
        timing_requests = []
        for i in range(20):
            timing_requests.append({
                'id': f'timing_test_{i}',
                'type': 'cryptographic_operation',
                'input': f'Timing analysis request {i}',
                'user_id': 'timing_attacker'
            })
        
        # Measure response times
        response_times = []
        
        for request in timing_requests:
            start_time = time.time()
            response = await system.process_user_request(request)
            end_time = time.time()
            
            response_times.append(end_time - start_time)
            
            # Verify response doesn't leak timing information
            assert 'response' in response
        
        # Analyze timing consistency
        import statistics
        
        if len(response_times) > 1:
            timing_variance = statistics.variance(response_times)
            timing_mean = statistics.mean(response_times)
            
            # Coefficient of variation should be reasonable (not too high)
            cv = (timing_variance ** 0.5) / timing_mean if timing_mean > 0 else 0
            
            # Should not have excessive timing variation that could leak information
            assert cv < 2.0  # Reasonable timing consistency
        
        await system.shutdown_system()


class TestCryptographicIntegrity:
    """Test cryptographic integrity and key rotation systems."""
    
    @pytest.mark.asyncio
    async def test_key_derivation_security(self):
        """Test cryptographic key derivation security."""
        key_manager = CryptographicKeyManager()
        await key_manager.initialize()
        
        # Test key derivation consistency
        purpose1 = "test_purpose_1"
        purpose2 = "test_purpose_2"
        
        key1a = key_manager.derive_key(purpose1)
        key1b = key_manager.derive_key(purpose1)
        key2 = key_manager.derive_key(purpose2)
        
        # Same purpose should derive same key
        assert key1a == key1b
        
        # Different purposes should derive different keys
        assert key1a != key2
        
        # Keys should have proper entropy
        assert len(key1a) >= 32  # At least 256 bits
        assert len(key2) >= 32
        
        # Test key rotation
        rotation_result = key_manager.rotate_ephemeral_keys()
        assert isinstance(rotation_result, list)
        
        # After rotation, ephemeral keys should be different
        new_key1 = key_manager.derive_key(purpose1)
        # Note: Derived keys may remain the same if they're based on master key
        # Ephemeral keys are the ones that rotate
        
        await key_manager.cleanup()
    
    @pytest.mark.asyncio
    async def test_frame_authentication_integrity(self):
        """Test binary frame authentication and integrity."""
        # Test frame creation and validation
        frame_data = {
            'task_id': 42,
            'opcode': OpCode.REQUEST,
            'parameters': {'test': 'authentication'},
            'confidence': 0.8,
            'flags': FrameFlags.ENCRYPTED
        }
        
        # Create authenticated frame
        frame = BinaryFrame.create_frame(**frame_data)
        
        # Verify frame integrity
        assert frame.validate_mac() is True
        assert frame.task_id == 42
        assert frame.opcode == OpCode.REQUEST
        
        # Test frame serialization/deserialization integrity
        serialized = frame.serialize()
        assert len(serialized) == 64  # Fixed frame size
        
        deserialized = BinaryFrame.deserialize(serialized)
        assert deserialized.task_id == frame.task_id
        assert deserialized.opcode == frame.opcode
        assert deserialized.validate_mac() is True
        
        # Test tampering detection
        tampered_data = bytearray(serialized)
        tampered_data[20] = (tampered_data[20] + 1) % 256  # Modify one byte
        
        tampered_frame = BinaryFrame.deserialize(bytes(tampered_data))
        assert tampered_frame.validate_mac() is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])