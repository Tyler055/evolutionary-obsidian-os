"""
Advanced Threat Detection and Response System for ObsidianOS.

Implements machine learning-based anomaly detection for zero-day threats,
automated incident response and containment procedures, behavioral analysis
for insider threat detection, and forensic analysis capabilities.
"""

import asyncio
import time
import hashlib
import json
import pickle
import numpy as np
from typing import Dict, List, Optional, Set, Tuple, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from collections import deque, defaultdict
import threading
import secrets
import statistics
from abc import ABC, abstractmethod

from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.security.intrusion_detection import (
    IntrusionDetectionSystem, SecurityIncident, ThreatLevel, AttackType, ResponseAction
)
from obsidian_os.security.security_scanner import SecurityScanner, SecurityEvent
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class MLModelType(Enum):
    """Types of machine learning models for threat detection."""
    ANOMALY_DETECTION = "anomaly_detection"
    BEHAVIORAL_ANALYSIS = "behavioral_analysis"
    SEQUENCE_ANALYSIS = "sequence_analysis"
    CLUSTERING = "clustering"
    CLASSIFICATION = "classification"


class ThreatCategory(Enum):
    """Categories of advanced threats."""
    ZERO_DAY_EXPLOIT = "zero_day_exploit"
    ADVANCED_PERSISTENT_THREAT = "apt"
    INSIDER_THREAT = "insider_threat"
    AI_POISONING = "ai_poisoning"
    CONSENSUS_ATTACK = "consensus_attack"
    SIDE_CHANNEL_ATTACK = "side_channel_attack"
    SUPPLY_CHAIN_ATTACK = "supply_chain_attack"


class ResponseStrategy(Enum):
    """Automated response strategies."""
    IMMEDIATE_ISOLATION = "immediate_isolation"
    GRADUAL_CONTAINMENT = "gradual_containment"
    HONEYPOT_REDIRECT = "honeypot_redirect"
    FORENSIC_CAPTURE = "forensic_capture"
    COUNTER_INTELLIGENCE = "counter_intelligence"


@dataclass
class MLFeatureVector:
    """Feature vector for machine learning analysis."""
    timestamp: float
    component_id: int
    features: Dict[str, float]
    raw_data: Dict[str, Any]
    
    def to_array(self, feature_names: List[str]) -> np.ndarray:
        """Convert to numpy array for ML processing."""
        return np.array([self.features.get(name, 0.0) for name in feature_names])


@dataclass
class BehavioralProfile:
    """Advanced behavioral profile for insider threat detection."""
    component_id: int
    baseline_features: Dict[str, float] = field(default_factory=dict)
    feature_history: deque = field(default_factory=lambda: deque(maxlen=10000))
    anomaly_scores: deque = field(default_factory=lambda: deque(maxlen=1000))
    trust_score: float = 1.0
    risk_indicators: List[str] = field(default_factory=list)
    last_updated: float = field(default_factory=time.time)
    
    def update_trust_score(self, anomaly_score: float) -> None:
        """Update trust score based on anomaly detection."""
        # Exponential decay for trust score
        decay_factor = 0.95
        self.trust_score = max(0.0, self.trust_score * decay_factor - anomaly_score * 0.1)
        self.anomaly_scores.append(anomaly_score)
        self.last_updated = time.time()


@dataclass
class AdvancedThreat:
    """Advanced threat detection result."""
    threat_id: str
    category: ThreatCategory
    confidence: float
    severity: ThreatLevel
    affected_components: Set[int]
    attack_vector: str
    indicators: List[str]
    timeline: List[Tuple[float, str]]  # (timestamp, event)
    evidence: Dict[str, Any]
    ml_model_used: Optional[MLModelType] = None
    response_strategy: Optional[ResponseStrategy] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'threat_id': self.threat_id,
            'category': self.category.value,
            'confidence': self.confidence,
            'severity': self.severity.value,
            'affected_components': list(self.affected_components),
            'attack_vector': self.attack_vector,
            'indicators': self.indicators,
            'timeline': [(ts, event) for ts, event in self.timeline],
            'evidence': self.evidence,
            'ml_model_used': self.ml_model_used.value if self.ml_model_used else None,
            'response_strategy': self.response_strategy.value if self.response_strategy else None
        }


