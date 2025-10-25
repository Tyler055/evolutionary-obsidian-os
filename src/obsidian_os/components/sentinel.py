"""
Sentinel AI Component - Input monitoring and intent extraction.

Managed by Super AI Alpha, responsible for monitoring user inputs,
extracting intent, and providing initial security screening.
"""

import asyncio
import time
import re
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum

from obsidian_os.components.base_component import (
    BaseAIComponent, ComponentType, TaintLevel
)
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class IntentCategory(Enum):
    """Categories of user intent."""
    INFORMATION_RETRIEVAL = "information_retrieval"
    CONTENT_GENERATION = "content_generation"
    DATA_ANALYSIS = "data_analysis"
    SYSTEM_CONTROL = "system_control"
    SECURITY_OPERATION = "security_operation"
    UNKNOWN = "unknown"


class ThreatLevel(Enum):
    """Input threat assessment levels."""
    SAFE = "safe"
    SUSPICIOUS = "suspicious"
    DANGEROUS = "dangerous"


@dataclass
class InputAnalysis:
    """Analysis result for user input."""
    intent_category: IntentCategory
    confidence: float
    threat_level: ThreatLevel
    extracted_entities: List[str] = field(default_factory=list)
    security_flags: List[str] = field(default_factory=list)
    processing_time: float = 0.0
    
    def is_safe(self) -> bool:
        """Check if input is considered safe."""
        return self.threat_level == ThreatLevel.SAFE and not self.security_flags


@dataclass
class MonitoringMetrics:
    """Metrics for input monitoring."""
    inputs_processed: int = 0
    threats_detected: int = 0
    false_positives: int = 0
    average_processing_time: float = 0.0
    intent_accuracy: float = 0.0
    
    def update_processing_time(self, processing_time: float) -> None:
        """Update average processing time."""
        if self.inputs_processed == 0:
            self.average_processing_time = processing_time
        else:
            alpha = 0.1
            self.average_processing_time = (alpha * processing_time + 
                                          (1 - alpha) * self.average_processing_time)


