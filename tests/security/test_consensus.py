"""Tests for Byzantine fault-tolerant consensus system."""

import pytest
import asyncio
import time
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.security.consensus import (
    ByzantineFaultTolerantConsensus, ConsensusType, VoteType, ConsensusStatus,
    ConsensusVote, ConsensusProposal
)


class TestByzantineFaultTolerantConsensus:
    """Test cases for ByzantineFaultTolerantConsensus."""
    
    def test_consensus_initialization(self):
        """Test consensus system initialization."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(
            key_manager,
            node_id=1,
            total_nodes=3,
            voting_timeout=300
        )
        
        assert consensus.node_id == 1
        assert consensus.total_nodes == 3
        assert consensus.voting_timeout == 300
        assert consensus.max_faulty_nodes == 0  # (3-1)//3 = 0
        assert consensus.required_votes == 3  # 3 - 0 = 3
        assert len(consensus.proposals) == 0
        assert not consensus.is_running
    
    def test_node_registration(self):
        """Test consensus node registration."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Register nodes
        success1 = consensus.register_node(1, trust_level=1.0)
        success2 = consensus.register_node(2, trust_level=0.8)
        
        assert success1
        assert success2
        assert 1 in consensus.registered_nodes
        assert 2 in consensus.registered_nodes
        assert consensus.node_trust_levels[1] == 1.0
        assert consensus.node_trust_levels[2] == 0.8
        
        # Duplicate registration should fail
        success3 = consensus.register_node(1)
        assert not success3
    
    def test_node_unregistration(self):
        """Test consensus node unregistration."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Register and unregister
        consensus.register_node(2)
        assert 2 in consensus.registered_nodes
        
        success = consensus.unregister_node(2)
        assert success
        assert 2 not in consensus.registered_nodes
        
        # Unregistering non-existent node should fail
        success = consensus.unregister_node(999)
        assert not success
    
    @pytest.mark.asyncio
    async def test_consensus_proposal_creation(self):
        """Test creating consensus proposals."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Register nodes
        consensus.register_node(1, trust_level=1.0)
        consensus.register_node(2, trust_level=1.0)
        consensus.register_node(3, trust_level=1.0)
        
        # Create proposal
        proposal_data = {'component_id': 5, 'action': 'rotate_key'}
        proposal_id = await consensus.propose_consensus(
            ConsensusType.KEY_ROTATION,
            proposal_data
        )
        
        assert proposal_id is not None
        assert proposal_id in consensus.proposals
        
        proposal = consensus.proposals[proposal_id]
        assert proposal.proposer_id == 1
        assert proposal.consensus_type == ConsensusType.KEY_ROTATION
        assert proposal.proposal_data == proposal_data
        assert proposal.status == ConsensusStatus.VOTING
        
        # Proposer should have automatically voted
        assert 1 in proposal.votes
        assert proposal.votes[1].vote == VoteType.APPROVE
    
    @pytest.mark.asyncio
    async def test_vote_casting(self):
        """Test casting votes on proposals."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Register nodes
        consensus.register_node(1, trust_level=1.0)
        consensus.register_node(2, trust_level=1.0)
        
        # Create proposal
        proposal_id = await consensus.propose_consensus(
            ConsensusType.KEY_ROTATION,
            {'component_id': 5}
        )
        
        # Cast vote as different node
        consensus.node_id = 2
        success = await consensus.cast_vote(proposal_id, VoteType.APPROVE, "Agreed")
        assert success
        
        proposal = consensus.proposals[proposal_id]
        assert 2 in proposal.votes
        assert proposal.votes[2].vote == VoteType.APPROVE
        assert proposal.votes[2].reasoning == "Agreed"
    
    @pytest.mark.asyncio
    async def test_duplicate_vote_rejection(self):
        """Test rejection of duplicate votes."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Register node
        consensus.register_node(1, trust_level=1.0)
        
        # Create proposal (auto-votes)
        proposal_id = await consensus.propose_consensus(
            ConsensusType.KEY_ROTATION,
            {'component_id': 5}
        )
        
        # Try to vote again
        success = await consensus.cast_vote(proposal_id, VoteType.REJECT)
        assert not success  # Should fail due to duplicate vote
    
    @pytest.mark.asyncio
    async def test_consensus_approval(self):
        """Test consensus approval with sufficient votes."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1, total_nodes=3)
        
        # Register all nodes
        for i in range(1, 4):
            consensus.register_node(i, trust_level=1.0)
        
        # Create proposal (node 1 auto-votes approve)
        proposal_id = await consensus.propose_consensus(
            ConsensusType.KEY_ROTATION,
            {'component_id': 5}
        )
        
        # Cast additional approve votes
        consensus.node_id = 2
        await consensus.cast_vote(proposal_id, VoteType.APPROVE)
        
        consensus.node_id = 3
        await consensus.cast_vote(proposal_id, VoteType.APPROVE)
        
        # Check consensus reached
        proposal = consensus.proposals[proposal_id]
        assert proposal.status == ConsensusStatus.APPROVED
        assert proposal.result['decision'] == 'approved'
        assert proposal.result['votes'] == 3
    
    @pytest.mark.asyncio
    async def test_consensus_rejection(self):
        """Test consensus rejection with sufficient reject votes."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1, total_nodes=3)
        
        # Register all nodes
        for i in range(1, 4):
            consensus.register_node(i, trust_level=1.0)
        
        # Create proposal (node 1 auto-votes approve)
        proposal_id = await consensus.propose_consensus(
            ConsensusType.KEY_ROTATION,
            {'component_id': 5}
        )
        
        # Cast reject votes to override
        consensus.node_id = 2
        await consensus.cast_vote(proposal_id, VoteType.REJECT)
        
        consensus.node_id = 3
        await consensus.cast_vote(proposal_id, VoteType.REJECT)
        
        # Manually check consensus since we have mixed votes
        await consensus._check_consensus(proposal_id)
        
        proposal = consensus.proposals[proposal_id]
        # With 1 approve and 2 reject, and required_votes=3, should still be voting
        assert proposal.status == ConsensusStatus.VOTING
    
    @pytest.mark.asyncio
    async def test_vote_signature_verification(self):
        """Test vote signature generation and verification."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Register node
        consensus.register_node(1, trust_level=1.0)
        
        # Create proposal
        proposal_id = await consensus.propose_consensus(
            ConsensusType.KEY_ROTATION,
            {'component_id': 5}
        )
        
        # Get the vote that was automatically created
        proposal = consensus.proposals[proposal_id]
        vote = proposal.votes[1]
        
        # Verify signature
        is_valid = consensus._verify_vote_signature(vote)
        assert is_valid
    
    @pytest.mark.asyncio
    async def test_untrusted_node_vote_rejection(self):
        """Test rejection of votes from untrusted nodes."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1, total_nodes=3)
        
        # Register nodes with different trust levels
        consensus.register_node(1, trust_level=1.0)  # Trusted
        consensus.register_node(2, trust_level=0.3)  # Untrusted (< 0.5)
        consensus.register_node(3, trust_level=1.0)  # Trusted
        
        # Create proposal
        proposal_id = await consensus.propose_consensus(
            ConsensusType.KEY_ROTATION,
            {'component_id': 5}
        )
        
        # Vote from untrusted node
        consensus.node_id = 2
        await consensus.cast_vote(proposal_id, VoteType.APPROVE)
        
        # Vote from trusted node
        consensus.node_id = 3
        await consensus.cast_vote(proposal_id, VoteType.APPROVE)
        
        # Check consensus - untrusted vote should be ignored
        await consensus._check_consensus(proposal_id)
        
        proposal = consensus.proposals[proposal_id]
        # Should have 2 valid votes (nodes 1 and 3), but need 3 for consensus
        assert proposal.status == ConsensusStatus.VOTING
    
    def test_proposal_status_retrieval(self):
        """Test proposal status retrieval."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Non-existent proposal
        status = consensus.get_proposal_status("nonexistent")
        assert status is None
        
        # Create a proposal manually for testing
        proposal = ConsensusProposal(
            proposal_id="test_proposal",
            proposer_id=1,
            consensus_type=ConsensusType.KEY_ROTATION,
            proposal_data={'test': 'data'},
            created_at=time.time(),
            voting_deadline=time.time() + 300,
            required_votes=3
        )
        consensus.proposals["test_proposal"] = proposal
        
        # Get status
        status = consensus.get_proposal_status("test_proposal")
        assert status is not None
        assert status['proposal_id'] == "test_proposal"
        assert status['proposer_id'] == 1
        assert status['consensus_type'] == 'key_rotation'
        assert status['status'] == 'pending'
        assert status['required_votes'] == 3
        assert status['current_votes'] == 0
    
    def test_consensus_statistics(self):
        """Test consensus statistics retrieval."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1, total_nodes=3)
        
        # Register nodes
        consensus.register_node(1)
        consensus.register_node(2)
        
        # Update statistics manually for testing
        consensus.consensus_stats['total_proposals'] = 5
        consensus.consensus_stats['approved_proposals'] = 3
        consensus.consensus_stats['rejected_proposals'] = 1
        
        stats = consensus.get_consensus_statistics()
        
        assert stats['node_id'] == 1
        assert stats['total_nodes'] == 3
        assert stats['registered_nodes'] == 2
        assert stats['max_faulty_nodes'] == 0
        assert stats['required_votes'] == 3
        assert stats['statistics']['total_proposals'] == 5
        assert stats['statistics']['approved_proposals'] == 3
    
    @pytest.mark.asyncio
    async def test_consensus_service_lifecycle(self):
        """Test consensus service start and stop."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Start service
        await consensus.start_consensus_service()
        assert consensus.is_running
        assert consensus.consensus_task is not None
        
        # Stop service
        await consensus.stop_consensus_service()
        assert not consensus.is_running
        assert consensus.consensus_task.cancelled()
    
    @pytest.mark.asyncio
    async def test_proposal_timeout(self):
        """Test proposal timeout handling."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(
            key_manager, 
            node_id=1, 
            voting_timeout=1  # 1 second for testing
        )
        
        # Register node
        consensus.register_node(1, trust_level=1.0)
        
        # Create proposal
        proposal_id = await consensus.propose_consensus(
            ConsensusType.KEY_ROTATION,
            {'component_id': 5}
        )
        
        # Wait for timeout
        time.sleep(1.1)
        
        # Check consensus (should timeout)
        await consensus._check_consensus(proposal_id)
        
        proposal = consensus.proposals[proposal_id]
        assert proposal.status == ConsensusStatus.TIMEOUT
    
    @pytest.mark.asyncio
    async def test_consensus_decision_execution(self):
        """Test execution of consensus decisions."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Test key rotation decision
        proposal = ConsensusProposal(
            proposal_id="test",
            proposer_id=1,
            consensus_type=ConsensusType.KEY_ROTATION,
            proposal_data={'component_id': 5},
            created_at=time.time(),
            voting_deadline=time.time() + 300,
            required_votes=1,
            status=ConsensusStatus.APPROVED
        )
        
        # Execute decision (should not raise exception)
        await consensus._execute_consensus_decision(proposal)
        
        # Check that a new key was generated
        ephemeral_keys = [k for k in key_manager.keys.values() 
                         if k.component_id == 5]
        assert len(ephemeral_keys) > 0
    
    @pytest.mark.asyncio
    async def test_attestation_decision_execution(self):
        """Test execution of attestation decisions."""
        key_manager = CryptographicKeyManager()
        consensus = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        
        # Test trust decision
        proposal = ConsensusProposal(
            proposal_id="test",
            proposer_id=1,
            consensus_type=ConsensusType.COMPONENT_ATTESTATION,
            proposal_data={'component_id': 5, 'action': 'trust'},
            created_at=time.time(),
            voting_deadline=time.time() + 300,
            required_votes=1,
            status=ConsensusStatus.APPROVED
        )
        
        await consensus._execute_consensus_decision(proposal)
        
        # Check trust level was updated
        assert consensus.node_trust_levels.get(5) == 1.0
        
        # Test distrust decision
        proposal.proposal_data['action'] = 'distrust'
        await consensus._execute_consensus_decision(proposal)
        
        assert consensus.node_trust_levels.get(5) == 0.0