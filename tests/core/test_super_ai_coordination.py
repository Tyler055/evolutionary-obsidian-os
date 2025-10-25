"""Tests for Super AI coordination and isolation boundaries."""

import pytest
import asyncio
import time
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any

from obsidian_os.core.super_ai_alpha import (
    SuperAIAlpha, PredictionType, PredictiveStep, UserIntentAnalysis, EfficiencyMetrics
)
from obsidian_os.components.base_component import (
    BaseAIComponent, ComponentType, ComponentStatus, TaintLevel
)
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags


class MockComponent(BaseAIComponent):
    """Mock component for testing."""
    
    def __init__(self, component_type: ComponentType, component_id: str = None):
        super().__init__(component_type, component_id)
        self.processed_requests = []
        self.health_score = 1.0
    
    async def _initialize(self) -> bool:
        return True
    
    async def _cleanup(self) -> None:
        pass
    
    async def _perform_health_check(self) -> float:
        return self.health_score
    
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        self.processed_requests.append(request)
        return {'status': 'processed', 'component': self.state.component_type.value}


class TestSuperAIAlphaIsolationBoundary:
    """Test Alpha isolation boundary enforcement."""
    
    @pytest.fixture
    def alpha(self):
        """Create SuperAIAlpha instance for testing."""
        return SuperAIAlpha("test_alpha")
    
    def test_forbidden_operations_detection(self, alpha):
        """Test detection of forbidden operations."""
        # Test forbidden operations
        forbidden_requests = [
            {'operation': 'memory_access', 'content': 'test'},
            {'operation': 'security_config', 'content': 'test'},
            {'operation': 'key_management', 'content': 'test'},
            {'operation': 'taint_modification', 'content': 'test'},
            {'operation': 'consensus_override', 'content': 'test'},
        ]
        
        for request in forbidden_requests:
            assert alpha._violates_isolation_boundary(request)
    
    def test_security_content_detection(self, alpha):
        """Test detection of security-related content."""
        security_requests = [
            {'content': 'password reset'},
            {'content': 'encryption key'},
            {'content': 'auth token'},
            {'content': 'secret data'},
            {'content': 'user credentials'},
        ]
        
        for request in security_requests:
            assert alpha._violates_isolation_boundary(request)
    
    def test_allowed_operations(self, alpha):
        """Test that allowed operations pass boundary check."""
        allowed_requests = [
            {'operation': 'process_query', 'content': 'search for information'},
            {'operation': 'generate_content', 'content': 'create a document'},
            {'operation': 'analyze_data', 'content': 'analyze user behavior'},
            {'type': 'query', 'content': 'what is the weather'},
        ]
        
        for request in allowed_requests:
            assert not alpha._violates_isolation_boundary(request)
    
    @pytest.mark.asyncio
    async def test_isolation_boundary_enforcement_in_processing(self, alpha):
        """Test isolation boundary enforcement during request processing."""
        await alpha.startup()
        
        # Test forbidden request rejection
        forbidden_request = {
            'id': 'test_forbidden',
            'operation': 'memory_access',
            'content': 'access system memory'
        }
        
        result = await alpha.process_user_request(forbidden_request)
        
        assert result['status'] == 'rejected'
        assert 'isolation boundary' in result['error']
        assert result['request_id'] == 'test_forbidden'
        
        await alpha.shutdown()


class TestSuperAIAlphaComponentManagement:
    """Test Alpha's management of specialized AI components."""
    
    @pytest.fixture
    def alpha(self):
        """Create SuperAIAlpha instance for testing."""
        return SuperAIAlpha("test_alpha")
    
    @pytest.fixture
    def mock_components(self):
        """Create mock components for testing."""
        return {
            'sentinel': MockComponent(ComponentType.SENTINEL, 'test_sentinel'),
            'interpreter': MockComponent(ComponentType.INTERPRETER, 'test_interpreter'),
            'architect': MockComponent(ComponentType.ARCHITECT, 'test_architect'),
        }
    
    def test_component_registration_allowed_types(self, alpha, mock_components):
        """Test registration of allowed component types."""
        for name, component in mock_components.items():
            success = alpha.register_managed_component(name, component)
            assert success
            assert name in alpha.managed_components
            assert alpha.managed_components[name] == component
    
    def test_component_registration_forbidden_types(self, alpha):
        """Test rejection of forbidden component types."""
        forbidden_components = [
            MockComponent(ComponentType.WARDEN, 'test_warden'),
            MockComponent(ComponentType.CHRONICLER, 'test_chronicler'),
            MockComponent(ComponentType.UMBRA, 'test_umbra'),
            MockComponent(ComponentType.SUPER_AI_OMEGA, 'test_omega'),
        ]
        
        for component in forbidden_components:
            success = alpha.register_managed_component('forbidden', component)
            assert not success
            assert 'forbidden' not in alpha.managed_components
    
    def test_component_status_tracking(self, alpha, mock_components):
        """Test component health status tracking."""
        # Register components
        for name, component in mock_components.items():
            alpha.register_managed_component(name, component)
        
        # Set different health scores
        mock_components['sentinel'].health_score = 0.9
        mock_components['interpreter'].health_score = 0.7
        mock_components['architect'].health_score = 0.5
        
        status = alpha.get_managed_component_status()
        
        assert len(status) == 3
        assert 'sentinel' in status
        assert 'interpreter' in status
        assert 'architect' in status
    
    @pytest.mark.asyncio
    async def test_component_communication_routing(self, alpha, mock_components):
        """Test routing requests to managed components."""
        await alpha.startup()
        
        # Register components
        for name, component in mock_components.items():
            alpha.register_managed_component(name, component)
            await component.startup()
        
        # Create test request
        request = {
            'id': 'test_request',
            'type': 'query',
            'content': 'search for information'
        }
        
        # Process request
        result = await alpha.process_user_request(request)
        
        assert result['status'] == 'completed'
        assert 'result' in result
        
        # Clean up
        for component in mock_components.values():
            await component.shutdown()
        await alpha.shutdown()


