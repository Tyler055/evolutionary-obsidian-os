"""
Intrusion Detection and Prevention System (IDS/IPS) for ObsidianOS.

Implements real-time threat detection, behavioral analysis, and automated
response mechanisms to protect against security intrusions.
"""

import asyncio
import time
import hashlib
import json
import statistics
from typing import Dict, List, Optional, Set, Tuple, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import threading

from obsidian_os.security.binary_frame import BinaryFrame, OpCode
from obsidian_os.security.network_segmentation import NetworkTrafficLog, NetworkZone
from obsidian_os.utils.logging import get_component_logger


class ThreatLevel(Enum):
    """Threat severity levels."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class AttackType(Enum):
    """Types of detected attacks."""
    BRUTE_FORCE = "brute_force"
    DDoS = "ddos"
    PORT_SCAN = "port_scan"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    DATA_EXFILTRATION = "data_exfiltration"
    MALWARE_INJECTION = "malware_injection"
    INSIDER_THREAT = "insider_threat"
    CONSENSUS_MANIPULATION = "consensus_manipulation"
    FRAME_TAMPERING = "frame_tampering"
    TIMING_ATTACK = "timing_attack"


class ResponseAction(Enum):
    """Automated response actions."""
    LOG_ONLY = "log_only"
    RATE_LIMIT = "rate_limit"
    TEMPORARY_BLOCK = "temporary_block"
    PERMANENT_BLOCK = "permanent_block"
    QUARANTINE_COMPONENT = "quarantine_component"
    EMERGENCY_SHUTDOWN = "emergency_shutdown"
    ALERT_ADMIN = "alert_admin"


@dataclass
class ThreatSignature:
    """Signature-based threat detection pattern."""
    signature_id: str
    name: str
    attack_type: AttackType
    pattern: str
    threshold: int
    time_window: int  # seconds
    enabled: bool = True
    false_positive_rate: float = 0.0
    
    def matches(self, events: List[Any]) -> bool:
        """Check if events match this signature pattern."""
        # Simplified pattern matching - in production, use more sophisticated algorithms
        return len(events) >= self.threshold


@dataclass
class SecurityIncident:
    """Security incident detected by IDS."""
    incident_id: str
    timestamp: float
    attack_type: AttackType
    threat_level: ThreatLevel
    source_component: Optional[int]
    target_component: Optional[int]
    source_ip: Optional[str]
    target_ip: Optional[str]
    description: str
    evidence: Dict[str, Any]
    signature_id: Optional[str] = None
    confidence: float = 0.0
    response_actions: List[ResponseAction] = field(default_factory=list)
    resolved: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert incident to dictionary for serialization."""
        return {
            'incident_id': self.incident_id,
            'timestamp': self.timestamp,
            'attack_type': self.attack_type.value,
            'threat_level': self.threat_level.value,
            'source_component': self.source_component,
            'target_component': self.target_component,
            'source_ip': self.source_ip,
            'target_ip': self.target_ip,
            'description': self.description,
            'evidence': self.evidence,
            'signature_id': self.signature_id,
            'confidence': self.confidence,
            'response_actions': [action.value for action in self.response_actions],
            'resolved': self.resolved
        }


@dataclass
class ComponentBehaviorProfile:
    """Behavioral profile for anomaly detection."""
    component_id: int
    normal_request_rate: float = 0.0
    normal_response_time: float = 0.0
    typical_opcodes: Set[OpCode] = field(default_factory=set)
    connection_patterns: Dict[int, int] = field(default_factory=dict)
    activity_timeline: deque = field(default_factory=lambda: deque(maxlen=1000))
    baseline_established: bool = False
    last_updated: float = field(default_factory=time.time)
    
    def update_profile(self, frame: BinaryFrame, response_time: float = 0.0) -> None:
        """Update behavioral profile with new data."""
        current_time = time.time()
        
        # Update activity timeline
        self.activity_timeline.append({
            'timestamp': current_time,
            'opcode': frame.opcode,
            'response_time': response_time,
            'confidence': frame.confidence
        })
        
        # Update typical opcodes
        self.typical_opcodes.add(frame.opcode)
        
        # Calculate normal metrics
        if len(self.activity_timeline) >= 50:
            recent_activities = list(self.activity_timeline)[-50:]
            
            # Calculate request rate (requests per minute)
            time_span = current_time - recent_activities[0]['timestamp']
            if time_span > 0:
                self.normal_request_rate = len(recent_activities) / (time_span / 60.0)
            
            # Calculate average response time
            response_times = [a['response_time'] for a in recent_activities if a['response_time'] > 0]
            if response_times:
                self.normal_response_time = statistics.mean(response_times)
            
            self.baseline_established = True
        
        self.last_updated = current_time


