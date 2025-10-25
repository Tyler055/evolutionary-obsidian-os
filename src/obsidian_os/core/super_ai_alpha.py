"""
Super AI Alpha - Logic Director for ObsidianOS.

Manages functional operations and user experience through reactive processing,
predictive analysis, and efficiency optimization. Oversees Sentinel, Interpreter,
and Architect components while maintaining isolation from memory/security subsystems.
"""

import asyncio
import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import numpy as np

from obsidian_os.components.base_component import (
    BaseAIComponent, ComponentType, ComponentStatus, TaintLevel
)
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class PredictionType(Enum):
    """Types of predictive analysis."""
    USER_INTENT = "user_intent"
    RESOURCE_NEED = "resource_need"
    TASK_SEQUENCE = "task_sequence"
    EFFICIENCY_OPTIMIZATION = "efficiency_optimization"


@dataclass
class PredictiveStep:
    """Single step in predictive analysis chain."""
    step_number: int
    prediction_type: PredictionType
    confidence: float
    estimated_resources: Dict[str, float]
    dependencies: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"Confidence must be 0.0-1.0, got {self.confidence}")


@dataclass
class UserIntentAnalysis:
    """Analysis of user intent with predictive steps."""
    primary_intent: str
    confidence: float
    predicted_steps: List[PredictiveStep]
    resource_requirements: Dict[str, float]
    optimization_opportunities: List[str] = field(default_factory=list)
    
    def get_total_confidence(self) -> float:
        """Calculate overall confidence across all steps."""
        if not self.predicted_steps:
            return self.confidence
        
        step_confidences = [step.confidence for step in self.predicted_steps]
        # Use geometric mean for conservative confidence estimation
        return (np.prod(step_confidences) ** (1.0 / len(step_confidences))) * self.confidence


@dataclass
class EfficiencyMetrics:
    """Real-time efficiency tracking."""
    processing_time: float = 0.0
    resource_utilization: Dict[str, float] = field(default_factory=dict)
    optimization_score: float = 1.0
    bottlenecks: List[str] = field(default_factory=list)
    
    def calculate_efficiency_score(self) -> float:
        """Calculate overall efficiency score (0.0-1.0)."""
        if not self.resource_utilization:
            return self.optimization_score
        
        # Penalize high resource usage and bottlenecks
        avg_utilization = np.mean(list(self.resource_utilization.values()))
        bottleneck_penalty = len(self.bottlenecks) * 0.1
        
        return max(0.0, self.optimization_score * (1.0 - avg_utilization * 0.5) - bottleneck_penalty)