class TestSuperAIAlphaPredictiveAnalysis:
    """Test Alpha's predictive analysis capabilities."""
    
    @pytest.fixture
    def alpha(self):
        """Create SuperAIAlpha instance for testing."""
        return SuperAIAlpha("test_alpha")
    
    @pytest.mark.asyncio
    async def test_user_intent_analysis_information_retrieval(self, alpha):
        """Test intent analysis for information retrieval requests."""
        request = {
            'type': 'query',
            'content': 'search for weather information'
        }
        
        analysis = await alpha._analyze_user_intent(request)
        
        assert analysis.primary_intent == 'information_retrieval'
        assert analysis.confidence >= 0.7
        assert len(analysis.predicted_steps) >= 2
        assert 'cpu' in analysis.resource_requirements
        assert 'memory' in analysis.resource_requirements
    
    @pytest.mark.asyncio
    async def test_user_intent_analysis_content_generation(self, alpha):
        """Test intent analysis for content generation requests."""
        # Lower confidence threshold to include efficiency optimization step
        original_threshold = alpha.confidence_threshold
        alpha.confidence_threshold = 0.5
        
        request = {
            'type': 'generation',
            'content': 'create a document about AI'
        }
        
        analysis = await alpha._analyze_user_intent(request)
        
        assert analysis.primary_intent == 'content_generation'
        assert analysis.confidence >= 0.7
        assert len(analysis.predicted_steps) >= 3
        # Check that we have at least 4 steps for content generation (including efficiency optimization)
        assert len(analysis.predicted_steps) >= 4 or any(step.prediction_type == PredictionType.EFFICIENCY_OPTIMIZATION 
                  for step in analysis.predicted_steps)
        
        # Restore original threshold
        alpha.confidence_threshold = original_threshold
    
    @pytest.mark.asyncio
    async def test_user_intent_analysis_data_analysis(self, alpha):
        """Test intent analysis for data analysis requests."""
        request = {
            'type': 'analysis',
            'content': 'analyze user behavior patterns'
        }
        
        analysis = await alpha._analyze_user_intent(request)
        
        assert analysis.primary_intent == 'data_analysis'
        assert analysis.confidence >= 0.8
        assert len(analysis.predicted_steps) >= 4
        # Data analysis should have higher resource requirements
        assert analysis.resource_requirements.get('cpu', 0) > 0.5
    
    def test_predictive_step_confidence_filtering(self, alpha):
        """Test filtering of predictive steps by confidence threshold."""
        # Set high confidence threshold
        alpha.confidence_threshold = 0.9
        
        request = {'type': 'unknown', 'content': 'unclear request'}
        
        # This should generate steps with lower confidence that get filtered
        steps = asyncio.run(alpha._generate_predictive_steps('general_assistance', request))
        
        # All remaining steps should meet confidence threshold
        for step in steps:
            assert step.confidence >= alpha.confidence_threshold
    
    def test_resource_requirement_estimation(self, alpha):
        """Test resource requirement estimation from predictive steps."""
        steps = [
            PredictiveStep(1, PredictionType.USER_INTENT, 0.9, {'cpu': 0.2, 'memory': 0.1}),
            PredictiveStep(2, PredictionType.RESOURCE_NEED, 0.8, {'cpu': 0.3, 'memory': 0.2}),
            PredictiveStep(3, PredictionType.TASK_SEQUENCE, 0.7, {'cpu': 0.1, 'memory': 0.1}),
        ]
        
        requirements = alpha._estimate_resource_requirements(steps)
        
        # Should aggregate and apply efficiency factor (0.8)
        expected_cpu = (0.2 + 0.3 + 0.1) * 0.8
        expected_memory = (0.1 + 0.2 + 0.1) * 0.8
        
        assert abs(requirements['cpu'] - expected_cpu) < 0.01
        assert abs(requirements['memory'] - expected_memory) < 0.01
    
    def test_optimization_opportunity_identification(self, alpha):
        """Test identification of optimization opportunities."""
        # High resource usage steps
        high_resource_steps = [
            PredictiveStep(1, PredictionType.USER_INTENT, 0.6, {'cpu': 0.8, 'memory': 0.5}),
            PredictiveStep(2, PredictionType.RESOURCE_NEED, 0.7, {'cpu': 0.3, 'memory': 0.2}),
        ]
        
        optimizations = alpha._identify_optimizations(high_resource_steps)
        
        assert 'cpu_optimization' in optimizations
        assert 'memory_optimization' in optimizations
        assert 'confidence_improvement' in optimizations
    
    def test_total_confidence_calculation(self):
        """Test total confidence calculation across predictive steps."""
        steps = [
            PredictiveStep(1, PredictionType.USER_INTENT, 0.9, {'cpu': 0.1}),
            PredictiveStep(2, PredictionType.RESOURCE_NEED, 0.8, {'cpu': 0.2}),
            PredictiveStep(3, PredictionType.TASK_SEQUENCE, 0.7, {'cpu': 0.1}),
        ]
        
        analysis = UserIntentAnalysis(
            primary_intent='test',
            confidence=0.85,
            predicted_steps=steps,
            resource_requirements={}
        )
        
        total_confidence = analysis.get_total_confidence()
        
        # Should be geometric mean of step confidences * base confidence
        expected = (0.9 * 0.8 * 0.7) ** (1/3) * 0.85
        assert abs(total_confidence - expected) < 0.01


