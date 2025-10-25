"""
Umbra AI Component - Adaptive governance and system learning.

Managed by Super AI Omega, responsible for adaptive governance,
system learning, policy evolution, and hidden system optimization.
"""

import asyncio
import time
import json
from typing import Dict, List, Any, Optional, Set, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum, IntEnum
import random
import math

from obsidian_os.components.base_component import (
    BaseAIComponent, ComponentType, TaintLevel
)
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class GovernanceLevel(IntEnum):
    """Levels of governance intervention."""
    PASSIVE = 0
    ADVISORY = 1
    ACTIVE = 2
    DIRECTIVE = 3
    EMERGENCY = 4


class LearningType(Enum):
    """Types of system learning."""
    PERFORMANCE_OPTIMIZATION = "performance_optimization"
    BEHAVIOR_ADAPTATION = "behavior_adaptation"
    POLICY_EVOLUTION = "policy_evolution"
    ANOMALY_DETECTION = "anomaly_detection"
    PREDICTIVE_MODELING = "predictive_modeling"


class AdaptationStrategy(Enum):
    """Strategies for system adaptation."""
    GRADUAL = "gradual"
    AGGRESSIVE = "aggressive"
    CONSERVATIVE = "conservative"
    EXPERIMENTAL = "experimental"


@dataclass
class LearningPattern:
    """Pattern learned from system behavior."""
    pattern_id: str
    pattern_type: LearningType
    confidence: float
    evidence_count: int
    last_observed: float
    parameters: Dict[str, Any]
    effectiveness: float = 0.0
    
    def update_confidence(self, new_evidence: bool) -> None:
        """Update pattern confidence based on new evidence."""
        self.evidence_count += 1
        self.last_observed = time.time()
        
        if new_evidence:
            # Increase confidence
            self.confidence = min(1.0, self.confidence + (1.0 - self.confidence) * 0.1)
            self.effectiveness = min(1.0, self.effectiveness + 0.05)
        else:
            # Decrease confidence
            self.confidence = max(0.0, self.confidence - self.confidence * 0.1)
            self.effectiveness = max(0.0, self.effectiveness - 0.05)


@dataclass
class GovernanceRule:
    """Adaptive governance rule."""
    rule_id: str
    name: str
    condition: str
    action: str
    priority: int
    enabled: bool = True
    activation_count: int = 0
    success_rate: float = 1.0
    created_at: float = field(default_factory=time.time)
    last_activated: Optional[float] = None
    
    def evaluate_condition(self, context: Dict[str, Any]) -> bool:
        """Evaluate rule condition against context."""
        try:
            # Simple condition evaluation (in practice, this would be more sophisticated)
            # For now, we'll use basic string matching and threshold checks
            
            if 'threshold' in self.condition:
                # Extract threshold conditions
                parts = self.condition.split()
                if len(parts) >= 3:
                    metric = parts[0]
                    operator = parts[1]
                    threshold = float(parts[2])
                    
                    if metric in context:
                        value = float(context[metric])
                        
                        if operator == '>':
                            return value > threshold
                        elif operator == '<':
                            return value < threshold
                        elif operator == '>=':
                            return value >= threshold
                        elif operator == '<=':
                            return value <= threshold
                        elif operator == '==':
                            return value == threshold
            
            elif 'contains' in self.condition:
                # String containment check
                parts = self.condition.split(' contains ')
                if len(parts) == 2:
                    field = parts[0]
                    value = parts[1].strip('"\'')
                    
                    if field in context:
                        return value in str(context[field])
            
            return False
            
        except Exception:
            return False
    
    def record_activation(self, success: bool) -> None:
        """Record rule activation and success."""
        self.activation_count += 1
        self.last_activated = time.time()
        
        # Update success rate using exponential moving average
        alpha = 0.1
        if success:
            self.success_rate = alpha * 1.0 + (1 - alpha) * self.success_rate
        else:
            self.success_rate = alpha * 0.0 + (1 - alpha) * self.success_rate


@dataclass
class UmbraMetrics:
    """Metrics for adaptive governance and learning."""
    patterns_learned: int = 0
    rules_created: int = 0
    rules_activated: int = 0
    adaptations_applied: int = 0
    learning_accuracy: float = 0.0
    governance_effectiveness: float = 0.0
    
    def update_learning_accuracy(self, accuracy: float) -> None:
        """Update learning accuracy metric."""
        if self.patterns_learned == 0:
            self.learning_accuracy = accuracy
        else:
            alpha = 0.1
            self.learning_accuracy = alpha * accuracy + (1 - alpha) * self.learning_accuracy
    
    def update_governance_effectiveness(self, effectiveness: float) -> None:
        """Update governance effectiveness metric."""
        if self.rules_activated == 0:
            self.governance_effectiveness = effectiveness
        else:
            alpha = 0.1
            self.governance_effectiveness = alpha * effectiveness + (1 - alpha) * self.governance_effectiveness


