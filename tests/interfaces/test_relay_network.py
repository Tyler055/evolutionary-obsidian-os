"""
Tests for Relay Network prediction and routing system.

Tests relay prediction accuracy, prefetch hit rates, node specialization,
and network routing efficiency.
"""

import asyncio
import pytest
import pytest_asyncio
import numpy as np
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any, List

from obsidian_os.interfaces.relay_network import (
    RelayNode, RelayNetwork, NodeSpecialization, PredictionType,
    MicroModel, PredictionResult, SessionLearning
)
from obsidian_os.components.base_component import ComponentType, ComponentStatus


@pytest.mark.asyncio
class TestRelayNode:
    """Test suite for individual relay nodes."""
    
    @pytest_asyncio.fixture
    async def relay_node(self):
        """Create RelayNode instance for testing."""
        node = RelayNode(NodeSpecialization.INTENT_ANALYZER)
        await node.startup()
        yield node
        await node.shutdown()
    
    @pytest.fixture
    def sample_input_vector(self):
        """Sample input vector for testing."""
        return np.random.rand(64).astype(np.float32)
    
    @pytest.fixture
    def sample_request_data(self, sample_input_vector):
        """Sample request data for testing."""
        return {
            'embedding_data': sample_input_vector.tobytes(),
            'session_id': 'test_session',
            'prediction_type': PredictionType.INTENT_PREDICTION.value,
            'intent': 'question',
            'urgency': 2,
            'complexity': 0.5
        }
    
    async def test_relay_node_initialization(self, relay_node):
        """Test relay node initialization."""
        assert relay_node.state.component_type == ComponentType.RELAY
        assert relay_node.specialization == NodeSpecialization.INTENT_ANALYZER
        assert relay_node.state.status == ComponentStatus.RUNNING
        assert len(relay_node._micro_models) > 0
        assert relay_node.max_parameters == 10_000_000
    
    async def test_micro_model_creation(self, relay_node):
        """Test micro-model creation and parameter limits."""
        # Test primary model creation
        primary_type = relay_node._get_default_prediction_type()
        model = await relay_node._get_or_create_model(primary_type)
        
        assert isinstance(model, MicroModel)
        assert model.specialization == primary_type
        assert model.parameter_count <= relay_node.max_parameters
        assert model.weights.shape[0] == 64  # Input size
        assert model.bias.shape[0] == model.weights.shape[1]  # Output size
        
        # Test model consistency
        model2 = await relay_node._get_or_create_model(primary_type)
        assert model is model2  # Should return same instance
    
    async def test_prediction_accuracy(self, relay_node, sample_input_vector):
        """Test prediction accuracy and consistency."""
        session_id = "accuracy_test_session"
        
        # Make multiple predictions with same input
        results = []
        for _ in range(5):
            result = await relay_node._make_prediction(sample_input_vector, session_id)
            results.append(result)
        
        # Check result consistency
        for result in results:
            assert isinstance(result, PredictionResult)
            assert 0.0 <= result.confidence <= 1.0
            assert result.processing_time > 0
            assert isinstance(result.output_vector, np.ndarray)
            assert len(result.output_vector) > 0
        
        # First prediction should be consistent (before session learning)
        np.testing.assert_array_almost_equal(
            results[0].output_vector, results[1].output_vector, decimal=5
        )
    
    async def test_session_learning_adaptation(self, relay_node, sample_input_vector):
        """Test session-scoped learning and adaptation."""
        session_id = "learning_test_session"
        
        # Make initial prediction
        result1 = await relay_node._make_prediction(sample_input_vector, session_id)
        
        # Simulate successful prediction (high confidence)
        result1.confidence = 0.9
        await relay_node._update_session_learning(session_id, result1)
        
        # Make another prediction - should be adapted
        result2 = await relay_node._make_prediction(sample_input_vector, session_id)
        
        # Check session learning data
        assert session_id in relay_node._session_learning
        session_data = relay_node._session_learning[session_id]
        assert len(session_data.prediction_history) >= 1
        assert session_data.session_id == session_id
        
        # Adaptation weights should be updated
        assert np.any(session_data.adaptation_weights != 1.0)
    
    async def test_entropy_routing_prevention(self, relay_node, sample_input_vector):
        """Test entropy-based routing to prevent predictable patterns."""
        session_id = "entropy_test_session"
        
        # Build up session history first to enable entropy routing
        for i in range(3):
            result = await relay_node._make_prediction(sample_input_vector, f"warmup_{i}")
            # Update session learning to build history
            await relay_node._update_session_learning(session_id, result)
        
        # Now make multiple predictions with the same session to test entropy
        results = []
        for i in range(10):
            result = await relay_node._make_prediction(sample_input_vector, session_id)
            results.append(result.output_vector)
            # Update session learning after each prediction
            await relay_node._update_session_learning(session_id, result)
        
        # Check that outputs have some variation due to entropy
        output_variations = []
        for i in range(1, len(results)):
            variation = np.linalg.norm(results[i] - results[0])
            output_variations.append(variation)
        
        # Should have some variation (not all identical)
        # With entropy routing, we should see at least some variation
        variation_count = sum(1 for v in output_variations if v > 1e-10)
        assert variation_count > 0, f"Expected some variation in outputs, but all {len(output_variations)} were identical"
    
    async def test_caching_efficiency(self, relay_node, sample_input_vector):
        """Test prediction caching and hit rates."""
        session_id = "cache_test_session"
        
        # Clear cache and reset hit rate
        relay_node._prediction_cache.clear()
        relay_node._cache_hit_rate = 0.0
        
        # First prediction (cache miss)
        result1 = await relay_node._make_prediction(sample_input_vector, session_id)
        
        # Second prediction with same input (cache hit)
        result2 = await relay_node._make_prediction(sample_input_vector, session_id)
        
        # Should have cache hit
        assert relay_node._cache_hit_rate > 0.0
        
        # Results should be identical for cached prediction
        np.testing.assert_array_equal(result1.output_vector, result2.output_vector)
        assert result1.confidence == result2.confidence
    
    async def test_request_processing(self, relay_node, sample_request_data):
        """Test complete request processing pipeline."""
        response = await relay_node.process_request(sample_request_data)
        
        assert 'prediction_result' in response
        assert 'node_specialization' in response
        assert 'confidence' in response
        
        prediction_result = response['prediction_result']
        assert 'prediction_type' in prediction_result
        assert 'output_data' in prediction_result
        assert 'confidence' in prediction_result
        assert 'processing_time' in prediction_result
        
        # Verify confidence is reasonable
        assert 0.0 <= response['confidence'] <= 1.0
    
    async def test_specialization_mapping(self, relay_node):
        """Test node specialization to prediction type mapping."""
        # Test default prediction type for each specialization
        specialization_mappings = {
            NodeSpecialization.INTENT_ANALYZER: PredictionType.INTENT_PREDICTION,
            NodeSpecialization.RESOURCE_OPTIMIZER: PredictionType.RESOURCE_PREDICTION,
            NodeSpecialization.RESPONSE_SYNTHESIZER: PredictionType.RESPONSE_PREDICTION,
            NodeSpecialization.ROUTING_COORDINATOR: PredictionType.ROUTING_PREDICTION,
            NodeSpecialization.CONTEXT_MANAGER: PredictionType.CONTEXT_PREDICTION,
            NodeSpecialization.PERFORMANCE_MONITOR: PredictionType.PERFORMANCE_PREDICTION
        }
        
        for spec, expected_type in specialization_mappings.items():
            test_node = RelayNode(spec)
            default_type = test_node._get_default_prediction_type()
            assert default_type == expected_type
    
    async def test_health_check(self, relay_node):
        """Test relay node health check."""
        health_score = await relay_node._perform_health_check()
        
        assert isinstance(health_score, float)
        assert 0.0 <= health_score <= 1.0
        
        # Should have good health for fresh node
        assert health_score > 0.5
    
    async def test_node_statistics(self, relay_node):
        """Test node statistics collection."""
        stats = relay_node.get_node_statistics()
        
        required_fields = [
            'specialization', 'micro_models', 'active_sessions',
            'cache_hit_rate', 'cached_predictions', 'total_parameters'
        ]
        
        for field in required_fields:
            assert field in stats
        
        assert isinstance(stats['micro_models'], int)
        assert isinstance(stats['active_sessions'], int)
        assert isinstance(stats['cache_hit_rate'], float)
        assert 0.0 <= stats['cache_hit_rate'] <= 1.0