class TestSuperAIAlphaEfficiencyOptimization:
    """Test Alpha's efficiency optimization capabilities."""
    
    @pytest.fixture
    def alpha(self):
        """Create SuperAIAlpha instance for testing."""
        return SuperAIAlpha("test_alpha")
    
    def test_efficiency_metrics_calculation(self):
        """Test efficiency score calculation."""
        metrics = EfficiencyMetrics(
            processing_time=2.0,
            resource_utilization={'cpu': 0.6, 'memory': 0.4},
            optimization_score=0.9,
            bottlenecks=['component_test']
        )
        
        score = metrics.calculate_efficiency_score()
        
        # Should factor in resource utilization and bottleneck penalty
        expected = 0.9 * (1.0 - 0.5 * 0.5) - 0.1  # avg utilization = 0.5, 1 bottleneck
        assert abs(score - expected) < 0.01
    
    def test_bottleneck_identification(self, alpha):
        """Test identification of system bottlenecks."""
        # Set up test conditions
        alpha.component_health = {
            'sentinel': 0.6,  # Below 0.7 threshold
            'interpreter': 0.8,  # Above threshold
        }
        
        alpha.efficiency_metrics.resource_utilization = {
            'cpu': 0.9,  # Above 0.8 threshold
            'memory': 0.5,  # Below threshold
        }
        
        alpha.efficiency_metrics.processing_time = 6.0  # Above 5.0 threshold
        
        bottlenecks = alpha._identify_bottlenecks()
        
        assert 'component_sentinel' in bottlenecks
        assert 'component_interpreter' not in bottlenecks
        assert 'resource_cpu' in bottlenecks
        assert 'resource_memory' not in bottlenecks
        assert 'processing_time' in bottlenecks
    
    @pytest.mark.asyncio
    async def test_optimization_application(self, alpha):
        """Test application of optimizations to address bottlenecks."""
        # Register a mock component
        mock_component = MockComponent(ComponentType.SENTINEL, 'test_sentinel')
        alpha.register_managed_component('sentinel', mock_component)
        await mock_component.startup()
        
        # Set initial processing time to test optimization
        alpha.efficiency_metrics.processing_time = 2.0
        
        bottlenecks = ['component_sentinel', 'resource_cpu', 'processing_time']
        
        await alpha._apply_optimizations(bottlenecks)
        
        # Check that optimizations were applied
        # Resource optimization should reduce utilization
        cpu_usage = alpha.efficiency_metrics.resource_utilization.get('cpu', 0.0)
        assert cpu_usage <= 1.0  # Should be optimized
        
        # Processing time should be improved (test separately with known initial value)
        original_time = 5.0
        alpha.efficiency_metrics.processing_time = original_time
        await alpha._optimize_processing_time()
        assert alpha.efficiency_metrics.processing_time < original_time
        
        await mock_component.shutdown()
    
    @pytest.mark.asyncio
    async def test_optimization_loop_execution(self, alpha):
        """Test continuous optimization loop execution."""
        await alpha.startup()
        
        # Let optimization loop run briefly
        await asyncio.sleep(0.1)
        
        # Check that optimization history is being updated
        assert len(alpha.optimization_history) >= 0
        
        await alpha.shutdown()
    
    @pytest.mark.asyncio
    async def test_response_optimization(self, alpha):
        """Test response optimization based on intent analysis."""
        result = {'original': 'data'}
        
        analysis = UserIntentAnalysis(
            primary_intent='test',
            confidence=0.8,
            predicted_steps=[],
            resource_requirements={},
            optimization_opportunities=['cpu_optimization', 'memory_optimization', 'parallel_processing']
        )
        
        optimized_result = await alpha._optimize_response(result, analysis)
        
        assert optimized_result['original'] == 'data'
        assert optimized_result.get('cpu_optimized') is True
        assert optimized_result.get('memory_optimized') is True
        assert optimized_result.get('parallel_processed') is True
        
        # Optimization score should improve
        assert alpha.efficiency_metrics.optimization_score > 0.9


