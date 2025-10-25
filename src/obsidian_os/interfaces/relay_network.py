"""
Six-node relay network with predictive capabilities for ObsidianOS.

The relay network consists of stateless nodes with session-scoped learning
that use specialized micro-models for different prediction types and route
requests using entropy-based patterns to prevent predictability.
"""

import asyncio
import hashlib
import random
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set
import numpy as np

from obsidian_os.components.base_component import BaseAIComponent, ComponentType
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class PredictionType(Enum):
    """Types of predictions handled by relay nodes."""
    INTENT_PREDICTION = "intent_prediction"
    RESOURCE_PREDICTION = "resource_prediction"
    RESPONSE_PREDICTION = "response_prediction"
    ROUTING_PREDICTION = "routing_prediction"
    CONTEXT_PREDICTION = "context_prediction"
    PERFORMANCE_PREDICTION = "performance_prediction"


class NodeSpecialization(Enum):
    """Specialized roles for relay nodes."""
    INTENT_ANALYZER = "intent_analyzer"
    RESOURCE_OPTIMIZER = "resource_optimizer"
    RESPONSE_SYNTHESIZER = "response_synthesizer"
    ROUTING_COORDINATOR = "routing_coordinator"
    CONTEXT_MANAGER = "context_manager"
    PERFORMANCE_MONITOR = "performance_monitor"


