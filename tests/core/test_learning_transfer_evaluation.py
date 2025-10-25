"""
Tests for Learning Transfer Evaluation System.

Tests meta-learning and federated updates evaluation, safe generalization,
catastrophic forgetting prevention, continuous improvement mechanisms,
and knowledge transfer between specialized AI components.
"""

import asyncio
import json
import pytest
import time
from unittest.mock import Mock, patch, AsyncMock

from obsidian_os.core.learning_transfer_evaluation import (
    LearningTransferEvaluationSystem,
    TransferEvaluationType,
    GeneralizationMetric,
    ForgettingDetectionMethod,
    TransferEvaluationConfig,
    FederatedUpdateSession,
    ComponentKnowledgeState
)
from obsidian_os.core.evolution_pipeline import SandboxedEnvironment, SafetyConstraint
from obsidian_os.core.meta_learning_system import MetaLearningResult, MetaLearningAlgorithm
from obsidian_os.security.cryptography import CryptographicKeyManager


class TestLearningTransferEvaluationSystem:
    """Test suite for learning transfer evaluation system."""
    
    @pytest.fixture
    def sandbox(self):
        """Create a mock sandboxed environment."""
        sandbox = Mock(spec=SandboxedEnvironment)
        sandbox.execute_code = AsyncMock()
        return sandbox
    
    @pytest.fixture
    def key_manager(self):
        """Create a mock cryptographic key manager."""
        return Mock(spec=CryptographicKeyManager)
    
    @pytest.fixture
    def evaluation_system(self, sandbox, key_manager):
        """Create learning transfer evaluation system."""
        return LearningTransferEvaluationSystem(sandbox, key_manager)
    
    @pytest.fixture
    def sample_meta_learning_results(self):
        """Create sample meta-learning results."""
        return [
            MetaLearningResult(
                algorithm=MetaLearningAlgorithm.MAML,
                performance_metrics={'avg_task_accuracy': 0.85, 'meta_loss': 0.15},
                adaptation_steps=5,
                meta_loss=0.15,
                task_losses=[0.2, 0.15, 0.12, 0.1, 0.08],
                adaptation_time=120.0,
                model_parameters={'weights': [1, 2, 3], 'biases': [0.1, 0.2]}
            ),
            MetaLearningResult(
                algorithm=MetaLearningAlgorithm.REPTILE,
                performance_metrics={'avg_task_accuracy': 0.82, 'meta_loss': 0.18},
                adaptation_steps=10,
                meta_loss=0.18,
                task_losses=[0.25, 0.2, 0.18, 0.15, 0.12],
                adaptation_time=180.0,
                model_parameters={'weights': [1.1, 2.1, 3.1], 'biases': [0.11, 0.21]}
            )
        ]
    
    @pytest.fixture
    def sample_federated_sessions(self):
        """Create sample federated learning sessions."""
        return [
            FederatedUpdateSession(
                session_id="session_1",
                node_id="node_1",
                local_updates={'gradient_norm': 0.1, 'learning_rate': 0.01},
                performance_metrics={'accuracy': 0.78, 'loss': 0.22},
                data_distribution={'class_0': 0.4, 'class_1': 0.6},
                timestamp=time.time()
            ),
            FederatedUpdateSession(
                session_id="session_2",
                node_id="node_2",
                local_updates={'gradient_norm': 0.12, 'learning_rate': 0.01},
                performance_metrics={'accuracy': 0.81, 'loss': 0.19},
                data_distribution={'class_0': 0.5, 'class_1': 0.5},
                timestamp=time.time() + 60
            ),
            FederatedUpdateSession(
                session_id="session_3",
                node_id="node_1",
                local_updates={'gradient_norm': 0.08, 'learning_rate': 0.01},
                performance_metrics={'accuracy': 0.83, 'loss': 0.17},
                data_distribution={'class_0': 0.45, 'class_1': 0.55},
                timestamp=time.time() + 120
            )
        ]
    
    @pytest.fixture
    def evaluation_config(self):
        """Create evaluation configuration."""
        return TransferEvaluationConfig(
            evaluation_type=TransferEvaluationType.FORWARD_TRANSFER,
            source_tasks=['task_1', 'task_2'],
            target_tasks=['task_3', 'task_4'],
            evaluation_metrics=[
                GeneralizationMetric.ACCURACY_RETENTION,
                GeneralizationMetric.PERFORMANCE_STABILITY
            ],
            forgetting_detection=[
                ForgettingDetectionMethod.PERFORMANCE_DEGRADATION,
                ForgettingDetectionMethod.FEATURE_DRIFT
            ],
            safety_thresholds={'min_accuracy_retention': 0.8},
            session_count=3,
            node_count=2
        )
    
    @pytest.mark.asyncio
    async def test_meta_learning_transfer_evaluation(self, evaluation_system, evaluation_config, 
                                                   sample_meta_learning_results, sandbox):
        """Test meta-learning transfer evaluation."""
        # Mock sandbox responses
        sandbox.execute_code.side_effect = [
            # Forward transfer evaluation
            (True, "FORWARD_TRANSFER:{\"task_1\": 0.85, \"task_2\": 0.82}", {}),
            # Backward transfer evaluation
            (True, "BACKWARD_TRANSFER:{\"task_1\": 0.88, \"task_2\": 0.86}", {}),
            # Generalization metrics
            (True, "GENERALIZATION_METRICS:{\"accuracy_retention\": 0.85, \"performance_stability\": 0.82, \"domain_adaptation\": 0.78, \"task_similarity_robustness\": 0.80, \"distribution_shift_tolerance\": 0.77}", {}),
            # Forgetting detection
            (True, "FORGETTING_DETECTION:{\"forgetting_detected\": false, \"forgetting_severity\": 0.05, \"indicators\": [0.03, 0.05]}", {})
        ]
        
        result = await evaluation_system.evaluate_meta_learning_transfer(
            evaluation_config, sample_meta_learning_results
        )
        
        assert result.success
        assert not result.forgetting_detected
        assert result.forgetting_severity == 0.05
        assert result.transfer_scores['forward_transfer'] > 0.8
        assert result.transfer_scores['backward_transfer'] > 0.8
        assert GeneralizationMetric.ACCURACY_RETENTION in result.generalization_metrics
        assert len(result.safety_violations) == 0
    
    @pytest.mark.asyncio
    async def test_federated_updates_evaluation(self, evaluation_system, evaluation_config,
                                              sample_federated_sessions, sandbox):
        """Test federated learning updates evaluation."""
        # Mock sandbox responses
        sandbox.execute_code.side_effect = [
            # Cross-node transfer
            (True, "CROSS_NODE_TRANSFER:0.78", {}),
            # Session continuity
            (True, "SESSION_CONTINUITY:0.85", {}),
            # Convergence metrics
            (True, "CONVERGENCE_METRICS:{\"convergence_rate\": 0.82, \"stability\": 0.88}", {}),
            # Distribution shift effects
            (True, "DISTRIBUTION_SHIFT:0.75", {}),
            # Privacy preservation
            (True, "PRIVACY_PRESERVATION:0.92", {})
        ]
        
        result = await evaluation_system.evaluate_federated_updates(
            evaluation_config, sample_federated_sessions
        )
        
        assert result.success
        assert not result.forgetting_detected
        assert result.transfer_scores['cross_node_transfer'] == 0.78
        assert result.transfer_scores['session_continuity'] == 0.85
        assert result.transfer_scores['privacy_preservation'] == 0.92
        assert len(result.safety_violations) == 0
    
    @pytest.mark.asyncio
    async def test_component_knowledge_transfer_evaluation(self, evaluation_system, evaluation_config, sandbox):
        """Test component knowledge transfer evaluation."""
        # Mock sandbox responses for component state updates
        component_responses = []
        for comp_id in ['sentinel', 'interpreter', 'architect', 'warden', 'chronicler', 'umbra']:
            component_state = {
                'component_id': comp_id,
                'knowledge_representation': {'feature_vectors': [[1, 2], [3, 4]]},
                'performance_metrics': {'accuracy': 0.8, 'specialization_score': 0.85},
                'specialization_score': 0.85,
                'transfer_capability': {other: 0.7 for other in ['sentinel', 'interpreter', 'architect', 'warden', 'chronicler', 'umbra'] if other != comp_id},
                'last_updated': time.time()
            }
            component_responses.append((True, f"COMPONENT_STATE:{json.dumps(component_state)}", {}))
        
        # Add complementarity evaluation response
        component_responses.append((True, "COMPLEMENTARITY:{\"sentinel\": 0.75, \"interpreter\": 0.78, \"architect\": 0.72, \"warden\": 0.80, \"chronicler\": 0.76, \"umbra\": 0.74}", {}))
        
        # Add interference detection response
        component_responses.append((True, "INTERFERENCE_DETECTION:false", {}))
        
        sandbox.execute_code.side_effect = component_responses
        
        result = await evaluation_system.evaluate_component_knowledge_transfer(evaluation_config)
        
        assert result.success
        assert not result.forgetting_detected
        assert 'inter_component_transfer' in result.transfer_scores
        assert 'specialization_preservation' in result.transfer_scores
        assert 'knowledge_complementarity' in result.transfer_scores
        assert len(result.component_transfer_matrix) > 0
    
    @pytest.mark.asyncio
    async def test_catastrophic_forgetting_detection(self, evaluation_system, evaluation_config,
                                                   sample_meta_learning_results, sandbox):
        """Test catastrophic forgetting detection."""
        # Mock sandbox responses with forgetting detected
        sandbox.execute_code.side_effect = [
            # Forward transfer evaluation
            (True, "FORWARD_TRANSFER:{\"task_1\": 0.65, \"task_2\": 0.62}", {}),
            # Backward transfer evaluation
            (True, "BACKWARD_TRANSFER:{\"task_1\": 0.58, \"task_2\": 0.55}", {}),
            # Generalization metrics
            (True, "GENERALIZATION_METRICS:{\"accuracy_retention\": 0.65, \"performance_stability\": 0.60, \"domain_adaptation\": 0.58, \"task_similarity_robustness\": 0.62, \"distribution_shift_tolerance\": 0.59}", {}),
            # Forgetting detection - high severity
            (True, "FORGETTING_DETECTION:{\"forgetting_detected\": true, \"forgetting_severity\": 0.25, \"indicators\": [0.20, 0.25]}", {})
        ]
        
        result = await evaluation_system.evaluate_meta_learning_transfer(
            evaluation_config, sample_meta_learning_results
        )
        
        assert not result.success  # Should fail due to forgetting
        assert result.forgetting_detected
        assert result.forgetting_severity == 0.25
        assert len(result.safety_violations) > 0
        assert any("forgetting" in violation.lower() for violation in result.safety_violations)
    
    @pytest.mark.asyncio
    async def test_safety_threshold_violations(self, evaluation_system, sample_meta_learning_results, sandbox):
        """Test safety threshold violations."""
        # Create config with strict thresholds
        strict_config = TransferEvaluationConfig(
            evaluation_type=TransferEvaluationType.FORWARD_TRANSFER,
            source_tasks=['task_1'],
            target_tasks=['task_2'],
            evaluation_metrics=[GeneralizationMetric.ACCURACY_RETENTION],
            forgetting_detection=[ForgettingDetectionMethod.PERFORMANCE_DEGRADATION],
            safety_thresholds={
                'min_accuracy_retention': 0.95,  # Very strict
                'min_transfer_efficiency': 0.90,  # Very strict
                'max_forgetting_severity': 0.05   # Very strict
            }
        )
        
        # Mock sandbox responses with mediocre performance
        sandbox.execute_code.side_effect = [
            (True, "FORWARD_TRANSFER:{\"task_1\": 0.75}", {}),
            (True, "BACKWARD_TRANSFER:{\"task_1\": 0.80}", {}),
            (True, "GENERALIZATION_METRICS:{\"accuracy_retention\": 0.80, \"performance_stability\": 0.75, \"domain_adaptation\": 0.70, \"task_similarity_robustness\": 0.72, \"distribution_shift_tolerance\": 0.68}", {}),
            (True, "FORGETTING_DETECTION:{\"forgetting_detected\": false, \"forgetting_severity\": 0.08, \"indicators\": [0.06, 0.08]}", {})
        ]
        
        result = await evaluation_system.evaluate_meta_learning_transfer(
            strict_config, sample_meta_learning_results
        )
        
        assert not result.success
        assert len(result.safety_violations) > 0
        # Should have violations for accuracy retention and transfer efficiency
        assert any("accuracy retention" in violation.lower() for violation in result.safety_violations)
        assert any("transfer efficiency" in violation.lower() for violation in result.safety_violations)
    
    def test_evaluation_config_creation(self, evaluation_system):
        """Test evaluation configuration creation."""
        config = evaluation_system.create_evaluation_config(
            evaluation_type=TransferEvaluationType.CROSS_DOMAIN_TRANSFER,
            source_tasks=['vision_task'],
            target_tasks=['nlp_task'],
            session_count=10,
            node_count=5
        )
        
        assert config.evaluation_type == TransferEvaluationType.CROSS_DOMAIN_TRANSFER
        assert config.source_tasks == ['vision_task']
        assert config.target_tasks == ['nlp_task']
        assert config.session_count == 10
        assert config.node_count == 5
        assert len(config.evaluation_metrics) > 0
        assert len(config.forgetting_detection) > 0
    
    def test_federated_session_registration(self, evaluation_system, sample_federated_sessions):
        """Test federated session registration."""
        for session in sample_federated_sessions:
            evaluation_system.register_federated_session(session)
        
        assert len(evaluation_system.federated_sessions) == 2  # Two unique nodes
        assert len(evaluation_system.federated_sessions['node_1']) == 2  # Two sessions for node_1
        assert len(evaluation_system.federated_sessions['node_2']) == 1  # One session for node_2
    
    @pytest.mark.asyncio
    async def test_evaluation_statistics(self, evaluation_system, evaluation_config,
                                       sample_meta_learning_results, sandbox):
        """Test evaluation statistics collection."""
        # Mock successful evaluation
        sandbox.execute_code.side_effect = [
            (True, "FORWARD_TRANSFER:{\"task_1\": 0.85, \"task_2\": 0.82}", {}),
            (True, "BACKWARD_TRANSFER:{\"task_1\": 0.88, \"task_2\": 0.86}", {}),
            (True, "GENERALIZATION_METRICS:{\"accuracy_retention\": 0.85, \"performance_stability\": 0.82, \"domain_adaptation\": 0.78, \"task_similarity_robustness\": 0.80, \"distribution_shift_tolerance\": 0.77}", {}),
            (True, "FORGETTING_DETECTION:{\"forgetting_detected\": false, \"forgetting_severity\": 0.05, \"indicators\": [0.03, 0.05]}", {})
        ]
        
        # Run evaluation
        await evaluation_system.evaluate_meta_learning_transfer(
            evaluation_config, sample_meta_learning_results
        )
        
        # Get statistics
        stats = evaluation_system.get_evaluation_statistics()
        
        assert stats['total_evaluations'] == 1
        assert stats['successful_evaluations'] == 1
        assert stats['success_rate'] == 1.0
        assert stats['average_transfer_score'] > 0.8
        assert stats['forgetting_incidents'] == 0
        assert stats['total_safety_violations'] == 0
    
    @pytest.mark.asyncio
    async def test_sandbox_execution_failure_handling(self, evaluation_system, evaluation_config,
                                                    sample_meta_learning_results, sandbox):
        """Test handling of sandbox execution failures."""
        # Mock sandbox failure
        sandbox.execute_code.return_value = (False, "Execution failed", {})
        
        result = await evaluation_system.evaluate_meta_learning_transfer(
            evaluation_config, sample_meta_learning_results
        )
        
        assert not result.success
        assert len(result.safety_violations) > 0
        # When sandbox fails, we get safety violations but not necessarily forgetting detection
    
    @pytest.mark.asyncio
    async def test_cross_domain_transfer_evaluation(self, evaluation_system, sandbox):
        """Test cross-domain transfer evaluation."""
        config = TransferEvaluationConfig(
            evaluation_type=TransferEvaluationType.CROSS_DOMAIN_TRANSFER,
            source_tasks=['vision_classification'],
            target_tasks=['text_classification'],
            evaluation_metrics=[GeneralizationMetric.DOMAIN_ADAPTATION],
            forgetting_detection=[ForgettingDetectionMethod.FEATURE_DRIFT],
            safety_thresholds={'min_accuracy_retention': 0.7}  # More lenient threshold
        )
        
        meta_results = [
            MetaLearningResult(
                algorithm=MetaLearningAlgorithm.PROTOTYPICAL_NETWORKS,
                performance_metrics={'avg_task_accuracy': 0.75, 'domain_adaptation_score': 0.68},
                adaptation_steps=3,
                meta_loss=0.25,
                task_losses=[0.3, 0.25, 0.22],
                adaptation_time=90.0,
                model_parameters={'prototypes': [1, 2, 3]}
            )
        ]
        
        # Mock cross-domain specific responses
        sandbox.execute_code.side_effect = [
            (True, "FORWARD_TRANSFER:{\"vision_classification\": 0.68}", {}),
            (True, "BACKWARD_TRANSFER:{\"vision_classification\": 0.72}", {}),
            (True, "GENERALIZATION_METRICS:{\"accuracy_retention\": 0.75, \"performance_stability\": 0.70, \"domain_adaptation\": 0.68, \"task_similarity_robustness\": 0.65, \"distribution_shift_tolerance\": 0.70}", {}),
            (True, "FORGETTING_DETECTION:{\"forgetting_detected\": false, \"forgetting_severity\": 0.12, \"indicators\": [0.10, 0.12]}", {})
        ]
        
        result = await evaluation_system.evaluate_meta_learning_transfer(config, meta_results)
        
        assert result.success
        assert GeneralizationMetric.DOMAIN_ADAPTATION in result.generalization_metrics
        assert result.generalization_metrics[GeneralizationMetric.DOMAIN_ADAPTATION] == 0.68
    
    @pytest.mark.asyncio
    async def test_continuous_improvement_trajectory(self, evaluation_system, evaluation_config, sandbox):
        """Test continuous improvement trajectory calculation."""
        # Create results with improving performance
        improving_results = [
            MetaLearningResult(
                algorithm=MetaLearningAlgorithm.MAML,
                performance_metrics={'avg_task_accuracy': 0.70},
                adaptation_steps=5, meta_loss=0.30, task_losses=[0.3],
                adaptation_time=100.0, model_parameters={}
            ),
            MetaLearningResult(
                algorithm=MetaLearningAlgorithm.MAML,
                performance_metrics={'avg_task_accuracy': 0.75},
                adaptation_steps=5, meta_loss=0.25, task_losses=[0.25],
                adaptation_time=100.0, model_parameters={}
            ),
            MetaLearningResult(
                algorithm=MetaLearningAlgorithm.MAML,
                performance_metrics={'avg_task_accuracy': 0.82},
                adaptation_steps=5, meta_loss=0.18, task_losses=[0.18],
                adaptation_time=100.0, model_parameters={}
            )
        ]
        
        # Mock sandbox responses
        sandbox.execute_code.side_effect = [
            (True, "FORWARD_TRANSFER:{\"task_1\": 0.80, \"task_2\": 0.78}", {}),
            (True, "BACKWARD_TRANSFER:{\"task_1\": 0.82, \"task_2\": 0.80}", {}),
            (True, "GENERALIZATION_METRICS:{\"accuracy_retention\": 0.85, \"performance_stability\": 0.88, \"domain_adaptation\": 0.80, \"task_similarity_robustness\": 0.82, \"distribution_shift_tolerance\": 0.79}", {}),
            (True, "FORGETTING_DETECTION:{\"forgetting_detected\": false, \"forgetting_severity\": 0.03, \"indicators\": [0.02, 0.03]}", {})
        ]
        
        result = await evaluation_system.evaluate_meta_learning_transfer(
            evaluation_config, improving_results
        )
        
        assert result.success
        assert len(result.improvement_trajectory) == 3
        assert result.improvement_trajectory == [0.70, 0.75, 0.82]  # Should show improvement
        
        # Verify improvement trend
        improvements = [result.improvement_trajectory[i] - result.improvement_trajectory[i-1] 
                       for i in range(1, len(result.improvement_trajectory))]
        assert all(imp > 0 for imp in improvements)  # All improvements should be positive


if __name__ == "__main__":
    pytest.main([__file__])