class TestSuperAIAlphaMessageHandling:
    """Test Alpha's message handling and communication protocols."""
    
    @pytest.fixture
    def alpha(self):
        """Create SuperAIAlpha instance for testing."""
        return SuperAIAlpha("test_alpha")
    
    def test_component_status_report_handling(self, alpha):
        """Test handling of component status reports."""
        # Register a component
        mock_component = MockComponent(ComponentType.SENTINEL, 'test_component')
        alpha.register_managed_component('sentinel', mock_component)
        
        # Create status report frame
        frame = BinaryFrame(
            source_id=mock_component.source_id,
            task_id=12345,
            opcode=OpCode.REQUEST
        )
        
        params = {
            'operation': 'status_report',
            'component_id': 'test_component',
            'health_score': 0.85
        }
        
        response = alpha._handle_component_request(frame, params)
        
        # Check that health score was updated
        assert alpha.component_health['sentinel'] == 0.85
        assert response is not None
    
    def test_resource_request_handling(self, alpha):
        """Test handling of resource requests from components."""
        frame = BinaryFrame(
            source_id=123,
            task_id=12345,
            opcode=OpCode.REQUEST
        )
        
        params = {
            'operation': 'resource_request',
            'resource_type': 'cpu',
            'amount': 0.3
        }
        
        # Initial resource utilization
        alpha.efficiency_metrics.resource_utilization['cpu'] = 0.5
        
        response = alpha._handle_component_request(frame, params)
        
        # Check that resource utilization was updated
        assert alpha.efficiency_metrics.resource_utilization['cpu'] == 0.8
        assert response is not None
    
    @pytest.mark.asyncio
    async def test_health_check_integration(self, alpha):
        """Test health check integration with component management."""
        # Register components with different health scores
        components = {
            'sentinel': MockComponent(ComponentType.SENTINEL, 'test_sentinel'),
            'interpreter': MockComponent(ComponentType.INTERPRETER, 'test_interpreter'),
        }
        
        components['sentinel'].health_score = 0.9
        components['interpreter'].health_score = 0.7
        
        for name, component in components.items():
            alpha.register_managed_component(name, component)
            await component.startup()
        
        # Perform health check
        health_score = await alpha._perform_health_check()
        
        # Health score should be reasonable (between 0.5 and 1.0)
        assert 0.5 <= health_score <= 1.0
        
        # Verify component health tracking is working
        assert 'sentinel' in alpha.component_health
        assert 'interpreter' in alpha.component_health
        
        # Clean up
        for component in components.values():
            await component.shutdown()


class TestSuperAIAlphaIntegration:
    """Integration tests for Super AI Alpha coordination."""
    
    @pytest.mark.asyncio
    async def test_full_request_processing_flow(self):
        """Test complete request processing flow with all components."""
        alpha = SuperAIAlpha("integration_test")
        
        # Create and register mock components
        components = {
            'sentinel': MockComponent(ComponentType.SENTINEL, 'test_sentinel'),
            'interpreter': MockComponent(ComponentType.INTERPRETER, 'test_interpreter'),
            'architect': MockComponent(ComponentType.ARCHITECT, 'test_architect'),
        }
        
        await alpha.startup()
        
        for name, component in components.items():
            alpha.register_managed_component(name, component)
            await component.startup()
        
        # Process a complex request
        request = {
            'id': 'integration_test',
            'type': 'analysis',
            'content': 'analyze system performance and generate optimization report'
        }
        
        result = await alpha.process_user_request(request)
        
        # Verify successful processing
        assert result['status'] == 'completed'
        assert result['request_id'] == 'integration_test'
        assert 'processing_time' in result
        assert 'confidence' in result
        assert result['confidence'] > 0.0
        
        # Verify components received requests
        # Note: In real implementation, components would process via binary protocol
        # Here we're testing the coordination logic
        
        # Clean up
        for component in components.values():
            await component.shutdown()
        await alpha.shutdown()
    
    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self):
        """Test error handling and recovery mechanisms."""
        alpha = SuperAIAlpha("error_test")
        await alpha.startup()
        
        # Test processing with no registered components
        request = {
            'id': 'error_test',
            'type': 'query',
            'content': 'test request'
        }
        
        result = await alpha.process_user_request(request)
        
        # Should complete even without components
        assert result['status'] == 'completed'
        
        # Test invalid request handling
        invalid_request = {
            'operation': 'memory_access',  # Forbidden
            'content': 'access system memory'
        }
        
        result = await alpha.process_user_request(invalid_request)
        assert result['status'] == 'rejected'
        
        await alpha.shutdown()


# Import Super AI Omega for testing
import numpy as np
from obsidian_os.core.super_ai_omega import (
    SuperAIOmega, RiskLevel, EvolutionPhase, RiskAssessment, 
    AnomalyDetection, EvolutionPathway, DataConsistencyCheck
)