class IntrusionDetectionSystem:
    """
    Comprehensive Intrusion Detection and Prevention System.
    
    Provides real-time monitoring, threat detection, behavioral analysis,
    and automated response capabilities for ObsidianOS security.
    """
    
    def __init__(self):
        """Initialize the IDS/IPS system."""
        self.logger = get_component_logger("intrusion_detection")
        
        # Threat detection
        self.threat_signatures: Dict[str, ThreatSignature] = {}
        self.security_incidents: deque = deque(maxlen=10000)
        self.active_threats: Dict[str, SecurityIncident] = {}
        
        # Behavioral analysis
        self.component_profiles: Dict[int, ComponentBehaviorProfile] = {}
        self.anomaly_thresholds = {
            'request_rate_multiplier': 5.0,
            'response_time_multiplier': 3.0,
            'unusual_opcode_threshold': 0.1,
            'connection_anomaly_threshold': 0.2
        }
        
        # Response system
        self.response_handlers: Dict[ResponseAction, Callable] = {}
        self.blocked_components: Set[int] = set()
        self.quarantined_components: Set[int] = set()
        
        # Monitoring state
        self.is_running = False
        self.monitoring_task: Optional[asyncio.Task] = None
        self.detection_stats = {
            'total_events_processed': 0,
            'threats_detected': 0,
            'false_positives': 0,
            'incidents_resolved': 0,
            'response_actions_taken': 0
        }
        
        # Initialize default signatures and handlers
        self._initialize_threat_signatures()
        self._initialize_response_handlers()
    
    def _initialize_threat_signatures(self) -> None:
        """Initialize default threat detection signatures."""
        signatures = [
            ThreatSignature(
                signature_id="brute_force_login",
                name="Brute Force Login Attempts",
                attack_type=AttackType.BRUTE_FORCE,
                pattern="repeated_failed_auth",
                threshold=10,
                time_window=300  # 5 minutes
            ),
            ThreatSignature(
                signature_id="ddos_flood",
                name="DDoS Flood Attack",
                attack_type=AttackType.DDoS,
                pattern="excessive_requests",
                threshold=1000,
                time_window=60  # 1 minute
            ),
            ThreatSignature(
                signature_id="port_scanning",
                name="Port Scanning Activity",
                attack_type=AttackType.PORT_SCAN,
                pattern="sequential_port_access",
                threshold=20,
                time_window=120  # 2 minutes
            ),
            ThreatSignature(
                signature_id="consensus_manipulation",
                name="Consensus Manipulation Attempt",
                attack_type=AttackType.CONSENSUS_MANIPULATION,
                pattern="suspicious_voting_pattern",
                threshold=3,
                time_window=600  # 10 minutes
            ),
            ThreatSignature(
                signature_id="frame_tampering",
                name="Binary Frame Tampering",
                attack_type=AttackType.FRAME_TAMPERING,
                pattern="mac_verification_failures",
                threshold=5,
                time_window=300  # 5 minutes
            ),
            ThreatSignature(
                signature_id="privilege_escalation",
                name="Privilege Escalation Attempt",
                attack_type=AttackType.PRIVILEGE_ESCALATION,
                pattern="unauthorized_opcode_usage",
                threshold=1,
                time_window=60  # 1 minute
            )
        ]
        
        for signature in signatures:
            self.threat_signatures[signature.signature_id] = signature
        
        self.logger.info(f"Initialized {len(signatures)} threat detection signatures")
    
    def _initialize_response_handlers(self) -> None:
        """Initialize automated response handlers."""
        self.response_handlers = {
            ResponseAction.LOG_ONLY: self._handle_log_only,
            ResponseAction.RATE_LIMIT: self._handle_rate_limit,
            ResponseAction.TEMPORARY_BLOCK: self._handle_temporary_block,
            ResponseAction.PERMANENT_BLOCK: self._handle_permanent_block,
            ResponseAction.QUARANTINE_COMPONENT: self._handle_quarantine_component,
            ResponseAction.EMERGENCY_SHUTDOWN: self._handle_emergency_shutdown,
            ResponseAction.ALERT_ADMIN: self._handle_alert_admin
        }
    
    async def start_monitoring(self) -> None:
        """Start the IDS monitoring system."""
        if self.is_running:
            return
        
        self.is_running = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("Intrusion detection system started")
    
    async def stop_monitoring(self) -> None:
        """Stop the IDS monitoring system."""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Intrusion detection system stopped")
    
    async def analyze_frame(self, frame: BinaryFrame, response_time: float = 0.0) -> List[SecurityIncident]:
        """
        Analyze a binary frame for potential security threats.
        
        Args:
            frame: Binary frame to analyze
            response_time: Response time for the frame processing
            
        Returns:
            List of detected security incidents
        """
        incidents = []
        
        try:
            self.detection_stats['total_events_processed'] += 1
            
            # Update component behavioral profile
            self._update_component_profile(frame, response_time)
            
            # Signature-based detection
            signature_incidents = await self._detect_signature_threats(frame)
            incidents.extend(signature_incidents)
            
            # Behavioral anomaly detection
            anomaly_incidents = await self._detect_behavioral_anomalies(frame)
            incidents.extend(anomaly_incidents)
            
            # Frame integrity analysis
            integrity_incidents = await self._analyze_frame_integrity(frame)
            incidents.extend(integrity_incidents)
            
            # Process detected incidents
            for incident in incidents:
                await self._process_security_incident(incident)
            
            return incidents
            
        except Exception as e:
            self.logger.error(f"Frame analysis failed: {e}")
            return []
    
    def _update_component_profile(self, frame: BinaryFrame, response_time: float) -> None:
        """Update behavioral profile for the source component."""
        component_id = frame.header.source_id
        
        if component_id not in self.component_profiles:
            self.component_profiles[component_id] = ComponentBehaviorProfile(component_id)
        
        profile = self.component_profiles[component_id]
        profile.update_profile(frame, response_time)
    
    async def _detect_signature_threats(self, frame: BinaryFrame) -> List[SecurityIncident]:
        """Detect threats using signature-based patterns."""
        incidents = []
        
        try:
            component_id = frame.header.source_id
            current_time = time.time()
            
            # Check each signature
            for signature in self.threat_signatures.values():
                if not signature.enabled:
                    continue
                
                # Get recent events for this component
                recent_events = [
                    incident for incident in self.security_incidents
                    if (current_time - incident.timestamp < signature.time_window and
                        incident.source_component == component_id)
                ]
                
                # Check specific signature patterns
                if signature.attack_type == AttackType.FRAME_TAMPERING:
                    # Check for MAC verification failures
                    mac_failures = [e for e in recent_events if 'mac_failure' in e.evidence]
                    if len(mac_failures) >= signature.threshold:
                        incidents.append(self._create_incident(
                            AttackType.FRAME_TAMPERING,
                            ThreatLevel.HIGH,
                            component_id,
                            None,
                            f"Frame tampering detected: {len(mac_failures)} MAC failures",
                            {'mac_failures': len(mac_failures), 'signature_id': signature.signature_id},
                            signature.signature_id,
                            0.8
                        ))
                
                elif signature.attack_type == AttackType.DDoS:
                    # Check for excessive request rate
                    if len(recent_events) >= signature.threshold:
                        incidents.append(self._create_incident(
                            AttackType.DDoS,
                            ThreatLevel.CRITICAL,
                            component_id,
                            None,
                            f"DDoS attack detected: {len(recent_events)} requests in {signature.time_window}s",
                            {'request_count': len(recent_events), 'signature_id': signature.signature_id},
                            signature.signature_id,
                            0.9
                        ))
                
                elif signature.attack_type == AttackType.PRIVILEGE_ESCALATION:
                    # Check for unauthorized opcode usage
                    if frame.opcode in [OpCode.SHUTDOWN, OpCode.CONSENSUS_VOTE]:
                        incidents.append(self._create_incident(
                            AttackType.PRIVILEGE_ESCALATION,
                            ThreatLevel.CRITICAL,
                            component_id,
                            None,
                            f"Privilege escalation attempt: unauthorized {frame.opcode.name}",
                            {'opcode': frame.opcode.name, 'signature_id': signature.signature_id},
                            signature.signature_id,
                            0.7
                        ))
            
            return incidents
            
        except Exception as e:
            self.logger.error(f"Signature threat detection failed: {e}")
            return []
    
    async def _detect_behavioral_anomalies(self, frame: BinaryFrame) -> List[SecurityIncident]:
        """Detect threats using behavioral anomaly analysis."""
        incidents = []
        
        try:
            component_id = frame.header.source_id
            
            if component_id not in self.component_profiles:
                return []
            
            profile = self.component_profiles[component_id]
            
            if not profile.baseline_established:
                return []
            
            # Check request rate anomaly
            current_time = time.time()
            recent_activities = [
                a for a in profile.activity_timeline
                if current_time - a['timestamp'] < 60  # Last minute
            ]
            
            current_rate = len(recent_activities)
            if (profile.normal_request_rate > 0 and 
                current_rate > profile.normal_request_rate * self.anomaly_thresholds['request_rate_multiplier']):
                
                incidents.append(self._create_incident(
                    AttackType.DDoS,
                    ThreatLevel.MEDIUM,
                    component_id,
                    None,
                    f"Abnormal request rate: {current_rate} vs normal {profile.normal_request_rate:.1f}",
                    {
                        'current_rate': current_rate,
                        'normal_rate': profile.normal_request_rate,
                        'anomaly_type': 'request_rate'
                    },
                    None,
                    0.6
                ))
            
            # Check for unusual opcodes
            if frame.opcode not in profile.typical_opcodes:
                # Calculate how unusual this opcode is
                total_opcodes = len(profile.typical_opcodes)
                if total_opcodes > 5:  # Only check if we have enough baseline data
                    incidents.append(self._create_incident(
                        AttackType.INSIDER_THREAT,
                        ThreatLevel.LOW,
                        component_id,
                        None,
                        f"Unusual opcode usage: {frame.opcode.name}",
                        {
                            'unusual_opcode': frame.opcode.name,
                            'typical_opcodes': list(op.name for op in profile.typical_opcodes),
                            'anomaly_type': 'unusual_opcode'
                        },
                        None,
                        0.4
                    ))
            
            return incidents
            
        except Exception as e:
            self.logger.error(f"Behavioral anomaly detection failed: {e}")
            return []
    
    async def _analyze_frame_integrity(self, frame: BinaryFrame) -> List[SecurityIncident]:
        """Analyze frame integrity for tampering or corruption."""
        incidents = []
        
        try:
            # Check frame structure integrity
            if not frame.validate():
                incidents.append(self._create_incident(
                    AttackType.FRAME_TAMPERING,
                    ThreatLevel.HIGH,
                    frame.header.source_id,
                    None,
                    "Frame integrity validation failed",
                    {
                        'validation_failed': True,
                        'frame_size': len(frame.serialize()) if hasattr(frame, 'serialize') else 0
                    },
                    None,
                    0.8
                ))
            
            # Check for suspicious confidence values
            if frame.confidence == 0 or frame.confidence == 255:
                incidents.append(self._create_incident(
                    AttackType.FRAME_TAMPERING,
                    ThreatLevel.LOW,
                    frame.header.source_id,
                    None,
                    f"Suspicious confidence value: {frame.confidence}",
                    {'confidence': frame.confidence},
                    None,
                    0.3
                ))
            
            # Check timestamp validity
            current_time = time.time()
            time_diff = abs(current_time - frame.header.timestamp)
            if time_diff > 3600:  # More than 1 hour difference
                incidents.append(self._create_incident(
                    AttackType.TIMING_ATTACK,
                    ThreatLevel.MEDIUM,
                    frame.header.source_id,
                    None,
                    f"Suspicious timestamp: {time_diff:.0f}s difference",
                    {
                        'time_difference': time_diff,
                        'frame_timestamp': frame.header.timestamp,
                        'current_timestamp': current_time
                    },
                    None,
                    0.5
                ))
            
            return incidents
            
        except Exception as e:
            self.logger.error(f"Frame integrity analysis failed: {e}")
            return []
    
    def _create_incident(self,
                        attack_type: AttackType,
                        threat_level: ThreatLevel,
                        source_component: Optional[int],
                        target_component: Optional[int],
                        description: str,
                        evidence: Dict[str, Any],
                        signature_id: Optional[str] = None,
                        confidence: float = 0.5) -> SecurityIncident:
        """Create a new security incident."""
        incident_id = self._generate_incident_id()
        
        incident = SecurityIncident(
            incident_id=incident_id,
            timestamp=time.time(),
            attack_type=attack_type,
            threat_level=threat_level,
            source_component=source_component,
            target_component=target_component,
            description=description,
            evidence=evidence,
            signature_id=signature_id,
            confidence=confidence
        )
        
        return incident
    
    async def _process_security_incident(self, incident: SecurityIncident) -> None:
        """Process a detected security incident and trigger responses."""
        try:
            # Add to incident log
            self.security_incidents.append(incident)
            self.active_threats[incident.incident_id] = incident
            self.detection_stats['threats_detected'] += 1
            
            # Determine response actions based on threat level and type
            response_actions = self._determine_response_actions(incident)
            incident.response_actions = response_actions
            
            # Execute response actions
            for action in response_actions:
                if action in self.response_handlers:
                    await self.response_handlers[action](incident)
                    self.detection_stats['response_actions_taken'] += 1
            
            # Log the incident
            self.logger.warning(f"Security incident detected: {incident.attack_type.value} "
                              f"(Level: {incident.threat_level.value}, "
                              f"Confidence: {incident.confidence:.2f}) - {incident.description}")
            
        except Exception as e:
            self.logger.error(f"Failed to process security incident: {e}")
    
    def _determine_response_actions(self, incident: SecurityIncident) -> List[ResponseAction]:
        """Determine appropriate response actions for an incident."""
        actions = [ResponseAction.LOG_ONLY]  # Always log
        
        # Critical threats
        if incident.threat_level == ThreatLevel.CRITICAL:
            if incident.attack_type in [AttackType.PRIVILEGE_ESCALATION, AttackType.CONSENSUS_MANIPULATION]:
                actions.extend([ResponseAction.QUARANTINE_COMPONENT, ResponseAction.ALERT_ADMIN])
            elif incident.attack_type == AttackType.DDoS:
                actions.extend([ResponseAction.RATE_LIMIT, ResponseAction.TEMPORARY_BLOCK])
        
        # High threats
        elif incident.threat_level == ThreatLevel.HIGH:
            if incident.attack_type == AttackType.FRAME_TAMPERING:
                actions.append(ResponseAction.TEMPORARY_BLOCK)
            elif incident.attack_type == AttackType.BRUTE_FORCE:
                actions.append(ResponseAction.RATE_LIMIT)
        
        # Medium threats
        elif incident.threat_level == ThreatLevel.MEDIUM:
            actions.append(ResponseAction.RATE_LIMIT)
        
        # Add admin alert for high confidence incidents
        if incident.confidence > 0.8:
            actions.append(ResponseAction.ALERT_ADMIN)
        
        return actions
    
    # Response handlers
    async def _handle_log_only(self, incident: SecurityIncident) -> None:
        """Log the incident without taking action."""
        pass  # Logging is handled in _process_security_incident
    
    async def _handle_rate_limit(self, incident: SecurityIncident) -> None:
        """Apply rate limiting to the source component."""
        if incident.source_component:
            # In a real implementation, this would integrate with rate limiting system
            self.logger.info(f"Applied rate limiting to component {incident.source_component}")
    
    async def _handle_temporary_block(self, incident: SecurityIncident) -> None:
        """Temporarily block the source component."""
        if incident.source_component:
            self.blocked_components.add(incident.source_component)
            self.logger.warning(f"Temporarily blocked component {incident.source_component}")
            
            # Schedule unblock after 1 hour
            asyncio.create_task(self._schedule_unblock(incident.source_component, 3600))
    
    async def _handle_permanent_block(self, incident: SecurityIncident) -> None:
        """Permanently block the source component."""
        if incident.source_component:
            self.blocked_components.add(incident.source_component)
            self.logger.critical(f"Permanently blocked component {incident.source_component}")
    
    async def _handle_quarantine_component(self, incident: SecurityIncident) -> None:
        """Quarantine the source component."""
        if incident.source_component:
            self.quarantined_components.add(incident.source_component)
            self.logger.critical(f"Quarantined component {incident.source_component}")
    
    async def _handle_emergency_shutdown(self, incident: SecurityIncident) -> None:
        """Trigger emergency shutdown procedures."""
        self.logger.critical(f"EMERGENCY SHUTDOWN triggered by incident {incident.incident_id}")
        # In a real implementation, this would trigger system-wide shutdown
    
    async def _handle_alert_admin(self, incident: SecurityIncident) -> None:
        """Send alert to system administrators."""
        self.logger.critical(f"ADMIN ALERT: {incident.description} (ID: {incident.incident_id})")
        # In a real implementation, this would send notifications via email, SMS, etc.
    
    async def _schedule_unblock(self, component_id: int, delay: int) -> None:
        """Schedule component unblocking after delay."""
        await asyncio.sleep(delay)
        self.blocked_components.discard(component_id)
        self.logger.info(f"Unblocked component {component_id} after {delay} seconds")
    
    def is_component_blocked(self, component_id: int) -> bool:
        """Check if a component is currently blocked."""
        return component_id in self.blocked_components
    
    def is_component_quarantined(self, component_id: int) -> bool:
        """Check if a component is currently quarantined."""
        return component_id in self.quarantined_components
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status and statistics."""
        current_time = time.time()
        
        # Count active threats by level
        active_threats_by_level = {level.name: 0 for level in ThreatLevel}
        for incident in self.active_threats.values():
            if not incident.resolved:
                active_threats_by_level[incident.threat_level.name] += 1
        
        # Recent incidents (last hour)
        recent_incidents = [
            incident for incident in self.security_incidents
            if current_time - incident.timestamp < 3600
        ]
        
        return {
            'monitoring_active': self.is_running,
            'total_signatures': len(self.threat_signatures),
            'active_threats': len(self.active_threats),
            'active_threats_by_level': active_threats_by_level,
            'recent_incidents_1h': len(recent_incidents),
            'blocked_components': len(self.blocked_components),
            'quarantined_components': len(self.quarantined_components),
            'component_profiles': len(self.component_profiles),
            'detection_statistics': self.detection_stats.copy()
        }
    
    def _generate_incident_id(self) -> str:
        """Generate a unique incident ID."""
        timestamp = int(time.time())
        hash_input = f"{timestamp}_{len(self.security_incidents)}"
        hash_suffix = hashlib.md5(hash_input.encode()).hexdigest()[:8]
        return f"INC_{timestamp}_{hash_suffix}"
    
    async def _monitoring_loop(self) -> None:
        """Main monitoring loop for continuous threat detection."""
        while self.is_running:
            try:
                current_time = time.time()
                
                # Clean up old incidents
                self._cleanup_old_incidents()
                
                # Update component profiles
                self._update_baseline_profiles()
                
                # Check for pattern-based threats
                await self._check_pattern_threats()
                
                # Resolve incidents that are no longer active
                self._resolve_inactive_incidents()
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(60)
    
    def _cleanup_old_incidents(self) -> None:
        """Clean up old resolved incidents."""
        current_time = time.time()
        cutoff_time = current_time - 86400  # Keep incidents for 24 hours
        
        # Remove old incidents from active threats
        expired_incidents = [
            incident_id for incident_id, incident in self.active_threats.items()
            if incident.timestamp < cutoff_time or incident.resolved
        ]
        
        for incident_id in expired_incidents:
            del self.active_threats[incident_id]
    
    def _update_baseline_profiles(self) -> None:
        """Update baseline profiles for all components."""
        current_time = time.time()
        
        for profile in self.component_profiles.values():
            # Mark profiles as stale if no recent activity
            if current_time - profile.last_updated > 3600:  # 1 hour
                profile.baseline_established = False
    
    async def _check_pattern_threats(self) -> None:
        """Check for pattern-based threats across multiple components."""
        try:
            current_time = time.time()
            
            # Look for coordinated attacks across components
            recent_incidents = [
                incident for incident in self.security_incidents
                if current_time - incident.timestamp < 300  # Last 5 minutes
            ]
            
            # Group incidents by attack type
            attack_groups = defaultdict(list)
            for incident in recent_incidents:
                attack_groups[incident.attack_type].append(incident)
            
            # Check for coordinated attacks
            for attack_type, incidents in attack_groups.items():
                if len(incidents) >= 3:  # 3+ incidents of same type
                    unique_sources = set(i.source_component for i in incidents if i.source_component)
                    if len(unique_sources) >= 2:  # From multiple sources
                        # Create coordinated attack incident
                        coordinated_incident = self._create_incident(
                            attack_type,
                            ThreatLevel.CRITICAL,
                            None,
                            None,
                            f"Coordinated {attack_type.value} attack detected from {len(unique_sources)} sources",
                            {
                                'coordinated_attack': True,
                                'attack_type': attack_type.value,
                                'source_count': len(unique_sources),
                                'incident_count': len(incidents)
                            },
                            None,
                            0.9
                        )
                        
                        await self._process_security_incident(coordinated_incident)
            
        except Exception as e:
            self.logger.error(f"Pattern threat checking failed: {e}")
    
    def _resolve_inactive_incidents(self) -> None:
        """Mark incidents as resolved if they are no longer active."""
        current_time = time.time()
        
        for incident in self.active_threats.values():
            if not incident.resolved:
                # Auto-resolve incidents older than 1 hour with no recent activity
                if current_time - incident.timestamp > 3600:
                    incident.resolved = True
                    self.detection_stats['incidents_resolved'] += 1
                    self.logger.info(f"Auto-resolved incident {incident.incident_id}")