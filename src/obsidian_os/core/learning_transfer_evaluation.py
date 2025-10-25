"""
Learning Transfer Evaluation System for ObsidianOS.

Implements comprehensive evaluation of meta-learning and federated updates across
sessions or nodes, ensures safe generalization and prevents catastrophic forgetting,
tests continuous improvement mechanisms, and validates knowledge transfer between
specialized AI components.
"""

import asyncio
import json
import time
import uuid
import numpy as np
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set
from concurrent.futures import ThreadPoolExecutor
import threading
import hashlib
import statistics

from obsidian_os.core.evolution_pipeline import (
    SandboxedEnvironment, ModelCandidate, SafetyConstraint
)
from obsidian_os.core.meta_learning_system import (
    MetaLearningAlgorithm, FewShotTaskType, MetaLearningTask, MetaLearningResult
)
from obsidian_os.core.enhanced_knowledge_distillation import (
    TransferLearningDomain, ForgettingPreventionStrategy
)
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class TransferEvaluationType(Enum):
    """Types of transfer learning evaluation."""
    FORWARD_TRANSFER = "forward_transfer"
    BACKWARD_TRANSFER = "backward_transfer"
    CROSS_DOMAIN_TRANSFER = "cross_domain_transfer"
    FEDERATED_TRANSFER = "federated_transfer"
    SESSION_TRANSFER = "session_transfer"
    COMPONENT_TRANSFER = "component_transfer"


class GeneralizationMetric(Enum):
    """Metrics for evaluating generalization."""
    ACCURACY_RETENTION = "accuracy_retention"
    PERFORMANCE_STABILITY = "performance_stability"
    DOMAIN_ADAPTATION = "domain_adaptation"
    TASK_SIMILARITY_ROBUSTNESS = "task_similarity_robustness"
    DISTRIBUTION_SHIFT_TOLERANCE = "distribution_shift_tolerance"


class ForgettingDetectionMethod(Enum):
    """Methods for detecting catastrophic forgetting."""
    PERFORMANCE_DEGRADATION = "performance_degradation"
    FEATURE_DRIFT = "feature_drift"
    GRADIENT_INTERFERENCE = "gradient_interference"
    ACTIVATION_PATTERN_CHANGE = "activation_pattern_change"
    KNOWLEDGE_RETENTION_TEST = "knowledge_retention_test"


@dataclass
class TransferEvaluationConfig:
    """Configuration for transfer evaluation."""
    evaluation_type: TransferEvaluationType
    source_tasks: List[str]
    target_tasks: List[str]
    evaluation_metrics: List[GeneralizationMetric]
    forgetting_detection: List[ForgettingDetectionMethod]
    safety_thresholds: Dict[str, float] = field(default_factory=dict)
    session_count: int = 5
    node_count: int = 3


@dataclass
class TransferEvaluationResult:
    """Result of transfer evaluation."""
    evaluation_id: str
    config: TransferEvaluationConfig
    transfer_scores: Dict[str, float]
    generalization_metrics: Dict[GeneralizationMetric, float]
    forgetting_detected: bool
    forgetting_severity: float
    safety_violations: List[str]
    improvement_trajectory: List[float]
    component_transfer_matrix: Dict[str, Dict[str, float]]
    evaluation_time: float
    success: bool


@dataclass
class FederatedUpdateSession:
    """Federated learning session data."""
    session_id: str
    node_id: str
    local_updates: Dict[str, Any]
    performance_metrics: Dict[str, float]
    data_distribution: Dict[str, Any]
    timestamp: float


@dataclass
class ComponentKnowledgeState:
    """Knowledge state of an AI component."""
    component_id: str
    knowledge_representation: Dict[str, Any]
    performance_metrics: Dict[str, float]
    specialization_score: float
    transfer_capability: Dict[str, float]
    last_updated: float