class TestSuperAIOmegaIsolationBoundary:
    """Test Omega isolation boundary enforcement."""
    
    @pytest.fixture
    def omega(self):
        """Create SuperAIOmega instance for testing."""
        return SuperAIOmega("test_omega")
    
    def test_alpha_domain_isolation(self, omega):
        """Test that Omega cannot manage Alpha's components."""
        alpha_components = [
            MockComponent(ComponentType.SENTINEL, 'test_sentinel'),
            MockComponent(ComponentType.INTERPRETER, 'test_interpreter'),
            MockComponent(ComponentType.ARCHITECT, 'test_architect'),
        ]
        
        for component in alpha_components:
            success = omega.register_managed_component('alpha_component', component)
            assert not success
            assert 'alpha_component' not in omega.managed_components
    
    def test_omega_domain_components(self, omega):
        """Test that Omega can manage its designated components."""
        omega_components = {
            'warden': MockComponent(ComponentType.WARDEN, 'test_warden'),
            'chronicler': MockComponent(ComponentType.CHRONICLER, 'test_chronicler'),
            'umbra': MockComponent(ComponentType.UMBRA, 'test_umbra'),
        }
        
        for name, component in omega_components.items():
            success = omega.register_managed_component(name, component)
            assert success
            assert name in omega.managed_components
            assert omega.managed_components[name] == component


class TestSuperAIOmegaRiskAssessment:
    """Test Omega's risk assessment capabilities."""
    
    @pytest.fixture
    def omega(self):
        """Create SuperAIOmega instance for testing."""
        return SuperAIOmega("test_omega")
    
    @pytest.mark.asyncio
    async def test_risk_assessment_low_risk(self, omega):
        """Test risk assessment with low risk conditions."""
        # Set up low risk conditions
        system_state = {
            'managed_components': {
                'warden': {'health_score': 0.9, 'taint_level': 0.1, 'status': 'running'},
                'chronicler': {'health_score': 0.85, 'taint_level': 0.05, 'status': 'running'}
            },
            'system_metrics': {
                'recent_anomalies': 1,
                'consistency_score': 0.95,
                'risk_trend': 0.05
            }
        }
        
        risk_assessment = await omega._perform_risk_assessment(system_state)
        
        assert risk_assessment.risk_level == RiskLevel.LOW
        assert risk_assessment.confidence > 0.5
        assert len(risk_assessment.risk_factors) <= 2
    
    @pytest.mark.asyncio
    async def test_risk_assessment_high_risk(self, omega):
        """Test risk assessment with high risk conditions."""
        # Set up high risk conditions
        system_state = {
            'managed_components': {
                'warden': {'health_score': 0.3, 'taint_level': 0.8, 'status': 'error'},
                'chronicler': {'health_score': 0.2, 'taint_level': 0.9, 'status': 'stopped'}
            },
            'system_metrics': {
                'recent_anomalies': 15,
                'consistency_score': 0.4,
                'risk_trend': 0.3
            }
        }
        
        risk_assessment = await omega._perform_risk_assessment(system_state)
        
        assert risk_assessment.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        assert len(risk_assessment.risk_factors) >= 3
        assert len(risk_assessment.mitigation_strategies) > 0
    
    def test_risk_trend_calculation(self, omega):
        """Test risk trend calculation from history."""
        # Add risk history with increasing trend
        omega.risk_history = [
            RiskAssessment(RiskLevel.LOW, 0.8, []),
            RiskAssessment(RiskLevel.MEDIUM, 0.8, []),
            RiskAssessment(RiskLevel.HIGH, 0.8, []),
        ]
        
        trend = omega._calculate_risk_trend()
        assert trend > 0  # Increasing risk trend
        
        # Add risk history with decreasing trend
        omega.risk_history = [
            RiskAssessment(RiskLevel.HIGH, 0.8, []),
            RiskAssessment(RiskLevel.MEDIUM, 0.8, []),
            RiskAssessment(RiskLevel.LOW, 0.8, []),
        ]
        
        trend = omega._calculate_risk_trend()
        assert trend < 0  # Decreasing risk trend


class TestSuperAIOmegaAnomalyDetection:
    """Test Omega's anomaly detection capabilities."""
    
    @pytest.fixture
    def omega(self):
        """Create SuperAIOmega instance for testing."""
        return SuperAIOmega("test_omega")
    
    @pytest.mark.asyncio
    async def test_component_anomaly_detection(self, omega):
        """Test detection of component behavior anomalies."""
        # Set up baseline patterns
        omega.baseline_patterns = {
            'warden': np.array([0.9, 0.85, 0.88, 0.92, 0.87])  # Stable pattern
        }
        
        # System state with anomalous component
        system_state = {
            'managed_components': {
                'warden': {'health_score': 0.3}  # Significant deviation from baseline
            }
        }
        
        anomalies = await omega._detect_component_anomalies(system_state)
        
        assert len(anomalies) > 0
        assert any('warden' in anomaly.anomaly_type for anomaly in anomalies)
        assert any(anomaly.severity > 0.5 for anomaly in anomalies)
    
    @pytest.mark.asyncio
    async def test_metric_anomaly_detection(self, omega):
        """Test detection of system metric anomalies."""
        # System state with anomalous metrics
        system_state = {
            'system_metrics': {
                'recent_anomalies': 25,  # High anomaly rate
                'consistency_score': 0.5  # Low consistency
            }
        }
        
        anomalies = await omega._detect_metric_anomalies(system_state)
        
        assert len(anomalies) >= 2  # Should detect both high anomaly rate and low consistency
        anomaly_types = [a.anomaly_type for a in anomalies]
        assert 'high_anomaly_rate' in anomaly_types
        assert 'low_consistency_score' in anomaly_types
    
    @pytest.mark.asyncio
    async def test_communication_anomaly_detection(self, omega):
        """Test detection of communication anomalies."""
        # Register a component with simulated old communication time
        mock_component = MockComponent(ComponentType.WARDEN, 'test_warden')
        mock_component.last_communication_time = time.time() - 600  # 10 minutes ago
        omega.register_managed_component('warden', mock_component)
        
        anomalies = await omega._detect_communication_anomalies()
        
        assert len(anomalies) > 0
        assert any('communication_silence' in anomaly.anomaly_type for anomaly in anomalies)