class UmbraComponent(BaseAIComponent):
    """
    Umbra AI Component for adaptive governance and system learning.
    
    Responsibilities:
    - Learn from system behavior and performance patterns
    - Adapt governance policies based on observations
    - Optimize system operations through hidden adjustments
    - Evolve system behavior to improve efficiency
    - Provide predictive insights for system management
    """
    
    def __init__(self, component_id: Optional[str] = None):
        """Initialize Umbra component."""
        super().__init__(ComponentType.UMBRA, component_id)
        
        # Learning configuration
        self.learning_rate = 0.01
        self.adaptation_threshold = 0.8
        self.pattern_confidence_threshold = 0.7
        self.max_patterns = 1000
        
        # Governance configuration
        self.governance_level = GovernanceLevel.ADVISORY
        self.adaptation_strategy = AdaptationStrategy.GRADUAL
        self.intervention_cooldown = 300.0  # 5 minutes
        
        # Learning system
        self.learned_patterns: Dict[str, LearningPattern] = {}
        self.pattern_history: List[Tuple[float, str, Dict[str, Any]]] = []
        self.learning_models: Dict[LearningType, Dict[str, Any]] = {}
        
        # Governance system
        self.governance_rules: Dict[str, GovernanceRule] = {}
        self.active_adaptations: Dict[str, Dict[str, Any]] = {}
        self.last_intervention: float = 0.0
        
        # Metrics and observations
        self.umbra_metrics = UmbraMetrics()
        self.system_observations: List[Dict[str, Any]] = []
        self.max_observations = 10000
        
        # Background tasks
        self.learning_task: Optional[asyncio.Task] = None
        self.governance_task: Optional[asyncio.Task] = None
        
        # Initialize learning models
        self._initialize_learning_models()
        
        # Initialize default governance rules
        self._initialize_default_rules()
        
        self.logger.info("Umbra component initialized")
    
    async def _initialize(self) -> bool:
        """Initialize Umbra-specific resources."""
        try:
            # Register message handlers
            self.register_message_handler(OpCode.REQUEST, self._handle_governance_request)
            
            # Start background learning and governance
            self.learning_task = asyncio.create_task(self._learning_loop())
            self.governance_task = asyncio.create_task(self._governance_loop())
            
            self.logger.info("Umbra initialization complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Umbra initialization failed: {e}")
            return False
    
    async def _cleanup(self) -> None:
        """Clean up Umbra-specific resources."""
        try:
            # Cancel background tasks
            if self.learning_task:
                self.learning_task.cancel()
            if self.governance_task:
                self.governance_task.cancel()
            
            # Wait for tasks to complete
            if self.learning_task or self.governance_task:
                await asyncio.gather(
                    self.learning_task, self.governance_task, 
                    return_exceptions=True
                )
            
            self.logger.info("Umbra cleanup complete")
            
        except Exception as e:
            self.logger.error(f"Umbra cleanup failed: {e}")
    
    async def _perform_health_check(self) -> float:
        """Perform Umbra-specific health check."""
        try:
            # Check learning effectiveness
            learning_score = self.umbra_metrics.learning_accuracy
            
            # Check governance effectiveness
            governance_score = self.umbra_metrics.governance_effectiveness
            
            # Check pattern quality
            pattern_score = 1.0
            if self.learned_patterns:
                avg_confidence = sum(p.confidence for p in self.learned_patterns.values()) / len(self.learned_patterns)
                pattern_score = avg_confidence
            
            # Calculate overall health
            health_score = (0.4 * learning_score + 0.4 * governance_score + 0.2 * pattern_score)
            
            self.logger.debug(f"Umbra health: learning={learning_score:.3f}, "
                            f"governance={governance_score:.3f}, patterns={pattern_score:.3f}, "
                            f"overall={health_score:.3f}")
            
            return health_score
            
        except Exception as e:
            self.logger.error(f"Umbra health check failed: {e}")
            return 0.0
    
    # Core Learning Functions
    
    async def observe_system_behavior(self, observation: Dict[str, Any]) -> None:
        """
        Observe and learn from system behavior.
        
        Args:
            observation: System behavior observation
        """
        try:
            # Add timestamp to observation
            observation['timestamp'] = time.time()
            observation['observer'] = 'umbra'
            
            # Store observation
            self.system_observations.append(observation)
            
            # Maintain observation history size
            if len(self.system_observations) > self.max_observations:
                self.system_observations = self.system_observations[-self.max_observations:]
            
            # Extract patterns from observation
            await self._extract_patterns(observation)
            
            # Update learning models
            await self._update_learning_models(observation)
            
            # Check for governance triggers
            await self._check_governance_triggers(observation)
            
            self.logger.debug(f"Processed system observation: {observation.get('type', 'unknown')}")
            
        except Exception as e:
            self.logger.error(f"System observation processing failed: {e}")
    
    async def _extract_patterns(self, observation: Dict[str, Any]) -> None:
        """Extract learning patterns from observation."""
        try:
            obs_type = observation.get('type', 'unknown')
            
            # Performance pattern extraction
            if 'performance' in obs_type:
                await self._extract_performance_patterns(observation)
            
            # Behavior pattern extraction
            elif 'behavior' in obs_type:
                await self._extract_behavior_patterns(observation)
            
            # Anomaly pattern extraction
            elif 'anomaly' in obs_type or 'error' in obs_type:
                await self._extract_anomaly_patterns(observation)
            
            # General pattern extraction
            await self._extract_general_patterns(observation)
            
        except Exception as e:
            self.logger.error(f"Pattern extraction failed: {e}")
    
    async def _extract_performance_patterns(self, observation: Dict[str, Any]) -> None:
        """Extract performance-related patterns."""
        try:
            metrics = observation.get('metrics', {})
            
            # CPU utilization patterns
            if 'cpu_usage' in metrics:
                cpu_usage = metrics['cpu_usage']
                
                # High CPU usage pattern
                if cpu_usage > 0.8:
                    pattern_id = f"high_cpu_{observation.get('component_id', 'system')}"
                    await self._update_or_create_pattern(
                        pattern_id=pattern_id,
                        pattern_type=LearningType.PERFORMANCE_OPTIMIZATION,
                        parameters={'cpu_threshold': 0.8, 'component': observation.get('component_id')},
                        evidence=True
                    )
            
            # Memory usage patterns
            if 'memory_usage' in metrics:
                memory_usage = metrics['memory_usage']
                
                # Memory leak detection
                recent_memory = [
                    obs.get('metrics', {}).get('memory_usage', 0)
                    for obs in self.system_observations[-10:]
                    if obs.get('component_id') == observation.get('component_id')
                ]
                
                if len(recent_memory) >= 5:
                    # Check for increasing trend (simple linear regression)
                    n = len(recent_memory)
                    x_vals = list(range(n))
                    x_mean = sum(x_vals) / n
                    y_mean = sum(recent_memory) / n
                    
                    numerator = sum((x_vals[i] - x_mean) * (recent_memory[i] - y_mean) for i in range(n))
                    denominator = sum((x_vals[i] - x_mean) ** 2 for i in range(n))
                    
                    trend = numerator / denominator if denominator != 0 else 0
                    if trend > 0.01:  # Increasing memory usage
                        pattern_id = f"memory_leak_{observation.get('component_id', 'system')}"
                        await self._update_or_create_pattern(
                            pattern_id=pattern_id,
                            pattern_type=LearningType.ANOMALY_DETECTION,
                            parameters={'trend': trend, 'component': observation.get('component_id')},
                            evidence=True
                        )
            
        except Exception as e:
            self.logger.error(f"Performance pattern extraction failed: {e}")
    
    async def _extract_behavior_patterns(self, observation: Dict[str, Any]) -> None:
        """Extract behavior-related patterns."""
        try:
            behavior = observation.get('behavior', {})
            
            # Request pattern analysis
            if 'request_type' in behavior:
                request_type = behavior['request_type']
                
                # Frequent request type pattern
                recent_requests = [
                    obs.get('behavior', {}).get('request_type')
                    for obs in self.system_observations[-50:]
                    if obs.get('behavior', {}).get('request_type') == request_type
                ]
                
                if len(recent_requests) > 10:  # Frequent pattern
                    pattern_id = f"frequent_request_{request_type}"
                    await self._update_or_create_pattern(
                        pattern_id=pattern_id,
                        pattern_type=LearningType.BEHAVIOR_ADAPTATION,
                        parameters={'request_type': request_type, 'frequency': len(recent_requests)},
                        evidence=True
                    )
            
            # Error pattern analysis
            if 'error_type' in behavior:
                error_type = behavior['error_type']
                
                pattern_id = f"error_pattern_{error_type}"
                await self._update_or_create_pattern(
                    pattern_id=pattern_id,
                    pattern_type=LearningType.ANOMALY_DETECTION,
                    parameters={'error_type': error_type, 'component': observation.get('component_id')},
                    evidence=True
                )
            
        except Exception as e:
            self.logger.error(f"Behavior pattern extraction failed: {e}")
    
    async def _extract_anomaly_patterns(self, observation: Dict[str, Any]) -> None:
        """Extract anomaly-related patterns."""
        try:
            anomaly_data = observation.get('anomaly', {})
            
            # Anomaly type patterns
            if 'type' in anomaly_data:
                anomaly_type = anomaly_data['type']
                severity = anomaly_data.get('severity', 'medium')
                
                pattern_id = f"anomaly_{anomaly_type}_{severity}"
                await self._update_or_create_pattern(
                    pattern_id=pattern_id,
                    pattern_type=LearningType.ANOMALY_DETECTION,
                    parameters={
                        'anomaly_type': anomaly_type,
                        'severity': severity,
                        'component': observation.get('component_id')
                    },
                    evidence=True
                )
            
            # Temporal anomaly patterns
            timestamp = observation.get('timestamp', time.time())
            hour_of_day = int((timestamp % 86400) / 3600)
            
            # Check if anomalies occur at specific times
            pattern_id = f"temporal_anomaly_hour_{hour_of_day}"
            await self._update_or_create_pattern(
                pattern_id=pattern_id,
                pattern_type=LearningType.PREDICTIVE_MODELING,
                parameters={'hour': hour_of_day, 'anomaly_type': anomaly_data.get('type', 'unknown')},
                evidence=True
            )
            
        except Exception as e:
            self.logger.error(f"Anomaly pattern extraction failed: {e}")
    
    async def _extract_general_patterns(self, observation: Dict[str, Any]) -> None:
        """Extract general system patterns."""
        try:
            # Component interaction patterns
            component_id = observation.get('component_id')
            target_component = observation.get('target_component')
            
            if component_id and target_component:
                pattern_id = f"interaction_{component_id}_{target_component}"
                await self._update_or_create_pattern(
                    pattern_id=pattern_id,
                    pattern_type=LearningType.BEHAVIOR_ADAPTATION,
                    parameters={
                        'source': component_id,
                        'target': target_component,
                        'interaction_type': observation.get('type', 'unknown')
                    },
                    evidence=True
                )
            
            # System load patterns
            system_load = observation.get('system_load', 0.0)
            if system_load > 0:
                # Categorize load levels
                if system_load > 0.8:
                    load_category = 'high'
                elif system_load > 0.5:
                    load_category = 'medium'
                else:
                    load_category = 'low'
                
                pattern_id = f"system_load_{load_category}"
                await self._update_or_create_pattern(
                    pattern_id=pattern_id,
                    pattern_type=LearningType.PERFORMANCE_OPTIMIZATION,
                    parameters={'load_category': load_category, 'load_value': system_load},
                    evidence=True
                )
            
        except Exception as e:
            self.logger.error(f"General pattern extraction failed: {e}")
    
    async def _update_or_create_pattern(self, 
                                      pattern_id: str, 
                                      pattern_type: LearningType, 
                                      parameters: Dict[str, Any], 
                                      evidence: bool) -> None:
        """Update existing pattern or create new one."""
        try:
            if pattern_id in self.learned_patterns:
                # Update existing pattern
                pattern = self.learned_patterns[pattern_id]
                pattern.update_confidence(evidence)
                pattern.parameters.update(parameters)
            else:
                # Create new pattern
                if len(self.learned_patterns) >= self.max_patterns:
                    # Remove least confident pattern
                    least_confident = min(self.learned_patterns.values(), key=lambda p: p.confidence)
                    del self.learned_patterns[least_confident.pattern_id]
                
                pattern = LearningPattern(
                    pattern_id=pattern_id,
                    pattern_type=pattern_type,
                    confidence=0.5 if evidence else 0.1,
                    evidence_count=1,
                    last_observed=time.time(),
                    parameters=parameters
                )
                
                self.learned_patterns[pattern_id] = pattern
                self.umbra_metrics.patterns_learned += 1
            
            # Store in pattern history
            self.pattern_history.append((time.time(), pattern_id, parameters))
            
            # Limit pattern history size
            if len(self.pattern_history) > 1000:
                self.pattern_history = self.pattern_history[-1000:]
            
        except Exception as e:
            self.logger.error(f"Pattern update/creation failed: {e}")
    
    # Adaptive Governance Functions
    
    async def apply_governance(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply adaptive governance based on learned patterns and rules.
        
        Args:
            context: Current system context
            
        Returns:
            Governance decisions and actions
        """
        try:
            # Check intervention cooldown
            if time.time() - self.last_intervention < self.intervention_cooldown:
                return {'status': 'cooldown', 'actions': []}
            
            actions = []
            
            # Evaluate governance rules
            for rule in self.governance_rules.values():
                if rule.enabled and rule.evaluate_condition(context):
                    # Execute rule action
                    action_result = await self._execute_governance_action(rule, context)
                    
                    if action_result.get('success', False):
                        actions.append({
                            'rule_id': rule.rule_id,
                            'action': rule.action,
                            'result': action_result
                        })
                        
                        rule.record_activation(True)
                        self.umbra_metrics.rules_activated += 1
                        self.last_intervention = time.time()
                    else:
                        rule.record_activation(False)
            
            # Apply pattern-based adaptations
            pattern_actions = await self._apply_pattern_adaptations(context)
            actions.extend(pattern_actions)
            
            # Update governance effectiveness
            if actions:
                effectiveness = sum(1 for action in actions if action.get('result', {}).get('success', False)) / len(actions)
                self.umbra_metrics.update_governance_effectiveness(effectiveness)
            
            return {
                'status': 'applied',
                'actions': actions,
                'governance_level': self.governance_level.name,
                'adaptation_strategy': self.adaptation_strategy.value
            }
            
        except Exception as e:
            self.logger.error(f"Governance application failed: {e}")
            return {'status': 'error', 'error': str(e), 'actions': []}
    
    async def _execute_governance_action(self, 
                                       rule: GovernanceRule, 
                                       context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a governance rule action."""
        try:
            action = rule.action
            
            if action == 'optimize_performance':
                # Performance optimization action
                return await self._optimize_performance_action(context)
            
            elif action == 'adjust_resources':
                # Resource adjustment action
                return await self._adjust_resources_action(context)
            
            elif action == 'modify_behavior':
                # Behavior modification action
                return await self._modify_behavior_action(context)
            
            elif action == 'alert_administrators':
                # Alert action
                return await self._alert_administrators_action(context)
            
            elif action == 'emergency_shutdown':
                # Emergency action
                return await self._emergency_shutdown_action(context)
            
            else:
                return {'success': False, 'reason': f'Unknown action: {action}'}
                
        except Exception as e:
            self.logger.error(f"Governance action execution failed: {e}")
            return {'success': False, 'reason': str(e)}
    
    async def _optimize_performance_action(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute performance optimization action."""
        # Simulate performance optimization
        optimization_type = 'cpu' if context.get('cpu_usage', 0) > 0.8 else 'memory'
        
        return {
            'success': True,
            'optimization_type': optimization_type,
            'estimated_improvement': '15%'
        }
    
    async def _adjust_resources_action(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute resource adjustment action."""
        # Simulate resource adjustment
        adjustment = 'increase' if context.get('system_load', 0) > 0.7 else 'decrease'
        
        return {
            'success': True,
            'adjustment_type': adjustment,
            'resource_type': 'compute',
            'adjustment_amount': '20%'
        }
    
    async def _modify_behavior_action(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute behavior modification action."""
        # Simulate behavior modification
        return {
            'success': True,
            'modification_type': 'adaptive_throttling',
            'target_component': context.get('component_id', 'system')
        }
    
    async def _alert_administrators_action(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute administrator alert action."""
        # Simulate alert sending
        return {
            'success': True,
            'alert_type': 'governance_intervention',
            'recipients': ['admin'],
            'context': context
        }
    
    async def _emergency_shutdown_action(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute emergency shutdown action."""
        # Simulate emergency action
        return {
            'success': True,
            'action_type': 'emergency_isolation',
            'target': context.get('component_id', 'unknown')
        }
    
    async def _apply_pattern_adaptations(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply adaptations based on learned patterns."""
        try:
            adaptations = []
            
            # Find relevant patterns
            relevant_patterns = [
                pattern for pattern in self.learned_patterns.values()
                if pattern.confidence >= self.pattern_confidence_threshold
            ]
            
            for pattern in relevant_patterns:
                # Check if pattern suggests an adaptation
                adaptation = await self._suggest_adaptation(pattern, context)
                
                if adaptation and adaptation.get('recommended', False):
                    # Apply adaptation based on strategy
                    if self.adaptation_strategy == AdaptationStrategy.GRADUAL:
                        adaptation['intensity'] = 0.3
                    elif self.adaptation_strategy == AdaptationStrategy.AGGRESSIVE:
                        adaptation['intensity'] = 0.8
                    elif self.adaptation_strategy == AdaptationStrategy.CONSERVATIVE:
                        adaptation['intensity'] = 0.1
                    else:  # EXPERIMENTAL
                        adaptation['intensity'] = random.uniform(0.2, 0.9)
                    
                    # Execute adaptation
                    result = await self._execute_adaptation(adaptation, context)
                    
                    if result.get('success', False):
                        adaptations.append({
                            'pattern_id': pattern.pattern_id,
                            'adaptation': adaptation,
                            'result': result
                        })
                        
                        self.umbra_metrics.adaptations_applied += 1
            
            return adaptations
            
        except Exception as e:
            self.logger.error(f"Pattern adaptation application failed: {e}")
            return []
    
    async def _suggest_adaptation(self, 
                                pattern: LearningPattern, 
                                context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Suggest adaptation based on learned pattern."""
        try:
            if pattern.pattern_type == LearningType.PERFORMANCE_OPTIMIZATION:
                # Performance-based adaptations
                if 'cpu_threshold' in pattern.parameters:
                    current_cpu = context.get('cpu_usage', 0.0)
                    threshold = pattern.parameters['cpu_threshold']
                    
                    if current_cpu > threshold:
                        return {
                            'type': 'cpu_optimization',
                            'recommended': True,
                            'target_reduction': min(0.3, (current_cpu - threshold) * 2)
                        }
            
            elif pattern.pattern_type == LearningType.BEHAVIOR_ADAPTATION:
                # Behavior-based adaptations
                if 'request_type' in pattern.parameters:
                    request_type = pattern.parameters['request_type']
                    frequency = pattern.parameters.get('frequency', 0)
                    
                    if frequency > 20:  # High frequency
                        return {
                            'type': 'request_optimization',
                            'recommended': True,
                            'request_type': request_type,
                            'optimization': 'caching'
                        }
            
            elif pattern.pattern_type == LearningType.ANOMALY_DETECTION:
                # Anomaly-based adaptations
                if 'error_type' in pattern.parameters:
                    return {
                        'type': 'error_mitigation',
                        'recommended': True,
                        'error_type': pattern.parameters['error_type'],
                        'mitigation': 'enhanced_monitoring'
                    }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Adaptation suggestion failed: {e}")
            return None
    
    async def _execute_adaptation(self, 
                                adaptation: Dict[str, Any], 
                                context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a suggested adaptation."""
        try:
            adaptation_type = adaptation.get('type', 'unknown')
            intensity = adaptation.get('intensity', 0.5)
            
            # Store active adaptation
            adaptation_id = f"{adaptation_type}_{int(time.time())}"
            self.active_adaptations[adaptation_id] = {
                'adaptation': adaptation,
                'context': context,
                'started_at': time.time(),
                'intensity': intensity
            }
            
            # Simulate adaptation execution
            if adaptation_type == 'cpu_optimization':
                return {
                    'success': True,
                    'adaptation_id': adaptation_id,
                    'estimated_improvement': f"{adaptation.get('target_reduction', 0.1) * 100:.1f}%"
                }
            
            elif adaptation_type == 'request_optimization':
                return {
                    'success': True,
                    'adaptation_id': adaptation_id,
                    'optimization_applied': adaptation.get('optimization', 'unknown')
                }
            
            elif adaptation_type == 'error_mitigation':
                return {
                    'success': True,
                    'adaptation_id': adaptation_id,
                    'mitigation_applied': adaptation.get('mitigation', 'unknown')
                }
            
            else:
                return {'success': False, 'reason': f'Unknown adaptation type: {adaptation_type}'}
                
        except Exception as e:
            self.logger.error(f"Adaptation execution failed: {e}")
            return {'success': False, 'reason': str(e)}
    
    # Learning Model Management
    
    def _initialize_learning_models(self) -> None:
        """Initialize learning models for different types."""
        self.learning_models = {
            LearningType.PERFORMANCE_OPTIMIZATION: {
                'model_type': 'regression',
                'parameters': {'learning_rate': 0.01, 'regularization': 0.001},
                'accuracy': 0.0,
                'training_samples': 0
            },
            LearningType.BEHAVIOR_ADAPTATION: {
                'model_type': 'classification',
                'parameters': {'learning_rate': 0.005, 'hidden_layers': 2},
                'accuracy': 0.0,
                'training_samples': 0
            },
            LearningType.ANOMALY_DETECTION: {
                'model_type': 'anomaly_detection',
                'parameters': {'threshold': 0.8, 'window_size': 100},
                'accuracy': 0.0,
                'training_samples': 0
            },
            LearningType.PREDICTIVE_MODELING: {
                'model_type': 'time_series',
                'parameters': {'window_size': 50, 'forecast_horizon': 10},
                'accuracy': 0.0,
                'training_samples': 0
            }
        }
    
    async def _update_learning_models(self, observation: Dict[str, Any]) -> None:
        """Update learning models with new observation."""
        try:
            # Update all relevant models
            for learning_type, model in self.learning_models.items():
                if self._is_relevant_observation(observation, learning_type):
                    # Simulate model update
                    model['training_samples'] += 1
                    
                    # Simulate accuracy improvement with more data
                    samples = model['training_samples']
                    model['accuracy'] = min(0.95, 0.5 + 0.45 * (1 - math.exp(-samples / 100)))
                    
                    # Update overall learning accuracy
                    avg_accuracy = sum(m['accuracy'] for m in self.learning_models.values()) / len(self.learning_models)
                    self.umbra_metrics.update_learning_accuracy(avg_accuracy)
            
        except Exception as e:
            self.logger.error(f"Learning model update failed: {e}")
    
    def _is_relevant_observation(self, observation: Dict[str, Any], learning_type: LearningType) -> bool:
        """Check if observation is relevant for a learning type."""
        obs_type = observation.get('type', '').lower()
        
        if learning_type == LearningType.PERFORMANCE_OPTIMIZATION:
            return 'performance' in obs_type or 'metrics' in observation
        elif learning_type == LearningType.BEHAVIOR_ADAPTATION:
            return 'behavior' in obs_type or 'request' in obs_type
        elif learning_type == LearningType.ANOMALY_DETECTION:
            return 'anomaly' in obs_type or 'error' in obs_type
        elif learning_type == LearningType.PREDICTIVE_MODELING:
            return True  # All observations can contribute to predictive modeling
        
        return False
    
    # Governance Rule Management
    
    def _initialize_default_rules(self) -> None:
        """Initialize default governance rules."""
        try:
            # High CPU usage rule
            cpu_rule = GovernanceRule(
                rule_id="high_cpu_usage",
                name="High CPU Usage Response",
                condition="cpu_usage > 0.85",
                action="optimize_performance",
                priority=1
            )
            self.governance_rules[cpu_rule.rule_id] = cpu_rule
            
            # High error rate rule
            error_rule = GovernanceRule(
                rule_id="high_error_rate",
                name="High Error Rate Response",
                condition="error_rate > 0.1",
                action="modify_behavior",
                priority=2
            )
            self.governance_rules[error_rule.rule_id] = error_rule
            
            # System overload rule
            overload_rule = GovernanceRule(
                rule_id="system_overload",
                name="System Overload Response",
                condition="system_load > 0.9",
                action="adjust_resources",
                priority=1
            )
            self.governance_rules[overload_rule.rule_id] = overload_rule
            
            self.umbra_metrics.rules_created = len(self.governance_rules)
            
        except Exception as e:
            self.logger.error(f"Default rule initialization failed: {e}")
    
    def add_governance_rule(self, rule: GovernanceRule) -> bool:
        """Add a new governance rule."""
        try:
            self.governance_rules[rule.rule_id] = rule
            self.umbra_metrics.rules_created += 1
            
            self.logger.info(f"Added governance rule: {rule.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add governance rule: {e}")
            return False
    
    # Background Processing
    
    async def _learning_loop(self) -> None:
        """Background learning loop."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(60)  # Run every minute
                
                if self._shutdown_event.is_set():
                    break
                
                # Analyze recent observations for new patterns
                await self._analyze_observation_trends()
                
                # Update pattern effectiveness
                await self._update_pattern_effectiveness()
                
                # Prune ineffective patterns
                await self._prune_patterns()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Learning loop error: {e}")
    
    async def _governance_loop(self) -> None:
        """Background governance loop."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(30)  # Run every 30 seconds
                
                if self._shutdown_event.is_set():
                    break
                
                # Check for governance opportunities
                await self._check_governance_opportunities()
                
                # Update rule effectiveness
                await self._update_rule_effectiveness()
                
                # Clean up completed adaptations
                await self._cleanup_adaptations()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Governance loop error: {e}")
    
    async def _analyze_observation_trends(self) -> None:
        """Analyze trends in recent observations."""
        try:
            if len(self.system_observations) < 10:
                return
            
            recent_obs = self.system_observations[-100:]  # Last 100 observations
            
            # Analyze performance trends
            performance_obs = [obs for obs in recent_obs if 'performance' in obs.get('type', '')]
            if len(performance_obs) >= 5:
                # Look for degradation trends
                cpu_values = [obs.get('metrics', {}).get('cpu_usage', 0) for obs in performance_obs]
                if len(cpu_values) >= 5:
                    # Simple linear regression for trend
                    n = len(cpu_values)
                    x_vals = list(range(n))
                    x_mean = sum(x_vals) / n
                    y_mean = sum(cpu_values) / n
                    
                    numerator = sum((x_vals[i] - x_mean) * (cpu_values[i] - y_mean) for i in range(n))
                    denominator = sum((x_vals[i] - x_mean) ** 2 for i in range(n))
                    
                    trend = numerator / denominator if denominator != 0 else 0
                    if trend > 0.01:  # Increasing CPU trend
                        await self._update_or_create_pattern(
                            pattern_id="cpu_degradation_trend",
                            pattern_type=LearningType.PREDICTIVE_MODELING,
                            parameters={'trend': trend, 'severity': 'moderate'},
                            evidence=True
                        )
            
        except Exception as e:
            self.logger.error(f"Observation trend analysis failed: {e}")
    
    async def _update_pattern_effectiveness(self) -> None:
        """Update effectiveness of learned patterns."""
        try:
            for pattern in self.learned_patterns.values():
                # Decay effectiveness over time if not recently observed
                time_since_observed = time.time() - pattern.last_observed
                if time_since_observed > 3600:  # 1 hour
                    decay_factor = math.exp(-time_since_observed / 7200)  # 2 hour half-life
                    pattern.effectiveness *= decay_factor
                
        except Exception as e:
            self.logger.error(f"Pattern effectiveness update failed: {e}")
    
    async def _prune_patterns(self) -> None:
        """Remove ineffective or outdated patterns."""
        try:
            patterns_to_remove = []
            
            for pattern_id, pattern in self.learned_patterns.items():
                # Remove patterns with very low confidence or effectiveness
                if (pattern.confidence < 0.1 or 
                    pattern.effectiveness < 0.1 or
                    time.time() - pattern.last_observed > 86400):  # 24 hours
                    patterns_to_remove.append(pattern_id)
            
            for pattern_id in patterns_to_remove:
                del self.learned_patterns[pattern_id]
            
            if patterns_to_remove:
                self.logger.info(f"Pruned {len(patterns_to_remove)} ineffective patterns")
                
        except Exception as e:
            self.logger.error(f"Pattern pruning failed: {e}")
    
    async def _check_governance_opportunities(self) -> None:
        """Check for governance intervention opportunities."""
        try:
            # Create synthetic context from recent observations
            if not self.system_observations:
                return
            
            recent_obs = self.system_observations[-10:]
            
            # Aggregate metrics
            cpu_values = [obs.get('metrics', {}).get('cpu_usage', 0) for obs in recent_obs]
            memory_values = [obs.get('metrics', {}).get('memory_usage', 0) for obs in recent_obs]
            load_values = [obs.get('system_load', 0) for obs in recent_obs]
            
            context = {
                'cpu_usage': sum(cpu_values) / len(cpu_values) if cpu_values else 0,
                'memory_usage': sum(memory_values) / len(memory_values) if memory_values else 0,
                'error_rate': len([obs for obs in recent_obs if 'error' in obs.get('type', '')]) / len(recent_obs),
                'system_load': sum(load_values) / len(load_values) if load_values else 0
            }
            
            # Apply governance if needed
            if self.governance_level >= GovernanceLevel.ACTIVE:
                governance_result = await self.apply_governance(context)
                
                if governance_result.get('actions'):
                    self.logger.info(f"Applied {len(governance_result['actions'])} governance actions")
            
        except Exception as e:
            self.logger.error(f"Governance opportunity check failed: {e}")
    
    async def _update_rule_effectiveness(self) -> None:
        """Update effectiveness of governance rules."""
        try:
            current_time = time.time()
            
            for rule in self.governance_rules.values():
                # Decay success rate for inactive rules
                if rule.last_activated and current_time - rule.last_activated > 3600:  # 1 hour
                    decay_factor = 0.99
                    rule.success_rate *= decay_factor
                
        except Exception as e:
            self.logger.error(f"Rule effectiveness update failed: {e}")
    
    async def _cleanup_adaptations(self) -> None:
        """Clean up completed adaptations."""
        try:
            current_time = time.time()
            completed_adaptations = []
            
            for adaptation_id, adaptation_info in self.active_adaptations.items():
                # Remove adaptations older than 1 hour
                if current_time - adaptation_info['started_at'] > 3600:
                    completed_adaptations.append(adaptation_id)
            
            for adaptation_id in completed_adaptations:
                del self.active_adaptations[adaptation_id]
                
        except Exception as e:
            self.logger.error(f"Adaptation cleanup failed: {e}")
    
    async def _check_governance_triggers(self, observation: Dict[str, Any]) -> None:
        """Check if observation triggers governance actions."""
        try:
            # Emergency triggers
            if observation.get('type') == 'critical_error':
                if self.governance_level >= GovernanceLevel.EMERGENCY:
                    await self._execute_governance_action(
                        GovernanceRule(
                            rule_id="emergency_response",
                            name="Emergency Response",
                            condition="type == critical_error",
                            action="emergency_shutdown",
                            priority=0
                        ),
                        observation
                    )
            
            # Performance triggers
            metrics = observation.get('metrics', {})
            if metrics.get('cpu_usage', 0) > 0.95:
                if self.governance_level >= GovernanceLevel.DIRECTIVE:
                    await self._execute_governance_action(
                        GovernanceRule(
                            rule_id="critical_cpu",
                            name="Critical CPU Usage",
                            condition="cpu_usage > 0.95",
                            action="optimize_performance",
                            priority=1
                        ),
                        observation
                    )
            
        except Exception as e:
            self.logger.error(f"Governance trigger check failed: {e}")
    
    # Message Handlers
    
    def _handle_governance_request(self, 
                                 frame: BinaryFrame, 
                                 params: Optional[Dict[str, Any]]) -> Optional[BinaryFrame]:
        """Handle governance requests from Super AI Omega."""
        try:
            if not params:
                return None
            
            operation = params.get('operation', '')
            
            if operation == 'observe_behavior':
                # System behavior observation
                observation = params.get('observation', {})
                asyncio.create_task(self.observe_system_behavior(observation))
            
            elif operation == 'apply_governance':
                # Governance application request
                context = params.get('context', {})
                asyncio.create_task(self.apply_governance(context))
            
            elif operation == 'update_governance_level':
                # Governance level update
                level_str = params.get('level', 'advisory')
                try:
                    self.governance_level = GovernanceLevel[level_str.upper()]
                except KeyError:
                    self.logger.error(f"Invalid governance level: {level_str}")
            
            # Send acknowledgment
            return BinaryFrame(
                source_id=self.source_id,
                task_id=frame.task_id,
                opcode=OpCode.RESPONSE,
                confidence=255
            )
            
        except Exception as e:
            self.logger.error(f"Governance request handling failed: {e}")
            return None
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process component-specific request (implements abstract method)."""
        try:
            operation = request.get('operation', 'observe_behavior')
            
            if operation == 'observe_behavior':
                observation = request.get('observation', {})
                await self.observe_system_behavior(observation)
                return {'status': 'observed'}
            
            elif operation == 'apply_governance':
                context = request.get('context', {})
                result = await self.apply_governance(context)
                return result
            
            elif operation == 'get_patterns':
                patterns = []
                for pattern in self.learned_patterns.values():
                    patterns.append({
                        'pattern_id': pattern.pattern_id,
                        'type': pattern.pattern_type.value,
                        'confidence': pattern.confidence,
                        'effectiveness': pattern.effectiveness,
                        'evidence_count': pattern.evidence_count,
                        'parameters': pattern.parameters
                    })
                return {'patterns': patterns}
            
            elif operation == 'get_metrics':
                return {
                    'patterns_learned': self.umbra_metrics.patterns_learned,
                    'rules_created': self.umbra_metrics.rules_created,
                    'rules_activated': self.umbra_metrics.rules_activated,
                    'adaptations_applied': self.umbra_metrics.adaptations_applied,
                    'learning_accuracy': self.umbra_metrics.learning_accuracy,
                    'governance_effectiveness': self.umbra_metrics.governance_effectiveness
                }
            
            elif operation == 'get_status':
                return {
                    'governance_level': self.governance_level.name,
                    'adaptation_strategy': self.adaptation_strategy.value,
                    'active_patterns': len(self.learned_patterns),
                    'active_rules': len([r for r in self.governance_rules.values() if r.enabled]),
                    'active_adaptations': len(self.active_adaptations),
                    'observations_processed': len(self.system_observations)
                }
            
            else:
                return {'error': f'Unknown operation: {operation}'}
                
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return {'error': str(e)}
    
    def get_umbra_status(self) -> Dict[str, Any]:
        """Get current Umbra status."""
        return {
            'governance_level': self.governance_level.name,
            'adaptation_strategy': self.adaptation_strategy.value,
            'learned_patterns': len(self.learned_patterns),
            'governance_rules': len(self.governance_rules),
            'active_adaptations': len(self.active_adaptations),
            'system_observations': len(self.system_observations),
            'learning_models': len(self.learning_models),
            'metrics': {
                'patterns_learned': self.umbra_metrics.patterns_learned,
                'rules_activated': self.umbra_metrics.rules_activated,
                'adaptations_applied': self.umbra_metrics.adaptations_applied,
                'learning_accuracy': self.umbra_metrics.learning_accuracy,
                'governance_effectiveness': self.umbra_metrics.governance_effectiveness
            },
            'pattern_types': {
                learning_type.value: len([p for p in self.learned_patterns.values() 
                                        if p.pattern_type == learning_type])
                for learning_type in LearningType
            }
        }