class SentinelComponent(BaseAIComponent):
    """
    Sentinel AI Component for input monitoring and intent extraction.
    
    Responsibilities:
    - Monitor all user inputs for security threats
    - Extract user intent and categorize requests
    - Perform initial security screening
    - Track input patterns and anomalies
    - Report to Super AI Alpha for coordination
    """
    
    def __init__(self, component_id: Optional[str] = None):
        """Initialize Sentinel component."""
        super().__init__(ComponentType.SENTINEL, component_id)
        
        # Monitoring configuration
        self.monitoring_enabled = True
        self.threat_detection_threshold = 0.7
        self.intent_confidence_threshold = 0.6
        
        # Pattern databases
        self.threat_patterns = self._initialize_threat_patterns()
        self.intent_patterns = self._initialize_intent_patterns()
        self.entity_patterns = self._initialize_entity_patterns()
        
        # Monitoring metrics
        self.monitoring_metrics = MonitoringMetrics()
        
        # Input history for pattern analysis
        self.input_history: List[Tuple[float, InputAnalysis]] = []
        self.max_history_size = 1000
        
        # Security flags tracking
        self.known_threats: Set[str] = set()
        self.whitelist_patterns: Set[str] = set()
        
        self.logger.info("Sentinel component initialized")
    
    async def _initialize(self) -> bool:
        """Initialize Sentinel-specific resources."""
        try:
            # Register message handlers
            self.register_message_handler(OpCode.REQUEST, self._handle_monitoring_request)
            
            # Load threat intelligence (simulated)
            await self._load_threat_intelligence()
            
            self.logger.info("Sentinel initialization complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Sentinel initialization failed: {e}")
            return False
    
    async def _cleanup(self) -> None:
        """Clean up Sentinel-specific resources."""
        self.monitoring_enabled = False
        self.logger.info("Sentinel cleanup complete")
    
    async def _perform_health_check(self) -> float:
        """Perform Sentinel-specific health check."""
        try:
            # Check monitoring capability
            monitoring_score = 1.0 if self.monitoring_enabled else 0.0
            
            # Check threat detection accuracy
            if self.monitoring_metrics.inputs_processed > 0:
                false_positive_rate = (self.monitoring_metrics.false_positives / 
                                     self.monitoring_metrics.inputs_processed)
                accuracy_score = max(0.0, 1.0 - false_positive_rate)
            else:
                accuracy_score = 1.0
            
            # Check processing performance
            performance_score = 1.0
            if self.monitoring_metrics.average_processing_time > 1.0:  # 1 second threshold
                performance_score = max(0.0, 1.0 - (self.monitoring_metrics.average_processing_time - 1.0) * 0.2)
            
            # Calculate overall health
            health_score = (0.4 * monitoring_score + 0.4 * accuracy_score + 0.2 * performance_score)
            
            self.logger.debug(f"Sentinel health: monitoring={monitoring_score:.3f}, "
                            f"accuracy={accuracy_score:.3f}, performance={performance_score:.3f}, "
                            f"overall={health_score:.3f}")
            
            return health_score
            
        except Exception as e:
            self.logger.error(f"Sentinel health check failed: {e}")
            return 0.0
    
    # Core Monitoring Functions
    
    async def monitor_input(self, user_input: Dict[str, Any]) -> InputAnalysis:
        """
        Monitor and analyze user input for intent and threats.
        
        Args:
            user_input: User input data to analyze
            
        Returns:
            Analysis result with intent and threat assessment
        """
        start_time = time.time()
        
        try:
            self.logger.debug(f"Monitoring input: {user_input.get('type', 'unknown')}")
            
            # Extract input content
            content = self._extract_input_content(user_input)
            
            # Perform threat detection
            threat_level, security_flags = await self._detect_threats(content)
            
            # Extract intent
            intent_category, confidence = await self._extract_intent(content)
            
            # Extract entities
            entities = await self._extract_entities(content)
            
            # Create analysis result
            processing_time = time.time() - start_time
            analysis = InputAnalysis(
                intent_category=intent_category,
                confidence=confidence,
                threat_level=threat_level,
                extracted_entities=entities,
                security_flags=security_flags,
                processing_time=processing_time
            )
            
            # Update metrics
            self.monitoring_metrics.inputs_processed += 1
            self.monitoring_metrics.update_processing_time(processing_time)
            
            if threat_level != ThreatLevel.SAFE:
                self.monitoring_metrics.threats_detected += 1
            
            # Store in history
            self._store_analysis_history(analysis)
            
            # Check for anomalies
            await self._check_input_anomalies(analysis)
            
            self.logger.debug(f"Input analysis complete: intent={intent_category.value}, "
                            f"threat={threat_level.value}, confidence={confidence:.3f}")
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Input monitoring failed: {e}")
            # Return safe default on error
            return InputAnalysis(
                intent_category=IntentCategory.UNKNOWN,
                confidence=0.0,
                threat_level=ThreatLevel.SUSPICIOUS,
                security_flags=['analysis_error']
            )
    
    def _extract_input_content(self, user_input: Dict[str, Any]) -> str:
        """Extract text content from user input."""
        content_fields = ['content', 'text', 'message', 'query', 'command']
        
        for field in content_fields:
            if field in user_input:
                return str(user_input[field])
        
        # Fallback to string representation
        return str(user_input)
    
    async def _detect_threats(self, content: str) -> Tuple[ThreatLevel, List[str]]:
        """
        Detect security threats in input content.
        
        Args:
            content: Input content to analyze
            
        Returns:
            Tuple of (threat_level, security_flags)
        """
        try:
            security_flags = []
            threat_score = 0.0
            
            # Check against known threat patterns
            for pattern_name, pattern in self.threat_patterns.items():
                if re.search(pattern, content, re.IGNORECASE):
                    security_flags.append(pattern_name)
                    threat_score += 0.3
            
            # Check for injection attempts
            injection_patterns = [
                r'<script.*?>.*?</script>',  # XSS
                r'union\s+select',  # SQL injection
                r'exec\s*\(',  # Code execution
                r'eval\s*\(',  # Code evaluation
                r'system\s*\(',  # System commands
            ]
            
            for pattern in injection_patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    security_flags.append('injection_attempt')
                    threat_score += 0.5
                    break
            
            # Check for suspicious keywords
            suspicious_keywords = [
                'password', 'secret', 'token', 'credential', 'private_key',
                'admin', 'root', 'sudo', 'chmod', 'rm -rf'
            ]
            
            for keyword in suspicious_keywords:
                if keyword.lower() in content.lower():
                    security_flags.append('suspicious_keyword')
                    threat_score += 0.2
                    break
            
            # Determine threat level
            if threat_score >= 0.8:
                threat_level = ThreatLevel.DANGEROUS
            elif threat_score >= 0.4:
                threat_level = ThreatLevel.SUSPICIOUS
            else:
                threat_level = ThreatLevel.SAFE
            
            return threat_level, security_flags
            
        except Exception as e:
            self.logger.error(f"Threat detection failed: {e}")
            return ThreatLevel.SUSPICIOUS, ['detection_error']
    
    async def _extract_intent(self, content: str) -> Tuple[IntentCategory, float]:
        """
        Extract user intent from input content.
        
        Args:
            content: Input content to analyze
            
        Returns:
            Tuple of (intent_category, confidence)
        """
        try:
            intent_scores = {}
            
            # Check against intent patterns
            for category, patterns in self.intent_patterns.items():
                score = 0.0
                matches = 0
                
                for pattern in patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        score += 1.0
                        matches += 1
                
                if matches > 0:
                    # Normalize score by number of patterns
                    intent_scores[category] = score / len(patterns)
            
            # Find highest scoring intent
            if intent_scores:
                best_intent = max(intent_scores.items(), key=lambda x: x[1])
                category_name, confidence = best_intent
                
                # Convert string to enum
                try:
                    intent_category = IntentCategory(category_name)
                except ValueError:
                    intent_category = IntentCategory.UNKNOWN
                    confidence = 0.0
                
                return intent_category, confidence
            else:
                return IntentCategory.UNKNOWN, 0.0
                
        except Exception as e:
            self.logger.error(f"Intent extraction failed: {e}")
            return IntentCategory.UNKNOWN, 0.0
    
    async def _extract_entities(self, content: str) -> List[str]:
        """
        Extract named entities from input content.
        
        Args:
            content: Input content to analyze
            
        Returns:
            List of extracted entities
        """
        try:
            entities = []
            
            # Check against entity patterns
            for entity_type, pattern in self.entity_patterns.items():
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    entities.append(f"{entity_type}:{match}")
            
            return entities
            
        except Exception as e:
            self.logger.error(f"Entity extraction failed: {e}")
            return []
    
    def _store_analysis_history(self, analysis: InputAnalysis) -> None:
        """Store analysis result in history for pattern detection."""
        timestamp = time.time()
        self.input_history.append((timestamp, analysis))
        
        # Maintain history size limit
        if len(self.input_history) > self.max_history_size:
            self.input_history = self.input_history[-self.max_history_size:]
    
    async def _check_input_anomalies(self, analysis: InputAnalysis) -> None:
        """Check for anomalous input patterns."""
        try:
            # Check for rapid threat detection (potential attack)
            recent_threats = 0
            current_time = time.time()
            
            for timestamp, hist_analysis in self.input_history[-10:]:  # Last 10 inputs
                if current_time - timestamp < 60:  # Within last minute
                    if hist_analysis.threat_level != ThreatLevel.SAFE:
                        recent_threats += 1
            
            if recent_threats >= 5:  # 5 threats in 1 minute
                self.logger.warning("Anomaly detected: High threat frequency")
                self.update_taint_level(TaintLevel.SUSPICIOUS, "High threat detection frequency")
            
            # Check for intent confusion (low confidence patterns)
            if len(self.input_history) >= 5:
                recent_confidences = [hist_analysis.confidence 
                                    for _, hist_analysis in self.input_history[-5:]]
                avg_confidence = sum(recent_confidences) / len(recent_confidences)
                
                if avg_confidence < 0.3:
                    self.logger.warning("Anomaly detected: Low intent confidence")
                    # Don't update taint for low confidence - this is expected
            
        except Exception as e:
            self.logger.error(f"Anomaly detection failed: {e}")
    
    # Pattern Initialization
    
    def _initialize_threat_patterns(self) -> Dict[str, str]:
        """Initialize threat detection patterns."""
        return {
            'sql_injection': r'(union|select|insert|update|delete|drop)\s+',
            'xss_attempt': r'<script|javascript:|onload=|onerror=',
            'path_traversal': r'\.\./|\.\.\\\|%2e%2e',
            'command_injection': r'[;&|`$(){}]',
            'buffer_overflow': r'A{100,}|X{100,}|0{100,}',
        }
    
    def _initialize_intent_patterns(self) -> Dict[str, List[str]]:
        """Initialize intent detection patterns."""
        return {
            'information_retrieval': [
                r'\b(what|who|when|where|why|how)\b',
                r'\b(search|find|lookup|query)\b',
                r'\b(tell me|show me|explain)\b',
            ],
            'content_generation': [
                r'\b(create|generate|write|compose)\b',
                r'\b(make|build|produce)\b',
                r'\b(draft|design|develop)\b',
            ],
            'data_analysis': [
                r'\b(analyze|examine|study|review)\b',
                r'\b(calculate|compute|process)\b',
                r'\b(compare|evaluate|assess)\b',
            ],
            'system_control': [
                r'\b(start|stop|restart|shutdown)\b',
                r'\b(configure|setup|install)\b',
                r'\b(enable|disable|activate)\b',
            ],
            'security_operation': [
                r'\b(secure|protect|encrypt|decrypt)\b',
                r'\b(authenticate|authorize|verify)\b',
                r'\b(audit|monitor|scan)\b',
            ],
        }
    
    def _initialize_entity_patterns(self) -> Dict[str, str]:
        """Initialize entity extraction patterns."""
        return {
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'url': r'https?://[^\s]+',
            'ip_address': r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b',
            'file_path': r'[A-Za-z]:\\[^<>:"|?*\n\r]*|/[^<>:"|?*\n\r]*',
            'phone': r'\b\d{3}-\d{3}-\d{4}\b|\b\(\d{3}\)\s*\d{3}-\d{4}\b',
        }
    
    async def _load_threat_intelligence(self) -> None:
        """Load threat intelligence data (simulated)."""
        try:
            # Simulate loading threat intelligence
            self.known_threats.update([
                'malware_signature_1',
                'known_attack_pattern_2',
                'suspicious_domain_3'
            ])
            
            self.whitelist_patterns.update([
                'safe_operation_1',
                'trusted_source_2'
            ])
            
            self.logger.info(f"Loaded {len(self.known_threats)} threat signatures")
            
        except Exception as e:
            self.logger.error(f"Failed to load threat intelligence: {e}")
    
    # Message Handlers
    
    def _handle_monitoring_request(self, 
                                 frame: BinaryFrame, 
                                 params: Optional[Dict[str, Any]]) -> Optional[BinaryFrame]:
        """Handle monitoring requests from Super AI Alpha."""
        try:
            if not params:
                return None
            
            operation = params.get('operation', '')
            
            if operation == 'monitor_input':
                # Monitor input request
                request_data = params.get('request', {})
                intent = params.get('intent', '')
                
                # Process monitoring asynchronously
                asyncio.create_task(self._process_monitoring_request(request_data, intent))
                
                # Send immediate acknowledgment
                return BinaryFrame(
                    source_id=self.source_id,
                    task_id=frame.task_id,
                    opcode=OpCode.RESPONSE,
                    confidence=255
                )
            
            elif operation == 'get_metrics':
                # Return monitoring metrics
                self.logger.debug("Providing monitoring metrics")
                return BinaryFrame(
                    source_id=self.source_id,
                    task_id=frame.task_id,
                    opcode=OpCode.RESPONSE,
                    confidence=255
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Monitoring request handling failed: {e}")
            return None
    
    async def _process_monitoring_request(self, request_data: Dict[str, Any], intent: str) -> None:
        """Process monitoring request asynchronously."""
        try:
            analysis = await self.monitor_input(request_data)
            
            # Log analysis result
            self.logger.info(f"Input monitoring complete: intent={analysis.intent_category.value}, "
                           f"threat={analysis.threat_level.value}, confidence={analysis.confidence:.3f}")
            
            # Report back to Alpha if needed
            if analysis.threat_level != ThreatLevel.SAFE:
                self.logger.warning(f"Threat detected: {analysis.security_flags}")
            
        except Exception as e:
            self.logger.error(f"Monitoring request processing failed: {e}")
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process component-specific request (implements abstract method)."""
        try:
            operation = request.get('operation', 'monitor_input')
            
            if operation == 'monitor_input':
                analysis = await self.monitor_input(request)
                return {
                    'intent_category': analysis.intent_category.value,
                    'confidence': analysis.confidence,
                    'threat_level': analysis.threat_level.value,
                    'entities': analysis.extracted_entities,
                    'security_flags': analysis.security_flags,
                    'processing_time': analysis.processing_time,
                    'is_safe': analysis.is_safe()
                }
            
            elif operation == 'get_metrics':
                return {
                    'inputs_processed': self.monitoring_metrics.inputs_processed,
                    'threats_detected': self.monitoring_metrics.threats_detected,
                    'false_positives': self.monitoring_metrics.false_positives,
                    'average_processing_time': self.monitoring_metrics.average_processing_time,
                    'intent_accuracy': self.monitoring_metrics.intent_accuracy
                }
            
            else:
                return {'error': f'Unknown operation: {operation}'}
                
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return {'error': str(e)}
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring status."""
        return {
            'monitoring_enabled': self.monitoring_enabled,
            'threat_patterns_loaded': len(self.threat_patterns),
            'intent_patterns_loaded': len(self.intent_patterns),
            'history_size': len(self.input_history),
            'known_threats': len(self.known_threats),
            'metrics': {
                'inputs_processed': self.monitoring_metrics.inputs_processed,
                'threats_detected': self.monitoring_metrics.threats_detected,
                'average_processing_time': self.monitoring_metrics.average_processing_time
            }
        }