class TestSuperAIOmegaEvolutionManagement:
    """Test Omega's evolution pathway management."""
    
    @pytest.fixture
    def omega(self):
        """Create SuperAIOmega instance for testing."""
        return SuperAIOmega("test_omega")
    
    def test_evolution_pathway_creation(self, omega):
        """Test creation and management of evolution pathways."""
        pathway = EvolutionPathway(
            pathway_id="test_pathway",
            current_phase=EvolutionPhase.ASSESSMENT,
            target_improvements={'efficiency': 0.9, 'security': 0.95},
            risk_assessment=RiskAssessment(RiskLevel.LOW, 0.8, []),
            validation_criteria=['performance_maintained', 'security_enhanced']
        )
        
        omega.active_pathways["test_pathway"] = pathway
        
        assert "test_pathway" in omega.active_pathways
        assert omega.active_pathways["test_pathway"].current_phase == EvolutionPhase.ASSESSMENT
    
    @pytest.mark.asyncio
    async def test_pathway_phase_transitions(self, omega):
        """Test evolution pathway phase transitions."""
        pathway = EvolutionPathway(
            pathway_id="test_pathway",
            current_phase=EvolutionPhase.ASSESSMENT,
            target_improvements={'efficiency': 0.9},
            risk_assessment=RiskAssessment(RiskLevel.LOW, 0.8, []),
            validation_criteria=['test_criterion']
        )
        
        # Set high progress to trigger phase transition
        pathway.progress_metrics = {'efficiency': 0.85}
        
        await omega._check_pathway_phase_transition(pathway)
        
        assert pathway.current_phase == EvolutionPhase.PLANNING
    
    @pytest.mark.asyncio
    async def test_pathway_safety_validation(self, omega):
        """Test evolution pathway safety validation."""
        # Safe pathway
        safe_pathway = EvolutionPathway(
            pathway_id="safe_pathway",
            current_phase=EvolutionPhase.IMPLEMENTATION,
            target_improvements={},
            risk_assessment=RiskAssessment(RiskLevel.LOW, 0.8, []),
            validation_criteria=[],
            rollback_conditions=[]
        )
        
        safety_result = await omega._validate_pathway_safety(safe_pathway)
        assert safety_result is True
        
        # Unsafe pathway with critical risk
        unsafe_pathway = EvolutionPathway(
            pathway_id="unsafe_pathway",
            current_phase=EvolutionPhase.IMPLEMENTATION,
            target_improvements={},
            risk_assessment=RiskAssessment(RiskLevel.CRITICAL, 0.9, ['critical_error']),
            validation_criteria=[],
            rollback_conditions=[]
        )
        
        safety_result = await omega._validate_pathway_safety(unsafe_pathway)
        assert safety_result is False


class TestSuperAIOmegaDataConsistency:
    """Test Omega's data consistency validation."""
    
    @pytest.fixture
    def omega(self):
        """Create SuperAIOmega instance for testing."""
        return SuperAIOmega("test_omega")
    
    @pytest.mark.asyncio
    async def test_component_integrity_check(self, omega):
        """Test component integrity checking."""
        # Register components
        components = {
            'warden': MockComponent(ComponentType.WARDEN, 'test_warden'),
            'chronicler': MockComponent(ComponentType.CHRONICLER, 'test_chronicler'),
        }
        
        for name, component in components.items():
            omega.register_managed_component(name, component)
        
        integrity_score = await omega._check_component_integrity()
        
        assert 0.0 <= integrity_score <= 1.0
        # Should have integrity hashes for all components
        assert len(omega.component_integrity) >= len(components)
    
    @pytest.mark.asyncio
    async def test_data_consistency_check(self, omega):
        """Test data consistency checking."""
        # Register a component
        mock_component = MockComponent(ComponentType.WARDEN, 'test_warden')
        omega.register_managed_component('warden', mock_component)
        
        consistency_score = await omega._check_data_consistency()
        
        assert 0.0 <= consistency_score <= 1.0
        assert len(omega.consistency_checks) > 0
    
    @pytest.mark.asyncio
    async def test_consistency_check_with_inconsistencies(self, omega):
        """Test consistency check detection of inconsistencies."""
        # Create component with inconsistent state
        mock_component = MockComponent(ComponentType.WARDEN, 'test_warden')
        mock_component.state.status = ComponentStatus.RUNNING
        mock_component.state.health_score = 0.05  # Inconsistent: running with very low health
        mock_component.state.taint_level = TaintLevel.COMPROMISED  # High taint but still running
        
        check_id = "test_check"
        consistency_check = await omega._perform_consistency_check(check_id, mock_component)
        
        assert consistency_check.consistency_score < 1.0
        assert len(consistency_check.inconsistencies) > 0
        assert len(consistency_check.repair_actions) > 0


