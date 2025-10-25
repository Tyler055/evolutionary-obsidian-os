"""
Byzantine fault-tolerant consensus system for ObsidianOS.

Implements distributed consensus mechanisms for critical security decisions,
including threshold cryptography operations and component attestation.
"""

import asyncio
import time
import hashlib
import json
from typing import Dict, List, Optional, Set, Tuple, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import secrets

from obsidian_os.security.cryptography import CryptographicKeyManager, KeyType
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class ConsensusType(Enum):
    """Types of consensus decisions."""
    KEY_ROTATION = "key_rotation"
    COMPONENT_ATTESTATION = "component_attestation"
    TAINT_ASSESSMENT = "taint_assessment"
    EMERGENCY_SHUTDOWN = "emergency_shutdown"
    SYSTEM_RECOVERY = "system_recovery"


class VoteType(Enum):
    """Vote types in consensus."""
    APPROVE = "approve"
    REJECT = "reject"
    ABSTAIN = "abstain"


class ConsensusStatus(Enum):
    """Consensus proposal status."""
    PENDING = "pending"
    VOTING = "voting"
    APPROVED = "approved"
    REJECTED = "rejected"
    TIMEOUT = "timeout"


@dataclass
class ConsensusVote:
    """Represents a vote in consensus."""
    voter_id: int
    proposal_id: str
    vote: VoteType
    timestamp: float
    signature: bytes
    reasoning: Optional[str] = None


@dataclass
class ConsensusProposal:
    """Represents a consensus proposal."""
    proposal_id: str
    proposer_id: int
    consensus_type: ConsensusType
    proposal_data: Dict[str, Any]
    created_at: float
    voting_deadline: float
    required_votes: int
    status: ConsensusStatus = ConsensusStatus.PENDING
    votes: Dict[int, ConsensusVote] = field(default_factory=dict)
    result: Optional[Dict[str, Any]] = None