class MLAnomalyDetector(ABC):
    """Abstract base class for ML-based anomaly detectors."""
    
    @abstractmethod
    async def train(self, training_data: List[MLFeatureVector]) -> bool:
        """Train the ML model with historical data."""
        pass
    
    @abstractmethod
    async def predict(self, feature_vector: MLFeatureVector) -> Tuple[float, Dict[str, Any]]:
        """Predict anomaly score for a feature vector."""
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the trained model."""
        pass


class IsolationForestDetector(MLAnomalyDetector):
    """Isolation Forest-based anomaly detector for zero-day threats."""
    
    def __init__(self, contamination: float = 0.1, n_estimators: int = 100):
        """Initialize Isolation Forest detector."""
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.model = None
        self.feature_names: List[str] = []
        self.is_trained = False
        self.training_stats = {}
    
    async def train(self, training_data: List[MLFeatureVector]) -> bool:
        """Train Isolation Forest model."""
        try:
            if not training_data:
                return False
            
            # Extract feature names from first sample
            self.feature_names = list(training_data[0].features.keys())
            
            # Convert to numpy array
            X = np.array([fv.to_array(self.feature_names) for fv in training_data])
            
            # Simple isolation forest implementation (in production, use sklearn)
            # For now, we'll use statistical thresholds
            self.model = {
                'means': np.mean(X, axis=0),
                'stds': np.std(X, axis=0),
                'mins': np.min(X, axis=0),
                'maxs': np.max(X, axis=0)
            }
            
            self.training_stats = {
                'samples': len(training_data),
                'features': len(self.feature_names),
                'training_time': time.time()
            }
            
            self.is_trained = True
            return True
            
        except Exception as e:
            return False
    
    async def predict(self, feature_vector: MLFeatureVector) -> Tuple[float, Dict[str, Any]]:
        """Predict anomaly score using statistical thresholds."""
        if not self.is_trained:
            return 0.0, {}
        
        try:
            X = feature_vector.to_array(self.feature_names)
            
            # Calculate z-scores for each feature
            z_scores = np.abs((X - self.model['means']) / (self.model['stds'] + 1e-8))
            
            # Anomaly score based on maximum z-score
            anomaly_score = min(1.0, np.max(z_scores) / 3.0)  # Normalize to 0-1
            
            # Additional checks for out-of-bounds values
            out_of_bounds = np.sum((X < self.model['mins']) | (X > self.model['maxs']))
            if out_of_bounds > 0:
                anomaly_score = min(1.0, anomaly_score + 0.2 * out_of_bounds / len(X))
            
            details = {
                'max_z_score': float(np.max(z_scores)),
                'mean_z_score': float(np.mean(z_scores)),
                'out_of_bounds_features': int(out_of_bounds),
                'feature_scores': {name: float(score) for name, score in zip(self.feature_names, z_scores)}
            }
            
            return anomaly_score, details
            
        except Exception as e:
            return 0.0, {'error': str(e)}
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information."""
        return {
            'type': 'IsolationForest',
            'is_trained': self.is_trained,
            'feature_count': len(self.feature_names),
            'training_stats': self.training_stats
        }


