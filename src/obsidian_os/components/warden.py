"""
Warden AI Component - Security enforcement and access control.

Managed by Super AI Omega, responsible for security enforcement,
access control, threat response, and security policy management.
"""

import asyncio
import time
import hashlib
import hmac
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum, IntEnum
import json

from obsidian_os.components.base_component import (
    BaseAIComponent, ComponentType, TaintLevel
)
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class SecurityLevel(IntEnum):
    """Security clearance levels."""
    PUBLIC = 0
    RESTRICTED = 1
    CONFIDENTIAL = 2
    SECRET = 3
    TOP_SECRET = 4


class AccessDecision(Enum):
    """Access control decisions."""
    ALLOW = "allow"
    DENY = "deny"
    CHALLENGE = "challenge"
    QUARANTINE = "quarantine"


class ThreatResponse(Enum):
    """Threat response actions."""
    MONITOR = "monitor"
    ALERT = "alert"
    BLOCK = "block"
    ISOLATE = "isolate"
    TERMINATE = "terminate"


@dataclass
class SecurityPolicy:
    """Security policy definition."""
    policy_id: str
    name: str
    rules: List[Dict[str, Any]]
    security_level: SecurityLevel
    enabled: bool = True
    created_at: float = field(default_factory=time.time)
    
    def evaluate_access(self, request: Dict[str, Any]) -> AccessDecision:
        """Evaluate access request against policy rules."""
        if not self.enabled:
            return AccessDecision.ALLOW
        
        # Simple rule evaluation (in practice, this would be more sophisticated)
        for rule in self.rules:
            if self._matches_rule(request, rule):
                action = rule.get('action', 'allow')
                try:
                    return AccessDecision(action)
                except ValueError:
                    return AccessDecision.DENY
        
        return AccessDecision.ALLOW  # Default allow if no rules match
    
    def _matches_rule(self, request: Dict[str, Any], rule: Dict[str, Any]) -> bool:
        """Check if request matches rule conditions."""
        conditions = rule.get('conditions', {})
        
        for key, expected_value in conditions.items():
            if key in request:
                if request[key] != expected_value:
                    return False
            else:
                return False  # Required condition not present
        
        return True


@dataclass
class SecurityEvent:
    """Security event record."""
    event_id: str
    event_type: str
    severity: str
    source: str
    target: str
    description: str
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)
    response_taken: Optional[ThreatResponse] = None


@dataclass
class SecurityMetrics:
    """Security enforcement metrics."""
    access_requests: int = 0
    access_granted: int = 0
    access_denied: int = 0
    threats_detected: int = 0
    threats_blocked: int = 0
    policy_violations: int = 0
    false_positives: int = 0
    
    @property
    def access_denial_rate(self) -> float:
        """Calculate access denial rate."""
        if self.access_requests == 0:
            return 0.0
        return self.access_denied / self.access_requests
    
    @property
    def threat_detection_rate(self) -> float:
        """Calculate threat detection effectiveness."""
        if self.threats_detected == 0:
            return 1.0
        return self.threats_blocked / self.threats_detected