@pytest.mark.asyncio
class TestRelayNetwork:
    """Test suite for relay network coordination."""
    
    @pytest_asyncio.fixture
    async def relay_network(self):
        """Create RelayNetwork instance for testing."""
        network = RelayNetwork()
        await network.initialize()
        yield network
        await network.shutdown()
    
    @pytest.fixture
    def sample_network_request(self):
        """Sample network request for testing."""
        input_vector = np.random.rand(64).astype(np.float32)
        return {
            'embedding_data': input_vector.tobytes(),
            'intent': 'question',
            'urgency': 3,
            'complexity': 0.7,
            'context_requirements': ['conversation_history']
        }
    
    async def test_network_initialization(self, relay_network):
        """Test relay network initialization."""
        assert len(relay_network.nodes) == 6  # Six specialized nodes
        
        # Check all specializations are present
        expected_specs = list(NodeSpecialization)
        actual_specs = list(relay_network.nodes.keys())
        
        assert set(expected_specs) == set(actual_specs)
        
        # Check all nodes are running
        for node in relay_network.nodes.values():
            assert node.state.is_running
    
    async def test_node_selection_logic(self, relay_network, sample_network_request):
        """Test intelligent node selection for requests."""
        # Test different request types
        test_cases = [
            ({'intent': 'question', 'urgency': 1, 'complexity': 0.3}, 
             [NodeSpecialization.INTENT_ANALYZER, NodeSpecialization.RESPONSE_SYNTHESIZER]),
            
            ({'intent': 'task_execution', 'urgency': 4, 'complexity': 0.8},
             [NodeSpecialization.INTENT_ANALYZER, NodeSpecialization.RESOURCE_OPTIMIZER, 
              NodeSpecialization.ROUTING_COORDINATOR, NodeSpecialization.PERFORMANCE_MONITOR]),
            
            ({'intent': 'system_control', 'urgency': 5, 'complexity': 0.9, 'context_requirements': ['history']},
             [NodeSpecialization.INTENT_ANALYZER, NodeSpecialization.RESOURCE_OPTIMIZER,
              NodeSpecialization.ROUTING_COORDINATOR, NodeSpecialization.CONTEXT_MANAGER,
              NodeSpecialization.PERFORMANCE_MONITOR])
        ]
        
        for request_data, expected_nodes in test_cases:
            selected_nodes = await relay_network._select_nodes_for_request(request_data)
            
            # Should select at least 2 nodes for redundancy
            assert len(selected_nodes) >= 2
            
            # Should include expected critical nodes
            for expected_spec in expected_nodes[:2]:  # Check first 2 expected
                assert expected_spec in selected_nodes
    
    async def test_request_routing_accuracy(self, relay_network, sample_network_request):
        """Test request routing accuracy and response collection."""
        session_id = "routing_test_session"
        
        responses = await relay_network.route_request(
            sample_network_request, session_id
        )
        
        assert isinstance(responses, list)
        assert len(responses) >= 2  # Should get multiple responses
        
        for response in responses:
            assert 'node_specialization' in response
            assert 'network_routing' in response
            assert 'network_id' in response['network_routing']
            assert 'node_id' in response['network_routing']
            assert 'routing_weight' in response['network_routing']
    
    async def test_preferred_specialization_routing(self, relay_network, sample_network_request):
        """Test routing with preferred specializations."""
        session_id = "preferred_test_session"
        preferred_specs = [NodeSpecialization.INTENT_ANALYZER, NodeSpecialization.CONTEXT_MANAGER]
        
        responses = await relay_network.route_request(
            sample_network_request, session_id, preferred_specs
        )
        
        # Should only route to preferred specializations
        response_specs = [NodeSpecialization(r['node_specialization']) for r in responses]
        for spec in response_specs:
            assert spec in preferred_specs
    
    async def test_network_performance_metrics(self, relay_network, sample_network_request):
        """Test network performance metrics tracking."""
        session_id = "metrics_test_session"
        
        # Make several requests to build metrics
        for i in range(5):
            await relay_network.route_request(sample_network_request, f"{session_id}_{i}")
        
        status = relay_network.get_network_status()
        
        assert 'network_id' in status
        assert 'active_nodes' in status
        assert 'metrics' in status
        assert 'routing_weights' in status
        assert 'node_health' in status
        
        metrics = status['metrics']
        assert metrics['total_requests'] >= 5
        assert metrics['average_response_time'] > 0
        assert 0.0 <= metrics['routing_efficiency'] <= 1.0
    
    async def test_routing_weight_updates(self, relay_network):
        """Test routing weight updates based on performance feedback."""
        # Get initial weights
        initial_weights = relay_network._routing_weights.copy()
        
        # Provide performance feedback
        performance_feedback = {
            NodeSpecialization.INTENT_ANALYZER: 1.5,  # Good performance
            NodeSpecialization.RESOURCE_OPTIMIZER: 0.7,  # Poor performance
        }
        
        await relay_network.update_routing_weights(performance_feedback)
        
        # Check weights were updated
        assert relay_network._routing_weights[NodeSpecialization.INTENT_ANALYZER] > initial_weights[NodeSpecialization.INTENT_ANALYZER]
        assert relay_network._routing_weights[NodeSpecialization.RESOURCE_OPTIMIZER] < initial_weights[NodeSpecialization.RESOURCE_OPTIMIZER]
        
        # Weights should be within valid range
        for weight in relay_network._routing_weights.values():
            assert 0.5 <= weight <= 2.0
    
    async def test_node_failure_handling(self, relay_network, sample_network_request):
        """Test network behavior when individual nodes fail."""
        session_id = "failure_test_session"
        
        # Mock one node to fail
        failing_node = relay_network.nodes[NodeSpecialization.INTENT_ANALYZER]
        original_process = failing_node.process_request
        
        async def failing_process_request(request):
            raise Exception("Simulated node failure")
        
        failing_node.process_request = failing_process_request
        
        try:
            responses = await relay_network.route_request(sample_network_request, session_id)
            
            # Should still get responses from other nodes
            assert len(responses) >= 1
            
            # Failed node should not be in responses
            response_specs = [r.get('node_specialization') for r in responses]
            assert NodeSpecialization.INTENT_ANALYZER.value not in response_specs
            
        finally:
            # Restore original method
            failing_node.process_request = original_process
    
    async def test_concurrent_request_handling(self, relay_network, sample_network_request):
        """Test network handling of concurrent requests."""
        session_ids = [f"concurrent_session_{i}" for i in range(10)]
        
        # Send concurrent requests
        tasks = [
            relay_network.route_request(sample_network_request, session_id)
            for session_id in session_ids
        ]
        
        responses_list = await asyncio.gather(*tasks)
        
        # All requests should complete successfully
        assert len(responses_list) == 10
        
        for responses in responses_list:
            assert isinstance(responses, list)
            assert len(responses) >= 1
    
    async def test_network_status_reporting(self, relay_network):
        """Test comprehensive network status reporting."""
        status = relay_network.get_network_status()
        
        # Check required status fields
        required_fields = ['network_id', 'active_nodes', 'metrics', 'routing_weights', 'node_health']
        for field in required_fields:
            assert field in status
        
        # Check node health scores
        node_health = status['node_health']
        assert len(node_health) == 6  # Six nodes
        
        for spec_name, health_score in node_health.items():
            assert isinstance(health_score, float)
            assert 0.0 <= health_score <= 1.0