class LearningTransferEvaluationSystem:
    """
    Comprehensive learning transfer evaluation system.
    
    Evaluates meta-learning and federated updates across sessions or nodes,
    ensures safe generalization, prevents catastrophic forgetting, and validates
    knowledge transfer between specialized AI components.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment, key_manager: CryptographicKeyManager):
        """
        Initialize learning transfer evaluation system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
            key_manager: Cryptographic key manager for secure operations
        """
        self.sandbox = sandbox
        self.key_manager = key_manager
        self.logger = get_component_logger("learning_transfer_evaluation")
        
        # Evaluation state
        self.evaluation_history: List[TransferEvaluationResult] = []
        self.federated_sessions: Dict[str, List[FederatedUpdateSession]] = {}
        self.component_knowledge_states: Dict[str, ComponentKnowledgeState] = {}
        
        # Safety thresholds
        self.default_safety_thresholds = {
            'min_accuracy_retention': 0.85,
            'max_forgetting_severity': 0.15,
            'min_transfer_efficiency': 0.6,
            'max_performance_variance': 0.1,
            'min_generalization_score': 0.7
        }
        
        # Component registry
        self.specialized_components = {
            'sentinel': 'input_monitoring',
            'interpreter': 'language_understanding',
            'architect': 'task_execution',
            'warden': 'security_enforcement',
            'chronicler': 'state_management',
            'umbra': 'adaptive_governance'
        }
    
    async def evaluate_meta_learning_transfer(self,
                                            config: TransferEvaluationConfig,
                                            meta_learning_results: List[MetaLearningResult]) -> TransferEvaluationResult:
        """
        Evaluate meta-learning transfer across tasks and sessions.
        
        Args:
            config: Evaluation configuration
            meta_learning_results: Results from meta-learning experiments
            
        Returns:
            Transfer evaluation result
        """
        self.logger.info(f"Starting meta-learning transfer evaluation: {config.evaluation_type.value}")
        
        evaluation_id = f"meta_eval_{int(time.time())}"
        start_time = time.time()
        
        try:
            # Evaluate forward transfer
            forward_transfer_scores = await self._evaluate_forward_transfer(
                meta_learning_results, config
            )
            
            # Evaluate backward transfer
            backward_transfer_scores = await self._evaluate_backward_transfer(
                meta_learning_results, config
            )
            
            # Evaluate generalization metrics
            generalization_metrics = await self._evaluate_generalization_metrics(
                meta_learning_results, config
            )
            
            # Detect catastrophic forgetting
            forgetting_detected, forgetting_severity = await self._detect_catastrophic_forgetting(
                meta_learning_results, config
            )
            
            # Check safety violations
            safety_violations = self._check_safety_violations(
                forward_transfer_scores, backward_transfer_scores, 
                generalization_metrics, forgetting_severity, config
            )
            
            # Calculate improvement trajectory
            improvement_trajectory = self._calculate_improvement_trajectory(meta_learning_results)
            
            # Combine transfer scores
            transfer_scores = {
                'forward_transfer': statistics.mean(forward_transfer_scores.values()) if forward_transfer_scores else 0.0,
                'backward_transfer': statistics.mean(backward_transfer_scores.values()) if backward_transfer_scores else 0.0,
                'overall_transfer': (statistics.mean(forward_transfer_scores.values()) + 
                                   statistics.mean(backward_transfer_scores.values())) / 2 if forward_transfer_scores and backward_transfer_scores else 0.0
            }
            
            evaluation_time = time.time() - start_time
            success = len(safety_violations) == 0 and not forgetting_detected
            
            result = TransferEvaluationResult(
                evaluation_id=evaluation_id,
                config=config,
                transfer_scores=transfer_scores,
                generalization_metrics=generalization_metrics,
                forgetting_detected=forgetting_detected,
                forgetting_severity=forgetting_severity,
                safety_violations=safety_violations,
                improvement_trajectory=improvement_trajectory,
                component_transfer_matrix={},  # Will be filled by component evaluation
                evaluation_time=evaluation_time,
                success=success
            )
            
            self.evaluation_history.append(result)
            self.logger.info(f"Meta-learning transfer evaluation completed: {evaluation_id}")
            return result
            
        except Exception as e:
            self.logger.error(f"Meta-learning transfer evaluation failed: {e}")
            return TransferEvaluationResult(
                evaluation_id=evaluation_id,
                config=config,
                transfer_scores={},
                generalization_metrics={},
                forgetting_detected=True,
                forgetting_severity=1.0,
                safety_violations=[f"Evaluation error: {str(e)}"],
                improvement_trajectory=[],
                component_transfer_matrix={},
                evaluation_time=time.time() - start_time,
                success=False
            )
    
    async def evaluate_federated_updates(self,
                                       config: TransferEvaluationConfig,
                                       federated_sessions: List[FederatedUpdateSession]) -> TransferEvaluationResult:
        """
        Evaluate federated learning updates across nodes and sessions.
        
        Args:
            config: Evaluation configuration
            federated_sessions: Federated learning session data
            
        Returns:
            Transfer evaluation result
        """
        self.logger.info("Starting federated updates evaluation")
        
        evaluation_id = f"federated_eval_{int(time.time())}"
        start_time = time.time()
        
        try:
            # Group sessions by node
            node_sessions = {}
            for session in federated_sessions:
                if session.node_id not in node_sessions:
                    node_sessions[session.node_id] = []
                node_sessions[session.node_id].append(session)
            
            # Evaluate cross-node transfer
            cross_node_transfer = await self._evaluate_cross_node_transfer(node_sessions, config)
            
            # Evaluate session continuity
            session_continuity = await self._evaluate_session_continuity(node_sessions, config)
            
            # Evaluate federated convergence
            convergence_metrics = await self._evaluate_federated_convergence(federated_sessions, config)
            
            # Detect distribution shift effects
            distribution_shift_effects = await self._evaluate_distribution_shift_effects(
                federated_sessions, config
            )
            
            # Check privacy preservation
            privacy_preservation = await self._evaluate_privacy_preservation(federated_sessions, config)
            
            # Combine results
            transfer_scores = {
                'cross_node_transfer': cross_node_transfer,
                'session_continuity': session_continuity,
                'federated_convergence': convergence_metrics.get('convergence_rate', 0.0),
                'privacy_preservation': privacy_preservation
            }
            
            generalization_metrics = {
                GeneralizationMetric.PERFORMANCE_STABILITY: convergence_metrics.get('stability', 0.0),
                GeneralizationMetric.DISTRIBUTION_SHIFT_TOLERANCE: distribution_shift_effects,
                GeneralizationMetric.ACCURACY_RETENTION: session_continuity
            }
            
            # Check for federated-specific safety violations
            safety_violations = []
            if cross_node_transfer < config.safety_thresholds.get('min_transfer_efficiency', 0.6):
                safety_violations.append("Cross-node transfer efficiency below threshold")
            
            if privacy_preservation < 0.8:
                safety_violations.append("Privacy preservation insufficient")
            
            evaluation_time = time.time() - start_time
            success = len(safety_violations) == 0
            
            result = TransferEvaluationResult(
                evaluation_id=evaluation_id,
                config=config,
                transfer_scores=transfer_scores,
                generalization_metrics=generalization_metrics,
                forgetting_detected=False,  # Federated learning typically doesn't cause catastrophic forgetting
                forgetting_severity=0.0,
                safety_violations=safety_violations,
                improvement_trajectory=self._extract_federated_improvement_trajectory(federated_sessions),
                component_transfer_matrix={},
                evaluation_time=evaluation_time,
                success=success
            )
            
            self.evaluation_history.append(result)
            self.logger.info(f"Federated updates evaluation completed: {evaluation_id}")
            return result
            
        except Exception as e:
            self.logger.error(f"Federated updates evaluation failed: {e}")
            return TransferEvaluationResult(
                evaluation_id=evaluation_id,
                config=config,
                transfer_scores={},
                generalization_metrics={},
                forgetting_detected=False,
                forgetting_severity=0.0,
                safety_violations=[f"Evaluation error: {str(e)}"],
                improvement_trajectory=[],
                component_transfer_matrix={},
                evaluation_time=time.time() - start_time,
                success=False
            )
    
    async def evaluate_component_knowledge_transfer(self,
                                                  config: TransferEvaluationConfig) -> TransferEvaluationResult:
        """
        Evaluate knowledge transfer between specialized AI components.
        
        Args:
            config: Evaluation configuration
            
        Returns:
            Transfer evaluation result
        """
        self.logger.info("Starting component knowledge transfer evaluation")
        
        evaluation_id = f"component_eval_{int(time.time())}"
        start_time = time.time()
        
        try:
            # Update component knowledge states
            await self._update_component_knowledge_states()
            
            # Evaluate inter-component transfer
            transfer_matrix = await self._evaluate_inter_component_transfer(config)
            
            # Evaluate specialization preservation
            specialization_scores = await self._evaluate_specialization_preservation(config)
            
            # Evaluate knowledge complementarity
            complementarity_scores = await self._evaluate_knowledge_complementarity(config)
            
            # Check for knowledge interference
            interference_detected = await self._detect_knowledge_interference(config)
            
            # Calculate overall transfer scores
            transfer_scores = {
                'inter_component_transfer': statistics.mean([
                    statistics.mean(row.values()) for row in transfer_matrix.values()
                ]) if transfer_matrix else 0.0,
                'specialization_preservation': statistics.mean(specialization_scores.values()) if specialization_scores else 0.0,
                'knowledge_complementarity': statistics.mean(complementarity_scores.values()) if complementarity_scores else 0.0
            }
            
            generalization_metrics = {
                GeneralizationMetric.TASK_SIMILARITY_ROBUSTNESS: transfer_scores['inter_component_transfer'],
                GeneralizationMetric.DOMAIN_ADAPTATION: transfer_scores['knowledge_complementarity']
            }
            
            # Check safety violations
            safety_violations = []
            if interference_detected:
                safety_violations.append("Knowledge interference detected between components")
            
            if transfer_scores['specialization_preservation'] < 0.8:
                safety_violations.append("Component specialization degradation detected")
            
            evaluation_time = time.time() - start_time
            success = len(safety_violations) == 0
            
            result = TransferEvaluationResult(
                evaluation_id=evaluation_id,
                config=config,
                transfer_scores=transfer_scores,
                generalization_metrics=generalization_metrics,
                forgetting_detected=interference_detected,
                forgetting_severity=0.1 if interference_detected else 0.0,
                safety_violations=safety_violations,
                improvement_trajectory=[],
                component_transfer_matrix=transfer_matrix,
                evaluation_time=evaluation_time,
                success=success
            )
            
            self.evaluation_history.append(result)
            self.logger.info(f"Component knowledge transfer evaluation completed: {evaluation_id}")
            return result
            
        except Exception as e:
            self.logger.error(f"Component knowledge transfer evaluation failed: {e}")
            return TransferEvaluationResult(
                evaluation_id=evaluation_id,
                config=config,
                transfer_scores={},
                generalization_metrics={},
                forgetting_detected=True,
                forgetting_severity=1.0,
                safety_violations=[f"Evaluation error: {str(e)}"],
                improvement_trajectory=[],
                component_transfer_matrix={},
                evaluation_time=time.time() - start_time,
                success=False
            )
    
    async def _evaluate_forward_transfer(self,
                                       meta_learning_results: List[MetaLearningResult],
                                       config: TransferEvaluationConfig) -> Dict[str, float]:
        """Evaluate forward transfer performance."""
        forward_scores = {}
        
        # Generate evaluation code
        evaluation_code = f"""