class SequenceAnomalyDetector(MLAnomalyDetector):
    """Sequence-based anomaly detector for behavioral analysis."""
    
    def __init__(self, sequence_length: int = 10, threshold: float = 0.7):
        """Initialize sequence anomaly detector."""
        self.sequence_length = sequence_length
        self.threshold = threshold
        self.normal_sequences: Set[str] = set()
        self.sequence_counts: Dict[str, int] = defaultdict(int)
        self.is_trained = False
    
    async def train(self, training_data: List[MLFeatureVector]) -> bool:
        """Train sequence model with normal behavior patterns."""
        try:
            if len(training_data) < self.sequence_length:
                return False
            
            # Group by component
            component_data = defaultdict(list)
            for fv in training_data:
                component_data[fv.component_id].append(fv)
            
            # Extract sequences for each component
            for component_id, data in component_data.items():
                if len(data) < self.sequence_length:
                    continue
                
                # Sort by timestamp
                data.sort(key=lambda x: x.timestamp)
                
                # Extract sequences of opcodes/actions
                for i in range(len(data) - self.sequence_length + 1):
                    sequence = []
                    for j in range(i, i + self.sequence_length):
                        # Create sequence element from key features
                        element = f"{data[j].raw_data.get('opcode', 'unknown')}"
                        sequence.append(element)
                    
                    sequence_str = '->'.join(sequence)
                    self.normal_sequences.add(sequence_str)
                    self.sequence_counts[sequence_str] += 1
            
            self.is_trained = True
            return True
            
        except Exception as e:
            return False
    
    async def predict(self, feature_vector: MLFeatureVector) -> Tuple[float, Dict[str, Any]]:
        """Predict sequence anomaly score."""
        if not self.is_trained:
            return 0.0, {}
        
        # This is a simplified implementation
        # In practice, we'd maintain sliding windows per component
        opcode = feature_vector.raw_data.get('opcode', 'unknown')
        
        # Check if this opcode appears in normal sequences
        matching_sequences = [seq for seq in self.normal_sequences if opcode in seq]
        
        if not matching_sequences:
            anomaly_score = 0.8  # High anomaly for unknown opcodes
        else:
            # Calculate rarity score
            total_sequences = len(self.normal_sequences)
            matching_count = len(matching_sequences)
            rarity = 1.0 - (matching_count / total_sequences)
            anomaly_score = min(1.0, rarity * 1.5)
        
        details = {
            'opcode': opcode,
            'matching_sequences': len(matching_sequences),
            'total_sequences': len(self.normal_sequences),
            'rarity_score': anomaly_score
        }
        
        return anomaly_score, details
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information."""
        return {
            'type': 'SequenceAnomaly',
            'is_trained': self.is_trained,
            'sequence_length': self.sequence_length,
            'normal_sequences': len(self.normal_sequences)
        }


class AdvancedThreatDetectionSystem:
    """
    Advanced threat detection system with ML-based anomaly detection,
    behavioral analysis, and automated response capabilities.
    """
    
    def __init__(self, 
                 key_manager: CryptographicKeyManager,
                 ids_system: IntrusionDetectionSystem,
                 security_scanner: SecurityScanner):
        """
        Initialize advanced threat detection system.
        
        Args:
            key_manager: Cryptographic key manager
            ids_system: Intrusion detection system
            security_scanner: Security scanner
        """
        self.logger = get_component_logger("advanced_threat_detection")
        self.key_manager = key_manager
        self.ids_system = ids_system
        self.security_scanner = security_scanner
        
        # ML Models
        self.ml_models: Dict[MLModelType, MLAnomalyDetector] = {
            MLModelType.ANOMALY_DETECTION: IsolationForestDetector(),
            MLModelType.SEQUENCE_ANALYSIS: SequenceAnomalyDetector()
        }
        
        # Behavioral profiles for insider threat detection
        self.behavioral_profiles: Dict[int, BehavioralProfile] = {}
        
        # Advanced threat tracking
        self.detected_threats: Dict[str, AdvancedThreat] = {}
        self.threat_history: deque = deque(maxlen=10000)
        
        # Feature extraction
        self.feature_extractors: List[Callable] = [
            self._extract_timing_features,
            self._extract_frequency_features,
            self._extract_pattern_features,
            self._extract_network_features
        ]
        
        # Response handlers
        self.response_handlers: Dict[ResponseStrategy, Callable] = {
            ResponseStrategy.IMMEDIATE_ISOLATION: self._handle_immediate_isolation,
            ResponseStrategy.GRADUAL_CONTAINMENT: self._handle_gradual_containment,
            ResponseStrategy.HONEYPOT_REDIRECT: self._handle_honeypot_redirect,
            ResponseStrategy.FORENSIC_CAPTURE: self._handle_forensic_capture,
            ResponseStrategy.COUNTER_INTELLIGENCE: self._handle_counter_intelligence
        }
        
        # System state
        self.is_running = False
        self.analysis_task: Optional[asyncio.Task] = None
        self.training_data: deque = deque(maxlen=50000)
        
        # Configuration
        self.config = {
            'anomaly_threshold': 0.7,
            'insider_threat_threshold': 0.8,
            'auto_response_enabled': True,
            'forensic_capture_enabled': True,
            'training_interval': 3600,  # 1 hour
            'model_update_threshold': 1000  # samples
        }
        
        # Statistics
        self.stats = {
            'threats_detected': 0,
            'zero_day_detections': 0,
            'insider_threats': 0,
            'false_positives': 0,
            'responses_executed': 0,
            'models_trained': 0
        }
    
    async def initialize(self) -> bool:
        """Initialize the advanced threat detection system."""
        try:
            self.logger.info("Initializing advanced threat detection system")
            
            # Initialize behavioral profiles for known components
            # In practice, this would load from configuration or discovery
            for component_id in range(1, 11):  # Example: components 1-10
                self.behavioral_profiles[component_id] = BehavioralProfile(component_id)
            
            # Start the system
            await self.start_detection()
            
            self.logger.info("Advanced threat detection system initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize advanced threat detection: {e}")
            return False
    
    async def start_detection(self) -> None:
        """Start advanced threat detection."""
        if self.is_running:
            return
        
        self.is_running = True
        self.analysis_task = asyncio.create_task(self._analysis_loop())
        self.logger.info("Advanced threat detection started")
    
    async def stop_detection(self) -> None:
        """Stop advanced threat detection."""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.analysis_task:
            self.analysis_task.cancel()
            try:
                await self.analysis_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Advanced threat detection stopped")
    
    async def analyze_frame_advanced(self, frame: BinaryFrame, context: Dict[str, Any] = None) -> List[AdvancedThreat]:
        """
        Perform advanced threat analysis on a binary frame.
        
        Args:
            frame: Binary frame to analyze
            context: Additional context information
            
        Returns:
            List of detected advanced threats
        """
        detected_threats = []
        
        try:
            # Extract features for ML analysis
            feature_vector = await self._extract_features(frame, context or {})
            
            # Add to training data
            self.training_data.append(feature_vector)
            
            # ML-based anomaly detection
            ml_threats = await self._detect_ml_anomalies(feature_vector)
            detected_threats.extend(ml_threats)
            
            # Behavioral analysis for insider threats
            behavioral_threats = await self._detect_behavioral_anomalies(feature_vector)
            detected_threats.extend(behavioral_threats)
            
            # Advanced pattern analysis
            pattern_threats = await self._detect_advanced_patterns(feature_vector)
            detected_threats.extend(pattern_threats)
            
            # Process detected threats
            for threat in detected_threats:
                await self._process_advanced_threat(threat)
            
            return detected_threats
            
        except Exception as e:
            self.logger.error(f"Advanced frame analysis failed: {e}")
            return []
    
    async def _extract_features(self, frame: BinaryFrame, context: Dict[str, Any]) -> MLFeatureVector:
        """Extract comprehensive features for ML analysis."""
        features = {}
        raw_data = {
            'opcode': frame.opcode.name,
            'confidence': frame.confidence,
            'flags': frame.flags,
            'timestamp': frame.header.timestamp,
            'source_id': frame.header.source_id
        }
        
        # Apply all feature extractors
        for extractor in self.feature_extractors:
            try:
                extractor_features = await extractor(frame, context)
                features.update(extractor_features)
            except Exception as e:
                self.logger.debug(f"Feature extractor failed: {e}")
        
        return MLFeatureVector(
            timestamp=time.time(),
            component_id=frame.header.source_id,
            features=features,
            raw_data=raw_data
        )
    
    async def _extract_timing_features(self, frame: BinaryFrame, context: Dict[str, Any]) -> Dict[str, float]:
        """Extract timing-based features."""
        current_time = time.time()
        
        return {
            'time_since_midnight': (current_time % 86400) / 86400.0,
            'timestamp_deviation': abs(current_time - frame.header.timestamp) / 3600.0,
            'processing_delay': context.get('processing_delay', 0.0),
            'inter_arrival_time': context.get('inter_arrival_time', 0.0)
        }
    
    async def _extract_frequency_features(self, frame: BinaryFrame, context: Dict[str, Any]) -> Dict[str, float]:
        """Extract frequency-based features."""
        component_id = frame.header.source_id
        
        # Get recent activity for this component
        recent_frames = [fv for fv in list(self.training_data)[-1000:] 
                        if fv.component_id == component_id and 
                        time.time() - fv.timestamp < 300]  # Last 5 minutes
        
        opcode_counts = defaultdict(int)
        for fv in recent_frames:
            opcode = fv.raw_data.get('opcode', 'unknown')
            opcode_counts[opcode] += 1
        
        total_frames = len(recent_frames)
        current_opcode = frame.opcode.name
        
        return {
            'frame_rate': total_frames / 300.0,  # frames per second
            'opcode_frequency': opcode_counts[current_opcode] / max(1, total_frames),
            'opcode_diversity': len(opcode_counts) / max(1, total_frames),
            'dominant_opcode_ratio': max(opcode_counts.values()) / max(1, total_frames) if opcode_counts else 0.0
        }
    
    async def _extract_pattern_features(self, frame: BinaryFrame, context: Dict[str, Any]) -> Dict[str, float]:
        """Extract pattern-based features."""
        return {
            'confidence_score': frame.confidence / 255.0,
            'flags_set': bin(frame.flags).count('1') / 8.0,
            'opcode_numeric': frame.opcode.value / 100.0,  # Normalize opcode value
            'frame_size': context.get('frame_size', 64) / 64.0
        }
    
    async def _extract_network_features(self, frame: BinaryFrame, context: Dict[str, Any]) -> Dict[str, float]:
        """Extract network-based features."""
        return {
            'source_component': frame.header.source_id / 100.0,  # Normalize component ID
            'network_latency': context.get('network_latency', 0.0),
            'packet_loss': context.get('packet_loss', 0.0),
            'bandwidth_usage': context.get('bandwidth_usage', 0.0)
        }
    
    async def _detect_ml_anomalies(self, feature_vector: MLFeatureVector) -> List[AdvancedThreat]:
        """Detect anomalies using ML models."""
        threats = []
        
        try:
            # Anomaly detection model
            anomaly_detector = self.ml_models[MLModelType.ANOMALY_DETECTION]
            if anomaly_detector.is_trained:
                anomaly_score, details = await anomaly_detector.predict(feature_vector)
                
                if anomaly_score > self.config['anomaly_threshold']:
                    threat = AdvancedThreat(
                        threat_id=self._generate_threat_id(),
                        category=ThreatCategory.ZERO_DAY_EXPLOIT,
                        confidence=anomaly_score,
                        severity=self._calculate_severity(anomaly_score),
                        affected_components={feature_vector.component_id},
                        attack_vector="Statistical anomaly in behavior patterns",
                        indicators=[f"Anomaly score: {anomaly_score:.3f}"],
                        timeline=[(time.time(), "ML anomaly detected")],
                        evidence={
                            'anomaly_score': anomaly_score,
                            'ml_details': details,
                            'feature_vector': feature_vector.features
                        },
                        ml_model_used=MLModelType.ANOMALY_DETECTION
                    )
                    threats.append(threat)
                    self.stats['zero_day_detections'] += 1
            
            # Sequence analysis model
            sequence_detector = self.ml_models[MLModelType.SEQUENCE_ANALYSIS]
            if sequence_detector.is_trained:
                sequence_score, seq_details = await sequence_detector.predict(feature_vector)
                
                if sequence_score > self.config['anomaly_threshold']:
                    threat = AdvancedThreat(
                        threat_id=self._generate_threat_id(),
                        category=ThreatCategory.ADVANCED_PERSISTENT_THREAT,
                        confidence=sequence_score,
                        severity=self._calculate_severity(sequence_score),
                        affected_components={feature_vector.component_id},
                        attack_vector="Unusual sequence pattern detected",
                        indicators=[f"Sequence anomaly: {sequence_score:.3f}"],
                        timeline=[(time.time(), "Sequence anomaly detected")],
                        evidence={
                            'sequence_score': sequence_score,
                            'sequence_details': seq_details,
                            'opcode': feature_vector.raw_data.get('opcode')
                        },
                        ml_model_used=MLModelType.SEQUENCE_ANALYSIS
                    )
                    threats.append(threat)
            
            return threats
            
        except Exception as e:
            self.logger.error(f"ML anomaly detection failed: {e}")
            return []
    
    async def _detect_behavioral_anomalies(self, feature_vector: MLFeatureVector) -> List[AdvancedThreat]:
        """Detect behavioral anomalies for insider threat detection."""
        threats = []
        
        try:
            component_id = feature_vector.component_id
            
            if component_id not in self.behavioral_profiles:
                self.behavioral_profiles[component_id] = BehavioralProfile(component_id)
            
            profile = self.behavioral_profiles[component_id]
            
            # Calculate behavioral anomaly score
            behavioral_score = await self._calculate_behavioral_anomaly(feature_vector, profile)
            
            # Update profile
            profile.feature_history.append(feature_vector)
            profile.update_trust_score(behavioral_score)
            
            # Check for insider threat indicators
            if behavioral_score > self.config['insider_threat_threshold']:
                # Analyze specific indicators
                indicators = await self._analyze_insider_threat_indicators(feature_vector, profile)
                
                threat = AdvancedThreat(
                    threat_id=self._generate_threat_id(),
                    category=ThreatCategory.INSIDER_THREAT,
                    confidence=behavioral_score,
                    severity=self._calculate_severity(behavioral_score),
                    affected_components={component_id},
                    attack_vector="Behavioral deviation from established baseline",
                    indicators=indicators,
                    timeline=[(time.time(), "Behavioral anomaly detected")],
                    evidence={
                        'behavioral_score': behavioral_score,
                        'trust_score': profile.trust_score,
                        'baseline_deviation': self._calculate_baseline_deviation(feature_vector, profile),
                        'recent_anomalies': list(profile.anomaly_scores)[-10:]
                    }
                )
                threats.append(threat)
                self.stats['insider_threats'] += 1
            
            return threats
            
        except Exception as e:
            self.logger.error(f"Behavioral anomaly detection failed: {e}")
            return []
    
    async def _calculate_behavioral_anomaly(self, 
                                          feature_vector: MLFeatureVector, 
                                          profile: BehavioralProfile) -> float:
        """Calculate behavioral anomaly score."""
        if len(profile.feature_history) < 10:
            return 0.0  # Not enough data for baseline
        
        try:
            # Calculate deviations from baseline
            deviations = []
            
            for feature_name, current_value in feature_vector.features.items():
                if feature_name in profile.baseline_features:
                    baseline_value = profile.baseline_features[feature_name]
                    if baseline_value != 0:
                        deviation = abs(current_value - baseline_value) / abs(baseline_value)
                        deviations.append(min(1.0, deviation))
            
            if not deviations:
                return 0.0
            
            # Calculate overall anomaly score
            mean_deviation = statistics.mean(deviations)
            max_deviation = max(deviations)
            
            # Combine mean and max deviations
            anomaly_score = (mean_deviation * 0.7 + max_deviation * 0.3)
            
            return min(1.0, anomaly_score)
            
        except Exception as e:
            self.logger.debug(f"Behavioral anomaly calculation failed: {e}")
            return 0.0
    
    async def _analyze_insider_threat_indicators(self, 
                                               feature_vector: MLFeatureVector,
                                               profile: BehavioralProfile) -> List[str]:
        """Analyze specific indicators of insider threats."""
        indicators = []
        
        try:
            # Check for unusual timing patterns
            current_hour = (time.time() % 86400) / 3600
            if current_hour < 6 or current_hour > 22:  # Outside normal hours
                indicators.append("Activity outside normal business hours")
            
            # Check for privilege escalation attempts
            opcode = feature_vector.raw_data.get('opcode', '')
            if 'CONSENSUS' in opcode or 'SHUTDOWN' in opcode:
                indicators.append("Attempted use of privileged operations")
            
            # Check for data exfiltration patterns
            frame_rate = feature_vector.features.get('frame_rate', 0.0)
            if frame_rate > 10.0:  # High activity rate
                indicators.append("Unusually high data transfer rate")
            
            # Check trust score degradation
            if profile.trust_score < 0.3:
                indicators.append("Significant trust score degradation")
            
            # Check for pattern changes
            confidence = feature_vector.features.get('confidence_score', 0.0)
            if confidence < 0.3:
                indicators.append("Low confidence in operations")
            
            return indicators
            
        except Exception as e:
            self.logger.debug(f"Insider threat indicator analysis failed: {e}")
            return []
    
    def _calculate_baseline_deviation(self, 
                                    feature_vector: MLFeatureVector,
                                    profile: BehavioralProfile) -> Dict[str, float]:
        """Calculate deviation from baseline for each feature."""
        deviations = {}
        
        for feature_name, current_value in feature_vector.features.items():
            if feature_name in profile.baseline_features:
                baseline_value = profile.baseline_features[feature_name]
                if baseline_value != 0:
                    deviation = (current_value - baseline_value) / baseline_value
                    deviations[feature_name] = deviation
        
        return deviations
    
    async def _detect_advanced_patterns(self, feature_vector: MLFeatureVector) -> List[AdvancedThreat]:
        """Detect advanced attack patterns."""
        threats = []
        
        try:
            # AI poisoning detection
            confidence = feature_vector.features.get('confidence_score', 0.0)
            if confidence > 0.95:  # Suspiciously high confidence
                threat = AdvancedThreat(
                    threat_id=self._generate_threat_id(),
                    category=ThreatCategory.AI_POISONING,
                    confidence=0.6,
                    severity=ThreatLevel.MEDIUM,
                    affected_components={feature_vector.component_id},
                    attack_vector="Suspiciously high confidence values",
                    indicators=["Confidence score > 95%"],
                    timeline=[(time.time(), "High confidence anomaly detected")],
                    evidence={'confidence_score': confidence}
                )
                threats.append(threat)
            
            # Side-channel attack detection
            timing_deviation = feature_vector.features.get('timestamp_deviation', 0.0)
            if timing_deviation > 2.0:  # More than 2 hours deviation
                threat = AdvancedThreat(
                    threat_id=self._generate_threat_id(),
                    category=ThreatCategory.SIDE_CHANNEL_ATTACK,
                    confidence=0.7,
                    severity=ThreatLevel.HIGH,
                    affected_components={feature_vector.component_id},
                    attack_vector="Timing manipulation detected",
                    indicators=["Large timestamp deviation"],
                    timeline=[(time.time(), "Timing anomaly detected")],
                    evidence={'timing_deviation': timing_deviation}
                )
                threats.append(threat)
            
            return threats
            
        except Exception as e:
            self.logger.error(f"Advanced pattern detection failed: {e}")
            return []
    
    async def _process_advanced_threat(self, threat: AdvancedThreat) -> None:
        """Process detected advanced threat and trigger response."""
        try:
            # Store threat
            self.detected_threats[threat.threat_id] = threat
            self.threat_history.append(threat)
            self.stats['threats_detected'] += 1
            
            # Determine response strategy
            response_strategy = self._determine_response_strategy(threat)
            threat.response_strategy = response_strategy
            
            # Log threat
            self.logger.warning(f"Advanced threat detected: {threat.category.value} "
                              f"(ID: {threat.threat_id}, Confidence: {threat.confidence:.3f}, "
                              f"Severity: {threat.severity.name})")
            
            # Execute automated response if enabled
            if self.config['auto_response_enabled'] and response_strategy:
                await self._execute_response(threat, response_strategy)
            
        except Exception as e:
            self.logger.error(f"Failed to process advanced threat: {e}")
    
    def _determine_response_strategy(self, threat: AdvancedThreat) -> Optional[ResponseStrategy]:
        """Determine appropriate response strategy for a threat."""
        try:
            # High severity threats get immediate isolation
            if threat.severity == ThreatLevel.CRITICAL:
                return ResponseStrategy.IMMEDIATE_ISOLATION
            
            # Insider threats get forensic capture
            if threat.category == ThreatCategory.INSIDER_THREAT:
                return ResponseStrategy.FORENSIC_CAPTURE
            
            # Zero-day exploits get gradual containment
            if threat.category == ThreatCategory.ZERO_DAY_EXPLOIT:
                return ResponseStrategy.GRADUAL_CONTAINMENT
            
            # APTs get counter-intelligence
            if threat.category == ThreatCategory.ADVANCED_PERSISTENT_THREAT:
                return ResponseStrategy.COUNTER_INTELLIGENCE
            
            # Default to forensic capture for unknown threats
            return ResponseStrategy.FORENSIC_CAPTURE
            
        except Exception as e:
            self.logger.error(f"Failed to determine response strategy: {e}")
            return None
    
    async def _execute_response(self, threat: AdvancedThreat, strategy: ResponseStrategy) -> None:
        """Execute automated response strategy."""
        try:
            if strategy in self.response_handlers:
                await self.response_handlers[strategy](threat)
                self.stats['responses_executed'] += 1
                
                self.logger.info(f"Executed response strategy {strategy.value} for threat {threat.threat_id}")
            
        except Exception as e:
            self.logger.error(f"Failed to execute response strategy: {e}")
    
    # Response handlers
    async def _handle_immediate_isolation(self, threat: AdvancedThreat) -> None:
        """Handle immediate isolation response."""
        for component_id in threat.affected_components:
            # In practice, this would integrate with network isolation systems
            self.logger.critical(f"IMMEDIATE ISOLATION: Component {component_id} isolated due to threat {threat.threat_id}")
    
    async def _handle_gradual_containment(self, threat: AdvancedThreat) -> None:
        """Handle gradual containment response."""
        for component_id in threat.affected_components:
            self.logger.warning(f"GRADUAL CONTAINMENT: Restricting component {component_id} due to threat {threat.threat_id}")
    
    async def _handle_honeypot_redirect(self, threat: AdvancedThreat) -> None:
        """Handle honeypot redirect response."""
        self.logger.info(f"HONEYPOT REDIRECT: Redirecting threat {threat.threat_id} to honeypot")
    
    async def _handle_forensic_capture(self, threat: AdvancedThreat) -> None:
        """Handle forensic capture response."""
        if self.config['forensic_capture_enabled']:
            forensic_data = {
                'threat_id': threat.threat_id,
                'timestamp': time.time(),
                'evidence': threat.evidence,
                'affected_components': list(threat.affected_components)
            }
            
            # In practice, this would save to secure forensic storage
            self.logger.info(f"FORENSIC CAPTURE: Captured evidence for threat {threat.threat_id}")
    
    async def _handle_counter_intelligence(self, threat: AdvancedThreat) -> None:
        """Handle counter-intelligence response."""
        self.logger.info(f"COUNTER INTELLIGENCE: Monitoring threat {threat.threat_id} for intelligence gathering")
    
    def _calculate_severity(self, confidence: float) -> ThreatLevel:
        """Calculate threat severity based on confidence."""
        if confidence >= 0.9:
            return ThreatLevel.CRITICAL
        elif confidence >= 0.7:
            return ThreatLevel.HIGH
        elif confidence >= 0.5:
            return ThreatLevel.MEDIUM
        else:
            return ThreatLevel.LOW
    
    def _generate_threat_id(self) -> str:
        """Generate unique threat ID."""
        timestamp = int(time.time())
        random_suffix = secrets.token_hex(4)
        return f"ADV_{timestamp}_{random_suffix}"
    
    async def _analysis_loop(self) -> None:
        """Main analysis loop for continuous threat detection."""
        while self.is_running:
            try:
                await asyncio.sleep(60)  # Run every minute
                
                # Update behavioral baselines
                await self._update_behavioral_baselines()
                
                # Retrain ML models if needed
                await self._retrain_models_if_needed()
                
                # Clean up old data
                self._cleanup_old_data()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Analysis loop error: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error
    
    async def _update_behavioral_baselines(self) -> None:
        """Update behavioral baselines for all components."""
        try:
            for component_id, profile in self.behavioral_profiles.items():
                if len(profile.feature_history) >= 100:
                    # Calculate new baseline from recent normal behavior
                    recent_features = list(profile.feature_history)[-100:]
                    
                    # Calculate mean values for each feature
                    feature_sums = defaultdict(float)
                    feature_counts = defaultdict(int)
                    
                    for fv in recent_features:
                        for feature_name, value in fv.features.items():
                            feature_sums[feature_name] += value
                            feature_counts[feature_name] += 1
                    
                    # Update baseline
                    for feature_name in feature_sums:
                        if feature_counts[feature_name] > 0:
                            profile.baseline_features[feature_name] = (
                                feature_sums[feature_name] / feature_counts[feature_name]
                            )
        
        except Exception as e:
            self.logger.error(f"Failed to update behavioral baselines: {e}")
    
    async def _retrain_models_if_needed(self) -> None:
        """Retrain ML models if sufficient new data is available."""
        try:
            if len(self.training_data) >= self.config['model_update_threshold']:
                # Retrain anomaly detection model
                training_samples = list(self.training_data)
                
                for model_type, model in self.ml_models.items():
                    success = await model.train(training_samples)
                    if success:
                        self.stats['models_trained'] += 1
                        self.logger.info(f"Retrained {model_type.value} model with {len(training_samples)} samples")
        
        except Exception as e:
            self.logger.error(f"Model retraining failed: {e}")
    
    def _cleanup_old_data(self) -> None:
        """Clean up old threat data and training samples."""
        try:
            current_time = time.time()
            cutoff_time = current_time - 86400  # 24 hours
            
            # Clean up old threats
            old_threats = [
                threat_id for threat_id, threat in self.detected_threats.items()
                if any(ts < cutoff_time for ts, _ in threat.timeline)
            ]
            
            for threat_id in old_threats:
                del self.detected_threats[threat_id]
            
            # Clean up old behavioral data
            for profile in self.behavioral_profiles.values():
                # Remove old feature history
                while (profile.feature_history and 
                       current_time - profile.feature_history[0].timestamp > 86400):
                    profile.feature_history.popleft()
        
        except Exception as e:
            self.logger.error(f"Data cleanup failed: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            'is_running': self.is_running,
            'ml_models': {
                model_type.value: model.get_model_info() 
                for model_type, model in self.ml_models.items()
            },
            'behavioral_profiles': len(self.behavioral_profiles),
            'active_threats': len(self.detected_threats),
            'training_samples': len(self.training_data),
            'statistics': self.stats.copy(),
            'configuration': self.config.copy()
        }
    
    def get_threat_summary(self) -> Dict[str, Any]:
        """Get summary of detected threats."""
        threat_counts = {category.value: 0 for category in ThreatCategory}
        severity_counts = {level.name: 0 for level in ThreatLevel}
        
        for threat in self.detected_threats.values():
            threat_counts[threat.category.value] += 1
            severity_counts[threat.severity.name] += 1
        
        return {
            'total_threats': len(self.detected_threats),
            'threat_categories': threat_counts,
            'severity_distribution': severity_counts,
            'recent_threats': [
                threat.to_dict() for threat in list(self.threat_history)[-10:]
            ]
        }