@dataclass
class MicroModel:
    """Lightweight prediction model (<10M parameters)."""
    model_id: str
    specialization: PredictionType
    parameter_count: int
    weights: np.ndarray
    bias: np.ndarray
    activation_function: str = "relu"
    confidence_threshold: float = 0.7
    last_updated: float = field(default_factory=time.time)
    
    def predict(self, input_vector: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Make prediction using micro-model.
        
        Args:
            input_vector: Input feature vector
            
        Returns:
            Tuple of (prediction_vector, confidence_score)
        """
        # Simple feedforward prediction
        output = np.dot(input_vector, self.weights) + self.bias
        
        # Apply activation function
        if self.activation_function == "relu":
            output = np.maximum(0, output)
        elif self.activation_function == "sigmoid":
            output = 1 / (1 + np.exp(-np.clip(output, -500, 500)))
        elif self.activation_function == "tanh":
            output = np.tanh(output)
        
        # Calculate confidence based on output magnitude
        confidence = min(1.0, np.linalg.norm(output) / len(output))
        
        return output, confidence
    
    def update_weights(self, gradient: np.ndarray, learning_rate: float = 0.001) -> None:
        """Update model weights with gradient descent."""
        self.weights -= learning_rate * gradient
        self.last_updated = time.time()


@dataclass
class PredictionResult:
    """Result of a prediction operation."""
    prediction_type: PredictionType
    output_vector: np.ndarray
    confidence: float
    processing_time: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_binary_frame_params(self) -> Dict[str, Any]:
        """Convert prediction result to binary frame parameters."""
        return {
            'prediction_type': self.prediction_type.value,
            'output_data': self.output_vector.tobytes(),
            'confidence': self.confidence,
            'processing_time': self.processing_time,
            'metadata': self.metadata
        }


@dataclass
class SessionLearning:
    """Session-scoped learning data for relay nodes."""
    session_id: str
    learned_patterns: Dict[str, np.ndarray] = field(default_factory=dict)
    prediction_history: List[PredictionResult] = field(default_factory=list)
    adaptation_weights: np.ndarray = field(default_factory=lambda: np.ones(64))
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)
    
    def add_prediction(self, result: PredictionResult) -> None:
        """Add prediction result to session history."""
        self.prediction_history.append(result)
        self.last_updated = time.time()
        
        # Keep only last 50 predictions to manage memory
        if len(self.prediction_history) > 50:
            self.prediction_history = self.prediction_history[-50:]
    
    def update_pattern(self, pattern_key: str, pattern_vector: np.ndarray) -> None:
        """Update learned pattern for this session."""
        self.learned_patterns[pattern_key] = pattern_vector
        self.last_updated = time.time()
    
    def is_expired(self, timeout_seconds: int = 3600) -> bool:
        """Check if session learning data has expired."""
        return time.time() - self.last_updated > timeout_seconds


class RelayNode(BaseAIComponent):
    """
    Individual relay node with specialized prediction capabilities.
    
    Each node is stateless between sessions but maintains session-scoped
    learning during active sessions. Uses micro-models for efficient
    prediction and entropy-based routing.
    """
    
    def __init__(self, 
                 specialization: NodeSpecialization,
                 node_id: Optional[str] = None,
                 max_parameters: int = 10_000_000):
        """
        Initialize relay node.
        
        Args:
            specialization: Node's specialized role
            node_id: Unique node identifier
            max_parameters: Maximum parameters for micro-models
        """
        super().__init__(ComponentType.RELAY, node_id)
        
        self.specialization = specialization
        self.max_parameters = max_parameters
        
        # Micro-models for different prediction types
        self._micro_models: Dict[PredictionType, MicroModel] = {}
        
        # Session-scoped learning
        self._session_learning: Dict[str, SessionLearning] = {}
        self._session_timeout = 3600  # 1 hour
        
        # Entropy-based routing
        self._routing_entropy_pool = np.random.RandomState(int(time.time()))
        self._routing_history: List[str] = []
        self._max_routing_history = 1000
        
        # Performance tracking
        self._prediction_cache: Dict[str, PredictionResult] = {}
        self._cache_hit_rate = 0.0
        
        # Model consistency tracking
        self._model_consistency_scores: Dict[PredictionType, float] = {}
        
        self.logger.info(f"Initialized relay node with specialization: {specialization.value}")
    
    async def _initialize(self) -> bool:
        """Initialize relay node resources."""
        try:
            # Initialize micro-models for this node's specialization
            await self._initialize_micro_models()
            
            # Start session cleanup task
            asyncio.create_task(self._session_cleanup_loop())
            
            # Start entropy pool refresh task
            asyncio.create_task(self._entropy_refresh_loop())
            
            self.logger.info(f"Relay node {self.specialization.value} initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"Relay node initialization failed: {e}")
            return False
    
    async def _cleanup(self) -> None:
        """Clean up relay node resources."""
        # Clear session learning data
        self._session_learning.clear()
        
        # Clear prediction cache
        self._prediction_cache.clear()
        
        self.logger.info(f"Relay node {self.specialization.value} cleanup complete")
    
    async def _perform_health_check(self) -> float:
        """Perform relay node health check."""
        health_score = 1.0
        
        # Check micro-model health
        if not self._micro_models:
            health_score -= 0.5
        
        # Check session learning capacity
        active_sessions = len(self._session_learning)
        if active_sessions > 100:  # Arbitrary limit
            health_score -= 0.2
        
        # Check cache performance
        if self._cache_hit_rate < 0.1:  # Very low hit rate
            health_score -= 0.1
        
        # Test prediction capability
        try:
            test_vector = np.random.rand(64)
            await self._make_prediction(test_vector, "test_session")
        except Exception:
            health_score -= 0.3
        
        return max(0.0, health_score)
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process prediction request."""
        try:
            input_data = request.get('embedding_data')
            session_id = request.get('session_id', 'default')
            prediction_type = request.get('prediction_type')
            
            if not input_data:
                return {'error': 'No input data provided'}
            
            # Convert input data to numpy array
            input_vector = np.frombuffer(input_data, dtype=np.float32)
            
            # Make prediction
            result = await self._make_prediction(input_vector, session_id, prediction_type)
            
            # Update session learning
            await self._update_session_learning(session_id, result)
            
            return {
                'prediction_result': result.to_binary_frame_params(),
                'node_specialization': self.specialization.value,
                'confidence': result.confidence
            }
            
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return {'error': f'Processing failed: {str(e)}'}
    
    async def _make_prediction(self, 
                             input_vector: np.ndarray, 
                             session_id: str,
                             prediction_type: Optional[str] = None) -> PredictionResult:
        """
        Make prediction using appropriate micro-model.
        
        Args:
            input_vector: Input feature vector
            session_id: Session identifier for learning context
            prediction_type: Specific prediction type requested
            
        Returns:
            PredictionResult containing prediction and metadata
        """
        start_time = time.time()
        
        # Determine prediction type based on specialization if not specified
        if not prediction_type:
            prediction_type = self._get_default_prediction_type()
        else:
            prediction_type = PredictionType(prediction_type)
        
        # Generate cache key with entropy consideration
        cache_key = self._generate_cache_key(input_vector, session_id, prediction_type)
        
        # Determine if we should use cache or apply entropy routing
        use_cache = True
        apply_entropy = True
        
        # Determine entropy application strategy
        if session_id not in self._session_learning:
            # New session - start with consistency, but allow some entropy after first prediction
            apply_entropy = False
        else:
            session_data = self._session_learning[session_id]
            prediction_count = len(session_data.prediction_history)
            
            if prediction_count <= 1:
                # First few predictions should be consistent
                apply_entropy = False
            elif prediction_count <= 3:
                # Gradually introduce entropy
                apply_entropy = np.random.random() < 0.3  # 30% chance
            else:
                # Established session - use entropy more frequently
                apply_entropy = np.random.random() < 0.7  # 70% chance
                
                # Also occasionally bypass cache for entropy variation
                recent_predictions = session_data.prediction_history[-3:]
                for pred in recent_predictions:
                    if pred.prediction_type == prediction_type:
                        entropy_factor = np.random.random()
                        if entropy_factor < 0.3:  # 30% chance to bypass cache
                            use_cache = False
                            break
        
        # Check cache if using cache
        if use_cache and cache_key in self._prediction_cache:
            cached_result = self._prediction_cache[cache_key]
            self._update_cache_hit_rate(True)
            
            # Return cached result as-is for consistency
            # Entropy routing will be handled separately for established sessions
            return cached_result
        
        self._update_cache_hit_rate(False)
        
        # Get appropriate micro-model
        model = self._micro_models.get(prediction_type)
        if not model:
            # Use default model or create one
            model = await self._get_or_create_model(prediction_type)
        
        # Apply session-specific adaptations
        adapted_input = await self._apply_session_adaptations(input_vector, session_id)
        
        # Make prediction with micro-model consistency improvements
        output_vector, confidence = await self._make_consistent_prediction(model, adapted_input)
        
        # Store base result for caching (before entropy routing)
        base_result = PredictionResult(
            prediction_type=prediction_type,
            output_vector=output_vector.copy(),  # Store base prediction without entropy
            confidence=confidence,
            processing_time=time.time() - start_time,
            metadata={
                'node_specialization': self.specialization.value,
                'model_parameters': model.parameter_count,
                'session_adapted': session_id in self._session_learning,
                'cached_base_prediction': True
            }
        )
        
        # Apply entropy-based routing adjustments only if needed
        if apply_entropy:
            output_vector = self._apply_entropy_routing(output_vector)
            entropy_applied = True
        else:
            entropy_applied = False
        
        processing_time = time.time() - start_time
        
        result = PredictionResult(
            prediction_type=prediction_type,
            output_vector=output_vector,
            confidence=confidence,
            processing_time=processing_time,
            metadata={
                'node_specialization': self.specialization.value,
                'model_parameters': model.parameter_count,
                'session_adapted': session_id in self._session_learning,
                'entropy_routing_applied': entropy_applied
            }
        )
        
        # Cache the base result (without entropy) for consistency
        self._prediction_cache[cache_key] = base_result
        
        # Manage cache size
        if len(self._prediction_cache) > 1000:
            # Remove oldest entries
            oldest_keys = list(self._prediction_cache.keys())[:100]
            for key in oldest_keys:
                del self._prediction_cache[key]
        
        return result
    
    async def _make_consistent_prediction(self, model: MicroModel, input_vector: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Make consistent prediction with improved micro-model handling.
        
        Args:
            model: MicroModel to use for prediction
            input_vector: Input feature vector
            
        Returns:
            Tuple of (output_vector, confidence_score)
        """
        # Ensure input vector is properly normalized for consistency
        if np.linalg.norm(input_vector) > 0:
            normalized_input = input_vector / np.linalg.norm(input_vector)
        else:
            normalized_input = input_vector
        
        # Make prediction with the model
        output_vector, base_confidence = model.predict(normalized_input)
        
        # Improve confidence calculation for better consistency
        # Use multiple metrics for confidence
        output_magnitude = np.linalg.norm(output_vector)
        output_stability = 1.0 / (1.0 + np.std(output_vector))  # Higher for more stable outputs
        
        # Combine confidence metrics
        improved_confidence = (
            0.5 * base_confidence +
            0.3 * min(1.0, output_magnitude / len(output_vector)) +
            0.2 * output_stability
        )
        
        # Ensure confidence is in valid range
        improved_confidence = max(0.0, min(1.0, improved_confidence))
        
        return output_vector, improved_confidence
    
    def _get_default_prediction_type(self) -> PredictionType:
        """Get default prediction type based on node specialization."""
        mapping = {
            NodeSpecialization.INTENT_ANALYZER: PredictionType.INTENT_PREDICTION,
            NodeSpecialization.RESOURCE_OPTIMIZER: PredictionType.RESOURCE_PREDICTION,
            NodeSpecialization.RESPONSE_SYNTHESIZER: PredictionType.RESPONSE_PREDICTION,
            NodeSpecialization.ROUTING_COORDINATOR: PredictionType.ROUTING_PREDICTION,
            NodeSpecialization.CONTEXT_MANAGER: PredictionType.CONTEXT_PREDICTION,
            NodeSpecialization.PERFORMANCE_MONITOR: PredictionType.PERFORMANCE_PREDICTION
        }
        return mapping.get(self.specialization, PredictionType.INTENT_PREDICTION)
    
    async def _get_or_create_model(self, prediction_type: PredictionType) -> MicroModel:
        """Get existing model or create new one for prediction type with improved initialization."""
        if prediction_type in self._micro_models:
            return self._micro_models[prediction_type]
        
        # Create new micro-model with improved initialization
        input_size = 64  # Standard input vector size
        output_size = 32  # Standard output vector size
        
        # Calculate parameter count (weights + bias)
        param_count = input_size * output_size + output_size
        
        if param_count > self.max_parameters:
            # Reduce dimensions to fit parameter limit
            output_size = (self.max_parameters - input_size) // (input_size + 1)
            param_count = input_size * output_size + output_size
        
        # Use deterministic initialization based on node and prediction type for consistency
        # but with enough variation to prevent identical models
        init_seed = hash(f"{self.component_id}_{prediction_type.value}") % (2**31)
        init_rng = np.random.RandomState(init_seed)
        
        # Initialize weights with Xavier/Glorot initialization for better stability
        fan_in, fan_out = input_size, output_size
        xavier_std = np.sqrt(2.0 / (fan_in + fan_out))
        weights = init_rng.normal(0, xavier_std, (input_size, output_size))
        
        # Initialize bias with small random values
        bias = init_rng.normal(0, 0.01, output_size)
        
        # Choose activation function based on prediction type for better specialization
        activation_functions = {
            PredictionType.INTENT_PREDICTION: "relu",
            PredictionType.RESOURCE_PREDICTION: "sigmoid",
            PredictionType.RESPONSE_PREDICTION: "tanh",
            PredictionType.ROUTING_PREDICTION: "relu",
            PredictionType.CONTEXT_PREDICTION: "tanh",
            PredictionType.PERFORMANCE_PREDICTION: "sigmoid"
        }
        
        activation_function = activation_functions.get(prediction_type, "relu")
        
        model = MicroModel(
            model_id=f"{self.specialization.value}_{prediction_type.value}_{self.component_id[:8]}",
            specialization=prediction_type,
            parameter_count=param_count,
            weights=weights,
            bias=bias,
            activation_function=activation_function,
            confidence_threshold=0.7
        )
        
        self._micro_models[prediction_type] = model
        self.logger.info(f"Created micro-model for {prediction_type.value} with {param_count} parameters using {activation_function} activation")
        
        return model
    
    async def _apply_session_adaptations(self, input_vector: np.ndarray, session_id: str) -> np.ndarray:
        """Apply session-specific adaptations to input vector."""
        if session_id not in self._session_learning:
            return input_vector
        
        session_data = self._session_learning[session_id]
        
        # Apply learned adaptation weights
        if len(session_data.adaptation_weights) == len(input_vector):
            adapted_vector = input_vector * session_data.adaptation_weights
        else:
            adapted_vector = input_vector
        
        # Apply learned patterns
        for pattern_key, pattern_vector in session_data.learned_patterns.items():
            if len(pattern_vector) == len(adapted_vector):
                # Blend with learned pattern (small influence)
                adapted_vector = 0.95 * adapted_vector + 0.05 * pattern_vector
        
        return adapted_vector
    
    def _apply_entropy_routing(self, output_vector: np.ndarray) -> np.ndarray:
        """Apply entropy-based routing to prevent predictable patterns."""
        # Generate entropy-based routing variation
        current_time = time.time()
        time_seed = int((current_time * 1000) % 1000000)  # Use microseconds for variation
        
        # Create time-based entropy pool for this specific routing
        routing_entropy = np.random.RandomState(time_seed)
        
        # Add controlled randomness to prevent routing predictability
        base_noise_scale = 0.02  # Increased base noise
        entropy_noise = routing_entropy.normal(0, base_noise_scale, len(output_vector))
        
        # Apply noise with adaptive magnitude based on output characteristics
        output_magnitude = np.linalg.norm(output_vector)
        if output_magnitude > 0:
            confidence_factor = output_magnitude / len(output_vector)
            # Ensure minimum noise for entropy, maximum for low confidence
            noise_factor = max(0.005, min(0.15, 0.1 * (1 - confidence_factor) + 0.05))
        else:
            noise_factor = 0.1  # Default noise for zero vectors
        
        # Add routing history influence to prevent patterns
        history_influence = self._get_routing_history_influence(output_vector)
        
        # Combine entropy sources
        final_noise = noise_factor * entropy_noise + 0.01 * history_influence
        
        # Record this routing pattern
        self._record_routing_pattern(output_vector)
        
        return output_vector + final_noise
    
    def _get_routing_history_influence(self, output_vector: np.ndarray) -> np.ndarray:
        """Get influence from routing history to prevent predictable patterns."""
        if len(self._routing_history) == 0:
            return np.zeros_like(output_vector)
        
        # Create influence based on recent routing patterns
        influence = np.zeros_like(output_vector)
        
        # Use last few routing patterns to create anti-correlation
        recent_patterns = self._routing_history[-5:]  # Last 5 patterns
        for i, pattern_hash in enumerate(recent_patterns):
            # Convert hash to influence vector
            pattern_seed = int(pattern_hash, 16) % (2**31)
            pattern_rng = np.random.RandomState(pattern_seed)
            pattern_influence = pattern_rng.normal(0, 0.01, len(output_vector))
            
            # Weight recent patterns more heavily
            weight = (i + 1) / len(recent_patterns)
            influence += weight * pattern_influence
        
        return influence / len(recent_patterns) if recent_patterns else influence
    
    def _record_routing_pattern(self, output_vector: np.ndarray) -> None:
        """Record routing pattern to prevent future predictability."""
        # Create hash of output pattern
        pattern_bytes = output_vector.tobytes()
        pattern_hash = hashlib.md5(pattern_bytes).hexdigest()[:8]
        
        self._routing_history.append(pattern_hash)
        
        # Maintain history size limit
        if len(self._routing_history) > self._max_routing_history:
            self._routing_history = self._routing_history[-self._max_routing_history//2:]
    
    async def _update_session_learning(self, session_id: str, result: PredictionResult) -> None:
        """Update session-scoped learning data."""
        if session_id not in self._session_learning:
            self._session_learning[session_id] = SessionLearning(session_id=session_id)
        
        session_data = self._session_learning[session_id]
        session_data.add_prediction(result)
        
        # Update adaptation weights based on prediction success
        if result.confidence > 0.8:
            # Reinforce successful patterns
            session_data.adaptation_weights *= 1.01
        elif result.confidence < 0.3:
            # Reduce influence of unsuccessful patterns
            session_data.adaptation_weights *= 0.99
        
        # Normalize adaptation weights
        session_data.adaptation_weights = np.clip(session_data.adaptation_weights, 0.1, 2.0)
    
    def _generate_cache_key(self, input_vector: np.ndarray, session_id: str, prediction_type: PredictionType) -> str:
        """Generate cache key for prediction result."""
        vector_hash = hashlib.md5(input_vector.tobytes()).hexdigest()[:16]
        return f"{prediction_type.value}_{session_id}_{vector_hash}"
    
    def _update_cache_hit_rate(self, hit: bool) -> None:
        """Update cache hit rate statistics."""
        # Exponential moving average
        alpha = 0.1
        hit_value = 1.0 if hit else 0.0
        self._cache_hit_rate = alpha * hit_value + (1 - alpha) * self._cache_hit_rate
    
    async def _initialize_micro_models(self) -> None:
        """Initialize micro-models for this node's specialization with improved consistency."""
        try:
            # Create primary model for node's specialization
            primary_type = self._get_default_prediction_type()
            primary_model = await self._get_or_create_model(primary_type)
            
            # Validate primary model
            await self._validate_micro_model(primary_model)
            
            # Create secondary models based on specialization
            secondary_types = self._get_secondary_prediction_types()
            for pred_type in secondary_types:
                try:
                    secondary_model = await self._get_or_create_model(pred_type)
                    await self._validate_micro_model(secondary_model)
                except Exception as e:
                    self.logger.warning(f"Failed to create secondary model {pred_type.value}: {e}")
            
            # Initialize model consistency tracking
            self._model_consistency_scores = {}
            for pred_type, model in self._micro_models.items():
                self._model_consistency_scores[pred_type] = 1.0
            
            self.logger.info(f"Initialized {len(self._micro_models)} micro-models with consistency validation")
            
        except Exception as e:
            self.logger.error(f"Micro-model initialization failed: {e}")
            raise
    
    async def _validate_micro_model(self, model: MicroModel) -> None:
        """Validate micro-model for consistency and functionality."""
        # Test with standard input
        test_input = np.ones(64) * 0.5  # Standard test vector
        
        try:
            # Make test prediction
            output, confidence = model.predict(test_input)
            
            # Validate output
            if not isinstance(output, np.ndarray):
                raise ValueError("Model output is not numpy array")
            
            if len(output) == 0:
                raise ValueError("Model output is empty")
            
            if not np.isfinite(output).all():
                raise ValueError("Model output contains non-finite values")
            
            # Validate confidence
            if not (0.0 <= confidence <= 1.0):
                raise ValueError(f"Model confidence {confidence} is out of range [0,1]")
            
            # Test consistency with multiple calls
            output2, confidence2 = model.predict(test_input)
            
            if not np.allclose(output, output2, rtol=1e-10):
                raise ValueError("Model predictions are not consistent")
            
            if abs(confidence - confidence2) > 1e-10:
                raise ValueError("Model confidence is not consistent")
            
        except Exception as e:
            raise ValueError(f"Model validation failed: {e}")
    
    def _get_secondary_prediction_types(self) -> List[PredictionType]:
        """Get secondary prediction types for this node's specialization."""
        # Define which secondary predictions each specialization should handle
        secondary_mapping = {
            NodeSpecialization.INTENT_ANALYZER: [PredictionType.CONTEXT_PREDICTION],
            NodeSpecialization.RESOURCE_OPTIMIZER: [PredictionType.PERFORMANCE_PREDICTION],
            NodeSpecialization.RESPONSE_SYNTHESIZER: [PredictionType.INTENT_PREDICTION],
            NodeSpecialization.ROUTING_COORDINATOR: [PredictionType.RESOURCE_PREDICTION],
            NodeSpecialization.CONTEXT_MANAGER: [PredictionType.RESPONSE_PREDICTION],
            NodeSpecialization.PERFORMANCE_MONITOR: [PredictionType.ROUTING_PREDICTION]
        }
        return secondary_mapping.get(self.specialization, [])
    
    async def _session_cleanup_loop(self) -> None:
        """Periodic cleanup of expired session learning data."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(300)  # Check every 5 minutes
                
                # Remove expired sessions
                expired_sessions = [
                    sid for sid, session_data in self._session_learning.items()
                    if session_data.is_expired(self._session_timeout)
                ]
                
                for session_id in expired_sessions:
                    del self._session_learning[session_id]
                
                if expired_sessions:
                    self.logger.info(f"Cleaned up {len(expired_sessions)} expired session learning data")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Session cleanup failed: {e}")
    
    async def _entropy_refresh_loop(self) -> None:
        """Periodic refresh of entropy pool for routing randomness."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(60)  # Refresh every minute
                
                # Refresh entropy pool with new seed
                new_seed = int(time.time() * 1000000) % (2**32)
                self._routing_entropy_pool = np.random.RandomState(new_seed)
                
                # Clear old routing history
                if len(self._routing_history) > self._max_routing_history:
                    self._routing_history = self._routing_history[-self._max_routing_history//2:]
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Entropy refresh failed: {e}")
    
    def get_node_statistics(self) -> Dict[str, Any]:
        """Get comprehensive node statistics."""
        return {
            'specialization': self.specialization.value,
            'micro_models': len(self._micro_models),
            'active_sessions': len(self._session_learning),
            'cache_hit_rate': self._cache_hit_rate,
            'cached_predictions': len(self._prediction_cache),
            'total_parameters': sum(model.parameter_count for model in self._micro_models.values()),
            'routing_entropy_size': len(self._routing_history)
        }


class RelayNetwork:
    """
    Six-node relay network coordinator.
    
    Manages the six specialized relay nodes and coordinates routing
    between them for optimal prediction and resource utilization.
    """
    
    def __init__(self, network_id: Optional[str] = None):
        """Initialize relay network."""
        self.network_id = network_id or str(uuid.uuid4())
        self.logger = get_component_logger(f"relay_network_{self.network_id[:8]}")
        
        # Six specialized relay nodes
        self.nodes: Dict[NodeSpecialization, RelayNode] = {}
        
        # Network routing and load balancing
        self._routing_weights: Dict[NodeSpecialization, float] = {}
        self._load_balancer_state: Dict[str, Any] = {}
        
        # Network performance tracking
        self._network_metrics = {
            'total_requests': 0,
            'average_response_time': 0.0,
            'node_utilization': {},
            'routing_efficiency': 0.0
        }
        
        # Entropy routing attributes
        self._node_entropy_pools: Dict[NodeSpecialization, np.random.RandomState] = {}
        self._routing_entropy_history: List[str] = []
        self._entropy_refresh_interval = 60
        
        self.logger.info(f"Initialized relay network {self.network_id[:8]}")
    
    async def initialize(self) -> bool:
        """Initialize all relay nodes in the network."""
        try:
            # Create six specialized nodes
            specializations = list(NodeSpecialization)
            
            for spec in specializations:
                node = RelayNode(specialization=spec)
                if not await node.startup():
                    self.logger.error(f"Failed to start node {spec.value}")
                    return False
                
                self.nodes[spec] = node
                self._routing_weights[spec] = 1.0  # Equal initial weights
            
            # Initialize network routing
            await self._initialize_network_routing()
            
            self.logger.info(f"Relay network initialized with {len(self.nodes)} nodes")
            return True
            
        except Exception as e:
            self.logger.error(f"Network initialization failed: {e}")
            return False
    
    async def shutdown(self) -> bool:
        """Shutdown all relay nodes."""
        try:
            shutdown_tasks = [node.shutdown() for node in self.nodes.values()]
            results = await asyncio.gather(*shutdown_tasks, return_exceptions=True)
            
            success_count = sum(1 for result in results if result is True)
            self.logger.info(f"Shutdown complete: {success_count}/{len(self.nodes)} nodes successful")
            
            return success_count == len(self.nodes)
            
        except Exception as e:
            self.logger.error(f"Network shutdown failed: {e}")
            return False
    
    async def route_request(self, 
                          request_data: Dict[str, Any], 
                          session_id: str,
                          preferred_specializations: Optional[List[NodeSpecialization]] = None) -> List[Dict[str, Any]]:
        """
        Route request to appropriate relay nodes.
        
        Args:
            request_data: Request data including embeddings and metadata
            session_id: Session identifier
            preferred_specializations: Optional list of preferred node types
            
        Returns:
            List of responses from selected nodes
        """
        start_time = time.time()
        
        try:
            # Select nodes for routing
            selected_nodes = await self._select_nodes_for_request(
                request_data, preferred_specializations
            )
            
            # Route to selected nodes in parallel
            routing_tasks = []
            for spec, node in selected_nodes.items():
                task = self._route_to_node(node, request_data, session_id)
                routing_tasks.append((spec, task))
            
            # Collect responses
            responses = []
            for spec, task in routing_tasks:
                try:
                    response = await task
                    response['node_specialization'] = spec.value
                    responses.append(response)
                except Exception as e:
                    self.logger.error(f"Node {spec.value} failed: {e}")
            
            # Update network metrics
            processing_time = time.time() - start_time
            await self._update_network_metrics(len(responses), processing_time)
            
            return responses
            
        except Exception as e:
            self.logger.error(f"Request routing failed: {e}")
            return []
    
    async def _select_nodes_for_request(self, 
                                      request_data: Dict[str, Any],
                                      preferred_specializations: Optional[List[NodeSpecialization]] = None) -> Dict[NodeSpecialization, RelayNode]:
        """Select appropriate nodes for request based on content and load."""
        selected_nodes = {}
        
        # If specific specializations requested, use those
        if preferred_specializations:
            for spec in preferred_specializations:
                if spec in self.nodes:
                    selected_nodes[spec] = self.nodes[spec]
            return selected_nodes
        
        # Analyze request to determine best nodes
        intent = request_data.get('intent', 'general_query')
        urgency = request_data.get('urgency', 1)
        complexity = request_data.get('complexity', 0.5)
        
        # Always include intent analyzer for any request
        selected_nodes[NodeSpecialization.INTENT_ANALYZER] = self.nodes[NodeSpecialization.INTENT_ANALYZER]
        
        # Add resource optimizer for complex or urgent requests
        if complexity > 0.7 or urgency >= 4:
            selected_nodes[NodeSpecialization.RESOURCE_OPTIMIZER] = self.nodes[NodeSpecialization.RESOURCE_OPTIMIZER]
        
        # Add response synthesizer for conversational intents
        if intent in ['conversation', 'question']:
            selected_nodes[NodeSpecialization.RESPONSE_SYNTHESIZER] = self.nodes[NodeSpecialization.RESPONSE_SYNTHESIZER]
        
        # Add routing coordinator for multi-step tasks
        if intent in ['task_execution', 'system_control']:
            selected_nodes[NodeSpecialization.ROUTING_COORDINATOR] = self.nodes[NodeSpecialization.ROUTING_COORDINATOR]
        
        # Add context manager if session context is important
        if request_data.get('context_requirements'):
            selected_nodes[NodeSpecialization.CONTEXT_MANAGER] = self.nodes[NodeSpecialization.CONTEXT_MANAGER]
        
        # Add performance monitor for system-related requests
        if intent == 'system_control' or urgency >= 4:
            selected_nodes[NodeSpecialization.PERFORMANCE_MONITOR] = self.nodes[NodeSpecialization.PERFORMANCE_MONITOR]
        
        # Ensure at least 2 nodes are selected for redundancy
        if len(selected_nodes) < 2:
            # Add highest-weighted available nodes
            available_specs = [spec for spec in self.nodes.keys() if spec not in selected_nodes]
            sorted_specs = sorted(available_specs, key=lambda s: self._routing_weights[s], reverse=True)
            
            for spec in sorted_specs[:2 - len(selected_nodes)]:
                selected_nodes[spec] = self.nodes[spec]
        
        return selected_nodes
    
    async def _route_to_node(self, node: RelayNode, request_data: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        """Route request to specific node."""
        # Prepare request for node
        node_request = {
            **request_data,
            'session_id': session_id,
            'network_id': self.network_id
        }
        
        # Process request
        response = await node.process_request(node_request)
        
        # Add network-level metadata
        response['network_routing'] = {
            'network_id': self.network_id,
            'node_id': node.component_id,
            'routing_weight': self._routing_weights.get(node.specialization, 1.0)
        }
        
        return response
    
    async def _initialize_network_routing(self) -> None:
        """Initialize network-level routing and load balancing with improved entropy."""
        # Set initial routing weights based on node capabilities and specialization
        specialization_weights = {
            NodeSpecialization.INTENT_ANALYZER: 1.2,  # Higher weight for critical intent analysis
            NodeSpecialization.RESOURCE_OPTIMIZER: 1.1,  # Important for performance
            NodeSpecialization.RESPONSE_SYNTHESIZER: 1.0,  # Standard weight
            NodeSpecialization.ROUTING_COORDINATOR: 1.1,  # Important for coordination
            NodeSpecialization.CONTEXT_MANAGER: 0.9,  # Slightly lower for context
            NodeSpecialization.PERFORMANCE_MONITOR: 1.0   # Standard weight
        }
        
        # Set routing weights based on specialization importance
        for spec in self.nodes.keys():
            self._routing_weights[spec] = specialization_weights.get(spec, 1.0)
        
        # Initialize enhanced load balancer state with entropy tracking
        self._load_balancer_state = {
            'round_robin_index': 0,
            'load_history': [],
            'performance_scores': {spec.value: 1.0 for spec in self.nodes.keys()},
            'entropy_seeds': {spec.value: hash(f"{spec.value}_{time.time()}") % (2**31) for spec in self.nodes.keys()},
            'routing_patterns': [],
            'last_entropy_refresh': time.time()
        }
        
        # Initialize entropy-based routing variation
        await self._initialize_entropy_routing()
        
        self.logger.info("Network routing initialized with entropy-based load balancing")
    
    async def _initialize_entropy_routing(self) -> None:
        """Initialize entropy-based routing to prevent predictable patterns."""
        # Create entropy pools for each node
        self._node_entropy_pools = {}
        
        for spec, node in self.nodes.items():
            # Create unique entropy pool for each node
            node_seed = hash(f"{self.network_id}_{spec.value}_{time.time()}") % (2**31)
            self._node_entropy_pools[spec] = np.random.RandomState(node_seed)
        
        # Initialize routing entropy tracking
        self._routing_entropy_history = []
        self._entropy_refresh_interval = 60  # Refresh every minute
        
        # Start entropy refresh task
        asyncio.create_task(self._entropy_refresh_loop())
        
        self.logger.info("Entropy-based routing initialized")
    
    async def _entropy_refresh_loop(self) -> None:
        """Periodic refresh of network entropy for routing variation."""
        while True:
            try:
                await asyncio.sleep(self._entropy_refresh_interval)
                
                # Refresh entropy pools
                current_time = time.time()
                for spec in self.nodes.keys():
                    new_seed = hash(f"{self.network_id}_{spec.value}_{current_time}") % (2**31)
                    self._node_entropy_pools[spec] = np.random.RandomState(new_seed)
                
                # Update load balancer entropy
                self._load_balancer_state['last_entropy_refresh'] = current_time
                self._load_balancer_state['entropy_seeds'] = {
                    spec.value: hash(f"{spec.value}_{current_time}") % (2**31) 
                    for spec in self.nodes.keys()
                }
                
                # Clear old routing patterns
                if len(self._routing_entropy_history) > 1000:
                    self._routing_entropy_history = self._routing_entropy_history[-500:]
                
                self.logger.debug("Network entropy refreshed")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Entropy refresh failed: {e}")
    
    async def _update_network_metrics(self, response_count: int, processing_time: float) -> None:
        """Update network-level performance metrics."""
        self._network_metrics['total_requests'] += 1
        
        # Update average response time (exponential moving average)
        alpha = 0.1
        self._network_metrics['average_response_time'] = (
            alpha * processing_time + 
            (1 - alpha) * self._network_metrics['average_response_time']
        )
        
        # Update routing efficiency
        max_possible_responses = len(self.nodes)
        efficiency = response_count / max_possible_responses if max_possible_responses > 0 else 0
        self._network_metrics['routing_efficiency'] = (
            alpha * efficiency + 
            (1 - alpha) * self._network_metrics['routing_efficiency']
        )
        
        # Update node utilization
        for spec, node in self.nodes.items():
            node_stats = node.get_node_statistics()
            self._network_metrics['node_utilization'][spec.value] = {
                'active_sessions': node_stats['active_sessions'],
                'cache_hit_rate': node_stats['cache_hit_rate'],
                'health_score': node.state.health_score
            }
    
    def get_network_status(self) -> Dict[str, Any]:
        """Get comprehensive network status."""
        return {
            'network_id': self.network_id,
            'active_nodes': len(self.nodes),
            'metrics': self._network_metrics,
            'routing_weights': {spec.value: weight for spec, weight in self._routing_weights.items()},
            'node_health': {
                spec.value: node.state.health_score 
                for spec, node in self.nodes.items()
            }
        }
    
    def get_node(self, specialization: NodeSpecialization) -> Optional[RelayNode]:
        """Get specific node by specialization."""
        return self.nodes.get(specialization)
    
    async def update_routing_weights(self, performance_feedback: Dict[NodeSpecialization, float]) -> None:
        """Update routing weights based on performance feedback."""
        for spec, performance_score in performance_feedback.items():
            if spec in self._routing_weights:
                # Adjust weight based on performance (0.5 to 2.0 range)
                new_weight = max(0.5, min(2.0, performance_score))
                self._routing_weights[spec] = new_weight
        
        self.logger.info("Routing weights updated based on performance feedback")