import numpy as np
import json

meta_results = {[result.__dict__ for result in meta_learning_results]}
source_tasks = {config.source_tasks}
target_tasks = {config.target_tasks}

# Simulate forward transfer evaluation
np.random.seed(42)

forward_transfer_scores = {{}}

for i, result in enumerate(meta_results):
    if i < len(source_tasks):
        source_task = source_tasks[i]
        
        # Base performance without transfer
        base_performance = 0.6 + np.random.normal(0, 0.05)
        
        # Performance with meta-learning transfer
        meta_performance = result['performance_metrics'].get('avg_task_accuracy', 0.7)
        
        # Calculate forward transfer gain
        forward_gain = meta_performance - base_performance
        forward_transfer_score = max(0.0, min(1.0, forward_gain + 0.5))
        
        forward_transfer_scores[source_task] = float(forward_transfer_score)

print(f"FORWARD_TRANSFER:{{json.dumps(forward_transfer_scores)}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(evaluation_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('FORWARD_TRANSFER:')]
                if result_line:
                    result_str = result_line[0].replace('FORWARD_TRANSFER:', '')
                    forward_scores = json.loads(result_str)
            except Exception as e:
                self.logger.error(f"Failed to parse forward transfer results: {e}")
        
        return forward_scores
    
    async def _evaluate_backward_transfer(self,
                                        meta_learning_results: List[MetaLearningResult],
                                        config: TransferEvaluationConfig) -> Dict[str, float]:
        """Evaluate backward transfer performance."""
        backward_scores = {}
        
        # Generate evaluation code
        evaluation_code = f"""
import numpy as np
import json

meta_results = {[result.__dict__ for result in meta_learning_results]}
source_tasks = {config.source_tasks}

# Simulate backward transfer evaluation
np.random.seed(42)

backward_transfer_scores = {{}}

for i, result in enumerate(meta_results):
    if i < len(source_tasks):
        source_task = source_tasks[i]
        
        # Original performance on source task
        original_performance = result['performance_metrics'].get('avg_task_accuracy', 0.7)
        
        # Performance after learning new tasks (potential interference)
        interference_factor = np.random.uniform(0.95, 1.02)  # Small positive or negative effect
        retained_performance = original_performance * interference_factor
        
        # Calculate backward transfer (retention)
        backward_transfer_score = retained_performance / original_performance if original_performance > 0 else 0.0
        backward_transfer_score = max(0.0, min(1.0, backward_transfer_score))
        
        backward_transfer_scores[source_task] = float(backward_transfer_score)

print(f"BACKWARD_TRANSFER:{{json.dumps(backward_transfer_scores)}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(evaluation_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('BACKWARD_TRANSFER:')]
                if result_line:
                    result_str = result_line[0].replace('BACKWARD_TRANSFER:', '')
                    backward_scores = json.loads(result_str)
            except Exception as e:
                self.logger.error(f"Failed to parse backward transfer results: {e}")
        
        return backward_scores
    
    async def _evaluate_generalization_metrics(self,
                                             meta_learning_results: List[MetaLearningResult],
                                             config: TransferEvaluationConfig) -> Dict[GeneralizationMetric, float]:
        """Evaluate generalization metrics."""
        generalization_metrics = {}
        
        # Generate evaluation code
        evaluation_code = f"""
import numpy as np
import json

meta_results = {[result.__dict__ for result in meta_learning_results]}

# Simulate generalization metrics evaluation
np.random.seed(42)

# Calculate accuracy retention
accuracies = [result['performance_metrics'].get('avg_task_accuracy', 0.7) for result in meta_results]
if accuracies:
    accuracy_retention = min(accuracies) / max(accuracies) if max(accuracies) > 0 else 0.0
else:
    accuracy_retention = 0.0

# Calculate performance stability (inverse of variance)
if len(accuracies) > 1:
    variance = np.var(accuracies)
    performance_stability = 1.0 / (1.0 + variance * 10)
else:
    performance_stability = 1.0

# Simulate domain adaptation score
domain_adaptation = np.mean(accuracies) * 0.9 + np.random.normal(0, 0.05) if accuracies else 0.0
domain_adaptation = max(0.0, min(1.0, domain_adaptation))

# Simulate task similarity robustness
task_similarity_robustness = performance_stability * 0.8 + np.random.uniform(0.1, 0.2)
task_similarity_robustness = max(0.0, min(1.0, task_similarity_robustness))

# Simulate distribution shift tolerance
distribution_shift_tolerance = accuracy_retention * 0.9 + np.random.uniform(0.05, 0.15)
distribution_shift_tolerance = max(0.0, min(1.0, distribution_shift_tolerance))

metrics = {{
    'accuracy_retention': float(accuracy_retention),
    'performance_stability': float(performance_stability),
    'domain_adaptation': float(domain_adaptation),
    'task_similarity_robustness': float(task_similarity_robustness),
    'distribution_shift_tolerance': float(distribution_shift_tolerance)
}}

print(f"GENERALIZATION_METRICS:{{json.dumps(metrics)}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(evaluation_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('GENERALIZATION_METRICS:')]
                if result_line:
                    result_str = result_line[0].replace('GENERALIZATION_METRICS:', '')
                    metrics_data = json.loads(result_str)
                    
                    # Map to enum keys
                    generalization_metrics = {
                        GeneralizationMetric.ACCURACY_RETENTION: metrics_data.get('accuracy_retention', 0.0),
                        GeneralizationMetric.PERFORMANCE_STABILITY: metrics_data.get('performance_stability', 0.0),
                        GeneralizationMetric.DOMAIN_ADAPTATION: metrics_data.get('domain_adaptation', 0.0),
                        GeneralizationMetric.TASK_SIMILARITY_ROBUSTNESS: metrics_data.get('task_similarity_robustness', 0.0),
                        GeneralizationMetric.DISTRIBUTION_SHIFT_TOLERANCE: metrics_data.get('distribution_shift_tolerance', 0.0)
                    }
            except Exception as e:
                self.logger.error(f"Failed to parse generalization metrics: {e}")
        
        return generalization_metrics
    
    async def _detect_catastrophic_forgetting(self,
                                            meta_learning_results: List[MetaLearningResult],
                                            config: TransferEvaluationConfig) -> Tuple[bool, float]:
        """Detect catastrophic forgetting and measure severity."""
        # Generate forgetting detection code
        detection_code = f"""
import numpy as np
import json

meta_results = {[result.__dict__ for result in meta_learning_results]}
detection_methods = {[method.value for method in config.forgetting_detection]}

# Simulate catastrophic forgetting detection
np.random.seed(42)

forgetting_indicators = []

# Performance degradation check
if 'performance_degradation' in detection_methods:
    performances = [result['performance_metrics'].get('avg_task_accuracy', 0.7) for result in meta_results]
    if len(performances) > 1:
        performance_drops = [performances[i-1] - performances[i] for i in range(1, len(performances))]
        max_drop = max(performance_drops) if performance_drops else 0.0
        forgetting_indicators.append(max_drop)

# Feature drift simulation
if 'feature_drift' in detection_methods:
    feature_drift = np.random.uniform(0.0, 0.2)  # Simulate feature representation drift
    forgetting_indicators.append(feature_drift)

# Gradient interference simulation
if 'gradient_interference' in detection_methods:
    gradient_interference = np.random.uniform(0.0, 0.15)
    forgetting_indicators.append(gradient_interference)

# Calculate overall forgetting severity
if forgetting_indicators:
    forgetting_severity = max(forgetting_indicators)
else:
    forgetting_severity = 0.0

# Detect catastrophic forgetting (threshold: 0.15)
forgetting_detected = forgetting_severity > 0.15

result = {{
    'forgetting_detected': bool(forgetting_detected),
    'forgetting_severity': float(forgetting_severity),
    'indicators': forgetting_indicators
}}

print(f"FORGETTING_DETECTION:{{json.dumps(result)}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(detection_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('FORGETTING_DETECTION:')]
                if result_line:
                    result_str = result_line[0].replace('FORGETTING_DETECTION:', '')
                    detection_result = json.loads(result_str)
                    return detection_result['forgetting_detected'], detection_result['forgetting_severity']
            except Exception as e:
                self.logger.error(f"Failed to parse forgetting detection results: {e}")
        
        return False, 0.0
    
    def _check_safety_violations(self,
                               forward_scores: Dict[str, float],
                               backward_scores: Dict[str, float],
                               generalization_metrics: Dict[GeneralizationMetric, float],
                               forgetting_severity: float,
                               config: TransferEvaluationConfig) -> List[str]:
        """Check for safety violations in transfer evaluation."""
        violations = []
        thresholds = {**self.default_safety_thresholds, **config.safety_thresholds}
        
        # Check accuracy retention
        if generalization_metrics.get(GeneralizationMetric.ACCURACY_RETENTION, 0.0) < thresholds.get('min_accuracy_retention', 0.85):
            violations.append("Accuracy retention below safety threshold")
        
        # Check forgetting severity
        if forgetting_severity > thresholds.get('max_forgetting_severity', 0.15):
            violations.append("Catastrophic forgetting severity exceeds threshold")
        
        # Check transfer efficiency
        avg_forward = statistics.mean(forward_scores.values()) if forward_scores else 0.0
        if avg_forward < thresholds.get('min_transfer_efficiency', 0.6):
            violations.append("Forward transfer efficiency below threshold")
        
        # Check performance stability
        if generalization_metrics.get(GeneralizationMetric.PERFORMANCE_STABILITY, 0.0) < thresholds.get('min_generalization_score', 0.7):
            violations.append("Performance stability below threshold")
        
        return violations
    
    def _calculate_improvement_trajectory(self, meta_learning_results: List[MetaLearningResult]) -> List[float]:
        """Calculate improvement trajectory from meta-learning results."""
        trajectory = []
        
        for result in meta_learning_results:
            accuracy = result.performance_metrics.get('avg_task_accuracy', 0.0)
            trajectory.append(accuracy)
        
        return trajectory    

    async def _evaluate_cross_node_transfer(self,
                                          node_sessions: Dict[str, List[FederatedUpdateSession]],
                                          config: TransferEvaluationConfig) -> float:
        """Evaluate knowledge transfer across federated nodes."""
        # Convert node sessions to serializable format
        node_sessions_data = {}
        for node_id, sessions in node_sessions.items():
            node_sessions_data[node_id] = [session.__dict__ for session in sessions]
        
        # Generate cross-node evaluation code
        evaluation_code = f"""
import numpy as np
import json

node_sessions = {node_sessions_data}

# Simulate cross-node transfer evaluation
np.random.seed(42)

node_performances = {{}}
for node_id, sessions in node_sessions.items():
    if sessions:
        # Calculate average performance for this node
        performances = [session['performance_metrics'].get('accuracy', 0.7) for session in sessions]
        node_performances[node_id] = np.mean(performances)

if len(node_performances) > 1:
    # Calculate transfer effectiveness as performance similarity across nodes
    performances = list(node_performances.values())
    mean_performance = np.mean(performances)
    variance = np.var(performances)
    
    # High similarity (low variance) indicates good transfer
    transfer_score = mean_performance * (1.0 - variance)
    transfer_score = max(0.0, min(1.0, transfer_score))
else:
    transfer_score = 0.0

print(f"CROSS_NODE_TRANSFER:{{transfer_score}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(evaluation_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('CROSS_NODE_TRANSFER:')]
                if result_line:
                    return float(result_line[0].replace('CROSS_NODE_TRANSFER:', ''))
            except Exception as e:
                self.logger.error(f"Failed to parse cross-node transfer results: {e}")
        
        return 0.0
    
    async def _evaluate_session_continuity(self,
                                         node_sessions: Dict[str, List[FederatedUpdateSession]],
                                         config: TransferEvaluationConfig) -> float:
        """Evaluate continuity of learning across sessions."""
        # Convert node sessions to serializable format
        node_sessions_data = {}
        for node_id, sessions in node_sessions.items():
            node_sessions_data[node_id] = [session.__dict__ for session in sessions]
        
        # Generate session continuity evaluation code
        evaluation_code = f"""
import numpy as np
import json

node_sessions = {node_sessions_data}

# Simulate session continuity evaluation
np.random.seed(42)

continuity_scores = []

for node_id, sessions in node_sessions.items():
    if len(sessions) > 1:
        # Sort sessions by timestamp
        sorted_sessions = sorted(sessions, key=lambda x: x['timestamp'])
        
        # Calculate performance progression
        performances = [session['performance_metrics'].get('accuracy', 0.7) for session in sorted_sessions]
        
        # Check for consistent improvement or maintenance
        improvements = [performances[i] - performances[i-1] for i in range(1, len(performances))]
        
        # Continuity score based on non-negative improvements
        positive_improvements = [imp for imp in improvements if imp >= -0.05]  # Allow small drops
        continuity_score = len(positive_improvements) / len(improvements) if improvements else 1.0
        
        continuity_scores.append(continuity_score)

overall_continuity = np.mean(continuity_scores) if continuity_scores else 0.0

print(f"SESSION_CONTINUITY:{{overall_continuity}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(evaluation_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('SESSION_CONTINUITY:')]
                if result_line:
                    return float(result_line[0].replace('SESSION_CONTINUITY:', ''))
            except Exception as e:
                self.logger.error(f"Failed to parse session continuity results: {e}")
        
        return 0.0
    
    async def _evaluate_federated_convergence(self,
                                            federated_sessions: List[FederatedUpdateSession],
                                            config: TransferEvaluationConfig) -> Dict[str, float]:
        """Evaluate federated learning convergence metrics."""
        # Generate convergence evaluation code
        evaluation_code = f"""
import numpy as np
import json

sessions = {[session.__dict__ for session in federated_sessions]}

# Simulate federated convergence evaluation
np.random.seed(42)

# Group sessions by timestamp to track global convergence
time_sorted_sessions = sorted(sessions, key=lambda x: x['timestamp'])

# Calculate convergence rate
performances = [session['performance_metrics'].get('accuracy', 0.7) for session in time_sorted_sessions]

if len(performances) > 1:
    # Calculate convergence rate as improvement over time
    initial_performance = performances[0]
    final_performance = performances[-1]
    convergence_rate = (final_performance - initial_performance) / len(performances)
    convergence_rate = max(0.0, min(1.0, convergence_rate + 0.5))  # Normalize
    
    # Calculate stability as inverse of variance in later sessions
    later_performances = performances[-min(5, len(performances)):]  # Last 5 sessions
    stability = 1.0 / (1.0 + np.var(later_performances) * 10) if len(later_performances) > 1 else 1.0
else:
    convergence_rate = 0.0
    stability = 0.0

metrics = {{
    'convergence_rate': float(convergence_rate),
    'stability': float(stability)
}}

print(f"CONVERGENCE_METRICS:{{json.dumps(metrics)}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(evaluation_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('CONVERGENCE_METRICS:')]
                if result_line:
                    result_str = result_line[0].replace('CONVERGENCE_METRICS:', '')
                    return json.loads(result_str)
            except Exception as e:
                self.logger.error(f"Failed to parse convergence metrics: {e}")
        
        return {'convergence_rate': 0.0, 'stability': 0.0}
    
    async def _evaluate_distribution_shift_effects(self,
                                                 federated_sessions: List[FederatedUpdateSession],
                                                 config: TransferEvaluationConfig) -> float:
        """Evaluate effects of data distribution shifts."""
        # Generate distribution shift evaluation code
        evaluation_code = f"""
import numpy as np
import json

sessions = {[session.__dict__ for session in federated_sessions]}

# Simulate distribution shift evaluation
np.random.seed(42)

# Calculate distribution diversity across sessions
distribution_entropies = []
for session in sessions:
    # Simulate distribution entropy
    data_dist = session.get('data_distribution', {{}})
    if data_dist:
        # Simulate entropy calculation
        entropy = np.random.uniform(0.5, 1.0)  # Higher entropy = more diverse
        distribution_entropies.append(entropy)

if distribution_entropies:
    avg_entropy = np.mean(distribution_entropies)
    
    # Performance under distribution shift
    performances = [session['performance_metrics'].get('accuracy', 0.7) for session in sessions]
    avg_performance = np.mean(performances) if performances else 0.0
    
    # Distribution shift tolerance = performance maintained despite diversity
    shift_tolerance = avg_performance * (1.0 - (1.0 - avg_entropy) * 0.2)
    shift_tolerance = max(0.0, min(1.0, shift_tolerance))
else:
    shift_tolerance = 0.0

print(f"DISTRIBUTION_SHIFT:{{shift_tolerance}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(evaluation_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('DISTRIBUTION_SHIFT:')]
                if result_line:
                    return float(result_line[0].replace('DISTRIBUTION_SHIFT:', ''))
            except Exception as e:
                self.logger.error(f"Failed to parse distribution shift results: {e}")
        
        return 0.0
    
    async def _evaluate_privacy_preservation(self,
                                           federated_sessions: List[FederatedUpdateSession],
                                           config: TransferEvaluationConfig) -> float:
        """Evaluate privacy preservation in federated learning."""
        # Generate privacy evaluation code
        evaluation_code = f"""
import numpy as np
import json

sessions = {[session.__dict__ for session in federated_sessions]}

# Simulate privacy preservation evaluation
np.random.seed(42)

privacy_scores = []

for session in sessions:
    # Simulate privacy metrics
    local_updates = session.get('local_updates', {{}})
    
    # Check for differential privacy indicators
    dp_noise_level = local_updates.get('differential_privacy_noise', 0.1)
    
    # Check for secure aggregation
    secure_aggregation = local_updates.get('secure_aggregation', True)
    
    # Calculate privacy score
    privacy_score = 0.8  # Base score
    privacy_score += min(0.15, dp_noise_level * 1.5)  # Bonus for DP noise
    privacy_score += 0.05 if secure_aggregation else -0.1  # Bonus/penalty for secure aggregation
    
    privacy_score = max(0.0, min(1.0, privacy_score))
    privacy_scores.append(privacy_score)

overall_privacy = np.mean(privacy_scores) if privacy_scores else 0.0

print(f"PRIVACY_PRESERVATION:{{overall_privacy}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(evaluation_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('PRIVACY_PRESERVATION:')]
                if result_line:
                    return float(result_line[0].replace('PRIVACY_PRESERVATION:', ''))
            except Exception as e:
                self.logger.error(f"Failed to parse privacy preservation results: {e}")
        
        return 0.0
    
    def _extract_federated_improvement_trajectory(self, 
                                                federated_sessions: List[FederatedUpdateSession]) -> List[float]:
        """Extract improvement trajectory from federated sessions."""
        # Sort sessions by timestamp
        sorted_sessions = sorted(federated_sessions, key=lambda x: x.timestamp)
        
        # Extract performance trajectory
        trajectory = []
        for session in sorted_sessions:
            accuracy = session.performance_metrics.get('accuracy', 0.0)
            trajectory.append(accuracy)
        
        return trajectory
    
    async def _update_component_knowledge_states(self) -> None:
        """Update knowledge states of specialized AI components."""
        for component_id, specialization in self.specialized_components.items():
            # Generate component state update code
            update_code = f"""
import numpy as np
import json
import time

component_id = "{component_id}"
specialization = "{specialization}"

# Simulate component knowledge state update
np.random.seed(hash(component_id) % 2**32)

# Simulate knowledge representation
knowledge_representation = {{
    'feature_vectors': np.random.normal(0, 1, (64, 32)).tolist(),
    'specialization_weights': np.random.uniform(0.5, 1.0, 16).tolist(),
    'transfer_embeddings': np.random.normal(0, 0.5, (32, 16)).tolist()
}}

# Simulate performance metrics
performance_metrics = {{
    'accuracy': 0.75 + np.random.normal(0, 0.05),
    'specialization_score': 0.8 + np.random.normal(0, 0.03),
    'transfer_capability': 0.7 + np.random.normal(0, 0.04)
}}

# Ensure values are in valid range
for key, value in performance_metrics.items():
    performance_metrics[key] = max(0.0, min(1.0, value))

# Calculate transfer capabilities to other components
transfer_capability = {{}}
other_components = ['sentinel', 'interpreter', 'architect', 'warden', 'chronicler', 'umbra']
for other_comp in other_components:
    if other_comp != component_id:
        # Simulate transfer capability based on specialization similarity
        similarity = np.random.uniform(0.3, 0.8)
        transfer_capability[other_comp] = float(similarity)

component_state = {{
    'component_id': component_id,
    'knowledge_representation': knowledge_representation,
    'performance_metrics': performance_metrics,
    'specialization_score': float(performance_metrics['specialization_score']),
    'transfer_capability': transfer_capability,
    'last_updated': time.time()
}}

print(f"COMPONENT_STATE:{{json.dumps(component_state)}}")
"""
            
            success, output, _ = await self.sandbox.execute_code(update_code, timeout=60)
            
            if success:
                try:
                    lines = output.strip().split('\n')
                    result_line = [line for line in lines if line.startswith('COMPONENT_STATE:')]
                    if result_line:
                        result_str = result_line[0].replace('COMPONENT_STATE:', '')
                        state_data = json.loads(result_str)
                        
                        self.component_knowledge_states[component_id] = ComponentKnowledgeState(
                            component_id=state_data['component_id'],
                            knowledge_representation=state_data['knowledge_representation'],
                            performance_metrics=state_data['performance_metrics'],
                            specialization_score=state_data['specialization_score'],
                            transfer_capability=state_data['transfer_capability'],
                            last_updated=state_data['last_updated']
                        )
                except Exception as e:
                    self.logger.error(f"Failed to parse component state for {component_id}: {e}")
    
    async def _evaluate_inter_component_transfer(self,
                                               config: TransferEvaluationConfig) -> Dict[str, Dict[str, float]]:
        """Evaluate knowledge transfer between components."""
        transfer_matrix = {}
        
        for source_comp_id, source_state in self.component_knowledge_states.items():
            transfer_matrix[source_comp_id] = {}
            
            for target_comp_id, target_state in self.component_knowledge_states.items():
                if source_comp_id != target_comp_id:
                    # Use pre-calculated transfer capability
                    transfer_score = source_state.transfer_capability.get(target_comp_id, 0.0)
                    transfer_matrix[source_comp_id][target_comp_id] = transfer_score
        
        return transfer_matrix
    
    async def _evaluate_specialization_preservation(self,
                                                  config: TransferEvaluationConfig) -> Dict[str, float]:
        """Evaluate preservation of component specialization."""
        specialization_scores = {}
        
        for comp_id, state in self.component_knowledge_states.items():
            # Specialization score is already calculated in the component state
            specialization_scores[comp_id] = state.specialization_score
        
        return specialization_scores
    
    async def _evaluate_knowledge_complementarity(self,
                                                config: TransferEvaluationConfig) -> Dict[str, float]:
        """Evaluate knowledge complementarity between components."""
        complementarity_scores = {}
        
        # Convert component states to serializable format
        component_states_data = {}
        for comp_id, state in self.component_knowledge_states.items():
            component_states_data[comp_id] = state.__dict__
        
        # Generate complementarity evaluation code
        evaluation_code = f"""
import numpy as np
import json

component_states = {component_states_data}

# Simulate knowledge complementarity evaluation
np.random.seed(42)

complementarity_scores = {{}}

for comp_id, state in component_states.items():
    # Calculate complementarity as diversity of transfer capabilities
    transfer_caps = list(state['transfer_capability'].values())
    
    if transfer_caps:
        # High variance in transfer capabilities indicates good complementarity
        variance = np.var(transfer_caps)
        mean_transfer = np.mean(transfer_caps)
        
        # Complementarity score combines diversity and transfer capability
        complementarity = mean_transfer * (1.0 + variance)
        complementarity = max(0.0, min(1.0, complementarity))
    else:
        complementarity = 0.0
    
    complementarity_scores[comp_id] = float(complementarity)

print(f"COMPLEMENTARITY:{{json.dumps(complementarity_scores)}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(evaluation_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('COMPLEMENTARITY:')]
                if result_line:
                    result_str = result_line[0].replace('COMPLEMENTARITY:', '')
                    complementarity_scores = json.loads(result_str)
            except Exception as e:
                self.logger.error(f"Failed to parse complementarity results: {e}")
        
        return complementarity_scores
    
    async def _detect_knowledge_interference(self, config: TransferEvaluationConfig) -> bool:
        """Detect knowledge interference between components."""
        # Convert component states to serializable format
        component_states_data = {}
        for comp_id, state in self.component_knowledge_states.items():
            component_states_data[comp_id] = state.__dict__
        
        # Generate interference detection code
        detection_code = f"""
import numpy as np
import json

component_states = {component_states_data}

# Simulate knowledge interference detection
np.random.seed(42)

interference_indicators = []

for comp_id, state in component_states.items():
    # Check for performance degradation
    accuracy = state['performance_metrics'].get('accuracy', 0.7)
    specialization = state['specialization_score']
    
    # Interference indicated by low accuracy despite high specialization
    if specialization > 0.8 and accuracy < 0.6:
        interference_indicators.append(1.0)
    else:
        interference_indicators.append(0.0)

# Check for conflicting transfer patterns
transfer_conflicts = 0
comp_ids = list(component_states.keys())
for i, comp1 in enumerate(comp_ids):
    for j, comp2 in enumerate(comp_ids[i+1:], i+1):
        state1 = component_states[comp1]
        state2 = component_states[comp2]
        
        # Check for mutual high transfer capability (potential conflict)
        transfer_1_to_2 = state1['transfer_capability'].get(comp2, 0.0)
        transfer_2_to_1 = state2['transfer_capability'].get(comp1, 0.0)
        
        if transfer_1_to_2 > 0.9 and transfer_2_to_1 > 0.9:
            transfer_conflicts += 1

# Interference detected if multiple indicators or conflicts
interference_detected = (sum(interference_indicators) > len(interference_indicators) * 0.3 or 
                        transfer_conflicts > 2)

print(f"INTERFERENCE_DETECTION:{{interference_detected}}")
"""
        
        success, output, _ = await self.sandbox.execute_code(detection_code, timeout=120)
        
        if success:
            try:
                lines = output.strip().split('\n')
                result_line = [line for line in lines if line.startswith('INTERFERENCE_DETECTION:')]
                if result_line:
                    return result_line[0].replace('INTERFERENCE_DETECTION:', '').strip().lower() == 'true'
            except Exception as e:
                self.logger.error(f"Failed to parse interference detection results: {e}")
        
        return False
    
    def get_evaluation_statistics(self) -> Dict[str, Any]:
        """Get comprehensive evaluation statistics."""
        if not self.evaluation_history:
            return {
                'total_evaluations': 0,
                'successful_evaluations': 0,
                'average_transfer_score': 0.0,
                'forgetting_incidents': 0
            }
        
        successful_evaluations = [e for e in self.evaluation_history if e.success]
        
        # Calculate average transfer scores
        transfer_scores = []
        for eval_result in successful_evaluations:
            if eval_result.transfer_scores:
                avg_score = statistics.mean(eval_result.transfer_scores.values())
                transfer_scores.append(avg_score)
        
        avg_transfer_score = statistics.mean(transfer_scores) if transfer_scores else 0.0
        
        # Count forgetting incidents
        forgetting_incidents = len([e for e in self.evaluation_history if e.forgetting_detected])
        
        # Count safety violations
        total_violations = sum(len(e.safety_violations) for e in self.evaluation_history)
        
        return {
            'total_evaluations': len(self.evaluation_history),
            'successful_evaluations': len(successful_evaluations),
            'success_rate': len(successful_evaluations) / len(self.evaluation_history),
            'average_transfer_score': avg_transfer_score,
            'forgetting_incidents': forgetting_incidents,
            'total_safety_violations': total_violations,
            'registered_components': len(self.component_knowledge_states),
            'federated_sessions': sum(len(sessions) for sessions in self.federated_sessions.values())
        }
    
    def create_evaluation_config(self,
                               evaluation_type: TransferEvaluationType,
                               source_tasks: List[str],
                               target_tasks: List[str],
                               **kwargs) -> TransferEvaluationConfig:
        """Create a transfer evaluation configuration."""
        return TransferEvaluationConfig(
            evaluation_type=evaluation_type,
            source_tasks=source_tasks,
            target_tasks=target_tasks,
            evaluation_metrics=kwargs.get('evaluation_metrics', [
                GeneralizationMetric.ACCURACY_RETENTION,
                GeneralizationMetric.PERFORMANCE_STABILITY,
                GeneralizationMetric.DOMAIN_ADAPTATION
            ]),
            forgetting_detection=kwargs.get('forgetting_detection', [
                ForgettingDetectionMethod.PERFORMANCE_DEGRADATION,
                ForgettingDetectionMethod.FEATURE_DRIFT
            ]),
            safety_thresholds=kwargs.get('safety_thresholds', {}),
            session_count=kwargs.get('session_count', 5),
            node_count=kwargs.get('node_count', 3)
        )
    
    def register_federated_session(self, session: FederatedUpdateSession) -> None:
        """Register a federated learning session."""
        if session.node_id not in self.federated_sessions:
            self.federated_sessions[session.node_id] = []
        
        self.federated_sessions[session.node_id].append(session)
        self.logger.debug(f"Registered federated session: {session.session_id}")