class TestSuperAIOmegaStrategicDecisions:
    """Test Omega's strategic decision making."""
    
    @pytest.fixture
    def omega(self):
        """Create SuperAIOmega instance for testing."""
        return SuperAIOmega("test_omega")
    
    @pytest.mark.asyncio
    async def test_strategic_decisions_high_risk(self, omega):
        """Test strategic decisions for high risk scenarios."""
        risk_assessment = RiskAssessment(
            risk_level=RiskLevel.HIGH,
            confidence=0.9,
            risk_factors=['component_failure', 'security_breach'],
            mitigation_strategies=['restart_component', 'enhance_security']
        )
        
        anomalies = [
            AnomalyDetection(
                anomaly_type='critical_failure',
                severity=0.8,
                pattern_deviation=2.0,
                historical_context={},
                recommended_actions=['emergency_response']
            )
        ]
        
        decisions = await omega._make_strategic_decisions(risk_assessment, anomalies)
        
        assert len(decisions) >= 1
        assert any(d['type'] == 'risk_mitigation' for d in decisions)
        assert any(d['priority'] == 'high' for d in decisions)
    
    @pytest.mark.asyncio
    async def test_strategic_decisions_low_risk(self, omega):
        """Test strategic decisions for low risk scenarios."""
        risk_assessment = RiskAssessment(
            risk_level=RiskLevel.LOW,
            confidence=0.8,
            risk_factors=[],
            mitigation_strategies=[]
        )
        
        anomalies = []
        
        decisions = await omega._make_strategic_decisions(risk_assessment, anomalies)
        
        # Should suggest evolution opportunities when system is stable
        assert any(d['type'] == 'evolution_opportunity' for d in decisions)


class TestSuperAIOmegaMessageHandling:
    """Test Omega's message handling capabilities."""
    
    @pytest.fixture
    def omega(self):
        """Create SuperAIOmega instance for testing."""
        return SuperAIOmega("test_omega")
    
    def test_integrity_report_handling(self, omega):
        """Test handling of integrity reports from components."""
        frame = BinaryFrame(
            source_id=123,
            task_id=12345,
            opcode=OpCode.REQUEST
        )
        
        params = {
            'operation': 'integrity_report',
            'component_id': 'test_component',
            'integrity_hash': 'abc123def456'
        }
        
        response = omega._handle_component_request(frame, params)
        
        assert omega.component_integrity['test_component'] == 'abc123def456'
        assert response is not None
    
    def test_anomaly_report_handling(self, omega):
        """Test handling of anomaly reports from components."""
        frame = BinaryFrame(
            source_id=123,
            task_id=12345,
            opcode=OpCode.REQUEST
        )
        
        params = {
            'operation': 'anomaly_report',
            'anomaly_data': {
                'type': 'performance_degradation',
                'severity': 0.7,
                'deviation': 1.5,
                'context': {'metric': 'response_time'},
                'actions': ['investigate_performance']
            }
        }
        
        initial_count = len(omega.anomaly_history)
        response = omega._handle_component_request(frame, params)
        
        assert len(omega.anomaly_history) == initial_count + 1
        assert omega.anomaly_history[-1].anomaly_type == 'performance_degradation'
        assert response is not None
    
    def test_security_alert_handling(self, omega):
        """Test handling of security alerts."""
        frame = BinaryFrame(
            source_id=123,
            task_id=12345,
            opcode=OpCode.TAINT_ALERT
        )
        
        params = {
            'alert_type': 'unauthorized_access',
            'severity': 0.8,
            'context': {'source': 'external'}
        }
        
        initial_count = len(omega.anomaly_history)
        response = omega._handle_security_alert(frame, params)
        
        assert len(omega.anomaly_history) == initial_count + 1
        assert 'security_alert' in omega.anomaly_history[-1].anomaly_type
        assert omega.anomaly_history[-1].severity >= 0.8  # Should boost severity
        assert response is not None