class TestMicroModel:
    """Test suite for micro-model functionality."""
    
    @pytest.fixture
    def micro_model(self):
        """Create MicroModel instance for testing."""
        input_size, output_size = 64, 32
        weights = np.random.randn(input_size, output_size) * 0.1
        bias = np.zeros(output_size)
        
        return MicroModel(
            model_id="test_model",
            specialization=PredictionType.INTENT_PREDICTION,
            parameter_count=input_size * output_size + output_size,
            weights=weights,
            bias=bias
        )
    
    def test_micro_model_prediction(self, micro_model):
        """Test micro-model prediction functionality."""
        input_vector = np.random.rand(64)
        
        output, confidence = micro_model.predict(input_vector)
        
        assert isinstance(output, np.ndarray)
        assert len(output) == 32  # Output size
        assert isinstance(confidence, float)
        assert 0.0 <= confidence <= 1.0
    
    def test_activation_functions(self, micro_model):
        """Test different activation functions."""
        input_vector = np.random.rand(64)
        
        # Test ReLU
        micro_model.activation_function = "relu"
        output_relu, _ = micro_model.predict(input_vector)
        assert np.all(output_relu >= 0)  # ReLU should be non-negative
        
        # Test Sigmoid
        micro_model.activation_function = "sigmoid"
        output_sigmoid, _ = micro_model.predict(input_vector)
        assert np.all((output_sigmoid >= 0) & (output_sigmoid <= 1))  # Sigmoid range
        
        # Test Tanh
        micro_model.activation_function = "tanh"
        output_tanh, _ = micro_model.predict(input_vector)
        assert np.all((output_tanh >= -1) & (output_tanh <= 1))  # Tanh range
    
    def test_weight_updates(self, micro_model):
        """Test model weight update functionality."""
        original_weights = micro_model.weights.copy()
        gradient = np.random.randn(*micro_model.weights.shape) * 0.01
        
        micro_model.update_weights(gradient, learning_rate=0.1)
        
        # Weights should have changed
        assert not np.array_equal(original_weights, micro_model.weights)
        
        # Update should follow gradient descent
        expected_weights = original_weights - 0.1 * gradient
        np.testing.assert_array_almost_equal(micro_model.weights, expected_weights)