class ByzantineFaultTolerantConsensus:
    """
    Implements Byzantine fault-tolerant consensus for critical decisions.
    
    Uses a 2/3 majority consensus mechanism with cryptographic verification
    to ensure security decisions are made reliably even with compromised nodes.
    """
    
    def __init__(self, 
                 key_manager: CryptographicKeyManager,
                 node_id: int,
                 total_nodes: int = 3,
                 voting_timeout: int = 300):  # 5 minutes
        """
        Initialize the consensus system.
        
        Args:
            key_manager: Cryptographic key manager
            node_id: This node's identifier
            total_nodes: Total number of consensus nodes
            voting_timeout: Voting timeout in seconds
        """
        self.logger = get_component_logger(f"consensus_node_{node_id}")
        self.key_manager = key_manager
        self.node_id = node_id
        self.total_nodes = total_nodes
        self.voting_timeout = voting_timeout
        
        # Calculate Byzantine fault tolerance
        self.max_faulty_nodes = (total_nodes - 1) // 3
        self.required_votes = total_nodes - self.max_faulty_nodes
        
        # Active proposals
        self.proposals: Dict[str, ConsensusProposal] = {}
        
        # Node registry and trust levels
        self.registered_nodes: Set[int] = set()
        self.node_trust_levels: Dict[int, float] = {}
        
        # Consensus statistics
        self.consensus_stats = {
            'total_proposals': 0,
            'approved_proposals': 0,
            'rejected_proposals': 0,
            'timeout_proposals': 0,
            'byzantine_failures_detected': 0
        }
        
        # Message handlers
        self.message_handlers: Dict[OpCode, Callable] = {
            OpCode.CONSENSUS_VOTE: self._handle_vote_message,
            OpCode.CONSENSUS_RESULT: self._handle_result_message
        }
        
        # System state
        self.is_running = False
        self.consensus_task: Optional[asyncio.Task] = None
    
    def register_node(self, node_id: int, trust_level: float = 1.0) -> bool:
        """
        Register a consensus node.
        
        Args:
            node_id: Node identifier
            trust_level: Initial trust level (0.0-1.0)
            
        Returns:
            True if registration successful
        """
        if node_id in self.registered_nodes:
            return False
        
        self.registered_nodes.add(node_id)
        self.node_trust_levels[node_id] = trust_level
        
        self.logger.info(f"Registered consensus node {node_id} with trust level {trust_level}")
        return True
    
    def unregister_node(self, node_id: int) -> bool:
        """
        Unregister a consensus node.
        
        Args:
            node_id: Node to unregister
            
        Returns:
            True if unregistration successful
        """
        if node_id not in self.registered_nodes:
            return False
        
        self.registered_nodes.remove(node_id)
        self.node_trust_levels.pop(node_id, None)
        
        self.logger.info(f"Unregistered consensus node {node_id}")
        return True
    
    async def propose_consensus(self, 
                              consensus_type: ConsensusType,
                              proposal_data: Dict[str, Any],
                              custom_timeout: Optional[int] = None) -> str:
        """
        Propose a new consensus decision.
        
        Args:
            consensus_type: Type of consensus
            proposal_data: Data for the proposal
            custom_timeout: Custom voting timeout
            
        Returns:
            Proposal ID
        """
        proposal_id = self._generate_proposal_id()
        timeout = custom_timeout or self.voting_timeout
        
        proposal = ConsensusProposal(
            proposal_id=proposal_id,
            proposer_id=self.node_id,
            consensus_type=consensus_type,
            proposal_data=proposal_data,
            created_at=time.time(),
            voting_deadline=time.time() + timeout,
            required_votes=self.required_votes,
            status=ConsensusStatus.VOTING
        )
        
        self.proposals[proposal_id] = proposal
        self.consensus_stats['total_proposals'] += 1
        
        # Automatically vote on our own proposal
        await self._cast_vote(proposal_id, VoteType.APPROVE, "Proposer auto-approval")
        
        self.logger.info(f"Proposed consensus {proposal_id} for {consensus_type.value}")
        return proposal_id
    
    async def cast_vote(self, 
                       proposal_id: str, 
                       vote: VoteType,
                       reasoning: Optional[str] = None) -> bool:
        """
        Cast a vote on a consensus proposal.
        
        Args:
            proposal_id: Proposal to vote on
            vote: Vote type
            reasoning: Optional reasoning for the vote
            
        Returns:
            True if vote was cast successfully
        """
        if proposal_id not in self.proposals:
            self.logger.error(f"Proposal {proposal_id} not found")
            return False
        
        proposal = self.proposals[proposal_id]
        
        # Check if voting is still open
        if proposal.status != ConsensusStatus.VOTING:
            self.logger.warning(f"Voting closed for proposal {proposal_id}")
            return False
        
        if time.time() > proposal.voting_deadline:
            self.logger.warning(f"Voting deadline passed for proposal {proposal_id}")
            return False
        
        return await self._cast_vote(proposal_id, vote, reasoning)
    
    async def _cast_vote(self, 
                        proposal_id: str, 
                        vote: VoteType,
                        reasoning: Optional[str] = None) -> bool:
        """Internal vote casting with signature generation."""
        proposal = self.proposals[proposal_id]
        
        # Check if we already voted
        if self.node_id in proposal.votes:
            self.logger.warning(f"Node {self.node_id} already voted on proposal {proposal_id}")
            return False
        
        # Generate vote signature
        vote_data = {
            'proposal_id': proposal_id,
            'voter_id': self.node_id,
            'vote': vote.value,
            'timestamp': time.time()
        }
        
        signature = self._sign_vote_data(vote_data)
        
        # Create vote object
        consensus_vote = ConsensusVote(
            voter_id=self.node_id,
            proposal_id=proposal_id,
            vote=vote,
            timestamp=vote_data['timestamp'],
            signature=signature,
            reasoning=reasoning
        )
        
        # Add vote to proposal
        proposal.votes[self.node_id] = consensus_vote
        
        # Check if consensus is reached
        await self._check_consensus(proposal_id)
        
        self.logger.info(f"Cast {vote.value} vote on proposal {proposal_id}")
        return True
    
    def _sign_vote_data(self, vote_data: Dict[str, Any]) -> bytes:
        """Sign vote data for integrity verification."""
        # Get signing key for this node
        signing_key_id = f"consensus_signing_{self.node_id}"
        
        # Generate signing key if it doesn't exist
        if signing_key_id not in self.key_manager.keys:
            self.key_manager.generate_key(KeyType.ATTESTATION, component_id=self.node_id)
        
        signing_key = self.key_manager.get_key(signing_key_id)
        if not signing_key:
            # Fallback to a deterministic signature
            data_str = json.dumps(vote_data, sort_keys=True)
            return hashlib.sha256(data_str.encode()).digest()
        
        # Sign the vote data
        data_str = json.dumps(vote_data, sort_keys=True)
        signature = hashlib.hmac.new(
            signing_key.key_data,
            data_str.encode(),
            hashlib.sha256
        ).digest()
        
        return signature
    
    def _verify_vote_signature(self, vote: ConsensusVote) -> bool:
        """Verify the signature on a vote."""
        # Reconstruct vote data
        vote_data = {
            'proposal_id': vote.proposal_id,
            'voter_id': vote.voter_id,
            'vote': vote.vote.value,
            'timestamp': vote.timestamp
        }
        
        # Get voter's signing key
        signing_key_id = f"consensus_signing_{vote.voter_id}"
        signing_key = self.key_manager.get_key(signing_key_id)
        
        if not signing_key:
            # Fallback verification
            data_str = json.dumps(vote_data, sort_keys=True)
            expected_signature = hashlib.sha256(data_str.encode()).digest()
            return vote.signature == expected_signature
        
        # Verify HMAC signature
        data_str = json.dumps(vote_data, sort_keys=True)
        expected_signature = hashlib.hmac.new(
            signing_key.key_data,
            data_str.encode(),
            hashlib.sha256
        ).digest()
        
        return vote.signature == expected_signature
    
    async def _check_consensus(self, proposal_id: str) -> None:
        """Check if consensus has been reached for a proposal."""
        proposal = self.proposals[proposal_id]
        
        if proposal.status != ConsensusStatus.VOTING:
            return
        
        # Count valid votes
        approve_votes = 0
        reject_votes = 0
        total_valid_votes = 0
        
        for vote in proposal.votes.values():
            # Verify vote signature and node trust
            if (self._verify_vote_signature(vote) and 
                vote.voter_id in self.registered_nodes and
                self.node_trust_levels.get(vote.voter_id, 0.0) > 0.5):
                
                total_valid_votes += 1
                if vote.vote == VoteType.APPROVE:
                    approve_votes += 1
                elif vote.vote == VoteType.REJECT:
                    reject_votes += 1
        
        # Check for consensus
        if approve_votes >= self.required_votes:
            proposal.status = ConsensusStatus.APPROVED
            proposal.result = {'decision': 'approved', 'votes': approve_votes}
            self.consensus_stats['approved_proposals'] += 1
            
            await self._execute_consensus_decision(proposal)
            self.logger.info(f"Consensus APPROVED for proposal {proposal_id} ({approve_votes} votes)")
            
        elif reject_votes >= self.required_votes:
            proposal.status = ConsensusStatus.REJECTED
            proposal.result = {'decision': 'rejected', 'votes': reject_votes}
            self.consensus_stats['rejected_proposals'] += 1
            
            self.logger.info(f"Consensus REJECTED for proposal {proposal_id} ({reject_votes} votes)")
        
        elif time.time() > proposal.voting_deadline:
            proposal.status = ConsensusStatus.TIMEOUT
            proposal.result = {'decision': 'timeout', 'votes': total_valid_votes}
            self.consensus_stats['timeout_proposals'] += 1
            
            self.logger.warning(f"Consensus TIMEOUT for proposal {proposal_id}")
    
    async def _execute_consensus_decision(self, proposal: ConsensusProposal) -> None:
        """Execute the decision from an approved consensus."""
        try:
            if proposal.consensus_type == ConsensusType.KEY_ROTATION:
                await self._execute_key_rotation_decision(proposal)
            elif proposal.consensus_type == ConsensusType.COMPONENT_ATTESTATION:
                await self._execute_attestation_decision(proposal)
            elif proposal.consensus_type == ConsensusType.TAINT_ASSESSMENT:
                await self._execute_taint_decision(proposal)
            elif proposal.consensus_type == ConsensusType.EMERGENCY_SHUTDOWN:
                await self._execute_shutdown_decision(proposal)
            elif proposal.consensus_type == ConsensusType.SYSTEM_RECOVERY:
                await self._execute_recovery_decision(proposal)
            
        except Exception as e:
            self.logger.error(f"Failed to execute consensus decision for {proposal.proposal_id}: {e}")
    
    async def _execute_key_rotation_decision(self, proposal: ConsensusProposal) -> None:
        """Execute key rotation consensus decision."""
        component_id = proposal.proposal_data.get('component_id')
        if component_id:
            # Trigger key rotation
            new_key_id = self.key_manager.generate_key(
                KeyType.EPHEMERAL,
                component_id=component_id
            )
            self.logger.info(f"Executed key rotation for component {component_id}: {new_key_id}")
    
    async def _execute_attestation_decision(self, proposal: ConsensusProposal) -> None:
        """Execute component attestation consensus decision."""
        component_id = proposal.proposal_data.get('component_id')
        action = proposal.proposal_data.get('action')
        
        if component_id and action:
            if action == 'trust':
                self.node_trust_levels[component_id] = 1.0
                self.logger.info(f"Consensus: Trusted component {component_id}")
            elif action == 'distrust':
                self.node_trust_levels[component_id] = 0.0
                self.logger.info(f"Consensus: Distrusted component {component_id}")
    
    async def _execute_taint_decision(self, proposal: ConsensusProposal) -> None:
        """Execute taint assessment consensus decision."""
        component_id = proposal.proposal_data.get('component_id')
        taint_level = proposal.proposal_data.get('taint_level', 0.0)
        
        if component_id is not None:
            # Update component trust based on taint level
            new_trust = max(0.0, 1.0 - taint_level)
            self.node_trust_levels[component_id] = new_trust
            self.logger.info(f"Consensus: Updated component {component_id} trust to {new_trust}")
    
    async def _execute_shutdown_decision(self, proposal: ConsensusProposal) -> None:
        """Execute emergency shutdown consensus decision."""
        component_id = proposal.proposal_data.get('component_id')
        if component_id:
            # Mark component as untrusted
            self.node_trust_levels[component_id] = 0.0
            self.logger.critical(f"Consensus: Emergency shutdown for component {component_id}")
    
    async def _execute_recovery_decision(self, proposal: ConsensusProposal) -> None:
        """Execute system recovery consensus decision."""
        recovery_type = proposal.proposal_data.get('recovery_type')
        if recovery_type == 'reset_trust':
            # Reset all trust levels to default
            for node_id in self.registered_nodes:
                self.node_trust_levels[node_id] = 1.0
            self.logger.info("Consensus: Reset all component trust levels")
    
    async def handle_consensus_message(self, frame: BinaryFrame) -> Optional[BinaryFrame]:
        """
        Handle incoming consensus messages.
        
        Args:
            frame: Incoming consensus frame
            
        Returns:
            Response frame if needed
        """
        if frame.opcode in self.message_handlers:
            return await self.message_handlers[frame.opcode](frame)
        
        return None
    
    async def _handle_vote_message(self, frame: BinaryFrame) -> Optional[BinaryFrame]:
        """Handle incoming vote message."""
        # In a real implementation, this would parse vote data from the frame
        # For now, just acknowledge receipt
        self.logger.debug(f"Received vote message from component {frame.header.source_id}")
        return None
    
    async def _handle_result_message(self, frame: BinaryFrame) -> Optional[BinaryFrame]:
        """Handle consensus result message."""
        self.logger.debug(f"Received consensus result from component {frame.header.source_id}")
        return None
    
    def get_proposal_status(self, proposal_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a consensus proposal."""
        if proposal_id not in self.proposals:
            return None
        
        proposal = self.proposals[proposal_id]
        
        return {
            'proposal_id': proposal_id,
            'proposer_id': proposal.proposer_id,
            'consensus_type': proposal.consensus_type.value,
            'status': proposal.status.value,
            'created_at': proposal.created_at,
            'voting_deadline': proposal.voting_deadline,
            'required_votes': proposal.required_votes,
            'current_votes': len(proposal.votes),
            'result': proposal.result
        }
    
    def get_consensus_statistics(self) -> Dict[str, Any]:
        """Get consensus system statistics."""
        return {
            'node_id': self.node_id,
            'total_nodes': self.total_nodes,
            'registered_nodes': len(self.registered_nodes),
            'max_faulty_nodes': self.max_faulty_nodes,
            'required_votes': self.required_votes,
            'active_proposals': len([p for p in self.proposals.values() 
                                   if p.status == ConsensusStatus.VOTING]),
            'statistics': self.consensus_stats.copy()
        }
    
    def _generate_proposal_id(self) -> str:
        """Generate a unique proposal ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"prop_{self.node_id}_{timestamp}_{random_suffix}"
    
    async def start_consensus_service(self) -> None:
        """Start the consensus service."""
        if self.is_running:
            return
        
        self.is_running = True
        self.consensus_task = asyncio.create_task(self._consensus_loop())
        self.logger.info("Consensus service started")
    
    async def stop_consensus_service(self) -> None:
        """Stop the consensus service."""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.consensus_task:
            self.consensus_task.cancel()
            try:
                await self.consensus_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Consensus service stopped")
    
    async def _consensus_loop(self) -> None:
        """Main consensus processing loop."""
        while self.is_running:
            try:
                current_time = time.time()
                
                # Check for expired proposals
                expired_proposals = []
                for proposal_id, proposal in self.proposals.items():
                    if (proposal.status == ConsensusStatus.VOTING and 
                        current_time > proposal.voting_deadline):
                        expired_proposals.append(proposal_id)
                
                # Process expired proposals
                for proposal_id in expired_proposals:
                    await self._check_consensus(proposal_id)
                
                # Clean up old proposals
                self._cleanup_old_proposals()
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                self.logger.error(f"Consensus loop error: {e}")
                await asyncio.sleep(30)
    
    def _cleanup_old_proposals(self) -> None:
        """Clean up old completed proposals."""
        current_time = time.time()
        cutoff_time = current_time - 86400  # Keep proposals for 24 hours
        
        proposals_to_remove = [
            proposal_id for proposal_id, proposal in self.proposals.items()
            if (proposal.status in [ConsensusStatus.APPROVED, ConsensusStatus.REJECTED, ConsensusStatus.TIMEOUT] and
                proposal.created_at < cutoff_time)
        ]
        
        for proposal_id in proposals_to_remove:
            del self.proposals[proposal_id]
        
        if proposals_to_remove:
            self.logger.debug(f"Cleaned up {len(proposals_to_remove)} old proposals")