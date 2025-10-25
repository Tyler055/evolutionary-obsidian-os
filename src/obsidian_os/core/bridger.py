"""
The Bridger - Third Eye consensus system for ObsidianOS.

Implements a three-node distributed Bridger architecture with blind consensus
for security decisions, threat assessment, and inter-AI communication monitoring.
"""

import asyncio
import time
import hashlib
import json
import secrets
from typing import Dict, List, Optional, Set, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum, IntEnum
import threading
from concurrent.futures import ThreadPoolExecutor

from obsidian_os.components.base_component import BaseAIComponent, ComponentType, TaintLevel
from obsidian_os.security.consensus import (
    ByzantineFaultTolerantConsensus, ConsensusType, VoteType, ConsensusProposal
)
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class ThreatLevel(IntEnum):
    """Three-tier threat assessment levels."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class BridgerNodeRole(Enum):
    """Roles within the three-node Bridger architecture."""
    PRIMARY = "primary"      # Node 0 - Primary decision maker
    SECONDARY = "secondary"  # Node 1 - Secondary validator
    TERTIARY = "tertiary"    # Node 2 - Tie-breaker and monitor


@dataclass
class ThreatAssessment:
    """Threat assessment data structure."""
    threat_id: str
    source_component: int
    threat_level: ThreatLevel
    threat_type: str
    evidence: Dict[str, Any]
    timestamp: float
    assessed_by: int  # Bridger node ID
    confidence: float  # 0.0 to 1.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'threat_id': self.threat_id,
            'source_component': self.source_component,
            'threat_level': self.threat_level.value,
            'threat_type': self.threat_type,
            'evidence': self.evidence,
            'timestamp': self.timestamp,
            'assessed_by': self.assessed_by,
            'confidence': self.confidence
        }


@dataclass
class ConsensusState:
    """State synchronization data between Bridger nodes."""
    node_id: int
    last_sync: float
    active_threats: Dict[str, ThreatAssessment]
    consensus_decisions: Dict[str, Any]
    node_health: Dict[int, float]  # Health scores of other nodes
    sync_hash: str = ""
    
    def calculate_sync_hash(self) -> str:
        """Calculate hash for state synchronization validation."""
        state_data = {
            'node_id': self.node_id,
            'active_threats': {tid: ta.to_dict() for tid, ta in self.active_threats.items()},
            'consensus_decisions': self.consensus_decisions,
            'node_health': self.node_health
        }
        state_str = json.dumps(state_data, sort_keys=True)
        self.sync_hash = hashlib.sha256(state_str.encode()).hexdigest()
        return self.sync_hash


class BridgerNode(BaseAIComponent):
    """
    Individual Bridger node implementing blind architecture design.
    
    Each node operates independently while maintaining consensus through
    cryptographic validation and distributed decision making.
    """
    
    def __init__(self, 
                 node_id: int,
                 role: BridgerNodeRole,
                 key_manager: CryptographicKeyManager,
                 total_nodes: int = 3):
        """
        Initialize Bridger node.
        
        Args:
            node_id: Unique node identifier (0, 1, or 2)
            role: Node role in the Bridger architecture
            key_manager: Cryptographic key manager
            total_nodes: Total number of Bridger nodes
        """
        super().__init__(ComponentType.BRIDGER, f"bridger_node_{node_id}", node_id)
        
        self.node_id = node_id
        self.role = role
        self.total_nodes = total_nodes
        self.key_manager = key_manager
        
        # Consensus system
        self.consensus = ByzantineFaultTolerantConsensus(
            key_manager=key_manager,
            node_id=node_id,
            total_nodes=total_nodes,
            voting_timeout=300  # 5 minutes for critical decisions
        )
        
        # Threat assessment pipeline
        self.threat_assessments: Dict[str, ThreatAssessment] = {}
        self.threat_statistics = {
            'total_assessments': 0,
            'low_threats': 0,
            'medium_threats': 0,
            'high_threats': 0,
            'false_positives': 0
        }
        
        # State synchronization
        self.consensus_state = ConsensusState(
            node_id=node_id,
            last_sync=time.time(),
            active_threats={},
            consensus_decisions={},
            node_health={}
        )
        
        # Inter-node communication
        self.peer_nodes: Dict[int, 'BridgerNode'] = {}
        self.sync_interval = 30.0  # seconds
        self.sync_task: Optional[asyncio.Task] = None
        
        # Threat detection thresholds
        self.threat_thresholds = {
            'response_time_multiplier': 3.0,
            'error_rate_multiplier': 5.0,
            'anomaly_score_threshold': 0.7,
            'taint_escalation_threshold': TaintLevel.SUSPICIOUS
        }
        
        # Register Bridger-specific message handlers
        self.register_message_handler(OpCode.CONSENSUS_VOTE, self._handle_consensus_vote)
        self.register_message_handler(OpCode.CONSENSUS_RESULT, self._handle_consensus_result)
        
        self.logger.info(f"Initialized Bridger node {node_id} with role {role.value}")
    
    async def _initialize(self) -> bool:
        """Initialize Bridger node resources."""
        try:
            # Register with consensus system
            self.consensus.register_node(self.node_id, trust_level=1.0)
            
            # Start consensus service
            await self.consensus.start_consensus_service()
            
            # Start state synchronization
            self.sync_task = asyncio.create_task(self._state_sync_loop())
            
            self.logger.info(f"Bridger node {self.node_id} initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Bridger node initialization failed: {e}")
            return False
    
    async def _cleanup(self) -> None:
        """Clean up Bridger node resources."""
        try:
            # Stop consensus service
            await self.consensus.stop_consensus_service()
            
            # Cancel sync task
            if self.sync_task:
                self.sync_task.cancel()
                try:
                    await self.sync_task
                except asyncio.CancelledError:
                    pass
            
            self.logger.info(f"Bridger node {self.node_id} cleanup complete")
            
        except Exception as e:
            self.logger.error(f"Bridger node cleanup failed: {e}")
    
    async def _perform_health_check(self) -> float:
        """Perform Bridger-specific health check."""
        try:
            health_factors = []
            
            # Consensus system health
            consensus_stats = self.consensus.get_consensus_statistics()
            active_proposals = consensus_stats.get('active_proposals', 0)
            if active_proposals < 10:  # Not overloaded
                health_factors.append(1.0)
            else:
                health_factors.append(max(0.1, 1.0 - (active_proposals - 10) * 0.1))
            
            # Peer connectivity health
            connected_peers = len([node for node in self.peer_nodes.values() 
                                 if node.state.is_healthy()])
            expected_peers = self.total_nodes - 1
            if expected_peers > 0:
                peer_health = connected_peers / expected_peers
                health_factors.append(peer_health)
            
            # Threat assessment pipeline health
            recent_assessments = len([ta for ta in self.threat_assessments.values()
                                    if time.time() - ta.timestamp < 3600])  # Last hour
            if recent_assessments < 100:  # Not overloaded
                health_factors.append(1.0)
            else:
                health_factors.append(max(0.1, 1.0 - (recent_assessments - 100) * 0.01))
            
            # Calculate overall health
            return sum(health_factors) / len(health_factors) if health_factors else 0.5
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return 0.1
    
    def add_peer_node(self, peer_node: 'BridgerNode') -> None:
        """Add a peer Bridger node for communication."""
        self.peer_nodes[peer_node.node_id] = peer_node
        self.consensus.register_node(peer_node.node_id, trust_level=1.0)
        self.add_communication_channel(f"bridger_{peer_node.node_id}", peer_node)
        self.logger.info(f"Added peer Bridger node {peer_node.node_id}") 
   
    async def assess_threat(self, 
                           source_component: int,
                           threat_type: str,
                           evidence: Dict[str, Any]) -> ThreatAssessment:
        """
        Assess threat level based on evidence and component behavior.
        
        Args:
            source_component: ID of component being assessed
            threat_type: Type of threat detected
            evidence: Evidence data for assessment
            
        Returns:
            ThreatAssessment object
        """
        threat_id = self._generate_threat_id()
        
        # Analyze threat level based on evidence
        threat_level = await self._analyze_threat_level(threat_type, evidence)
        
        # Calculate confidence based on evidence quality
        confidence = self._calculate_confidence(evidence)
        
        # Create threat assessment
        assessment = ThreatAssessment(
            threat_id=threat_id,
            source_component=source_component,
            threat_level=threat_level,
            threat_type=threat_type,
            evidence=evidence,
            timestamp=time.time(),
            assessed_by=self.node_id,
            confidence=confidence
        )
        
        # Store assessment
        self.threat_assessments[threat_id] = assessment
        self.threat_statistics['total_assessments'] += 1
        self.threat_statistics[f'{threat_level.name.lower()}_threats'] += 1
        
        # Log assessment
        self.logger.info(f"Assessed threat {threat_id}: {threat_level.name} level "
                        f"for component {source_component} (confidence: {confidence:.2f})")
        
        # Trigger consensus if threat level is medium or high
        if threat_level >= ThreatLevel.MEDIUM:
            await self._initiate_threat_consensus(assessment)
        
        return assessment
    
    async def _analyze_threat_level(self, threat_type: str, evidence: Dict[str, Any]) -> ThreatLevel:
        """Analyze threat level based on type and evidence."""
        threat_score = 0.0
        
        # Analyze different types of evidence
        if 'anomaly_score' in evidence:
            anomaly_score = evidence['anomaly_score']
            if anomaly_score > 0.8:
                threat_score += 0.4
            elif anomaly_score > 0.5:
                threat_score += 0.2
        
        if 'error_rate' in evidence:
            error_rate = evidence['error_rate']
            if error_rate > 0.1:  # >10% error rate
                threat_score += 0.3
            elif error_rate > 0.05:  # >5% error rate
                threat_score += 0.1
        
        if 'response_time_deviation' in evidence:
            deviation = evidence['response_time_deviation']
            if deviation > 5.0:  # 5x slower than baseline
                threat_score += 0.3
            elif deviation > 2.0:  # 2x slower than baseline
                threat_score += 0.1
        
        if 'taint_level' in evidence:
            taint_level = evidence['taint_level']
            if taint_level >= TaintLevel.COMPROMISED:
                threat_score += 0.5
            elif taint_level >= TaintLevel.SUSPICIOUS:
                threat_score += 0.2
        
        # Threat type specific scoring and evidence analysis
        if threat_type == 'replay_attack':
            occurrence_count = evidence.get('occurrence_count', 0)
            time_window = evidence.get('time_window', 0)
            if occurrence_count >= 3:  # Multiple occurrences indicate attack
                threat_score += 0.4
            if time_window < 600:  # Rapid succession (< 10 minutes)
                threat_score += 0.2
        elif threat_type == 'malformed_frame':
            if evidence.get('zero_task_id', False):
                threat_score += 0.2
            if evidence.get('zero_confidence', False):
                threat_score += 0.2
            if evidence.get('shutdown_opcode', False):
                threat_score += 0.3
        elif threat_type == 'timing_attack':
            cv = evidence.get('coefficient_of_variation', 1.0)
            if cv < 0.05:  # Very precise timing indicates attack
                threat_score += 0.4
        elif threat_type == 'frame_injection':
            injection_patterns = evidence.get('injection_patterns', 0)
            if injection_patterns >= 3:
                threat_score += 0.6  # Increased severity
            elif injection_patterns >= 1:
                threat_score += 0.4
            # Additional scoring for injection indicators
            if evidence.get('malformed_structure', False):
                threat_score += 0.2
            if evidence.get('invalid_size', False):
                threat_score += 0.2
            if evidence.get('suspicious_opcodes'):
                threat_score += 0.1
        elif threat_type == 'taint_propagation':
            taint_level = evidence.get('taint_level')
            if taint_level == TaintLevel.COMPROMISED:
                threat_score += 0.6
            elif taint_level == TaintLevel.SUSPICIOUS:
                threat_score += 0.3
        elif threat_type in ['consensus_failure', 'integrity_violation', 'unauthorized_access']:
            threat_score += 0.3
        elif threat_type in ['performance_degradation', 'communication_anomaly']:
            threat_score += 0.1
        
        # Convert score to threat level
        if threat_score >= 0.7:
            return ThreatLevel.HIGH
        elif threat_score >= 0.3:
            return ThreatLevel.MEDIUM
        else:
            return ThreatLevel.LOW
    
    def _calculate_confidence(self, evidence: Dict[str, Any]) -> float:
        """Calculate confidence score based on evidence quality."""
        confidence_factors = []
        
        # Evidence completeness based on available fields
        total_fields = len(evidence)
        if total_fields >= 3:
            confidence_factors.append(0.9)  # High completeness
        elif total_fields >= 2:
            confidence_factors.append(0.7)  # Medium completeness
        else:
            confidence_factors.append(0.5)  # Low completeness
        
        # Evidence quality based on specific values
        if 'occurrence_count' in evidence:
            count = evidence['occurrence_count']
            if count >= 4:
                confidence_factors.append(0.9)  # High confidence for multiple occurrences
            elif count >= 2:
                confidence_factors.append(0.7)
            else:
                confidence_factors.append(0.5)
        
        if 'time_window' in evidence:
            window = evidence['time_window']
            if window <= 300:  # 5 minutes or less
                confidence_factors.append(0.8)  # High confidence for rapid succession
            else:
                confidence_factors.append(0.6)
        
        # Evidence recency
        if 'timestamp' in evidence:
            age = time.time() - evidence['timestamp']
            recency = max(0.0, 1.0 - age / 3600)  # Decay over 1 hour
            confidence_factors.append(recency)
        else:
            confidence_factors.append(0.8)  # Default for current evidence
        
        return sum(confidence_factors) / len(confidence_factors) if confidence_factors else 0.5
    
    async def _initiate_threat_consensus(self, assessment: ThreatAssessment) -> None:
        """Initiate consensus voting for medium/high threat assessments."""
        try:
            proposal_data = {
                'threat_assessment': assessment.to_dict(),
                'proposed_action': self._determine_threat_response(assessment),
                'proposer_node': self.node_id
            }
            
            # Propose consensus based on threat type
            if assessment.threat_level == ThreatLevel.HIGH:
                consensus_type = ConsensusType.EMERGENCY_SHUTDOWN
            else:
                consensus_type = ConsensusType.TAINT_ASSESSMENT
            
            proposal_id = await self.consensus.propose_consensus(
                consensus_type=consensus_type,
                proposal_data=proposal_data,
                custom_timeout=180  # 3 minutes for threat response
            )
            
            self.logger.info(f"Initiated threat consensus {proposal_id} for assessment {assessment.threat_id}")
            
        except Exception as e:
            self.logger.error(f"Failed to initiate threat consensus: {e}")
    
    def _determine_threat_response(self, assessment: ThreatAssessment) -> str:
        """Determine appropriate response action for threat assessment."""
        if assessment.threat_level == ThreatLevel.HIGH:
            if assessment.confidence > 0.8:
                return "quarantine_component"
            else:
                return "enhanced_monitoring"
        elif assessment.threat_level == ThreatLevel.MEDIUM:
            return "increase_taint_level"
        else:
            return "log_and_monitor"
    
    async def vote_on_consensus(self, 
                               proposal_id: str, 
                               vote: VoteType,
                               reasoning: Optional[str] = None) -> bool:
        """Vote on a consensus proposal with Bridger-specific logic."""
        try:
            # Get proposal details
            proposal_status = self.consensus.get_proposal_status(proposal_id)
            if not proposal_status:
                self.logger.error(f"Proposal {proposal_id} not found")
                return False
            
            # Apply Bridger-specific voting logic based on role
            final_vote = self._apply_role_based_voting(vote, proposal_status)
            
            # Cast vote
            success = await self.consensus.cast_vote(proposal_id, final_vote, reasoning)
            
            if success:
                self.logger.info(f"Cast {final_vote.value} vote on proposal {proposal_id}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Failed to vote on consensus: {e}")
            return False
    
    def _apply_role_based_voting(self, vote: VoteType, proposal_status: Dict[str, Any]) -> VoteType:
        """Apply role-based voting logic for blind architecture."""
        # Primary node: More conservative, requires higher confidence
        if self.role == BridgerNodeRole.PRIMARY:
            if vote == VoteType.APPROVE:
                # Only approve if we have high confidence
                proposal_data = proposal_status.get('proposal_data', {})
                if 'threat_assessment' in proposal_data:
                    confidence = proposal_data['threat_assessment'].get('confidence', 0.0)
                    if confidence < 0.8:
                        return VoteType.ABSTAIN
            return vote
        
        # Secondary node: Balanced approach
        elif self.role == BridgerNodeRole.SECONDARY:
            return vote  # Use original vote
        
        # Tertiary node: Tie-breaker, slightly more permissive
        elif self.role == BridgerNodeRole.TERTIARY:
            if vote == VoteType.ABSTAIN:
                # Convert abstain to approve for tie-breaking
                return VoteType.APPROVE
            return vote
        
        return vote
    
    async def _state_sync_loop(self) -> None:
        """Continuous state synchronization with peer nodes."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(self.sync_interval)
                
                if self._shutdown_event.is_set():
                    break
                
                # Synchronize state with peer nodes
                await self._synchronize_consensus_state()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"State sync loop error: {e}")
                await asyncio.sleep(60)  # Wait longer on error
    
    async def _synchronize_consensus_state(self) -> None:
        """Synchronize consensus state between Bridger nodes."""
        try:
            # Update our state
            self.consensus_state.last_sync = time.time()
            self.consensus_state.active_threats = {
                tid: ta for tid, ta in self.threat_assessments.items()
                if time.time() - ta.timestamp < 3600  # Last hour
            }
            
            # Calculate state hash
            self.consensus_state.calculate_sync_hash()
            
            # Sync with peer nodes
            for peer_id, peer_node in self.peer_nodes.items():
                try:
                    # Send sync message
                    await self.send_message(
                        peer_node,
                        OpCode.REQUEST,
                        {
                            'sync_type': 'consensus_state',
                            'state_hash': self.consensus_state.sync_hash,
                            'node_health': self.state.health_score
                        },
                        priority=FrameFlags.PRIORITY_NORMAL
                    )
                    
                    # Update peer health
                    self.consensus_state.node_health[peer_id] = peer_node.state.health_score
                    
                except Exception as e:
                    self.logger.warning(f"Failed to sync with peer {peer_id}: {e}")
            
            self.logger.debug(f"Synchronized consensus state (hash: {self.consensus_state.sync_hash[:8]})")
            
        except Exception as e:
            self.logger.error(f"State synchronization failed: {e}")
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process Bridger-specific requests."""
        try:
            request_type = request.get('type', 'unknown')
            
            if request_type == 'threat_assessment':
                # Process threat assessment request
                source_component = request.get('source_component', 0)
                threat_type = request.get('threat_type', 'unknown')
                evidence = request.get('evidence', {})
                
                assessment = await self.assess_threat(source_component, threat_type, evidence)
                
                return {
                    'status': 'success',
                    'threat_id': assessment.threat_id,
                    'threat_level': assessment.threat_level.name,
                    'confidence': assessment.confidence
                }
            
            elif request_type == 'consensus_vote':
                # Process consensus voting request
                proposal_id = request.get('proposal_id', '')
                vote = VoteType(request.get('vote', 'abstain'))
                reasoning = request.get('reasoning', '')
                
                success = await self.vote_on_consensus(proposal_id, vote, reasoning)
                
                return {
                    'status': 'success' if success else 'failed',
                    'proposal_id': proposal_id,
                    'vote_cast': vote.value
                }
            
            elif request_type == 'get_statistics':
                # Return Bridger statistics
                consensus_stats = self.consensus.get_consensus_statistics()
                
                return {
                    'status': 'success',
                    'node_id': self.node_id,
                    'role': self.role.value,
                    'threat_statistics': self.threat_statistics.copy(),
                    'consensus_statistics': consensus_stats,
                    'peer_health': self.consensus_state.node_health.copy()
                }
            
            else:
                return {
                    'status': 'error',
                    'message': f'Unknown request type: {request_type}'
                }
                
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return {
                'status': 'error',
                'message': str(e)
            } 
   
    async def _handle_consensus_vote(self, frame: BinaryFrame, params: Optional[Dict[str, Any]]) -> Optional[BinaryFrame]:
        """Handle consensus vote message from peer nodes."""
        try:
            if params:
                proposal_id = params.get('proposal_id', '')
                vote = params.get('vote', 'abstain')
                
                self.logger.debug(f"Received consensus vote from node {frame.header.source_id}: "
                                f"{vote} on proposal {proposal_id}")
            
            # Forward to consensus system
            return await self.consensus.handle_consensus_message(frame)
            
        except Exception as e:
            self.logger.error(f"Failed to handle consensus vote: {e}")
            return None
    
    async def _handle_consensus_result(self, frame: BinaryFrame, params: Optional[Dict[str, Any]]) -> Optional[BinaryFrame]:
        """Handle consensus result message from peer nodes."""
        try:
            if params:
                proposal_id = params.get('proposal_id', '')
                result = params.get('result', 'unknown')
                
                self.logger.info(f"Received consensus result from node {frame.header.source_id}: "
                               f"{result} for proposal {proposal_id}")
            
            # Forward to consensus system
            return await self.consensus.handle_consensus_message(frame)
            
        except Exception as e:
            self.logger.error(f"Failed to handle consensus result: {e}")
            return None
    
    def _generate_threat_id(self) -> str:
        """Generate unique threat assessment ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"threat_{self.node_id}_{timestamp}_{random_suffix}"
    
    def get_bridger_status(self) -> Dict[str, Any]:
        """Get comprehensive Bridger node status."""
        return {
            'node_id': self.node_id,
            'role': self.role.value,
            'component_status': self.get_health_status(),
            'threat_statistics': self.threat_statistics.copy(),
            'consensus_statistics': self.consensus.get_consensus_statistics(),
            'peer_nodes': list(self.peer_nodes.keys()),
            'peer_health': self.consensus_state.node_health.copy(),
            'active_threats': len(self.consensus_state.active_threats),
            'last_sync': self.consensus_state.last_sync,
            'sync_hash': self.consensus_state.sync_hash
        }


