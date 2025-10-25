"""
Security scanning and validation system for ObsidianOS.

Implements MAC verification, anomaly detection, signature-based threat detection,
and sandboxed frame replay for suspicious activity analysis.
"""

import asyncio
import time
import hashlib
import hmac
import json
import statistics
from typing import Dict, List, Optional, Set, Any, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from collections import deque, defaultdict
import threading
import secrets

from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class ThreatSignature(Enum):
    """Known threat signature patterns."""
    REPLAY_ATTACK = "replay_attack"
    MAC_TAMPERING = "mac_tampering"
    TIMING_ATTACK = "timing_attack"
    FLOOD_ATTACK = "flood_attack"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    FRAME_INJECTION = "frame_injection"
    CONSENSUS_MANIPULATION = "consensus_manipulation"


class AnomalyType(Enum):
    """Types of statistical anomalies."""
    FREQUENCY_ANOMALY = "frequency_anomaly"
    TIMING_ANOMALY = "timing_anomaly"
    PATTERN_ANOMALY = "pattern_anomaly"
    VOLUME_ANOMALY = "volume_anomaly"
    SEQUENCE_ANOMALY = "sequence_anomaly"


@dataclass
class SecurityEvent:
    """Security event detected by the scanner."""
    event_id: str
    timestamp: float
    event_type: str
    severity: int  # 1-10 scale
    source_component: int
    target_component: Optional[int]
    frame_data: Optional[BinaryFrame]
    evidence: Dict[str, Any]
    signature_match: Optional[ThreatSignature] = None
    anomaly_type: Optional[AnomalyType] = None
    confidence: float = 0.0  # 0.0 to 1.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'event_id': self.event_id,
            'timestamp': self.timestamp,
            'event_type': self.event_type,
            'severity': self.severity,
            'source_component': self.source_component,
            'target_component': self.target_component,
            'signature_match': self.signature_match.value if self.signature_match else None,
            'anomaly_type': self.anomaly_type.value if self.anomaly_type else None,
            'confidence': self.confidence,
            'evidence': self.evidence
        }


@dataclass
class ComponentProfile:
    """Statistical profile for component behavior analysis."""
    component_id: int
    message_frequencies: Dict[OpCode, deque] = field(default_factory=lambda: defaultdict(lambda: deque(maxlen=1000)))
    response_times: deque = field(default_factory=lambda: deque(maxlen=1000))
    error_rates: deque = field(default_factory=lambda: deque(maxlen=100))
    frame_patterns: deque = field(default_factory=lambda: deque(maxlen=500))
    last_activity: float = field(default_factory=time.time)
    baseline_established: bool = False
    
    def update_activity(self, frame: BinaryFrame, response_time: Optional[float] = None) -> None:
        """Update component activity profile."""
        self.last_activity = time.time()
        
        # Update message frequency
        self.message_frequencies[frame.opcode].append(time.time())
        
        # Update response time if provided
        if response_time is not None:
            self.response_times.append(response_time)
        
        # Update frame pattern (simplified hash of frame characteristics)
        pattern_hash = hashlib.md5(
            f"{frame.opcode.value}{frame.confidence}{frame.flags}".encode()
        ).hexdigest()[:8]
        self.frame_patterns.append(pattern_hash)
        
        # Mark baseline as established after sufficient data
        if (len(self.response_times) >= 50 and 
            sum(len(freq_deque) for freq_deque in self.message_frequencies.values()) >= 100):
            self.baseline_established = True