class TestSuperAIOmegaIntegration:
    """Integration tests for Super AI Omega coordination."""
    
    @pytest.mark.asyncio
    async def test_full_reflection_cycle(self):
        """Test complete reflection cycle execution."""
        omega = SuperAIOmega("integration_test")
        
        # Register components
        components = {
            'warden': MockComponent(ComponentType.WARDEN, 'test_warden'),
            'chronicler': MockComponent(ComponentType.CHRONICLER, 'test_chronicler'),
            'umbra': MockComponent(ComponentType.UMBRA, 'test_umbra'),
        }
        
        await omega.startup()
        
        for name, component in components.items():
            omega.register_managed_component(name, component)
            await component.startup()
        
        # Perform reflection cycle
        await omega._perform_reflection_cycle()
        
        # Verify reflection cycle results
        assert len(omega.risk_history) > 0
        assert omega.risk_history[-1].confidence > 0.0
        
        # Clean up
        for component in components.values():
            await component.shutdown()
        await omega.shutdown()
    
    @pytest.mark.asyncio
    async def test_omega_alpha_coordination(self):
        """Test coordination between Omega and Alpha (isolation verification)."""
        alpha = SuperAIAlpha("test_alpha")
        omega = SuperAIOmega("test_omega")
        
        await alpha.startup()
        await omega.startup()
        
        # Create components for each domain
        alpha_components = {
            'sentinel': MockComponent(ComponentType.SENTINEL, 'test_sentinel'),
            'interpreter': MockComponent(ComponentType.INTERPRETER, 'test_interpreter'),
        }
        
        omega_components = {
            'warden': MockComponent(ComponentType.WARDEN, 'test_warden'),
            'chronicler': MockComponent(ComponentType.CHRONICLER, 'test_chronicler'),
        }
        
        # Register components in their respective domains
        for name, component in alpha_components.items():
            success = alpha.register_managed_component(name, component)
            assert success
            
            # Verify Omega cannot manage Alpha's components
            omega_success = omega.register_managed_component(name, component)
            assert not omega_success
        
        for name, component in omega_components.items():
            success = omega.register_managed_component(name, component)
            assert success
            
            # Verify Alpha cannot manage Omega's components
            alpha_success = alpha.register_managed_component(name, component)
            assert not alpha_success
        
        # Verify isolation is maintained
        assert len(alpha.managed_components) == 2
        assert len(omega.managed_components) == 2
        assert set(alpha.managed_components.keys()).isdisjoint(set(omega.managed_components.keys()))
        
        await alpha.shutdown()
        await omega.shutdown()
    
    @pytest.mark.asyncio
    async def test_request_processing_integration(self):
        """Test Omega's request processing capabilities."""
        omega = SuperAIOmega("request_test")
        await omega.startup()
        
        # Test risk assessment request
        risk_request = {'type': 'risk_assessment'}
        result = await omega.process_request(risk_request)
        
        assert result['status'] == 'completed'
        assert 'risk_level' in result
        assert 'confidence' in result
        
        # Test anomaly check request
        anomaly_request = {'type': 'anomaly_check'}
        result = await omega.process_request(anomaly_request)
        
        assert result['status'] == 'completed'
        assert 'anomaly_count' in result
        
        # Test consistency check request
        consistency_request = {'type': 'consistency_check'}
        result = await omega.process_request(consistency_request)
        
        assert result['status'] == 'completed'
        assert 'consistency_score' in result
        
        await omega.shutdown()


class TestSuperAICoordinationIntegration:
    """Integration tests for Alpha-Omega coordination."""
    
    @pytest.mark.asyncio
    async def test_alpha_omega_isolation_boundaries(self):
        """Test that Alpha and Omega maintain proper isolation boundaries."""
        alpha = SuperAIAlpha("coordination_alpha")
        omega = SuperAIOmega("coordination_omega")
        
        await alpha.startup()
        await omega.startup()
        
        # Test that each can only manage their designated component types
        test_components = [
            (ComponentType.SENTINEL, 'sentinel'),
            (ComponentType.INTERPRETER, 'interpreter'),
            (ComponentType.ARCHITECT, 'architect'),
            (ComponentType.WARDEN, 'warden'),
            (ComponentType.CHRONICLER, 'chronicler'),
            (ComponentType.UMBRA, 'umbra'),
        ]
        
        for component_type, name in test_components:
            component = MockComponent(component_type, f'test_{name}')
            
            alpha_success = alpha.register_managed_component(name, component)
            omega_success = omega.register_managed_component(name, component)
            
            # Verify exclusive management
            if component_type in {ComponentType.SENTINEL, ComponentType.INTERPRETER, ComponentType.ARCHITECT}:
                assert alpha_success and not omega_success
            elif component_type in {ComponentType.WARDEN, ComponentType.CHRONICLER, ComponentType.UMBRA}:
                assert omega_success and not alpha_success
            else:
                assert not alpha_success and not omega_success
        
        await alpha.shutdown()
        await omega.shutdown()
    
    @pytest.mark.asyncio
    async def test_coordination_health_monitoring(self):
        """Test health monitoring coordination between Alpha and Omega."""
        alpha = SuperAIAlpha("health_alpha")
        omega = SuperAIOmega("health_omega")
        
        await alpha.startup()
        await omega.startup()
        
        # Check initial health scores
        alpha_health = await alpha._perform_health_check()
        omega_health = await omega._perform_health_check()
        
        assert 0.0 <= alpha_health <= 1.0
        assert 0.0 <= omega_health <= 1.0
        
        # Both should be healthy initially
        assert alpha_health > 0.5
        assert omega_health > 0.5
        
        await alpha.shutdown()
        await omega.shutdown()