@pytest.mark.asyncio
class TestPredictionAccuracy:
    """Test suite for overall prediction accuracy and performance."""
    
    @pytest_asyncio.fixture
    async def prediction_system(self):
        """Create complete prediction system for testing."""
        network = RelayNetwork()
        await network.initialize()
        yield network
        await network.shutdown()
    
    async def test_prediction_consistency(self, prediction_system):
        """Test prediction consistency across multiple calls."""
        input_vector = np.random.rand(64).astype(np.float32)
        request_data = {
            'embedding_data': input_vector.tobytes(),
            'intent': 'question',
            'urgency': 2,
            'complexity': 0.5
        }
        
        # Make multiple predictions
        results = []
        for _ in range(5):
            responses = await prediction_system.route_request(request_data, "consistency_test")
            results.append(responses)
        
        # Check consistency in number of responses
        response_counts = [len(r) for r in results]
        assert len(set(response_counts)) <= 2  # Should be mostly consistent
        
        # Check confidence scores are reasonable
        for responses in results:
            for response in responses:
                if 'confidence' in response:
                    assert 0.0 <= response['confidence'] <= 1.0
    
    async def test_prediction_performance_benchmarks(self, prediction_system):
        """Test prediction performance benchmarks."""
        input_vector = np.random.rand(64).astype(np.float32)
        request_data = {
            'embedding_data': input_vector.tobytes(),
            'intent': 'task_execution',
            'urgency': 3,
            'complexity': 0.7
        }
        
        # Measure prediction latency
        import time
        start_time = time.time()
        
        responses = await prediction_system.route_request(request_data, "performance_test")
        
        end_time = time.time()
        latency = end_time - start_time
        
        # Should complete within reasonable time
        assert latency < 1.0  # Less than 1 second
        assert len(responses) >= 2  # Should get multiple predictions
        
        # Check processing times in responses
        for response in responses:
            if 'prediction_result' in response:
                pred_result = response['prediction_result']
                if 'processing_time' in pred_result:
                    assert pred_result['processing_time'] < 0.5  # Individual predictions should be fast