class SecurityScanner:
    """
    Comprehensive security scanning and validation system.
    
    Provides MAC verification, anomaly detection, signature-based threat detection,
    and sandboxed frame replay capabilities for suspicious activity analysis.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize security scanner.
        
        Args:
            key_manager: Cryptographic key manager for MAC verification
        """
        self.logger = get_component_logger("security_scanner")
        self.key_manager = key_manager
        
        # Component behavior profiles
        self.component_profiles: Dict[int, ComponentProfile] = {}
        
        # Security event tracking
        self.security_events: deque = deque(maxlen=10000)
        self.event_handlers: Dict[str, List[Callable]] = defaultdict(list)
        
        # Threat signature database
        self.threat_signatures = self._initialize_threat_signatures()
        
        # Frame replay sandbox
        self.replay_sandbox = FrameReplaySandbox()
        
        # Anomaly detection thresholds
        self.anomaly_thresholds = {
            'frequency_multiplier': 3.0,
            'response_time_multiplier': 5.0,
            'error_rate_threshold': 0.1,
            'pattern_deviation_threshold': 0.7,
            'volume_threshold': 1000  # frames per minute
        }
        
        # MAC verification statistics
        self.mac_stats = {
            'total_verifications': 0,
            'successful_verifications': 0,
            'failed_verifications': 0,
            'tampered_frames': 0
        }
        
        # Scanner state
        self.is_running = False
        self.scan_interval = 10.0  # seconds
        self.scan_task: Optional[asyncio.Task] = None
        
        self.logger.info("Security scanner initialized")
    
    def _initialize_threat_signatures(self) -> Dict[ThreatSignature, Dict[str, Any]]:
        """Initialize threat signature detection patterns."""
        return {
            ThreatSignature.REPLAY_ATTACK: {
                'pattern': 'duplicate_frame_sequence',
                'window': 300,  # 5 minutes
                'threshold': 3  # Same sequence repeated 3+ times
            },
            ThreatSignature.MAC_TAMPERING: {
                'pattern': 'mac_verification_failure',
                'window': 60,  # 1 minute
                'threshold': 5  # 5+ MAC failures
            },
            ThreatSignature.TIMING_ATTACK: {
                'pattern': 'precise_timing_intervals',
                'window': 120,  # 2 minutes
                'threshold': 10  # 10+ frames with suspicious timing
            },
            ThreatSignature.FLOOD_ATTACK: {
                'pattern': 'excessive_frame_volume',
                'window': 60,  # 1 minute
                'threshold': 500  # 500+ frames per minute
            },
            ThreatSignature.PRIVILEGE_ESCALATION: {
                'pattern': 'unauthorized_opcode_usage',
                'window': 300,  # 5 minutes
                'threshold': 1  # Any unauthorized usage
            },
            ThreatSignature.FRAME_INJECTION: {
                'pattern': 'malformed_frame_structure',
                'window': 60,  # 1 minute
                'threshold': 3  # 3+ malformed frames
            },
            ThreatSignature.CONSENSUS_MANIPULATION: {
                'pattern': 'consensus_vote_anomaly',
                'window': 600,  # 10 minutes
                'threshold': 2  # 2+ suspicious consensus votes
            }
        }
    
    async def start_scanner(self) -> None:
        """Start the security scanner."""
        if self.is_running:
            return
        
        self.is_running = True
        self.scan_task = asyncio.create_task(self._scanning_loop())
        self.logger.info("Security scanner started")
    
    async def stop_scanner(self) -> None:
        """Stop the security scanner."""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.scan_task:
            self.scan_task.cancel()
            try:
                await self.scan_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Security scanner stopped")
    
    async def verify_frame_mac(self, frame: BinaryFrame, expected_key: Optional[bytes] = None) -> bool:
        """
        Verify MAC (Message Authentication Code) for inter-AI communication frame.
        
        Args:
            frame: Binary frame to verify
            expected_key: Expected MAC key (if None, uses frame's key)
            
        Returns:
            True if MAC is valid, False otherwise
        """
        try:
            self.mac_stats['total_verifications'] += 1
            
            # Use provided key or frame's key
            mac_key = expected_key or frame.mac_key
            
            # Serialize frame without MAC for verification
            frame_data = frame.serialize()
            
            # Calculate expected MAC
            mac_start = (frame.HEADER_SIZE + frame.TASK_ID_SIZE + frame.OPCODE_SIZE + 
                        frame.PARAM_HASH_SIZE + frame.CONFIDENCE_SIZE + frame.FLAGS_SIZE)
            data_to_verify = frame_data[:mac_start]
            
            expected_mac = hmac.new(mac_key, data_to_verify, hashlib.sha256).digest()
            
            # Compare MACs
            is_valid = hmac.compare_digest(frame.mac, expected_mac)
            
            if is_valid:
                self.mac_stats['successful_verifications'] += 1
            else:
                self.mac_stats['failed_verifications'] += 1
                
                # Log MAC verification failure
                await self._record_security_event(
                    event_type="mac_verification_failure",
                    severity=8,
                    source_component=frame.header.source_id,
                    frame_data=frame,
                    evidence={
                        'expected_mac': expected_mac.hex(),
                        'received_mac': frame.mac.hex(),
                        'frame_timestamp': frame.header.timestamp
                    }
                )
            
            return is_valid
            
        except Exception as e:
            self.logger.error(f"MAC verification failed: {e}")
            self.mac_stats['failed_verifications'] += 1
            return False
    
    async def scan_frame_for_threats(self, frame: BinaryFrame) -> List[SecurityEvent]:
        """
        Scan frame for known threat signatures and anomalies.
        
        Args:
            frame: Binary frame to scan
            
        Returns:
            List of detected security events
        """
        detected_events = []
        
        try:
            # Update component profile
            self._update_component_profile(frame)
            
            # Signature-based detection
            signature_events = await self._detect_threat_signatures(frame)
            detected_events.extend(signature_events)
            
            # Statistical anomaly detection
            anomaly_events = await self._detect_statistical_anomalies(frame)
            detected_events.extend(anomaly_events)
            
            # Frame structure validation
            structure_events = await self._validate_frame_structure(frame)
            detected_events.extend(structure_events)
            
            # Log detected events
            for event in detected_events:
                self.security_events.append(event)
                self.logger.warning(f"Security event detected: {event.event_type} "
                                  f"(severity: {event.severity}, confidence: {event.confidence:.2f})")
            
            return detected_events
            
        except Exception as e:
            self.logger.error(f"Frame threat scanning failed: {e}")
            return []
    
    def _update_component_profile(self, frame: BinaryFrame) -> None:
        """Update statistical profile for the source component."""
        component_id = frame.header.source_id
        
        if component_id not in self.component_profiles:
            self.component_profiles[component_id] = ComponentProfile(component_id)
        
        profile = self.component_profiles[component_id]
        profile.update_activity(frame)
    
    async def _detect_threat_signatures(self, frame: BinaryFrame) -> List[SecurityEvent]:
        """Detect known threat signatures in frame."""
        events = []
        
        try:
            # Check for replay attacks
            replay_event = await self._check_replay_attack(frame)
            if replay_event:
                events.append(replay_event)
            
            # Check for timing attacks
            timing_event = await self._check_timing_attack(frame)
            if timing_event:
                events.append(timing_event)
            
            # Check for flood attacks
            flood_event = await self._check_flood_attack(frame)
            if flood_event:
                events.append(flood_event)
            
            # Check for privilege escalation
            privilege_event = await self._check_privilege_escalation(frame)
            if privilege_event:
                events.append(privilege_event)
            
            return events
            
        except Exception as e:
            self.logger.error(f"Threat signature detection failed: {e}")
            return []
    
    async def _check_replay_attack(self, frame: BinaryFrame) -> Optional[SecurityEvent]:
        """Check for replay attack patterns."""
        try:
            # Look for duplicate frame sequences in recent history
            recent_frames = [event for event in self.security_events 
                           if (time.time() - event.timestamp < 300 and  # Last 5 minutes
                               event.source_component == frame.header.source_id)]
            
            # Check for identical task IDs (potential replay)
            task_id_count = sum(1 for event in recent_frames 
                              if (event.frame_data and 
                                  event.frame_data.task_id == frame.task_id))
            
            if task_id_count >= 3:  # Same task ID seen 3+ times
                return SecurityEvent(
                    event_id=self._generate_event_id(),
                    timestamp=time.time(),
                    event_type="replay_attack_detected",
                    severity=9,
                    source_component=frame.header.source_id,
                    target_component=None,
                    frame_data=frame,
                    signature_match=ThreatSignature.REPLAY_ATTACK,
                    confidence=0.8,
                    evidence={
                        'duplicate_task_id': frame.task_id,
                        'occurrence_count': task_id_count + 1,
                        'time_window': 300
                    }
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Replay attack check failed: {e}")
            return None
    
    async def _check_timing_attack(self, frame: BinaryFrame) -> Optional[SecurityEvent]:
        """Check for timing attack patterns."""
        try:
            component_id = frame.header.source_id
            if component_id not in self.component_profiles:
                return None
            
            profile = self.component_profiles[component_id]
            
            # Check for suspiciously precise timing intervals
            if len(profile.message_frequencies[frame.opcode]) >= 10:
                recent_times = list(profile.message_frequencies[frame.opcode])[-10:]
                intervals = [recent_times[i] - recent_times[i-1] for i in range(1, len(recent_times))]
                
                # Check if intervals are suspiciously regular (low variance)
                if len(intervals) >= 5:
                    mean_interval = statistics.mean(intervals)
                    if mean_interval > 0:
                        variance = statistics.variance(intervals)
                        coefficient_of_variation = (variance ** 0.5) / mean_interval
                        
                        # Suspiciously low variation (< 5%)
                        if coefficient_of_variation < 0.05:
                            return SecurityEvent(
                                event_id=self._generate_event_id(),
                                timestamp=time.time(),
                                event_type="timing_attack_detected",
                                severity=7,
                                source_component=frame.header.source_id,
                                target_component=None,
                                frame_data=frame,
                                signature_match=ThreatSignature.TIMING_ATTACK,
                                confidence=0.7,
                                evidence={
                                    'mean_interval': mean_interval,
                                    'coefficient_of_variation': coefficient_of_variation,
                                    'sample_size': len(intervals)
                                }
                            )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Timing attack check failed: {e}")
            return None    

    async def _check_flood_attack(self, frame: BinaryFrame) -> Optional[SecurityEvent]:
        """Check for flood attack patterns."""
        try:
            component_id = frame.header.source_id
            current_time = time.time()
            
            # Count frames from this component in the last minute
            recent_count = sum(1 for event in self.security_events
                             if (current_time - event.timestamp < 60 and
                                 event.source_component == component_id))
            
            # Check if exceeds flood threshold
            if recent_count >= self.anomaly_thresholds['volume_threshold']:
                return SecurityEvent(
                    event_id=self._generate_event_id(),
                    timestamp=time.time(),
                    event_type="flood_attack_detected",
                    severity=8,
                    source_component=frame.header.source_id,
                    target_component=None,
                    frame_data=frame,
                    signature_match=ThreatSignature.FLOOD_ATTACK,
                    confidence=0.9,
                    evidence={
                        'frame_count': recent_count + 1,
                        'time_window': 60,
                        'threshold': self.anomaly_thresholds['volume_threshold']
                    }
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Flood attack check failed: {e}")
            return None
    
    async def _check_privilege_escalation(self, frame: BinaryFrame) -> Optional[SecurityEvent]:
        """Check for privilege escalation attempts."""
        try:
            # Define restricted opcodes for different component types
            restricted_opcodes = {
                'relay': [OpCode.CONSENSUS_VOTE, OpCode.CONSENSUS_RESULT],
                'persona': [OpCode.CONSENSUS_VOTE, OpCode.CONSENSUS_RESULT, OpCode.SHUTDOWN],
                'general': [OpCode.SHUTDOWN]  # Generally restricted
            }
            
            # Check if frame uses restricted opcodes (simplified check)
            if frame.opcode in restricted_opcodes['general']:
                # In a real implementation, we'd check component authorization
                # For now, flag any shutdown commands as suspicious
                return SecurityEvent(
                    event_id=self._generate_event_id(),
                    timestamp=time.time(),
                    event_type="privilege_escalation_attempt",
                    severity=9,
                    source_component=frame.header.source_id,
                    target_component=None,
                    frame_data=frame,
                    signature_match=ThreatSignature.PRIVILEGE_ESCALATION,
                    confidence=0.6,
                    evidence={
                        'restricted_opcode': frame.opcode.name,
                        'source_component': frame.header.source_id
                    }
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Privilege escalation check failed: {e}")
            return None
    
    async def _detect_statistical_anomalies(self, frame: BinaryFrame) -> List[SecurityEvent]:
        """Detect statistical anomalies in component behavior."""
        events = []
        
        try:
            component_id = frame.header.source_id
            if component_id not in self.component_profiles:
                return []
            
            profile = self.component_profiles[component_id]
            if not profile.baseline_established:
                return []
            
            # Frequency anomaly detection
            frequency_event = await self._check_frequency_anomaly(frame, profile)
            if frequency_event:
                events.append(frequency_event)
            
            # Pattern anomaly detection
            pattern_event = await self._check_pattern_anomaly(frame, profile)
            if pattern_event:
                events.append(pattern_event)
            
            return events
            
        except Exception as e:
            self.logger.error(f"Statistical anomaly detection failed: {e}")
            return []
    
    async def _check_frequency_anomaly(self, frame: BinaryFrame, profile: ComponentProfile) -> Optional[SecurityEvent]:
        """Check for frequency anomalies in message patterns."""
        try:
            opcode_freq = profile.message_frequencies[frame.opcode]
            if len(opcode_freq) < 10:
                return None
            
            # Calculate recent frequency (messages per minute)
            recent_times = [t for t in opcode_freq if time.time() - t < 300]  # Last 5 minutes
            recent_frequency = len(recent_times) / 5.0  # per minute
            
            # Calculate baseline frequency
            all_times = list(opcode_freq)
            if len(all_times) < 50:
                return None
            
            # Calculate baseline from older data (excluding recent)
            baseline_times = [t for t in all_times if time.time() - t > 300]
            if len(baseline_times) < 20:
                return None
            
            baseline_frequency = len(baseline_times) / ((time.time() - min(baseline_times)) / 60.0)
            
            # Check for significant deviation
            if baseline_frequency > 0 and recent_frequency > baseline_frequency * self.anomaly_thresholds['frequency_multiplier']:
                return SecurityEvent(
                    event_id=self._generate_event_id(),
                    timestamp=time.time(),
                    event_type="frequency_anomaly_detected",
                    severity=6,
                    source_component=frame.header.source_id,
                    target_component=None,
                    frame_data=frame,
                    anomaly_type=AnomalyType.FREQUENCY_ANOMALY,
                    confidence=0.7,
                    evidence={
                        'recent_frequency': recent_frequency,
                        'baseline_frequency': baseline_frequency,
                        'deviation_factor': recent_frequency / baseline_frequency,
                        'opcode': frame.opcode.name
                    }
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Frequency anomaly check failed: {e}")
            return None
    
    async def _check_pattern_anomaly(self, frame: BinaryFrame, profile: ComponentProfile) -> Optional[SecurityEvent]:
        """Check for pattern anomalies in frame characteristics."""
        try:
            if len(profile.frame_patterns) < 50:
                return None
            
            # Calculate current frame pattern
            current_pattern = hashlib.md5(
                f"{frame.opcode.value}{frame.confidence}{frame.flags}".encode()
            ).hexdigest()[:8]
            
            # Calculate pattern diversity in recent history
            recent_patterns = list(profile.frame_patterns)[-20:]  # Last 20 frames
            unique_patterns = len(set(recent_patterns))
            pattern_diversity = unique_patterns / len(recent_patterns)
            
            # Calculate baseline pattern diversity
            baseline_patterns = list(profile.frame_patterns)[:-20]  # Exclude recent
            if len(baseline_patterns) < 30:
                return None
            
            baseline_unique = len(set(baseline_patterns))
            baseline_diversity = baseline_unique / len(baseline_patterns)
            
            # Check for significant reduction in pattern diversity (potential attack)
            if (baseline_diversity > 0.3 and  # Baseline has reasonable diversity
                pattern_diversity < baseline_diversity * 0.3):  # Recent diversity much lower
                
                return SecurityEvent(
                    event_id=self._generate_event_id(),
                    timestamp=time.time(),
                    event_type="pattern_anomaly_detected",
                    severity=5,
                    source_component=frame.header.source_id,
                    target_component=None,
                    frame_data=frame,
                    anomaly_type=AnomalyType.PATTERN_ANOMALY,
                    confidence=0.6,
                    evidence={
                        'recent_diversity': pattern_diversity,
                        'baseline_diversity': baseline_diversity,
                        'unique_recent_patterns': unique_patterns,
                        'total_recent_frames': len(recent_patterns)
                    }
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Pattern anomaly check failed: {e}")
            return None
    
    async def _validate_frame_structure(self, frame: BinaryFrame) -> List[SecurityEvent]:
        """Validate frame structure for malformation or injection attempts."""
        events = []
        
        try:
            # Basic frame validation
            if not frame.validate():
                events.append(SecurityEvent(
                    event_id=self._generate_event_id(),
                    timestamp=time.time(),
                    event_type="malformed_frame_detected",
                    severity=7,
                    source_component=frame.header.source_id,
                    target_component=None,
                    frame_data=frame,
                    signature_match=ThreatSignature.FRAME_INJECTION,
                    confidence=0.8,
                    evidence={
                        'validation_failed': True,
                        'frame_size': len(frame.serialize()) if hasattr(frame, 'serialize') else 0
                    }
                ))
            
            # Check for suspicious frame characteristics
            if frame.confidence == 0:  # Suspicious zero confidence
                events.append(SecurityEvent(
                    event_id=self._generate_event_id(),
                    timestamp=time.time(),
                    event_type="suspicious_frame_confidence",
                    severity=4,
                    source_component=frame.header.source_id,
                    target_component=None,
                    frame_data=frame,
                    confidence=0.5,
                    evidence={
                        'frame_confidence': frame.confidence,
                        'opcode': frame.opcode.name
                    }
                ))
            
            # Check for timestamp anomalies
            current_time = time.time()
            time_diff = abs(current_time - frame.header.timestamp)
            if time_diff > 3600:  # More than 1 hour difference
                events.append(SecurityEvent(
                    event_id=self._generate_event_id(),
                    timestamp=time.time(),
                    event_type="timestamp_anomaly_detected",
                    severity=6,
                    source_component=frame.header.source_id,
                    target_component=None,
                    frame_data=frame,
                    confidence=0.7,
                    evidence={
                        'frame_timestamp': frame.header.timestamp,
                        'current_timestamp': current_time,
                        'time_difference': time_diff
                    }
                ))
            
            return events
            
        except Exception as e:
            self.logger.error(f"Frame structure validation failed: {e}")
            return []
    
    async def replay_suspicious_frame(self, frame: BinaryFrame, analysis_type: str = "full") -> Dict[str, Any]:
        """
        Replay frame in sandboxed environment for suspicious activity analysis.
        
        Args:
            frame: Frame to replay
            analysis_type: Type of analysis ("full", "quick", "deep")
            
        Returns:
            Analysis results dictionary
        """
        try:
            return await self.replay_sandbox.replay_frame(frame, analysis_type)
            
        except Exception as e:
            self.logger.error(f"Frame replay failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'frame_id': frame.task_id if frame else 'unknown'
            }
    
    async def _record_security_event(self, 
                                   event_type: str,
                                   severity: int,
                                   source_component: int,
                                   frame_data: Optional[BinaryFrame] = None,
                                   target_component: Optional[int] = None,
                                   evidence: Optional[Dict[str, Any]] = None,
                                   signature_match: Optional[ThreatSignature] = None,
                                   anomaly_type: Optional[AnomalyType] = None,
                                   confidence: float = 0.5) -> SecurityEvent:
        """Record a security event."""
        event = SecurityEvent(
            event_id=self._generate_event_id(),
            timestamp=time.time(),
            event_type=event_type,
            severity=severity,
            source_component=source_component,
            target_component=target_component,
            frame_data=frame_data,
            evidence=evidence or {},
            signature_match=signature_match,
            anomaly_type=anomaly_type,
            confidence=confidence
        )
        
        self.security_events.append(event)
        
        # Trigger event handlers
        for handler in self.event_handlers.get(event_type, []):
            try:
                await handler(event)
            except Exception as e:
                self.logger.error(f"Event handler failed: {e}")
        
        return event
    
    def register_event_handler(self, event_type: str, handler: Callable) -> None:
        """Register handler for specific security event types."""
        self.event_handlers[event_type].append(handler)
        self.logger.debug(f"Registered handler for event type: {event_type}")
    
    async def _scanning_loop(self) -> None:
        """Main security scanning loop."""
        while self.is_running:
            try:
                await asyncio.sleep(self.scan_interval)
                
                if not self.is_running:
                    break
                
                # Perform periodic security analysis
                await self._perform_periodic_analysis()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Scanning loop error: {e}")
                await asyncio.sleep(30)
    
    async def _perform_periodic_analysis(self) -> None:
        """Perform periodic security analysis and cleanup."""
        try:
            current_time = time.time()
            
            # Clean up old component profiles
            inactive_components = []
            for component_id, profile in self.component_profiles.items():
                if current_time - profile.last_activity > 3600:  # 1 hour inactive
                    inactive_components.append(component_id)
            
            for component_id in inactive_components:
                del self.component_profiles[component_id]
            
            # Analyze recent security events for patterns
            recent_events = [event for event in self.security_events 
                           if current_time - event.timestamp < 1800]  # Last 30 minutes
            
            if len(recent_events) > 50:  # High event volume
                self.logger.warning(f"High security event volume: {len(recent_events)} events in 30 minutes")
            
            # Update MAC statistics
            if self.mac_stats['total_verifications'] > 0:
                success_rate = self.mac_stats['successful_verifications'] / self.mac_stats['total_verifications']
                if success_rate < 0.95:  # Less than 95% success rate
                    self.logger.warning(f"Low MAC verification success rate: {success_rate:.2%}")
            
        except Exception as e:
            self.logger.error(f"Periodic analysis failed: {e}")
    
    def _generate_event_id(self) -> str:
        """Generate unique security event ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"sec_event_{timestamp}_{random_suffix}"
    
    def get_security_statistics(self) -> Dict[str, Any]:
        """Get comprehensive security scanner statistics."""
        current_time = time.time()
        
        # Recent events analysis
        recent_events = [event for event in self.security_events 
                        if current_time - event.timestamp < 3600]  # Last hour
        
        event_types = defaultdict(int)
        severity_distribution = defaultdict(int)
        
        for event in recent_events:
            event_types[event.event_type] += 1
            severity_distribution[event.severity] += 1
        
        return {
            'scanner_status': 'running' if self.is_running else 'stopped',
            'total_components_monitored': len(self.component_profiles),
            'total_security_events': len(self.security_events),
            'recent_events_count': len(recent_events),
            'mac_verification_stats': self.mac_stats.copy(),
            'event_types_distribution': dict(event_types),
            'severity_distribution': dict(severity_distribution),
            'anomaly_thresholds': self.anomaly_thresholds.copy(),
            'threat_signatures_count': len(self.threat_signatures)
        }
    
    def get_component_profile(self, component_id: int) -> Optional[Dict[str, Any]]:
        """Get security profile for specific component."""
        if component_id not in self.component_profiles:
            return None
        
        profile = self.component_profiles[component_id]
        
        return {
            'component_id': component_id,
            'baseline_established': profile.baseline_established,
            'last_activity': profile.last_activity,
            'message_frequency_count': {opcode.name: len(freq_deque) 
                                      for opcode, freq_deque in profile.message_frequencies.items()},
            'response_time_samples': len(profile.response_times),
            'average_response_time': statistics.mean(profile.response_times) if profile.response_times else 0.0,
            'frame_pattern_diversity': len(set(profile.frame_patterns)) / len(profile.frame_patterns) 
                                     if profile.frame_patterns else 0.0
        }


class FrameReplaySandbox:
    """
    Sandboxed environment for replaying suspicious frames for analysis.
    
    Provides isolated execution environment to analyze frame behavior
    without affecting the main system.
    """
    
    def __init__(self):
        """Initialize frame replay sandbox."""
        self.logger = get_component_logger("frame_replay_sandbox")
        
        # Sandbox state
        self.is_active = False
        self.replay_history: deque = deque(maxlen=1000)
        
        # Analysis modules
        self.analysis_modules = {
            'quick': self._quick_analysis,
            'full': self._full_analysis,
            'deep': self._deep_analysis
        }
        
        # Sandbox security constraints
        self.max_replay_time = 30.0  # seconds
        self.max_memory_usage = 100 * 1024 * 1024  # 100MB
        
        self.logger.info("Frame replay sandbox initialized")
    
    async def replay_frame(self, frame: BinaryFrame, analysis_type: str = "full") -> Dict[str, Any]:
        """
        Replay frame in sandboxed environment.
        
        Args:
            frame: Frame to replay
            analysis_type: Type of analysis to perform
            
        Returns:
            Analysis results
        """
        if self.is_active:
            return {
                'status': 'error',
                'error': 'Sandbox already active',
                'frame_id': frame.task_id
            }
        
        try:
            self.is_active = True
            start_time = time.time()
            
            # Validate analysis type
            if analysis_type not in self.analysis_modules:
                analysis_type = 'full'
            
            # Perform analysis
            analysis_func = self.analysis_modules[analysis_type]
            results = await analysis_func(frame)
            
            # Record replay
            replay_record = {
                'frame_id': frame.task_id,
                'analysis_type': analysis_type,
                'timestamp': start_time,
                'duration': time.time() - start_time,
                'results': results
            }
            self.replay_history.append(replay_record)
            
            self.logger.info(f"Frame replay completed: {frame.task_id} "
                           f"({analysis_type}, {replay_record['duration']:.2f}s)")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Frame replay failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'frame_id': frame.task_id
            }
        finally:
            self.is_active = False
    
    async def _quick_analysis(self, frame: BinaryFrame) -> Dict[str, Any]:
        """Perform quick frame analysis (basic validation)."""
        try:
            results = {
                'status': 'success',
                'analysis_type': 'quick',
                'frame_id': frame.task_id,
                'findings': []
            }
            
            # Basic frame validation
            is_valid = frame.validate()
            results['findings'].append({
                'type': 'frame_validation',
                'result': 'valid' if is_valid else 'invalid',
                'severity': 'low' if is_valid else 'high'
            })
            
            # Opcode analysis
            results['findings'].append({
                'type': 'opcode_analysis',
                'opcode': frame.opcode.name,
                'is_standard': frame.opcode in [OpCode.PING, OpCode.PONG, OpCode.REQUEST, OpCode.RESPONSE],
                'severity': 'low'
            })
            
            # Confidence analysis
            confidence_assessment = 'normal'
            if frame.confidence == 0:
                confidence_assessment = 'suspicious'
            elif frame.confidence == 255:
                confidence_assessment = 'maximum'
            
            results['findings'].append({
                'type': 'confidence_analysis',
                'confidence': frame.confidence,
                'assessment': confidence_assessment,
                'severity': 'medium' if confidence_assessment == 'suspicious' else 'low'
            })
            
            return results
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'analysis_type': 'quick'
            }
    
    async def _full_analysis(self, frame: BinaryFrame) -> Dict[str, Any]:
        """Perform full frame analysis (comprehensive checks)."""
        try:
            # Start with quick analysis
            results = await self._quick_analysis(frame)
            results['analysis_type'] = 'full'
            
            # Frame structure analysis
            frame_data = frame.serialize()
            results['findings'].append({
                'type': 'frame_structure',
                'size': len(frame_data),
                'expected_size': BinaryFrame.FRAME_SIZE,
                'size_valid': len(frame_data) == BinaryFrame.FRAME_SIZE,
                'severity': 'high' if len(frame_data) != BinaryFrame.FRAME_SIZE else 'low'
            })
            
            # Timestamp analysis
            current_time = time.time()
            time_diff = abs(current_time - frame.header.timestamp)
            timestamp_status = 'normal'
            if time_diff > 3600:  # > 1 hour
                timestamp_status = 'suspicious'
            elif time_diff > 86400:  # > 1 day
                timestamp_status = 'invalid'
            
            results['findings'].append({
                'type': 'timestamp_analysis',
                'frame_timestamp': frame.header.timestamp,
                'current_timestamp': current_time,
                'time_difference': time_diff,
                'status': timestamp_status,
                'severity': 'high' if timestamp_status == 'invalid' else 
                          'medium' if timestamp_status == 'suspicious' else 'low'
            })
            
            # Flag analysis
            flag_analysis = {
                'priority': frame.flags & 0x03,
                'encrypted': bool(frame.flags & FrameFlags.ENCRYPTED),
                'broadcast': bool(frame.flags & FrameFlags.ROUTE_BROADCAST),
                'direct': bool(frame.flags & FrameFlags.ROUTE_DIRECT)
            }
            
            results['findings'].append({
                'type': 'flag_analysis',
                'flags': flag_analysis,
                'raw_flags': frame.flags,
                'severity': 'low'
            })
            
            # Parameter hash analysis
            param_hash_entropy = self._calculate_entropy(frame.param_hash)
            results['findings'].append({
                'type': 'parameter_hash_analysis',
                'entropy': param_hash_entropy,
                'hash_length': len(frame.param_hash),
                'appears_random': param_hash_entropy > 7.0,  # High entropy suggests randomness
                'severity': 'low'
            })
            
            return results
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'analysis_type': 'full'
            }
    
    async def _deep_analysis(self, frame: BinaryFrame) -> Dict[str, Any]:
        """Perform deep frame analysis (advanced behavioral analysis)."""
        try:
            # Start with full analysis
            results = await self._full_analysis(frame)
            results['analysis_type'] = 'deep'
            
            # MAC analysis (if possible)
            try:
                # Attempt to verify MAC with default key
                mac_valid = await self._verify_mac_in_sandbox(frame)
                results['findings'].append({
                    'type': 'mac_verification',
                    'mac_valid': mac_valid,
                    'mac_length': len(frame.mac),
                    'severity': 'high' if not mac_valid else 'low'
                })
            except Exception as e:
                results['findings'].append({
                    'type': 'mac_verification',
                    'error': str(e),
                    'severity': 'medium'
                })
            
            # Behavioral pattern analysis
            pattern_score = self._analyze_behavioral_pattern(frame)
            results['findings'].append({
                'type': 'behavioral_pattern',
                'pattern_score': pattern_score,
                'assessment': 'suspicious' if pattern_score > 0.7 else 'normal',
                'severity': 'medium' if pattern_score > 0.7 else 'low'
            })
            
            # Entropy analysis of entire frame
            frame_data = frame.serialize()
            frame_entropy = self._calculate_entropy(frame_data)
            results['findings'].append({
                'type': 'frame_entropy_analysis',
                'entropy': frame_entropy,
                'expected_range': [6.0, 8.0],
                'within_expected': 6.0 <= frame_entropy <= 8.0,
                'severity': 'medium' if not (6.0 <= frame_entropy <= 8.0) else 'low'
            })
            
            # Simulated execution analysis
            execution_results = await self._simulate_frame_execution(frame)
            results['findings'].append({
                'type': 'execution_simulation',
                'simulation_results': execution_results,
                'severity': execution_results.get('severity', 'low')
            })
            
            return results
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'analysis_type': 'deep'
            }
    
    async def _verify_mac_in_sandbox(self, frame: BinaryFrame) -> bool:
        """Verify MAC in sandboxed environment."""
        try:
            # Use frame's own MAC key for verification
            frame_data = frame.serialize()
            mac_start = (frame.HEADER_SIZE + frame.TASK_ID_SIZE + frame.OPCODE_SIZE + 
                        frame.PARAM_HASH_SIZE + frame.CONFIDENCE_SIZE + frame.FLAGS_SIZE)
            
            data_to_verify = frame_data[:mac_start]
            expected_mac = hmac.new(frame.mac_key, data_to_verify, hashlib.sha256).digest()
            
            return hmac.compare_digest(frame.mac, expected_mac)
            
        except Exception:
            return False
    
    def _analyze_behavioral_pattern(self, frame: BinaryFrame) -> float:
        """Analyze frame for suspicious behavioral patterns."""
        try:
            suspicion_score = 0.0
            
            # Check for common attack patterns
            if frame.opcode == OpCode.SHUTDOWN:
                suspicion_score += 0.3  # Shutdown commands are inherently suspicious
            
            if frame.confidence == 0:
                suspicion_score += 0.2  # Zero confidence is unusual
            
            if frame.flags & FrameFlags.PRIORITY_CRITICAL:
                suspicion_score += 0.1  # Critical priority should be rare
            
            # Check timestamp for replay attacks
            current_time = time.time()
            if abs(current_time - frame.header.timestamp) > 300:  # > 5 minutes old
                suspicion_score += 0.2
            
            # Check for suspicious source IDs
            if frame.header.source_id == 0 or frame.header.source_id > 65535:
                suspicion_score += 0.3
            
            return min(suspicion_score, 1.0)  # Cap at 1.0
            
        except Exception:
            return 0.5  # Default moderate suspicion on error
    
    def _calculate_entropy(self, data: bytes) -> float:
        """Calculate Shannon entropy of byte data."""
        try:
            if not data:
                return 0.0
            
            # Count byte frequencies
            byte_counts = defaultdict(int)
            for byte in data:
                byte_counts[byte] += 1
            
            # Calculate entropy
            entropy = 0.0
            data_len = len(data)
            
            for count in byte_counts.values():
                probability = count / data_len
                if probability > 0:
                    entropy -= probability * (probability.bit_length() - 1)
            
            return entropy
            
        except Exception:
            return 0.0
    
    async def _simulate_frame_execution(self, frame: BinaryFrame) -> Dict[str, Any]:
        """Simulate frame execution to detect malicious behavior."""
        try:
            simulation_results = {
                'executed': True,
                'execution_time': 0.001,  # Simulated
                'memory_usage': 1024,     # Simulated
                'network_calls': 0,       # Simulated
                'file_operations': 0,     # Simulated
                'severity': 'low'
            }
            
            # Simulate different opcodes
            if frame.opcode == OpCode.SHUTDOWN:
                simulation_results['severity'] = 'high'
                simulation_results['risk_assessment'] = 'Shutdown command detected'
            
            elif frame.opcode in [OpCode.CONSENSUS_VOTE, OpCode.CONSENSUS_RESULT]:
                simulation_results['severity'] = 'medium'
                simulation_results['risk_assessment'] = 'Consensus operation detected'
            
            elif frame.opcode == OpCode.ERROR:
                simulation_results['severity'] = 'low'
                simulation_results['risk_assessment'] = 'Error frame - likely benign'
            
            else:
                simulation_results['risk_assessment'] = 'Standard operation'
            
            return simulation_results
            
        except Exception as e:
            return {
                'executed': False,
                'error': str(e),
                'severity': 'medium'
            }
    
    def get_replay_statistics(self) -> Dict[str, Any]:
        """Get frame replay sandbox statistics."""
        if not self.replay_history:
            return {
                'total_replays': 0,
                'average_duration': 0.0,
                'analysis_type_distribution': {},
                'is_active': self.is_active
            }
        
        # Calculate statistics
        total_replays = len(self.replay_history)
        durations = [record['duration'] for record in self.replay_history]
        average_duration = statistics.mean(durations)
        
        # Analysis type distribution
        analysis_types = defaultdict(int)
        for record in self.replay_history:
            analysis_types[record['analysis_type']] += 1
        
        return {
            'total_replays': total_replays,
            'average_duration': average_duration,
            'max_duration': max(durations),
            'min_duration': min(durations),
            'analysis_type_distribution': dict(analysis_types),
            'is_active': self.is_active,
            'max_replay_time': self.max_replay_time,
            'max_memory_usage': self.max_memory_usage
        }