class BridgerCluster:
    """
    Three-node Bridger cluster implementing distributed consensus architecture.
    
    Manages the coordination between three Bridger nodes with 2/3 consensus
    voting mechanism for critical security decisions.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize Bridger cluster.
        
        Args:
            key_manager: Cryptographic key manager for all nodes
        """
        self.logger = get_component_logger("bridger_cluster")
        self.key_manager = key_manager
        
        # Create three Bridger nodes
        self.nodes: Dict[int, BridgerNode] = {}
        self.roles = [BridgerNodeRole.PRIMARY, BridgerNodeRole.SECONDARY, BridgerNodeRole.TERTIARY]
        
        for i in range(3):
            self.nodes[i] = BridgerNode(
                node_id=i,
                role=self.roles[i],
                key_manager=key_manager,
                total_nodes=3
            )
        
        # Establish peer connections
        self._establish_peer_connections()
        
        # Cluster state
        self.is_running = False
        self.cluster_health = 1.0
        
        self.logger.info("Initialized Bridger cluster with 3 nodes")
    
    def _establish_peer_connections(self) -> None:
        """Establish communication channels between all Bridger nodes."""
        for node_id, node in self.nodes.items():
            for peer_id, peer_node in self.nodes.items():
                if node_id != peer_id:
                    node.add_peer_node(peer_node)
        
        self.logger.info("Established peer connections between all Bridger nodes")
    
    async def startup(self) -> bool:
        """Start all Bridger nodes in the cluster."""
        try:
            self.logger.info("Starting Bridger cluster...")
            
            # Start all nodes
            startup_results = []
            for node_id, node in self.nodes.items():
                result = await node.startup()
                startup_results.append(result)
                if result:
                    self.logger.info(f"Bridger node {node_id} started successfully")
                else:
                    self.logger.error(f"Bridger node {node_id} failed to start")
            
            # Check if at least 2/3 nodes started successfully
            successful_nodes = sum(startup_results)
            if successful_nodes >= 2:
                self.is_running = True
                self.logger.info(f"Bridger cluster started with {successful_nodes}/3 nodes")
                return True
            else:
                self.logger.error(f"Bridger cluster failed to start - only {successful_nodes}/3 nodes started")
                return False
                
        except Exception as e:
            self.logger.error(f"Bridger cluster startup failed: {e}")
            return False
    
    async def shutdown(self) -> bool:
        """Shutdown all Bridger nodes in the cluster."""
        try:
            self.logger.info("Shutting down Bridger cluster...")
            
            # Shutdown all nodes
            shutdown_results = []
            for node_id, node in self.nodes.items():
                result = await node.shutdown()
                shutdown_results.append(result)
                if result:
                    self.logger.info(f"Bridger node {node_id} shutdown successfully")
                else:
                    self.logger.error(f"Bridger node {node_id} failed to shutdown")
            
            self.is_running = False
            successful_shutdowns = sum(shutdown_results)
            self.logger.info(f"Bridger cluster shutdown complete - {successful_shutdowns}/3 nodes")
            return successful_shutdowns >= 2
            
        except Exception as e:
            self.logger.error(f"Bridger cluster shutdown failed: {e}")
            return False
    
    async def assess_threat_cluster(self, 
                                   source_component: int,
                                   threat_type: str,
                                   evidence: Dict[str, Any]) -> List[ThreatAssessment]:
        """
        Perform threat assessment across all Bridger nodes.
        
        Args:
            source_component: ID of component being assessed
            threat_type: Type of threat detected
            evidence: Evidence data for assessment
            
        Returns:
            List of threat assessments from all nodes
        """
        assessments = []
        
        # Get assessments from all healthy nodes
        for node_id, node in self.nodes.items():
            if node.state.is_healthy():
                try:
                    assessment = await node.assess_threat(source_component, threat_type, evidence)
                    assessments.append(assessment)
                except Exception as e:
                    self.logger.error(f"Threat assessment failed on node {node_id}: {e}")
        
        self.logger.info(f"Completed cluster threat assessment: {len(assessments)} assessments")
        return assessments
    
    def get_cluster_consensus(self, assessments: List[ThreatAssessment]) -> ThreatAssessment:
        """
        Determine cluster consensus from individual node assessments.
        
        Args:
            assessments: List of threat assessments from nodes
            
        Returns:
            Consensus threat assessment
        """
        if not assessments:
            raise ValueError("No assessments provided for consensus")
        
        # Count threat level votes
        threat_votes = {level: 0 for level in ThreatLevel}
        confidence_sum = 0.0
        
        for assessment in assessments:
            threat_votes[assessment.threat_level] += 1
            confidence_sum += assessment.confidence
        
        # Determine consensus threat level (highest voted)
        consensus_level = max(threat_votes.keys(), key=lambda x: threat_votes[x])
        
        # Calculate average confidence
        average_confidence = confidence_sum / len(assessments)
        
        # Create consensus assessment
        consensus_assessment = ThreatAssessment(
            threat_id=f"cluster_consensus_{int(time.time())}",
            source_component=assessments[0].source_component,
            threat_level=consensus_level,
            threat_type=assessments[0].threat_type,
            evidence=assessments[0].evidence,
            timestamp=time.time(),
            assessed_by=-1,  # Cluster consensus
            confidence=average_confidence
        )
        
        self.logger.info(f"Cluster consensus: {consensus_level.name} threat level "
                        f"(confidence: {average_confidence:.2f})")
        
        return consensus_assessment
    
    def get_cluster_status(self) -> Dict[str, Any]:
        """Get comprehensive cluster status."""
        node_statuses = {}
        healthy_nodes = 0
        
        for node_id, node in self.nodes.items():
            status = node.get_bridger_status()
            node_statuses[node_id] = status
            if node.state.is_healthy():
                healthy_nodes += 1
        
        # Calculate cluster health
        self.cluster_health = healthy_nodes / len(self.nodes)
        
        return {
            'cluster_health': self.cluster_health,
            'healthy_nodes': healthy_nodes,
            'total_nodes': len(self.nodes),
            'is_running': self.is_running,
            'consensus_capable': healthy_nodes >= 2,
            'node_statuses': node_statuses
        }
    
    def get_node(self, node_id: int) -> Optional[BridgerNode]:
        """Get specific Bridger node by ID."""
        return self.nodes.get(node_id)
    
    def get_primary_node(self) -> Optional[BridgerNode]:
        """Get the primary Bridger node."""
        for node in self.nodes.values():
            if node.role == BridgerNodeRole.PRIMARY:
                return node
        return None