class SuperAIAlpha(BaseAIComponent):
    """
    Super AI Alpha - Logic Director for reactive processing and user experience.
    
    Responsibilities:
    - Reactive processing for immediate user needs
    - 3-5 step predictive analysis of user intent
    - Management of Sentinel, Interpreter, and Architect components
    - Real-time efficiency optimization
    - Isolation boundary enforcement (no access to memory/security)
    """
    
    def __init__(self, component_id: Optional[str] = None):
        """Initialize Super AI Alpha component."""
        super().__init__(ComponentType.SUPER_AI_ALPHA, component_id)
        
        # Predictive analysis configuration
        self.prediction_horizon = 5  # Maximum steps to predict ahead
        self.confidence_threshold = 0.7  # Minimum confidence for predictions
        self.optimization_interval = 1.0  # Seconds between optimization cycles
        
        # Managed components
        self.managed_components: Dict[str, BaseAIComponent] = {}
        self.component_health: Dict[str, float] = {}
        
        # Efficiency tracking
        self.efficiency_metrics = EfficiencyMetrics()
        self.optimization_history: List[Tuple[float, float]] = []  # (timestamp, score)
        
        # Reactive processing state
        self.active_requests: Dict[str, Dict[str, Any]] = {}
        self.request_queue: asyncio.Queue = asyncio.Queue()
        
        # Isolation boundary enforcement
        self.forbidden_operations = {
            'memory_access', 'security_config', 'key_management',
            'taint_modification', 'consensus_override'
        }
        
        # Performance optimization
        self.optimization_task: Optional[asyncio.Task] = None
        
        self.logger.info("Super AI Alpha (Logic Director) initialized")
    
    async def _initialize(self) -> bool:
        """Initialize Alpha-specific resources."""
        try:
            # Start optimization loop
            self.optimization_task = asyncio.create_task(self._optimization_loop())
            
            # Register message handlers for managed components
            self.register_message_handler(OpCode.REQUEST, self._handle_component_request)
            
            self.logger.info("Super AI Alpha initialization complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Alpha initialization failed: {e}")
            return False
    
    async def _cleanup(self) -> None:
        """Clean up Alpha-specific resources."""
        if self.optimization_task:
            self.optimization_task.cancel()
            try:
                await self.optimization_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Super AI Alpha cleanup complete")
    
    async def _perform_health_check(self) -> float:
        """Perform Alpha-specific health check."""
        try:
            # Check managed component health
            if self.managed_components:
                component_scores = []
                for comp_name, component in self.managed_components.items():
                    health = component.get_health_status()
                    score = health.get('health_score', 0.0)
                    component_scores.append(score)
                    self.component_health[comp_name] = score
                
                avg_component_health = np.mean(component_scores)
            else:
                avg_component_health = 1.0
            
            # Factor in efficiency metrics
            efficiency_score = self.efficiency_metrics.calculate_efficiency_score()
            
            # Calculate overall health (weighted average)
            health_score = (0.6 * avg_component_health + 0.4 * efficiency_score)
            
            self.logger.debug(f"Alpha health check: components={avg_component_health:.3f}, "
                            f"efficiency={efficiency_score:.3f}, overall={health_score:.3f}")
            
            return health_score
            
        except Exception as e:
            self.logger.error(f"Alpha health check failed: {e}")
            return 0.0
    
    # Component Management Interface
    
    def register_managed_component(self, component_name: str, component: BaseAIComponent) -> bool:
        """
        Register a component under Alpha's management.
        
        Args:
            component_name: Name identifier for the component
            component: Component instance to manage
            
        Returns:
            True if registration successful, False otherwise
        """
        try:
            # Validate component type (Alpha manages Sentinel, Interpreter, Architect)
            allowed_types = {
                ComponentType.SENTINEL, ComponentType.INTERPRETER, ComponentType.ARCHITECT
            }
            
            if component.state.component_type not in allowed_types:
                self.logger.error(f"Alpha cannot manage component type {component.state.component_type}")
                return False
            
            self.managed_components[component_name] = component
            self.add_communication_channel(component_name, component)
            
            self.logger.info(f"Registered {component_name} under Alpha management")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register component {component_name}: {e}")
            return False
    
    def get_managed_component_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all managed components."""
        status = {}
        for name, component in self.managed_components.items():
            status[name] = component.get_health_status()
        return status
    
    # Reactive Processing Engine
    
    async def process_user_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process immediate user request with reactive processing.
        
        Args:
            request: User request data
            
        Returns:
            Processing result
        """
        start_time = time.time()
        request_id = request.get('id', f"req_{int(time.time() * 1000000)}")
        
        try:
            self.logger.info(f"Processing user request {request_id}")
            
            # Enforce isolation boundary
            if self._violates_isolation_boundary(request):
                return {
                    'error': 'Request violates isolation boundary',
                    'request_id': request_id,
                    'status': 'rejected'
                }
            
            # Store active request
            self.active_requests[request_id] = {
                'request': request,
                'start_time': start_time,
                'status': 'processing'
            }
            
            # Perform predictive analysis
            intent_analysis = await self._analyze_user_intent(request)
            
            # Route to appropriate managed components
            result = await self._route_request_to_components(request, intent_analysis)
            
            # Apply efficiency optimizations
            optimized_result = await self._optimize_response(result, intent_analysis)
            
            # Update metrics
            processing_time = time.time() - start_time
            self.efficiency_metrics.processing_time = processing_time
            
            # Clean up active request
            del self.active_requests[request_id]
            
            self.logger.info(f"Completed request {request_id} in {processing_time:.3f}s")
            
            return {
                'result': optimized_result,
                'request_id': request_id,
                'processing_time': processing_time,
                'confidence': intent_analysis.get_total_confidence(),
                'status': 'completed'
            }
            
        except Exception as e:
            self.logger.error(f"Failed to process request {request_id}: {e}")
            
            # Clean up on error
            if request_id in self.active_requests:
                del self.active_requests[request_id]
            
            return {
                'error': str(e),
                'request_id': request_id,
                'status': 'error'
            }
    
    async def _analyze_user_intent(self, request: Dict[str, Any]) -> UserIntentAnalysis:
        """
        Perform 3-5 step predictive analysis of user intent.
        
        Args:
            request: User request data
            
        Returns:
            Intent analysis with predicted steps
        """
        try:
            # Extract primary intent (simplified heuristic)
            request_type = request.get('type', 'unknown')
            request_content = request.get('content', '')
            
            # Determine primary intent
            if 'search' in request_content.lower() or request_type == 'query':
                primary_intent = 'information_retrieval'
                base_confidence = 0.8
            elif 'create' in request_content.lower() or request_type == 'generation':
                primary_intent = 'content_generation'
                base_confidence = 0.75
            elif 'analyze' in request_content.lower() or request_type == 'analysis':
                primary_intent = 'data_analysis'
                base_confidence = 0.85
            else:
                primary_intent = 'general_assistance'
                base_confidence = 0.6
            
            # Generate predictive steps
            predicted_steps = await self._generate_predictive_steps(primary_intent, request)
            
            # Estimate resource requirements
            resource_requirements = self._estimate_resource_requirements(predicted_steps)
            
            # Identify optimization opportunities
            optimization_opportunities = self._identify_optimizations(predicted_steps)
            
            return UserIntentAnalysis(
                primary_intent=primary_intent,
                confidence=base_confidence,
                predicted_steps=predicted_steps,
                resource_requirements=resource_requirements,
                optimization_opportunities=optimization_opportunities
            )
            
        except Exception as e:
            self.logger.error(f"Intent analysis failed: {e}")
            # Return minimal analysis on error
            return UserIntentAnalysis(
                primary_intent='unknown',
                confidence=0.1,
                predicted_steps=[],
                resource_requirements={}
            )
    
    async def _generate_predictive_steps(self, 
                                       primary_intent: str, 
                                       request: Dict[str, Any]) -> List[PredictiveStep]:
        """Generate 3-5 predictive steps based on intent."""
        steps = []
        
        try:
            if primary_intent == 'information_retrieval':
                steps = [
                    PredictiveStep(1, PredictionType.USER_INTENT, 0.9, {'cpu': 0.2, 'memory': 0.1}),
                    PredictiveStep(2, PredictionType.RESOURCE_NEED, 0.8, {'cpu': 0.4, 'memory': 0.3}),
                    PredictiveStep(3, PredictionType.TASK_SEQUENCE, 0.7, {'cpu': 0.3, 'memory': 0.2}),
                ]
            elif primary_intent == 'content_generation':
                steps = [
                    PredictiveStep(1, PredictionType.USER_INTENT, 0.85, {'cpu': 0.3, 'memory': 0.2}),
                    PredictiveStep(2, PredictionType.RESOURCE_NEED, 0.75, {'cpu': 0.6, 'memory': 0.4}),
                    PredictiveStep(3, PredictionType.TASK_SEQUENCE, 0.7, {'cpu': 0.5, 'memory': 0.3}),
                    PredictiveStep(4, PredictionType.EFFICIENCY_OPTIMIZATION, 0.6, {'cpu': 0.2, 'memory': 0.1}),
                ]
            elif primary_intent == 'data_analysis':
                steps = [
                    PredictiveStep(1, PredictionType.USER_INTENT, 0.9, {'cpu': 0.4, 'memory': 0.3}),
                    PredictiveStep(2, PredictionType.RESOURCE_NEED, 0.85, {'cpu': 0.7, 'memory': 0.5}),
                    PredictiveStep(3, PredictionType.TASK_SEQUENCE, 0.8, {'cpu': 0.6, 'memory': 0.4}),
                    PredictiveStep(4, PredictionType.EFFICIENCY_OPTIMIZATION, 0.7, {'cpu': 0.3, 'memory': 0.2}),
                    PredictiveStep(5, PredictionType.USER_INTENT, 0.6, {'cpu': 0.2, 'memory': 0.1}),
                ]
            else:
                # General assistance - minimal prediction
                steps = [
                    PredictiveStep(1, PredictionType.USER_INTENT, 0.6, {'cpu': 0.2, 'memory': 0.1}),
                    PredictiveStep(2, PredictionType.TASK_SEQUENCE, 0.5, {'cpu': 0.3, 'memory': 0.2}),
                ]
            
            # Filter steps by confidence threshold
            return [step for step in steps if step.confidence >= self.confidence_threshold]
            
        except Exception as e:
            self.logger.error(f"Failed to generate predictive steps: {e}")
            return []
    
    def _estimate_resource_requirements(self, steps: List[PredictiveStep]) -> Dict[str, float]:
        """Estimate total resource requirements from predictive steps."""
        if not steps:
            return {'cpu': 0.1, 'memory': 0.1}
        
        # Aggregate resource estimates
        total_resources = {}
        for step in steps:
            for resource, amount in step.estimated_resources.items():
                total_resources[resource] = total_resources.get(resource, 0.0) + amount
        
        # Apply efficiency factor based on optimization opportunities
        efficiency_factor = 0.8  # Assume 20% efficiency gain from optimization
        return {resource: amount * efficiency_factor 
                for resource, amount in total_resources.items()}
    
    def _identify_optimizations(self, steps: List[PredictiveStep]) -> List[str]:
        """Identify optimization opportunities from predictive steps."""
        optimizations = []
        
        # Check for resource-intensive steps
        for step in steps:
            cpu_usage = step.estimated_resources.get('cpu', 0.0)
            memory_usage = step.estimated_resources.get('memory', 0.0)
            
            if cpu_usage > 0.5:
                optimizations.append('cpu_optimization')
            if memory_usage > 0.4:
                optimizations.append('memory_optimization')
            if step.confidence < 0.8:
                optimizations.append('confidence_improvement')
        
        # Check for parallelization opportunities
        if len(steps) > 3:
            optimizations.append('parallel_processing')
        
        return list(set(optimizations))  # Remove duplicates
    
    async def _route_request_to_components(self, 
                                         request: Dict[str, Any], 
                                         intent_analysis: UserIntentAnalysis) -> Dict[str, Any]:
        """Route request to appropriate managed components."""
        try:
            results = {}
            
            # Route based on primary intent and available components
            if 'sentinel' in self.managed_components:
                # Sentinel handles input monitoring and intent extraction
                sentinel_result = await self._send_to_component('sentinel', {
                    'operation': 'monitor_input',
                    'request': request,
                    'intent': intent_analysis.primary_intent
                })
                results['sentinel'] = sentinel_result
            
            if 'interpreter' in self.managed_components:
                # Interpreter handles language understanding and context
                interpreter_result = await self._send_to_component('interpreter', {
                    'operation': 'understand_context',
                    'request': request,
                    'predicted_steps': [step.__dict__ for step in intent_analysis.predicted_steps]
                })
                results['interpreter'] = interpreter_result
            
            if 'architect' in self.managed_components:
                # Architect handles task execution and orchestration
                architect_result = await self._send_to_component('architect', {
                    'operation': 'execute_task',
                    'request': request,
                    'context': results.get('interpreter', {}),
                    'resource_requirements': intent_analysis.resource_requirements
                })
                results['architect'] = architect_result
            
            return results
            
        except Exception as e:
            self.logger.error(f"Component routing failed: {e}")
            return {'error': str(e)}
    
    async def _send_to_component(self, component_name: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Send request to managed component."""
        try:
            if component_name not in self.managed_components:
                return {'error': f'Component {component_name} not available'}
            
            component = self.managed_components[component_name]
            
            # Send via binary protocol
            response_frame = await self.send_message(
                component,
                OpCode.REQUEST,
                data,
                confidence=200,  # High confidence for internal requests
                priority=FrameFlags.PRIORITY_NORMAL
            )
            
            if response_frame:
                return {'status': 'success', 'response': 'processed'}
            else:
                return {'error': 'No response from component'}
                
        except Exception as e:
            self.logger.error(f"Failed to send to component {component_name}: {e}")
            return {'error': str(e)}
    
    async def _optimize_response(self, 
                               result: Dict[str, Any], 
                               intent_analysis: UserIntentAnalysis) -> Dict[str, Any]:
        """Apply efficiency optimizations to response."""
        try:
            optimized_result = result.copy()
            
            # Apply identified optimizations
            for optimization in intent_analysis.optimization_opportunities:
                if optimization == 'cpu_optimization':
                    # Simulate CPU optimization
                    optimized_result['cpu_optimized'] = True
                elif optimization == 'memory_optimization':
                    # Simulate memory optimization
                    optimized_result['memory_optimized'] = True
                elif optimization == 'parallel_processing':
                    # Simulate parallel processing optimization
                    optimized_result['parallel_processed'] = True
            
            # Update efficiency metrics
            self.efficiency_metrics.optimization_score = min(1.0, 
                self.efficiency_metrics.optimization_score + 0.1 * len(intent_analysis.optimization_opportunities))
            
            return optimized_result
            
        except Exception as e:
            self.logger.error(f"Response optimization failed: {e}")
            return result
    
    # Efficiency Optimization
    
    async def _optimization_loop(self) -> None:
        """Continuous efficiency optimization loop."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(self.optimization_interval)
                
                if self._shutdown_event.is_set():
                    break
                
                # Perform optimization cycle
                await self._perform_optimization_cycle()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Optimization loop error: {e}")
    
    async def _perform_optimization_cycle(self) -> None:
        """Perform single optimization cycle."""
        try:
            # Analyze current efficiency
            current_score = self.efficiency_metrics.calculate_efficiency_score()
            
            # Identify bottlenecks
            bottlenecks = self._identify_bottlenecks()
            self.efficiency_metrics.bottlenecks = bottlenecks
            
            # Apply optimizations
            if bottlenecks:
                await self._apply_optimizations(bottlenecks)
            
            # Update optimization history
            self.optimization_history.append((time.time(), current_score))
            
            # Keep only recent history (last 100 entries)
            if len(self.optimization_history) > 100:
                self.optimization_history = self.optimization_history[-100:]
            
            self.logger.debug(f"Optimization cycle: score={current_score:.3f}, "
                            f"bottlenecks={len(bottlenecks)}")
            
        except Exception as e:
            self.logger.error(f"Optimization cycle failed: {e}")
    
    def _identify_bottlenecks(self) -> List[str]:
        """Identify current system bottlenecks."""
        bottlenecks = []
        
        try:
            # Check component health
            for name, health_score in self.component_health.items():
                if health_score < 0.7:
                    bottlenecks.append(f"component_{name}")
            
            # Check resource utilization
            for resource, utilization in self.efficiency_metrics.resource_utilization.items():
                if utilization > 0.8:
                    bottlenecks.append(f"resource_{resource}")
            
            # Check processing time
            if self.efficiency_metrics.processing_time > 5.0:  # 5 second threshold
                bottlenecks.append("processing_time")
            
        except Exception as e:
            self.logger.error(f"Bottleneck identification failed: {e}")
        
        return bottlenecks
    
    async def _apply_optimizations(self, bottlenecks: List[str]) -> None:
        """Apply optimizations to address bottlenecks."""
        try:
            for bottleneck in bottlenecks:
                if bottleneck.startswith('component_'):
                    # Component-specific optimization
                    component_name = bottleneck.replace('component_', '')
                    await self._optimize_component(component_name)
                elif bottleneck.startswith('resource_'):
                    # Resource optimization
                    resource_name = bottleneck.replace('resource_', '')
                    await self._optimize_resource_usage(resource_name)
                elif bottleneck == 'processing_time':
                    # Processing time optimization
                    await self._optimize_processing_time()
            
        except Exception as e:
            self.logger.error(f"Optimization application failed: {e}")
    
    async def _optimize_component(self, component_name: str) -> None:
        """Optimize specific component performance."""
        if component_name in self.managed_components:
            # Send optimization signal to component
            await self._send_to_component(component_name, {
                'operation': 'optimize_performance',
                'target_improvement': 0.2
            })
    
    async def _optimize_resource_usage(self, resource_name: str) -> None:
        """Optimize specific resource usage."""
        # Simulate resource optimization
        current_usage = self.efficiency_metrics.resource_utilization.get(resource_name, 0.0)
        optimized_usage = max(0.1, current_usage * 0.9)  # 10% improvement
        self.efficiency_metrics.resource_utilization[resource_name] = optimized_usage
    
    async def _optimize_processing_time(self) -> None:
        """Optimize overall processing time."""
        # Simulate processing time optimization
        self.efficiency_metrics.processing_time *= 0.95  # 5% improvement
    
    # Isolation Boundary Enforcement
    
    def _violates_isolation_boundary(self, request: Dict[str, Any]) -> bool:
        """Check if request violates Alpha's isolation boundary."""
        try:
            # Check for forbidden operations
            operation = request.get('operation', '').lower()
            request_type = request.get('type', '').lower()
            
            for forbidden_op in self.forbidden_operations:
                if forbidden_op in operation or forbidden_op in request_type:
                    self.logger.warning(f"Request violates isolation boundary: {forbidden_op}")
                    return True
            
            # Check request content for security-related keywords
            content = str(request.get('content', '')).lower()
            security_keywords = ['password', 'key', 'token', 'secret', 'credential']
            
            for keyword in security_keywords:
                if keyword in content:
                    self.logger.warning(f"Request contains security-related content: {keyword}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Isolation boundary check failed: {e}")
            return True  # Fail safe - reject on error
    
    # Message Handlers
    
    def _handle_component_request(self, 
                                frame: BinaryFrame, 
                                params: Optional[Dict[str, Any]]) -> Optional[BinaryFrame]:
        """Handle requests from managed components."""
        try:
            if not params:
                return None
            
            operation = params.get('operation', '')
            
            if operation == 'status_report':
                # Component reporting status
                component_id = params.get('component_id', '')
                health_score = params.get('health_score', 0.0)
                
                # Update component health tracking
                for name, component in self.managed_components.items():
                    if component.component_id == component_id:
                        self.component_health[name] = health_score
                        break
            
            elif operation == 'resource_request':
                # Component requesting additional resources
                resource_type = params.get('resource_type', '')
                amount = params.get('amount', 0.0)
                
                # Update resource utilization tracking
                current = self.efficiency_metrics.resource_utilization.get(resource_type, 0.0)
                self.efficiency_metrics.resource_utilization[resource_type] = min(1.0, current + amount)
            
            # Send acknowledgment
            return BinaryFrame(
                source_id=self.source_id,
                task_id=frame.task_id,
                opcode=OpCode.RESPONSE,
                confidence=255
            )
            
        except Exception as e:
            self.logger.error(f"Component request handling failed: {e}")
            return None
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process component-specific request (implements abstract method)."""
        return await self.process_user_request(request)
    
    def get_efficiency_metrics(self) -> Dict[str, Any]:
        """Get current efficiency metrics."""
        return {
            'processing_time': self.efficiency_metrics.processing_time,
            'resource_utilization': self.efficiency_metrics.resource_utilization.copy(),
            'optimization_score': self.efficiency_metrics.optimization_score,
            'bottlenecks': self.efficiency_metrics.bottlenecks.copy(),
            'efficiency_score': self.efficiency_metrics.calculate_efficiency_score(),
            'managed_components': len(self.managed_components),
            'active_requests': len(self.active_requests)
        }
    
    def get_optimization_history(self) -> List[Tuple[float, float]]:
        """Get optimization history (timestamp, score pairs)."""
        return self.optimization_history.copy()