class WardenComponent(BaseAIComponent):
    """
    Warden AI Component for security enforcement and access control.
    
    Responsibilities:
    - Enforce security policies and access control
    - Monitor for security threats and violations
    - Respond to security incidents
    - Manage security configurations and policies
    - Coordinate with Bridger for consensus on security decisions
    """
    
    def __init__(self, component_id: Optional[str] = None):
        """Initialize Warden component."""
        super().__init__(ComponentType.WARDEN, component_id)
        
        # Security configuration
        self.default_security_level = SecurityLevel.RESTRICTED
        self.threat_detection_threshold = 0.7
        self.policy_enforcement_enabled = True
        
        # Security policies
        self.security_policies: Dict[str, SecurityPolicy] = {}
        self.active_policies: Set[str] = set()
        
        # Access control
        self.access_control_list: Dict[str, SecurityLevel] = {}
        self.blocked_entities: Set[str] = set()
        self.quarantined_entities: Set[str] = set()
        
        # Security monitoring
        self.security_events: List[SecurityEvent] = []
        self.security_metrics = SecurityMetrics()
        self.max_event_history = 10000
        
        # Threat detection
        self.threat_signatures: Dict[str, Dict[str, Any]] = {}
        self.active_threats: Dict[str, Dict[str, Any]] = {}
        
        # Initialize default policies
        self._initialize_default_policies()
        
        self.logger.info("Warden component initialized")
    
    async def _initialize(self) -> bool:
        """Initialize Warden-specific resources."""
        try:
            # Register message handlers
            self.register_message_handler(OpCode.REQUEST, self._handle_security_request)
            self.register_message_handler(OpCode.TAINT_ALERT, self._handle_security_alert)
            
            # Load threat intelligence
            await self._load_threat_intelligence()
            
            # Start security monitoring
            self.monitoring_task = asyncio.create_task(self._security_monitor())
            
            self.logger.info("Warden initialization complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Warden initialization failed: {e}")
            return False
    
    async def _cleanup(self) -> None:
        """Clean up Warden-specific resources."""
        try:
            # Cancel monitoring task
            if hasattr(self, 'monitoring_task'):
                self.monitoring_task.cancel()
                try:
                    await self.monitoring_task
                except asyncio.CancelledError:
                    pass
            
            self.logger.info("Warden cleanup complete")
            
        except Exception as e:
            self.logger.error(f"Warden cleanup failed: {e}")
    
    async def _perform_health_check(self) -> float:
        """Perform Warden-specific health check."""
        try:
            # Check policy enforcement effectiveness
            policy_score = 1.0
            if self.security_metrics.access_requests > 0:
                # Reasonable denial rate indicates active enforcement
                denial_rate = self.security_metrics.access_denial_rate
                if denial_rate < 0.01:  # Too permissive
                    policy_score = 0.7
                elif denial_rate > 0.5:  # Too restrictive
                    policy_score = 0.8
            
            # Check threat detection effectiveness
            threat_score = self.security_metrics.threat_detection_rate
            
            # Check system security state
            security_score = 1.0
            if self.quarantined_entities:
                security_score = max(0.5, 1.0 - len(self.quarantined_entities) * 0.1)
            
            # Calculate overall health
            health_score = (0.4 * policy_score + 0.4 * threat_score + 0.2 * security_score)
            
            self.logger.debug(f"Warden health: policy={policy_score:.3f}, "
                            f"threat={threat_score:.3f}, security={security_score:.3f}, "
                            f"overall={health_score:.3f}")
            
            return health_score
            
        except Exception as e:
            self.logger.error(f"Warden health check failed: {e}")
            return 0.0
    
    # Core Security Functions
    
    async def enforce_access_control(self, 
                                   request: Dict[str, Any], 
                                   requester_id: str) -> Dict[str, Any]:
        """
        Enforce access control for a request.
        
        Args:
            request: Access request to evaluate
            requester_id: ID of the requesting entity
            
        Returns:
            Access control decision and metadata
        """
        try:
            self.logger.debug(f"Evaluating access request from {requester_id}")
            
            # Check if requester is blocked or quarantined
            if requester_id in self.blocked_entities:
                decision = AccessDecision.DENY
                reason = "Requester is blocked"
            elif requester_id in self.quarantined_entities:
                decision = AccessDecision.QUARANTINE
                reason = "Requester is quarantined"
            else:
                # Evaluate against security policies
                decision, reason = await self._evaluate_security_policies(request, requester_id)
            
            # Record security event
            await self._record_security_event(
                event_type="access_control",
                severity="info" if decision == AccessDecision.ALLOW else "warning",
                source=requester_id,
                target=request.get('target', 'unknown'),
                description=f"Access {decision.value}: {reason}"
            )
            
            # Update metrics
            self.security_metrics.access_requests += 1
            if decision == AccessDecision.ALLOW:
                self.security_metrics.access_granted += 1
            else:
                self.security_metrics.access_denied += 1
            
            result = {
                'decision': decision.value,
                'reason': reason,
                'requester_id': requester_id,
                'security_level': self._get_requester_security_level(requester_id).name,
                'timestamp': time.time()
            }
            
            self.logger.info(f"Access control decision: {decision.value} for {requester_id}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Access control enforcement failed: {e}")
            return {
                'decision': AccessDecision.DENY.value,
                'reason': f'Security evaluation error: {str(e)}',
                'requester_id': requester_id,
                'timestamp': time.time()
            }
    
    async def _evaluate_security_policies(self, 
                                        request: Dict[str, Any], 
                                        requester_id: str) -> Tuple[AccessDecision, str]:
        """Evaluate request against active security policies."""
        try:
            requester_level = self._get_requester_security_level(requester_id)
            
            # Check each active policy
            for policy_id in self.active_policies:
                if policy_id in self.security_policies:
                    policy = self.security_policies[policy_id]
                    
                    # Check if requester meets policy security level
                    if requester_level < policy.security_level:
                        return AccessDecision.DENY, f"Insufficient security clearance for policy {policy.name}"
                    
                    # Evaluate policy rules
                    decision = policy.evaluate_access(request)
                    if decision != AccessDecision.ALLOW:
                        return decision, f"Policy {policy.name} violation"
            
            # Check for threat indicators
            threat_level = await self._assess_threat_level(request, requester_id)
            if threat_level > self.threat_detection_threshold:
                return AccessDecision.CHALLENGE, f"High threat level detected: {threat_level:.3f}"
            
            return AccessDecision.ALLOW, "All security checks passed"
            
        except Exception as e:
            self.logger.error(f"Security policy evaluation failed: {e}")
            return AccessDecision.DENY, f"Policy evaluation error: {str(e)}"
    
    def _get_requester_security_level(self, requester_id: str) -> SecurityLevel:
        """Get security clearance level for requester."""
        return self.access_control_list.get(requester_id, self.default_security_level)
    
    async def _assess_threat_level(self, 
                                 request: Dict[str, Any], 
                                 requester_id: str) -> float:
        """Assess threat level of the request."""
        try:
            threat_score = 0.0
            
            # Check against threat signatures
            for signature_name, signature in self.threat_signatures.items():
                if self._matches_threat_signature(request, signature):
                    threat_score += signature.get('severity', 0.5)
            
            # Check requester history
            recent_events = [
                event for event in self.security_events[-100:]  # Last 100 events
                if event.source == requester_id and 
                   time.time() - event.timestamp < 3600  # Last hour
            ]
            
            # Increase threat score for frequent violations
            violation_count = len([e for e in recent_events if 'violation' in e.event_type])
            threat_score += min(0.5, violation_count * 0.1)
            
            # Check for suspicious patterns
            if len(recent_events) > 20:  # High activity
                threat_score += 0.2
            
            return min(1.0, threat_score)
            
        except Exception as e:
            self.logger.error(f"Threat assessment failed: {e}")
            return 0.0
    
    def _matches_threat_signature(self, 
                                request: Dict[str, Any], 
                                signature: Dict[str, Any]) -> bool:
        """Check if request matches a threat signature."""
        try:
            patterns = signature.get('patterns', [])
            
            for pattern in patterns:
                field = pattern.get('field', '')
                value = pattern.get('value', '')
                match_type = pattern.get('type', 'exact')
                
                if field in request:
                    request_value = str(request[field]).lower()
                    pattern_value = str(value).lower()
                    
                    if match_type == 'exact' and request_value == pattern_value:
                        return True
                    elif match_type == 'contains' and pattern_value in request_value:
                        return True
                    elif match_type == 'regex':
                        import re
                        if re.search(pattern_value, request_value):
                            return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Threat signature matching failed: {e}")
            return False
    
    # Security Event Management
    
    async def _record_security_event(self, 
                                    event_type: str, 
                                    severity: str, 
                                    source: str, 
                                    target: str, 
                                    description: str, 
                                    metadata: Optional[Dict[str, Any]] = None) -> None:
        """Record a security event."""
        try:
            event = SecurityEvent(
                event_id=hashlib.md5(f"{time.time()}{source}{target}".encode()).hexdigest(),
                event_type=event_type,
                severity=severity,
                source=source,
                target=target,
                description=description,
                metadata=metadata or {}
            )
            
            self.security_events.append(event)
            
            # Maintain event history size
            if len(self.security_events) > self.max_event_history:
                self.security_events = self.security_events[-self.max_event_history:]
            
            # Log high-severity events
            if severity in ['warning', 'error', 'critical']:
                self.logger.warning(f"Security event: {description}")
            
        except Exception as e:
            self.logger.error(f"Security event recording failed: {e}")
    
    async def respond_to_threat(self, 
                              threat_info: Dict[str, Any], 
                              response_level: ThreatResponse) -> Dict[str, Any]:
        """
        Respond to a detected security threat.
        
        Args:
            threat_info: Information about the threat
            response_level: Level of response to take
            
        Returns:
            Response action result
        """
        try:
            threat_id = threat_info.get('threat_id', 'unknown')
            source = threat_info.get('source', 'unknown')
            
            self.logger.warning(f"Responding to threat {threat_id} with {response_level.value}")
            
            # Execute response action
            if response_level == ThreatResponse.MONITOR:
                # Enhanced monitoring
                result = await self._enhance_monitoring(source)
                
            elif response_level == ThreatResponse.ALERT:
                # Send alert to administrators
                result = await self._send_security_alert(threat_info)
                
            elif response_level == ThreatResponse.BLOCK:
                # Block the source
                self.blocked_entities.add(source)
                result = {'action': 'blocked', 'source': source}
                
            elif response_level == ThreatResponse.ISOLATE:
                # Quarantine the source
                self.quarantined_entities.add(source)
                result = {'action': 'quarantined', 'source': source}
                
            elif response_level == ThreatResponse.TERMINATE:
                # Terminate connection/session
                result = await self._terminate_session(source)
                
            else:
                result = {'error': f'Unknown response level: {response_level}'}
            
            # Record response event
            await self._record_security_event(
                event_type="threat_response",
                severity="warning",
                source="warden",
                target=source,
                description=f"Threat response {response_level.value} executed",
                metadata={'threat_info': threat_info, 'result': result}
            )
            
            # Update metrics
            self.security_metrics.threats_detected += 1
            if response_level in [ThreatResponse.BLOCK, ThreatResponse.ISOLATE, ThreatResponse.TERMINATE]:
                self.security_metrics.threats_blocked += 1
            
            return result
            
        except Exception as e:
            self.logger.error(f"Threat response failed: {e}")
            return {'error': str(e)}
    
    async def _enhance_monitoring(self, source: str) -> Dict[str, Any]:
        """Enhance monitoring for a specific source."""
        # Simulate enhanced monitoring
        return {'action': 'monitoring_enhanced', 'source': source, 'duration': 3600}
    
    async def _send_security_alert(self, threat_info: Dict[str, Any]) -> Dict[str, Any]:
        """Send security alert to administrators."""
        # Simulate alert sending
        return {'action': 'alert_sent', 'recipients': ['admin'], 'threat_info': threat_info}
    
    async def _terminate_session(self, source: str) -> Dict[str, Any]:
        """Terminate session for a source."""
        # Simulate session termination
        return {'action': 'session_terminated', 'source': source}
    
    # Security Policy Management
    
    def add_security_policy(self, policy: SecurityPolicy) -> bool:
        """Add a new security policy."""
        try:
            self.security_policies[policy.policy_id] = policy
            if policy.enabled:
                self.active_policies.add(policy.policy_id)
            
            self.logger.info(f"Added security policy: {policy.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add security policy: {e}")
            return False
    
    def update_access_control(self, entity_id: str, security_level: SecurityLevel) -> None:
        """Update access control level for an entity."""
        self.access_control_list[entity_id] = security_level
        self.logger.info(f"Updated access control for {entity_id}: {security_level.name}")
    
    # Security Monitoring
    
    async def _security_monitor(self) -> None:
        """Continuous security monitoring loop."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(30.0)  # Monitor every 30 seconds
                
                if self._shutdown_event.is_set():
                    break
                
                # Check for security anomalies
                await self._check_security_anomalies()
                
                # Clean up old events
                await self._cleanup_old_events()
                
                # Update threat intelligence
                await self._update_threat_intelligence()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Security monitoring error: {e}")
    
    async def _check_security_anomalies(self) -> None:
        """Check for security anomalies in recent events."""
        try:
            current_time = time.time()
            recent_events = [
                event for event in self.security_events
                if current_time - event.timestamp < 300  # Last 5 minutes
            ]
            
            # Check for unusual patterns
            if len(recent_events) > 50:  # High event volume
                await self._record_security_event(
                    event_type="anomaly_detection",
                    severity="warning",
                    source="warden",
                    target="system",
                    description=f"High security event volume: {len(recent_events)} events in 5 minutes"
                )
            
            # Check for repeated violations from same source
            source_counts = {}
            for event in recent_events:
                if 'violation' in event.event_type:
                    source_counts[event.source] = source_counts.get(event.source, 0) + 1
            
            for source, count in source_counts.items():
                if count > 5:  # More than 5 violations in 5 minutes
                    await self.respond_to_threat(
                        {'threat_id': f'repeated_violations_{source}', 'source': source},
                        ThreatResponse.BLOCK
                    )
            
        except Exception as e:
            self.logger.error(f"Security anomaly check failed: {e}")
    
    async def _cleanup_old_events(self) -> None:
        """Clean up old security events."""
        try:
            current_time = time.time()
            # Keep events from last 24 hours
            self.security_events = [
                event for event in self.security_events
                if current_time - event.timestamp < 86400
            ]
            
        except Exception as e:
            self.logger.error(f"Event cleanup failed: {e}")
    
    async def _update_threat_intelligence(self) -> None:
        """Update threat intelligence data."""
        try:
            # Simulate threat intelligence update
            # In practice, this would fetch from external sources
            pass
            
        except Exception as e:
            self.logger.error(f"Threat intelligence update failed: {e}")
    
    # Initialization
    
    def _initialize_default_policies(self) -> None:
        """Initialize default security policies."""
        try:
            # Default access control policy
            default_policy = SecurityPolicy(
                policy_id="default_access",
                name="Default Access Control",
                rules=[
                    {
                        'conditions': {'operation': 'admin'},
                        'action': 'deny'
                    },
                    {
                        'conditions': {'security_level': 'low'},
                        'action': 'challenge'
                    }
                ],
                security_level=SecurityLevel.RESTRICTED
            )
            
            self.add_security_policy(default_policy)
            
        except Exception as e:
            self.logger.error(f"Default policy initialization failed: {e}")
    
    async def _load_threat_intelligence(self) -> None:
        """Load threat intelligence signatures."""
        try:
            # Initialize basic threat signatures
            self.threat_signatures = {
                'sql_injection': {
                    'patterns': [
                        {'field': 'query', 'value': 'union select', 'type': 'contains'},
                        {'field': 'query', 'value': 'drop table', 'type': 'contains'}
                    ],
                    'severity': 0.8
                },
                'xss_attempt': {
                    'patterns': [
                        {'field': 'content', 'value': '<script', 'type': 'contains'},
                        {'field': 'content', 'value': 'javascript:', 'type': 'contains'}
                    ],
                    'severity': 0.7
                },
                'privilege_escalation': {
                    'patterns': [
                        {'field': 'operation', 'value': 'sudo', 'type': 'contains'},
                        {'field': 'operation', 'value': 'admin', 'type': 'contains'}
                    ],
                    'severity': 0.9
                }
            }
            
            self.logger.info(f"Loaded {len(self.threat_signatures)} threat signatures")
            
        except Exception as e:
            self.logger.error(f"Threat intelligence loading failed: {e}")
    
    # Message Handlers
    
    def _handle_security_request(self, 
                               frame: BinaryFrame, 
                               params: Optional[Dict[str, Any]]) -> Optional[BinaryFrame]:
        """Handle security requests from Super AI Omega."""
        try:
            if not params:
                return None
            
            operation = params.get('operation', '')
            
            if operation == 'enforce_access':
                # Access control request
                request_data = params.get('request', {})
                requester_id = params.get('requester_id', 'unknown')
                
                # Process access control asynchronously
                asyncio.create_task(self._process_access_control_request(request_data, requester_id))
                
            elif operation == 'threat_response':
                # Threat response request
                threat_info = params.get('threat_info', {})
                response_level_str = params.get('response_level', 'monitor')
                
                try:
                    response_level = ThreatResponse(response_level_str)
                    asyncio.create_task(self.respond_to_threat(threat_info, response_level))
                except ValueError:
                    self.logger.error(f"Invalid response level: {response_level_str}")
            
            # Send acknowledgment
            return BinaryFrame(
                source_id=self.source_id,
                task_id=frame.task_id,
                opcode=OpCode.RESPONSE,
                confidence=255
            )
            
        except Exception as e:
            self.logger.error(f"Security request handling failed: {e}")
            return None
    
    def _handle_security_alert(self, 
                             frame: BinaryFrame, 
                             params: Optional[Dict[str, Any]]) -> None:
        """Handle security alerts from other components."""
        try:
            if params:
                alert_type = params.get('alert_type', 'unknown')
                source = params.get('source', 'unknown')
                description = params.get('description', 'Security alert received')
                
                asyncio.create_task(self._record_security_event(
                    event_type=f"alert_{alert_type}",
                    severity="warning",
                    source=source,
                    target="warden",
                    description=description,
                    metadata=params
                ))
                
        except Exception as e:
            self.logger.error(f"Security alert handling failed: {e}")
    
    async def _process_access_control_request(self, 
                                            request_data: Dict[str, Any], 
                                            requester_id: str) -> None:
        """Process access control request asynchronously."""
        try:
            result = await self.enforce_access_control(request_data, requester_id)
            
            self.logger.info(f"Access control processed: {result.get('decision', 'unknown')} "
                           f"for {requester_id}")
            
        except Exception as e:
            self.logger.error(f"Access control request processing failed: {e}")
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process component-specific request (implements abstract method)."""
        try:
            operation = request.get('operation', 'enforce_access')
            
            if operation == 'enforce_access':
                requester_id = request.get('requester_id', 'unknown')
                return await self.enforce_access_control(request, requester_id)
            
            elif operation == 'threat_response':
                threat_info = request.get('threat_info', {})
                response_level_str = request.get('response_level', 'monitor')
                response_level = ThreatResponse(response_level_str)
                return await self.respond_to_threat(threat_info, response_level)
            
            elif operation == 'get_metrics':
                return {
                    'access_requests': self.security_metrics.access_requests,
                    'access_granted': self.security_metrics.access_granted,
                    'access_denied': self.security_metrics.access_denied,
                    'access_denial_rate': self.security_metrics.access_denial_rate,
                    'threats_detected': self.security_metrics.threats_detected,
                    'threats_blocked': self.security_metrics.threats_blocked,
                    'threat_detection_rate': self.security_metrics.threat_detection_rate
                }
            
            elif operation == 'get_status':
                return {
                    'active_policies': len(self.active_policies),
                    'blocked_entities': len(self.blocked_entities),
                    'quarantined_entities': len(self.quarantined_entities),
                    'recent_events': len([e for e in self.security_events 
                                        if time.time() - e.timestamp < 3600]),
                    'threat_signatures': len(self.threat_signatures)
                }
            
            else:
                return {'error': f'Unknown operation: {operation}'}
                
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return {'error': str(e)}
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get current security status."""
        return {
            'policy_enforcement_enabled': self.policy_enforcement_enabled,
            'active_policies': len(self.active_policies),
            'total_policies': len(self.security_policies),
            'access_control_entries': len(self.access_control_list),
            'blocked_entities': len(self.blocked_entities),
            'quarantined_entities': len(self.quarantined_entities),
            'security_events_24h': len([
                e for e in self.security_events 
                if time.time() - e.timestamp < 86400
            ]),
            'threat_signatures': len(self.threat_signatures),
            'metrics': {
                'access_denial_rate': self.security_metrics.access_denial_rate,
                'threat_detection_rate': self.security_metrics.threat_detection_rate,
                'total_access_requests': self.security_metrics.access_requests
            }
        }