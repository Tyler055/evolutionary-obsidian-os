"""
Automated Incident Response and Containment System for ObsidianOS.

Implements automated incident response procedures, containment strategies,
escalation protocols, and recovery mechanisms for security incidents.
"""

import asyncio
import time
import json
import hashlib
from typing import Dict, List, Optional, Set, Tuple, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from collections import deque, defaultdict
import secrets

from obsidian_os.security.advanced_threat_detection import AdvancedThreat, ThreatCategory, ResponseStrategy
from obsidian_os.security.intrusion_detection import SecurityIncident, ThreatLevel, AttackType, ResponseAction
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class IncidentStatus(Enum):
    """Status of security incidents."""
    NEW = "new"
    INVESTIGATING = "investigating"
    CONTAINING = "containing"
    ERADICATING = "eradicating"
    RECOVERING = "recovering"
    RESOLVED = "resolved"
    CLOSED = "closed"


class ContainmentLevel(Enum):
    """Levels of containment for incidents."""
    NONE = "none"
    MONITORING = "monitoring"
    RATE_LIMITING = "rate_limiting"
    PARTIAL_ISOLATION = "partial_isolation"
    FULL_ISOLATION = "full_isolation"
    QUARANTINE = "quarantine"
    SHUTDOWN = "shutdown"


class EscalationLevel(Enum):
    """Escalation levels for incidents."""
    AUTOMATED = "automated"
    SECURITY_TEAM = "security_team"
    MANAGEMENT = "management"
    EXTERNAL_EXPERTS = "external_experts"
    LAW_ENFORCEMENT = "law_enforcement"


class RecoveryPhase(Enum):
    """Phases of incident recovery."""
    ASSESSMENT = "assessment"
    RESTORATION = "restoration"
    VALIDATION = "validation"
    MONITORING = "monitoring"
    LESSONS_LEARNED = "lessons_learned"


@dataclass
class IncidentAction:
    """Represents an action taken during incident response."""
    action_id: str
    timestamp: float
    action_type: str
    description: str
    executor: str
    success: bool
    details: Dict[str, Any] = field(default_factory=dict)
    duration: Optional[float] = None


@dataclass
class ContainmentMeasure:
    """Represents a containment measure applied to components."""
    measure_id: str
    containment_level: ContainmentLevel
    affected_components: Set[int]
    applied_at: float
    expires_at: Optional[float]
    description: str
    success: bool = False
    side_effects: List[str] = field(default_factory=list)


@dataclass
class IncidentRecord:
    """Comprehensive incident record for tracking and analysis."""
    incident_id: str
    title: str
    description: str
    severity: ThreatLevel
    status: IncidentStatus
    created_at: float
    updated_at: float
    
    # Classification
    incident_type: str
    attack_vectors: List[str] = field(default_factory=list)
    affected_components: Set[int] = field(default_factory=set)
    affected_services: Set[str] = field(default_factory=set)
    
    # Response tracking
    actions_taken: List[IncidentAction] = field(default_factory=list)
    containment_measures: List[ContainmentMeasure] = field(default_factory=list)
    escalation_level: EscalationLevel = EscalationLevel.AUTOMATED
    
    # Timeline
    detection_time: Optional[float] = None
    containment_time: Optional[float] = None
    eradication_time: Optional[float] = None
    recovery_time: Optional[float] = None
    
    # Evidence and analysis
    evidence: Dict[str, Any] = field(default_factory=dict)
    root_cause: Optional[str] = None
    lessons_learned: List[str] = field(default_factory=list)
    
    # Metrics
    impact_score: float = 0.0
    response_effectiveness: float = 0.0
    
    def get_response_time(self) -> Optional[float]:
        """Calculate total response time."""
        if self.detection_time and self.recovery_time:
            return self.recovery_time - self.detection_time
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'incident_id': self.incident_id,
            'title': self.title,
            'description': self.description,
            'severity': self.severity.name,
            'status': self.status.value,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'incident_type': self.incident_type,
            'attack_vectors': self.attack_vectors,
            'affected_components': list(self.affected_components),
            'affected_services': list(self.affected_services),
            'escalation_level': self.escalation_level.value,
            'detection_time': self.detection_time,
            'containment_time': self.containment_time,
            'eradication_time': self.eradication_time,
            'recovery_time': self.recovery_time,
            'response_time': self.get_response_time(),
            'impact_score': self.impact_score,
            'response_effectiveness': self.response_effectiveness,
            'actions_count': len(self.actions_taken),
            'containment_measures_count': len(self.containment_measures)
        }


