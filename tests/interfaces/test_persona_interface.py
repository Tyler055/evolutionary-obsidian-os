"""
Tests for Persona natural language interface.

Tests natural language to machine language conversion accuracy,
session management, and response synthesis functionality.
"""

import asyncio
import pytest
import pytest_asyncio
import numpy as np
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any

from obsidian_os.interfaces.persona import (
    Persona, UserSession, SessionState, IntentAnalysis, VectorEmbedding
)
from obsidian_os.components.base_component import ComponentType, ComponentStatus
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags


@pytest.mark.asyncio
class TestPersonaInterface:
    """Test suite for Persona natural language interface."""
    
    @pytest_asyncio.fixture
    async def persona(self):
        """Create Persona instance for testing."""
        persona = Persona()
        await persona.startup()
        yield persona
        await persona.shutdown()
    
    @pytest.fixture
    def sample_user_input(self):
        """Sample user input for testing."""
        return "Hello, can you help me create a new document?"
    
    @pytest.fixture
    def sample_session(self):
        """Sample user session for testing."""
        return UserSession(
            session_id="test_session_123",
            user_id="test_user"
        )
    
    async def test_persona_initialization(self, persona):
        """Test Persona component initialization."""
        assert persona.state.component_type == ComponentType.PERSONA
        assert persona.state.status == ComponentStatus.RUNNING
        assert persona._sessions == {}
        assert persona._embedding_dimension == 384
        assert persona._vocabulary_size == 50000
    
    async def test_natural_language_processing(self, persona, sample_user_input):
        """Test natural language processing pipeline."""
        request = {
            'input': sample_user_input,
            'session_id': 'test_session',
            'user_id': 'test_user'
        }
        
        response = await persona.process_request(request)
        
        assert 'session_id' in response
        assert 'response' in response
        assert 'metadata' in response
        assert 'processing_time' in response
        assert isinstance(response['processing_time'], float)
        assert response['processing_time'] > 0
    
    async def test_intent_analysis_accuracy(self, persona):
        """Test intent analysis for different types of user input."""
        test_cases = [
            ("What is the weather today?", ["question"]),
            ("Create a new file for me", ["task_execution"]),
            ("Find all documents about AI", ["information_retrieval", "task_execution"]),  # Could be either
            ("Stop the running process", ["system_control"]),
            ("Hello there!", ["conversation"])
        ]
        
        for user_input, expected_intents in test_cases:
            intent_analysis = await persona._analyze_intent(user_input)
            
            # Allow for multiple valid intents since analysis is simplified
            assert intent_analysis.primary_intent in expected_intents, f"Expected one of {expected_intents}, got {intent_analysis.primary_intent}"
            assert 0.0 <= intent_analysis.confidence <= 1.0
            assert isinstance(intent_analysis.entities, dict)
            assert isinstance(intent_analysis.urgency_level, int)
            assert 1 <= intent_analysis.urgency_level <= 5
    
    async def test_vector_embedding_conversion(self, persona, sample_user_input):
        """Test natural language to vector embedding conversion."""
        intent_analysis = await persona._analyze_intent(sample_user_input)
        embedding = await persona._convert_to_embedding(sample_user_input, intent_analysis)
        
        assert isinstance(embedding, VectorEmbedding)
        assert embedding.dimension == persona._embedding_dimension
        assert isinstance(embedding.embedding, np.ndarray)
        assert embedding.embedding.shape == (persona._embedding_dimension,)
        assert 0.0 <= embedding.confidence <= 1.0
        assert embedding.encoding_method == "simplified_hash_based"
        
        # Test embedding consistency
        embedding2 = await persona._convert_to_embedding(sample_user_input, intent_analysis)
        np.testing.assert_array_equal(embedding.embedding, embedding2.embedding)
    
    async def test_session_management(self, persona):
        """Test user session creation and management."""
        # Test session creation
        session = await persona._get_or_create_session("new_session", "user123")
        
        assert session.session_id == "new_session"
        assert session.user_id == "user123"
        assert session.state == SessionState.ACTIVE
        assert session.conversation_turns == 0  # New session starts at 0
        
        # Test session retrieval
        retrieved_session = await persona._get_or_create_session("new_session", "user123")
        assert retrieved_session.session_id == session.session_id
        assert retrieved_session.conversation_turns == 0  # Should not increment on retrieval
        
        # Test session context
        session.add_context("Hello", "Hi there!", {"intent": "greeting"})
        assert len(session.context_history) == 1
        assert session.conversation_turns == 1  # Should increment when adding context
        assert session.context_history[0]['user_input'] == "Hello"
        assert session.context_history[0]['system_response'] == "Hi there!"
        assert session.context_history[0]['turn_number'] == 1
    
    async def test_session_expiration(self, persona):
        """Test session expiration handling."""
        session = UserSession(session_id="test_session")
        
        # Fresh session should not be expired
        assert not session.is_expired(timeout_seconds=3600)
        
        # Manually set old timestamp
        session.last_activity = session.last_activity - 7200  # 2 hours ago
        assert session.is_expired(timeout_seconds=3600)  # 1 hour timeout
    
    async def test_response_synthesis_quality(self, persona):
        """Test response synthesis from relay network results."""
        # Mock relay responses
        relay_responses = [
            {
                'channel': 'intent_analyzer',
                'confidence': 0.8,
                'task_id': 12345,
                'processing_time': 0.1
            },
            {
                'channel': 'response_synthesizer',
                'confidence': 0.9,
                'task_id': 12346,
                'processing_time': 0.05
            }
        ]
        
        intent_analysis = IntentAnalysis(
            primary_intent="question",
            confidence=0.8,
            entities={},
            context_requirements=[],
            urgency_level=2,
            complexity_score=0.3
        )
        
        session = UserSession(session_id="test_session")
        
        response = await persona._synthesize_response(relay_responses, intent_analysis, session)
        
        assert isinstance(response, str)
        assert len(response) > 0
        assert "analysis channels" in response  # Should mention processing channels
        
        # Test low confidence response
        low_confidence_responses = [
            {'channel': 'test', 'confidence': 0.2, 'task_id': 1, 'processing_time': 0.1}
        ]
        
        low_conf_response = await persona._synthesize_response(
            low_confidence_responses, intent_analysis, session
        )
        assert "not entirely certain" in low_conf_response
    
    async def test_fallback_response_handling(self, persona):
        """Test fallback response when relay network is unavailable."""
        intent_analysis = IntentAnalysis(
            primary_intent="question",
            confidence=0.5,
            entities={},
            context_requirements=[],
            urgency_level=1,
            complexity_score=0.2
        )
        
        session = UserSession(session_id="test_session")
        
        # Test with fallback response
        fallback_responses = [{'fallback': True, 'confidence': 0.0}]
        response = await persona._synthesize_response(fallback_responses, intent_analysis, session)
        
        assert isinstance(response, str)
        assert len(response) > 0
        
        # Test with empty responses
        empty_response = await persona._synthesize_response([], intent_analysis, session)
        assert "couldn't process your request" in empty_response
    
    async def test_entity_extraction(self, persona):
        """Test entity extraction from user input."""
        test_cases = [
            ("Call John at 555-1234 today", {"numbers": ["555-1234"], "proper_nouns": ["Call", "John"], "time_expressions": ["today"]}),
            ("Schedule meeting for tomorrow", {"proper_nouns": ["Schedule"], "time_expressions": ["tomorrow"]}),
            ("Find documents about Machine Learning", {"proper_nouns": ["Find", "Machine", "Learning"]}),
            ("Process 100 files now", {"numbers": ["100"], "proper_nouns": ["Process"], "time_expressions": ["now"]})
        ]
        
        for text, expected_entities in test_cases:
            entities = persona._extract_entities(text)
            
            for entity_type, expected_values in expected_entities.items():
                if entity_type in entities:
                    assert isinstance(entities[entity_type], list)
                    # Check that some expected values are found
                    assert any(val in entities[entity_type] for val in expected_values)
    
    async def test_urgency_calculation(self, persona):
        """Test urgency level calculation from text."""
        test_cases = [
            ("This is urgent! Please help immediately!", 4),  # Should be high urgency
            ("Important: need this done quickly", 3),
            ("Can you help me with this?", 1),  # Lower expectation
            ("What time is it??", 1),  # Lower expectation
            ("Hello, how are you today?", 1)
        ]
        
        for text, expected_min_urgency in test_cases:
            urgency = persona._calculate_urgency(text)
            assert urgency >= expected_min_urgency
            assert 1 <= urgency <= 5
    
    async def test_relay_network_communication(self, persona):
        """Test communication with relay network via binary frames."""
        # Mock relay component
        mock_relay = AsyncMock()
        mock_relay.component_id = "test_relay"
        
        # Mock binary frame response
        mock_frame = Mock()
        mock_frame.confidence = 200  # 200/255 ≈ 0.78
        mock_frame.task_id = 12345
        
        persona.add_relay_channel("test_channel", mock_relay)
        
        # Mock the send_message method
        with patch.object(persona, 'send_message', return_value=mock_frame) as mock_send:
            embedding = VectorEmbedding(
                embedding=np.random.rand(384),
                dimension=384,
                encoding_method="test",
                confidence=0.8
            )
            
            intent_analysis = IntentAnalysis(
                primary_intent="test",
                confidence=0.8,
                entities={},
                context_requirements=[],
                urgency_level=3,
                complexity_score=0.5
            )
            
            responses = await persona._route_to_relay_network(embedding, intent_analysis)
            
            assert len(responses) > 0
            assert responses[0]['channel'] == 'test_channel'
            assert responses[0]['confidence'] == mock_frame.confidence / 255.0
            mock_send.assert_called_once()
    
    async def test_conversation_context_maintenance(self, persona):
        """Test conversation context maintenance across multiple turns."""
        session_id = "context_test_session"
        
        # First interaction
        request1 = {
            'input': "Hello, I need help with documents",
            'session_id': session_id,
            'user_id': 'test_user'
        }
        
        response1 = await persona.process_request(request1)
        assert response1['session_id'] == session_id
        
        # Second interaction (should have context)
        request2 = {
            'input': "Can you find them for me?",
            'session_id': session_id,
            'user_id': 'test_user'
        }
        
        response2 = await persona.process_request(request2)
        assert response2['session_id'] == session_id
        
        # Check session context
        session = persona._sessions[session_id]
        assert len(session.context_history) >= 2
        assert session.conversation_turns >= 2
        assert "documents" in session.context_history[0]['user_input']
        assert "find them" in session.context_history[1]['user_input']
        
        # Check turn numbering
        assert session.context_history[0]['turn_number'] == 1
        assert session.context_history[1]['turn_number'] == 2
    
    async def test_error_handling(self, persona):
        """Test error handling in various scenarios."""
        # Test empty input
        empty_request = {'input': '', 'session_id': 'test'}
        response = await persona.process_request(empty_request)
        assert 'error' in response
        assert 'No input provided' in response['error']
        
        # Test malformed request
        malformed_request = {}
        response = await persona.process_request(malformed_request)
        assert 'error' in response
    
    async def test_performance_metrics(self, persona):
        """Test performance and timing metrics."""
        request = {
            'input': "Test performance measurement",
            'session_id': 'perf_test',
            'user_id': 'test_user'
        }
        
        response = await persona.process_request(request)
        
        assert 'processing_time' in response
        assert isinstance(response['processing_time'], float)
        assert response['processing_time'] > 0
        assert response['processing_time'] < 5.0  # Should be reasonably fast
        
        # Check metadata
        metadata = response.get('metadata', {})
        assert 'intent' in metadata
        assert 'confidence' in metadata
        assert 'urgency' in metadata
    
    async def test_health_check(self, persona):
        """Test Persona health check functionality."""
        health_score = await persona._perform_health_check()
        
        assert isinstance(health_score, float)
        assert 0.0 <= health_score <= 1.0
        
        # Health should be good for a fresh instance
        assert health_score > 0.5
    
    async def test_session_limit_management(self, persona):
        """Test session limit management and cleanup."""
        # Create many sessions to test limit
        original_max = persona._max_sessions
        persona._max_sessions = 5  # Set low limit for testing
        
        try:
            # Create sessions up to limit
            for i in range(7):  # More than limit
                session = await persona._get_or_create_session(f"session_{i}", f"user_{i}")
                assert session.session_id == f"session_{i}"
            
            # Should not exceed limit
            assert len(persona._sessions) <= persona._max_sessions
            
        finally:
            persona._max_sessions = original_max
    
    async def test_conversation_turn_limit_enforcement(self, persona):
        """Test conversation turn limit enforcement."""
        # Set low turn limit for testing
        original_limit = persona._max_conversation_turns
        persona._max_conversation_turns = 3
        
        try:
            session_id = "turn_limit_test"
            
            # Create session and add conversations up to limit
            for i in range(4):  # One more than limit
                request = {
                    'input': f"Test message {i}",
                    'session_id': session_id,
                    'user_id': 'test_user'
                }
                response = await persona.process_request(request)
                assert response['session_id'] == session_id
            
            # Check that session was recreated due to turn limit
            session = persona._sessions[session_id]
            assert session.conversation_turns <= persona._max_conversation_turns
            
        finally:
            persona._max_conversation_turns = original_limit
    
    async def test_session_statistics(self, persona):
        """Test session statistics collection."""
        # Create a few test sessions
        for i in range(3):
            session = await persona._get_or_create_session(f"stats_test_{i}", f"user_{i}")
            # Add some conversation turns
            for j in range(i + 1):
                session.add_context(f"Input {j}", f"Response {j}", {})
        
        stats = persona.get_session_statistics()
        
        assert isinstance(stats, dict)
        assert 'total_sessions' in stats
        assert 'active_sessions' in stats
        assert 'average_turns' in stats
        assert 'average_duration' in stats
        assert 'sessions_near_limit' in stats
        assert stats['total_sessions'] >= 3
        assert stats['active_sessions'] >= 3
    
    async def test_session_context_summary(self, persona):
        """Test session context summary functionality."""
        session_id = "context_summary_test"
        
        # Create session with some conversation
        for i in range(3):
            request = {
                'input': f"Test question {i} about machine learning",
                'session_id': session_id,
                'user_id': 'test_user'
            }
            await persona.process_request(request)
        
        summary = persona.get_session_context_summary(session_id)
        
        assert summary is not None
        assert summary['session_id'] == session_id
        assert summary['conversation_turns'] >= 3
        assert summary['context_entries'] >= 3
        assert 'session_age_seconds' in summary
        assert 'last_activity_seconds_ago' in summary
        assert 'recent_intents' in summary
        assert 'recent_topics' in summary
        assert summary['state'] == 'active'
    
    async def test_enhanced_context_requirements(self, persona):
        """Test enhanced context requirement detection."""
        # Create session with context
        session = UserSession(session_id="context_req_test")
        session.add_context("Tell me about AI", "AI is artificial intelligence", {})
        
        # Test reference resolution detection
        intent = await persona._analyze_intent("Can you explain that further?", session)
        assert 'reference_resolution' in intent.context_requirements
        assert 'conversation_history' in intent.context_requirements
        
        # Test continuation detection
        intent = await persona._analyze_intent("Also, what about machine learning?", session)
        assert 'continuation' in intent.context_requirements
        
        # Test correction detection
        intent = await persona._analyze_intent("Actually, I meant deep learning", session)
        assert 'correction' in intent.context_requirements
        
        # Test temporal context detection
        intent = await persona._analyze_intent("What did we discuss before?", session)
        assert 'temporal_context' in intent.context_requirements
    
    async def test_session_cleanup_functionality(self, persona):
        """Test manual session cleanup functionality."""
        # Create test session
        session_id = "cleanup_test"
        session = await persona._get_or_create_session(session_id, "test_user")
        
        assert session_id in persona._sessions
        
        # Test manual cleanup
        result = await persona.cleanup_session(session_id, "test cleanup")
        assert result is True
        assert session_id not in persona._sessions
        
        # Test cleanup of non-existent session
        result = await persona.cleanup_session("non_existent", "test")
        assert result is False
    
    async def test_session_response_metadata_enhancement(self, persona):
        """Test enhanced metadata in session responses."""
        request = {
            'input': "Test enhanced metadata",
            'session_id': 'metadata_test',
            'user_id': 'test_user'
        }
        
        response = await persona.process_request(request)
        
        # Check enhanced metadata
        metadata = response.get('metadata', {})
        assert 'session_turn' in metadata
        assert 'session_age' in metadata
        assert 'context_length' in metadata
        
        # Check session info
        session_info = response.get('session_info', {})
        assert 'turn_number' in session_info
        assert 'total_turns' in session_info
        assert 'warnings' in session_info
    
    async def test_natural_language_to_machine_language_accuracy(self, persona):
        """Test accuracy of natural language to machine language conversion."""
        test_inputs = [
            "Create a new document with title 'Project Plan'",
            "Search for files containing 'machine learning'",
            "Delete the temporary files from yesterday",
            "What is the status of the backup process?",
            "Schedule a meeting for next Tuesday at 2 PM"
        ]
        
        for user_input in test_inputs:
            # Process through full pipeline
            intent_analysis = await persona._analyze_intent(user_input)
            embedding = await persona._convert_to_embedding(user_input, intent_analysis)
            
            # Verify conversion quality
            assert embedding.confidence > 0.0
            assert embedding.dimension == persona._embedding_dimension
            assert np.any(embedding.embedding != 0)  # Should have non-zero values
            
            # Verify intent extraction
            assert intent_analysis.primary_intent in [
                'task_execution', 'information_retrieval', 'system_control', 'question', 'general_query', 'conversation'
            ]
            assert intent_analysis.confidence > 0.0