class PlaybookEngine:
    """
    Automated playbook execution engine for incident response.
    
    Executes predefined response playbooks based on incident characteristics.
    """
    
    def __init__(self):
        """Initialize playbook engine."""
        self.logger = get_component_logger("playbook_engine")
        self.playbooks: Dict[str, Dict[str, Any]] = {}
        self._initialize_default_playbooks()
    
    def _initialize_default_playbooks(self) -> None:
        """Initialize default incident response playbooks."""
        self.playbooks = {
            'malware_infection': {
                'name': 'Malware Infection Response',
                'triggers': ['malware_detected', 'suspicious_behavior'],
                'steps': [
                    {'action': 'isolate_component', 'priority': 1},
                    {'action': 'capture_forensics', 'priority': 2},
                    {'action': 'scan_related_components', 'priority': 3},
                    {'action': 'update_signatures', 'priority': 4},
                    {'action': 'restore_from_backup', 'priority': 5}
                ]
            },
            'data_exfiltration': {
                'name': 'Data Exfiltration Response',
                'triggers': ['unusual_data_transfer', 'unauthorized_access'],
                'steps': [
                    {'action': 'block_network_access', 'priority': 1},
                    {'action': 'identify_data_scope', 'priority': 2},
                    {'action': 'notify_stakeholders', 'priority': 3},
                    {'action': 'forensic_analysis', 'priority': 4},
                    {'action': 'strengthen_access_controls', 'priority': 5}
                ]
            },
            'insider_threat': {
                'name': 'Insider Threat Response',
                'triggers': ['behavioral_anomaly', 'privilege_abuse'],
                'steps': [
                    {'action': 'monitor_activities', 'priority': 1},
                    {'action': 'restrict_privileges', 'priority': 2},
                    {'action': 'collect_evidence', 'priority': 3},
                    {'action': 'escalate_to_hr', 'priority': 4},
                    {'action': 'review_access_logs', 'priority': 5}
                ]
            },
            'ddos_attack': {
                'name': 'DDoS Attack Response',
                'triggers': ['traffic_spike', 'service_degradation'],
                'steps': [
                    {'action': 'enable_rate_limiting', 'priority': 1},
                    {'action': 'activate_ddos_protection', 'priority': 2},
                    {'action': 'scale_resources', 'priority': 3},
                    {'action': 'block_attack_sources', 'priority': 4},
                    {'action': 'monitor_recovery', 'priority': 5}
                ]
            },
            'zero_day_exploit': {
                'name': 'Zero-Day Exploit Response',
                'triggers': ['unknown_attack_pattern', 'system_compromise'],
                'steps': [
                    {'action': 'immediate_isolation', 'priority': 1},
                    {'action': 'emergency_patching', 'priority': 2},
                    {'action': 'threat_intelligence', 'priority': 3},
                    {'action': 'system_hardening', 'priority': 4},
                    {'action': 'continuous_monitoring', 'priority': 5}
                ]
            }
        }
        
        self.logger.info(f"Initialized {len(self.playbooks)} incident response playbooks")
    
    async def execute_playbook(self, 
                              playbook_name: str, 
                              incident: IncidentRecord,
                              context: Dict[str, Any]) -> List[IncidentAction]:
        """Execute incident response playbook."""
        actions = []
        
        try:
            if playbook_name not in self.playbooks:
                self.logger.error(f"Unknown playbook: {playbook_name}")
                return actions
            
            playbook = self.playbooks[playbook_name]
            self.logger.info(f"Executing playbook: {playbook['name']} for incident {incident.incident_id}")
            
            # Execute steps in priority order
            steps = sorted(playbook['steps'], key=lambda x: x['priority'])
            
            for step in steps:
                action = await self._execute_playbook_step(step, incident, context)
                if action:
                    actions.append(action)
            
            return actions
            
        except Exception as e:
            self.logger.error(f"Playbook execution failed: {e}")
            return actions
    
    async def _execute_playbook_step(self, 
                                   step: Dict[str, Any], 
                                   incident: IncidentRecord,
                                   context: Dict[str, Any]) -> Optional[IncidentAction]:
        """Execute a single playbook step."""
        try:
            action_type = step['action']
            start_time = time.time()
            
            # Simulate action execution (in practice, would call actual systems)
            success = await self._simulate_action_execution(action_type, incident, context)
            
            duration = time.time() - start_time
            
            action = IncidentAction(
                action_id=self._generate_action_id(),
                timestamp=start_time,
                action_type=action_type,
                description=f"Executed {action_type} as part of incident response",
                executor="automated_playbook",
                success=success,
                duration=duration,
                details={
                    'step_priority': step['priority'],
                    'incident_id': incident.incident_id,
                    'context': context
                }
            )
            
            self.logger.info(f"Executed playbook step: {action_type} "
                           f"(Success: {success}, Duration: {duration:.2f}s)")
            
            return action
            
        except Exception as e:
            self.logger.error(f"Playbook step execution failed: {e}")
            return None
    
    async def _simulate_action_execution(self, 
                                       action_type: str, 
                                       incident: IncidentRecord,
                                       context: Dict[str, Any]) -> bool:
        """Simulate execution of incident response actions."""
        # Simulate processing time
        await asyncio.sleep(0.1)
        
        # Most actions succeed in simulation
        success_rate = {
            'isolate_component': 0.95,
            'capture_forensics': 0.90,
            'block_network_access': 0.98,
            'enable_rate_limiting': 0.99,
            'immediate_isolation': 0.97
        }
        
        import random
        return random.random() < success_rate.get(action_type, 0.85)
    
    def _generate_action_id(self) -> str:
        """Generate unique action ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"ACT_{timestamp}_{random_suffix}"


class AutomatedIncidentResponse:
    """
    Comprehensive automated incident response and containment system.
    
    Provides automated detection, classification, containment, eradication,
    and recovery capabilities for security incidents.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize automated incident response system.
        
        Args:
            key_manager: Cryptographic key manager for secure operations
        """
        self.logger = get_component_logger("incident_response")
        self.key_manager = key_manager
        
        # Core components
        self.playbook_engine = PlaybookEngine()
        
        # Incident tracking
        self.active_incidents: Dict[str, IncidentRecord] = {}
        self.incident_history: deque = deque(maxlen=10000)
        
        # Containment management
        self.active_containments: Dict[str, ContainmentMeasure] = {}
        self.containment_policies: Dict[str, Dict[str, Any]] = {}
        
        # Response handlers
        self.response_handlers: Dict[str, Callable] = {
            'isolate_component': self._isolate_component,
            'quarantine_component': self._quarantine_component,
            'rate_limit_component': self._rate_limit_component,
            'block_network_access': self._block_network_access,
            'capture_forensics': self._capture_forensics,
            'escalate_incident': self._escalate_incident,
            'notify_stakeholders': self._notify_stakeholders,
            'restore_from_backup': self._restore_from_backup
        }
        
        # Escalation rules
        self.escalation_rules = {
            ThreatLevel.CRITICAL: EscalationLevel.SECURITY_TEAM,
            ThreatLevel.HIGH: EscalationLevel.SECURITY_TEAM,
            ThreatLevel.MEDIUM: EscalationLevel.AUTOMATED,
            ThreatLevel.LOW: EscalationLevel.AUTOMATED
        }
        
        # System state
        self.is_running = False
        self.response_task: Optional[asyncio.Task] = None
        
        # Configuration
        self.config = {
            'auto_containment_enabled': True,
            'max_containment_duration': 3600,  # 1 hour
            'escalation_timeout': 1800,  # 30 minutes
            'forensic_capture_enabled': True,
            'notification_enabled': True
        }
        
        # Statistics
        self.stats = {
            'incidents_processed': 0,
            'containments_applied': 0,
            'escalations_triggered': 0,
            'recoveries_completed': 0,
            'false_positives': 0,
            'average_response_time': 0.0
        }
        
        # Initialize containment policies
        self._initialize_containment_policies()
    
    def _initialize_containment_policies(self) -> None:
        """Initialize containment policies for different threat types."""
        self.containment_policies = {
            'malware': {
                'immediate_actions': ['isolate_component', 'capture_forensics'],
                'containment_level': ContainmentLevel.FULL_ISOLATION,
                'duration': 3600,  # 1 hour
                'escalation_threshold': ThreatLevel.HIGH
            },
            'insider_threat': {
                'immediate_actions': ['monitor_activities', 'restrict_privileges'],
                'containment_level': ContainmentLevel.PARTIAL_ISOLATION,
                'duration': 7200,  # 2 hours
                'escalation_threshold': ThreatLevel.MEDIUM
            },
            'ddos': {
                'immediate_actions': ['enable_rate_limiting', 'block_sources'],
                'containment_level': ContainmentLevel.RATE_LIMITING,
                'duration': 1800,  # 30 minutes
                'escalation_threshold': ThreatLevel.HIGH
            },
            'data_breach': {
                'immediate_actions': ['block_network_access', 'notify_stakeholders'],
                'containment_level': ContainmentLevel.FULL_ISOLATION,
                'duration': 7200,  # 2 hours
                'escalation_threshold': ThreatLevel.CRITICAL
            }
        }
    
    async def start_response_system(self) -> None:
        """Start the automated incident response system."""
        if self.is_running:
            return
        
        self.is_running = True
        self.response_task = asyncio.create_task(self._response_loop())
        self.logger.info("Automated incident response system started")
    
    async def stop_response_system(self) -> None:
        """Stop the automated incident response system."""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.response_task:
            self.response_task.cancel()
            try:
                await self.response_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Automated incident response system stopped")
    
    async def handle_security_incident(self, 
                                     incident: Union[SecurityIncident, AdvancedThreat],
                                     context: Dict[str, Any] = None) -> str:
        """
        Handle a security incident with automated response.
        
        Args:
            incident: Security incident or advanced threat
            context: Additional context information
            
        Returns:
            Incident ID for tracking
        """
        try:
            # Create incident record
            incident_record = await self._create_incident_record(incident, context or {})
            
            # Store incident
            self.active_incidents[incident_record.incident_id] = incident_record
            self.stats['incidents_processed'] += 1
            
            # Log incident
            self.logger.warning(f"Handling security incident: {incident_record.title} "
                              f"(ID: {incident_record.incident_id}, Severity: {incident_record.severity.name})")
            
            # Execute immediate response
            await self._execute_immediate_response(incident_record)
            
            # Apply containment measures
            if self.config['auto_containment_enabled']:
                await self._apply_containment_measures(incident_record)
            
            # Execute response playbook
            await self._execute_response_playbook(incident_record)
            
            # Check escalation requirements
            await self._check_escalation_requirements(incident_record)
            
            return incident_record.incident_id
            
        except Exception as e:
            self.logger.error(f"Failed to handle security incident: {e}")
            return ""
    
    async def _create_incident_record(self, 
                                    incident: Union[SecurityIncident, AdvancedThreat],
                                    context: Dict[str, Any]) -> IncidentRecord:
        """Create comprehensive incident record."""
        incident_id = self._generate_incident_id()
        current_time = time.time()
        
        if isinstance(incident, SecurityIncident):
            # Convert SecurityIncident to IncidentRecord
            record = IncidentRecord(
                incident_id=incident_id,
                title=f"Security Incident: {incident.attack_type.value}",
                description=incident.description,
                severity=incident.threat_level,
                status=IncidentStatus.NEW,
                created_at=current_time,
                updated_at=current_time,
                incident_type=incident.attack_type.value,
                detection_time=incident.timestamp
            )
            
            if incident.source_component:
                record.affected_components.add(incident.source_component)
            if incident.target_component:
                record.affected_components.add(incident.target_component)
            
            record.evidence = incident.evidence.copy()
            
        elif isinstance(incident, AdvancedThreat):
            # Convert AdvancedThreat to IncidentRecord
            record = IncidentRecord(
                incident_id=incident_id,
                title=f"Advanced Threat: {incident.category.value}",
                description=incident.attack_vector,
                severity=incident.severity,
                status=IncidentStatus.NEW,
                created_at=current_time,
                updated_at=current_time,
                incident_type=incident.category.value,
                detection_time=current_time
            )
            
            record.affected_components = incident.affected_components.copy()
            record.attack_vectors = [incident.attack_vector]
            record.evidence = incident.evidence.copy()
        
        else:
            raise ValueError(f"Unsupported incident type: {type(incident)}")
        
        # Add context information
        record.evidence.update(context)
        
        return record
    
    async def _execute_immediate_response(self, incident: IncidentRecord) -> None:
        """Execute immediate response actions."""
        try:
            immediate_actions = []
            
            # Determine immediate actions based on incident type
            if incident.incident_type in self.containment_policies:
                policy = self.containment_policies[incident.incident_type]
                immediate_actions = policy.get('immediate_actions', [])
            else:
                # Default immediate actions
                if incident.severity in [ThreatLevel.CRITICAL, ThreatLevel.HIGH]:
                    immediate_actions = ['isolate_component', 'capture_forensics']
                else:
                    immediate_actions = ['monitor_activities']
            
            # Execute immediate actions
            for action_type in immediate_actions:
                if action_type in self.response_handlers:
                    action = await self._execute_response_action(action_type, incident)
                    if action:
                        incident.actions_taken.append(action)
            
            # Update incident status
            incident.status = IncidentStatus.INVESTIGATING
            incident.updated_at = time.time()
            
        except Exception as e:
            self.logger.error(f"Immediate response execution failed: {e}")
    
    async def _apply_containment_measures(self, incident: IncidentRecord) -> None:
        """Apply appropriate containment measures."""
        try:
            # Determine containment level
            containment_level = self._determine_containment_level(incident)
            
            if containment_level == ContainmentLevel.NONE:
                return
            
            # Create containment measure
            measure = ContainmentMeasure(
                measure_id=self._generate_measure_id(),
                containment_level=containment_level,
                affected_components=incident.affected_components.copy(),
                applied_at=time.time(),
                expires_at=time.time() + self.config['max_containment_duration'],
                description=f"Containment for {incident.incident_type} incident"
            )
            
            # Apply containment
            success = await self._apply_containment_measure(measure, incident)
            measure.success = success
            
            if success:
                self.active_containments[measure.measure_id] = measure
                incident.containment_measures.append(measure)
                incident.containment_time = time.time()
                incident.status = IncidentStatus.CONTAINING
                self.stats['containments_applied'] += 1
                
                self.logger.info(f"Applied {containment_level.value} containment for incident {incident.incident_id}")
            
        except Exception as e:
            self.logger.error(f"Containment application failed: {e}")
    
    def _determine_containment_level(self, incident: IncidentRecord) -> ContainmentLevel:
        """Determine appropriate containment level for incident."""
        try:
            # Check policy-based containment
            if incident.incident_type in self.containment_policies:
                policy = self.containment_policies[incident.incident_type]
                return policy.get('containment_level', ContainmentLevel.MONITORING)
            
            # Severity-based containment
            if incident.severity == ThreatLevel.CRITICAL:
                return ContainmentLevel.FULL_ISOLATION
            elif incident.severity == ThreatLevel.HIGH:
                return ContainmentLevel.PARTIAL_ISOLATION
            elif incident.severity == ThreatLevel.MEDIUM:
                return ContainmentLevel.RATE_LIMITING
            else:
                return ContainmentLevel.MONITORING
            
        except Exception as e:
            self.logger.error(f"Containment level determination failed: {e}")
            return ContainmentLevel.MONITORING
    
    async def _apply_containment_measure(self, 
                                       measure: ContainmentMeasure, 
                                       incident: IncidentRecord) -> bool:
        """Apply specific containment measure."""
        try:
            containment_actions = {
                ContainmentLevel.MONITORING: 'monitor_activities',
                ContainmentLevel.RATE_LIMITING: 'rate_limit_component',
                ContainmentLevel.PARTIAL_ISOLATION: 'restrict_network_access',
                ContainmentLevel.FULL_ISOLATION: 'isolate_component',
                ContainmentLevel.QUARANTINE: 'quarantine_component',
                ContainmentLevel.SHUTDOWN: 'shutdown_component'
            }
            
            action_type = containment_actions.get(measure.containment_level)
            if not action_type:
                return False
            
            # Execute containment action
            action = await self._execute_response_action(action_type, incident)
            if action and action.success:
                incident.actions_taken.append(action)
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Containment measure application failed: {e}")
            return False
    
    async def _execute_response_playbook(self, incident: IncidentRecord) -> None:
        """Execute appropriate response playbook."""
        try:
            # Determine playbook based on incident type
            playbook_mapping = {
                'malware_injection': 'malware_infection',
                'data_exfiltration': 'data_exfiltration',
                'insider_threat': 'insider_threat',
                'ddos': 'ddos_attack',
                'zero_day_exploit': 'zero_day_exploit'
            }
            
            playbook_name = playbook_mapping.get(incident.incident_type)
            if not playbook_name:
                playbook_name = 'malware_infection'  # Default playbook
            
            # Execute playbook
            context = {
                'incident_id': incident.incident_id,
                'severity': incident.severity.name,
                'affected_components': list(incident.affected_components)
            }
            
            actions = await self.playbook_engine.execute_playbook(playbook_name, incident, context)
            incident.actions_taken.extend(actions)
            
            # Update incident status
            incident.status = IncidentStatus.ERADICATING
            incident.eradication_time = time.time()
            
        except Exception as e:
            self.logger.error(f"Response playbook execution failed: {e}")
    
    async def _check_escalation_requirements(self, incident: IncidentRecord) -> None:
        """Check if incident requires escalation."""
        try:
            # Determine escalation level
            required_escalation = self.escalation_rules.get(incident.severity, EscalationLevel.AUTOMATED)
            
            # Check for automatic escalation triggers
            if (incident.severity == ThreatLevel.CRITICAL or
                len(incident.affected_components) > 5 or
                'data_breach' in incident.incident_type):
                required_escalation = EscalationLevel.SECURITY_TEAM
            
            # Apply escalation if needed
            if required_escalation != EscalationLevel.AUTOMATED:
                await self._escalate_incident(incident, required_escalation)
            
        except Exception as e:
            self.logger.error(f"Escalation check failed: {e}")
    
    async def _escalate_incident(self, 
                               incident: IncidentRecord, 
                               escalation_level: EscalationLevel = None) -> None:
        """Escalate incident to appropriate level."""
        try:
            if escalation_level:
                incident.escalation_level = escalation_level
            
            # Execute escalation action
            action = await self._execute_response_action('escalate_incident', incident)
            if action:
                incident.actions_taken.append(action)
                self.stats['escalations_triggered'] += 1
            
            self.logger.warning(f"Escalated incident {incident.incident_id} to {incident.escalation_level.value}")
            
        except Exception as e:
            self.logger.error(f"Incident escalation failed: {e}")
    
    async def _execute_response_action(self, 
                                     action_type: str, 
                                     incident: IncidentRecord) -> Optional[IncidentAction]:
        """Execute a specific response action."""
        try:
            if action_type not in self.response_handlers:
                self.logger.error(f"Unknown response action: {action_type}")
                return None
            
            start_time = time.time()
            
            # Execute action handler
            success = await self.response_handlers[action_type](incident)
            
            duration = time.time() - start_time
            
            action = IncidentAction(
                action_id=self._generate_action_id(),
                timestamp=start_time,
                action_type=action_type,
                description=f"Executed {action_type} for incident response",
                executor="automated_response",
                success=success,
                duration=duration,
                details={'incident_id': incident.incident_id}
            )
            
            return action
            
        except Exception as e:
            self.logger.error(f"Response action execution failed: {e}")
            return None
    
    # Response action handlers
    async def _isolate_component(self, incident: IncidentRecord) -> bool:
        """Isolate affected components."""
        try:
            for component_id in incident.affected_components:
                # In practice, this would integrate with network isolation systems
                self.logger.warning(f"ISOLATION: Component {component_id} isolated")
            return True
        except Exception as e:
            self.logger.error(f"Component isolation failed: {e}")
            return False
    
    async def _quarantine_component(self, incident: IncidentRecord) -> bool:
        """Quarantine affected components."""
        try:
            for component_id in incident.affected_components:
                self.logger.warning(f"QUARANTINE: Component {component_id} quarantined")
            return True
        except Exception as e:
            self.logger.error(f"Component quarantine failed: {e}")
            return False
    
    async def _rate_limit_component(self, incident: IncidentRecord) -> bool:
        """Apply rate limiting to affected components."""
        try:
            for component_id in incident.affected_components:
                self.logger.info(f"RATE LIMIT: Applied to component {component_id}")
            return True
        except Exception as e:
            self.logger.error(f"Rate limiting failed: {e}")
            return False
    
    async def _block_network_access(self, incident: IncidentRecord) -> bool:
        """Block network access for affected components."""
        try:
            for component_id in incident.affected_components:
                self.logger.warning(f"NETWORK BLOCK: Component {component_id} network access blocked")
            return True
        except Exception as e:
            self.logger.error(f"Network access blocking failed: {e}")
            return False
    
    async def _capture_forensics(self, incident: IncidentRecord) -> bool:
        """Capture forensic evidence."""
        try:
            if not self.config['forensic_capture_enabled']:
                return True
            
            forensic_data = {
                'incident_id': incident.incident_id,
                'timestamp': time.time(),
                'affected_components': list(incident.affected_components),
                'evidence': incident.evidence,
                'system_state': 'captured'  # In practice, would capture actual system state
            }
            
            # In practice, this would save to secure forensic storage
            self.logger.info(f"FORENSICS: Captured evidence for incident {incident.incident_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Forensic capture failed: {e}")
            return False
    
    async def _notify_stakeholders(self, incident: IncidentRecord) -> bool:
        """Notify relevant stakeholders."""
        try:
            if not self.config['notification_enabled']:
                return True
            
            # In practice, this would send actual notifications
            self.logger.warning(f"NOTIFICATION: Stakeholders notified of incident {incident.incident_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Stakeholder notification failed: {e}")
            return False
    
    async def _restore_from_backup(self, incident: IncidentRecord) -> bool:
        """Restore affected components from backup."""
        try:
            for component_id in incident.affected_components:
                # In practice, this would trigger actual backup restoration
                self.logger.info(f"RESTORE: Component {component_id} restored from backup")
            
            incident.status = IncidentStatus.RECOVERING
            incident.recovery_time = time.time()
            self.stats['recoveries_completed'] += 1
            return True
            
        except Exception as e:
            self.logger.error(f"Backup restoration failed: {e}")
            return False
    
    async def resolve_incident(self, incident_id: str, resolution_notes: str = "") -> bool:
        """Resolve an incident and perform cleanup."""
        try:
            if incident_id not in self.active_incidents:
                return False
            
            incident = self.active_incidents[incident_id]
            
            # Remove active containments
            for measure in incident.containment_measures:
                if measure.measure_id in self.active_containments:
                    await self._remove_containment_measure(measure)
                    del self.active_containments[measure.measure_id]
            
            # Update incident status
            incident.status = IncidentStatus.RESOLVED
            incident.updated_at = time.time()
            if not incident.recovery_time:
                incident.recovery_time = time.time()
            
            # Calculate response effectiveness
            incident.response_effectiveness = self._calculate_response_effectiveness(incident)
            
            # Move to history
            self.incident_history.append(incident)
            del self.active_incidents[incident_id]
            
            self.logger.info(f"Resolved incident {incident_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Incident resolution failed: {e}")
            return False
    
    async def _remove_containment_measure(self, measure: ContainmentMeasure) -> None:
        """Remove a containment measure."""
        try:
            for component_id in measure.affected_components:
                self.logger.info(f"CONTAINMENT REMOVED: Component {component_id} containment lifted")
        except Exception as e:
            self.logger.error(f"Containment removal failed: {e}")
    
    def _calculate_response_effectiveness(self, incident: IncidentRecord) -> float:
        """Calculate response effectiveness score."""
        try:
            effectiveness = 0.0
            
            # Time-based scoring
            response_time = incident.get_response_time()
            if response_time:
                if response_time < 300:  # 5 minutes
                    effectiveness += 0.4
                elif response_time < 1800:  # 30 minutes
                    effectiveness += 0.3
                else:
                    effectiveness += 0.1
            
            # Action success rate
            successful_actions = sum(1 for action in incident.actions_taken if action.success)
            total_actions = len(incident.actions_taken)
            if total_actions > 0:
                effectiveness += 0.3 * (successful_actions / total_actions)
            
            # Containment effectiveness
            if incident.containment_time and incident.detection_time:
                containment_delay = incident.containment_time - incident.detection_time
                if containment_delay < 60:  # 1 minute
                    effectiveness += 0.3
                elif containment_delay < 300:  # 5 minutes
                    effectiveness += 0.2
                else:
                    effectiveness += 0.1
            
            return min(1.0, effectiveness)
            
        except Exception as e:
            self.logger.error(f"Response effectiveness calculation failed: {e}")
            return 0.0
    
    async def _response_loop(self) -> None:
        """Main response loop for continuous monitoring."""
        while self.is_running:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                # Check containment expirations
                await self._check_containment_expirations()
                
                # Update incident statuses
                await self._update_incident_statuses()
                
                # Clean up old data
                self._cleanup_old_data()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Response loop error: {e}")
                await asyncio.sleep(60)
    
    async def _check_containment_expirations(self) -> None:
        """Check for expired containment measures."""
        try:
            current_time = time.time()
            expired_measures = []
            
            for measure_id, measure in self.active_containments.items():
                if measure.expires_at and current_time > measure.expires_at:
                    expired_measures.append(measure_id)
            
            # Remove expired containments
            for measure_id in expired_measures:
                measure = self.active_containments[measure_id]
                await self._remove_containment_measure(measure)
                del self.active_containments[measure_id]
                
                self.logger.info(f"Expired containment measure {measure_id}")
        
        except Exception as e:
            self.logger.error(f"Containment expiration check failed: {e}")
    
    async def _update_incident_statuses(self) -> None:
        """Update incident statuses based on current state."""
        try:
            for incident in self.active_incidents.values():
                # Auto-resolve incidents that have been recovering for a while
                if (incident.status == IncidentStatus.RECOVERING and
                    incident.recovery_time and
                    time.time() - incident.recovery_time > 3600):  # 1 hour
                    
                    await self.resolve_incident(incident.incident_id, "Auto-resolved after recovery period")
        
        except Exception as e:
            self.logger.error(f"Incident status update failed: {e}")
    
    def _cleanup_old_data(self) -> None:
        """Clean up old incident data."""
        try:
            # Keep only recent history
            while len(self.incident_history) > 1000:
                self.incident_history.popleft()
        
        except Exception as e:
            self.logger.error(f"Data cleanup failed: {e}")
    
    def _generate_incident_id(self) -> str:
        """Generate unique incident ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"INC_{timestamp}_{random_suffix}"
    
    def _generate_measure_id(self) -> str:
        """Generate unique containment measure ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"CTN_{timestamp}_{random_suffix}"
    
    def _generate_action_id(self) -> str:
        """Generate unique action ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"ACT_{timestamp}_{random_suffix}"
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            'is_running': self.is_running,
            'active_incidents': len(self.active_incidents),
            'active_containments': len(self.active_containments),
            'incident_history_count': len(self.incident_history),
            'statistics': self.stats.copy(),
            'configuration': self.config.copy()
        }
    
    def get_incident_summary(self) -> Dict[str, Any]:
        """Get summary of incidents and response activities."""
        status_counts = {status.value: 0 for status in IncidentStatus}
        severity_counts = {level.name: 0 for level in ThreatLevel}
        
        for incident in self.active_incidents.values():
            status_counts[incident.status.value] += 1
            severity_counts[incident.severity.name] += 1
        
        return {
            'active_incidents': len(self.active_incidents),
            'status_distribution': status_counts,
            'severity_distribution': severity_counts,
            'recent_incidents': [
                incident.to_dict() for incident in list(self.incident_history)[-10:]
            ]
        }