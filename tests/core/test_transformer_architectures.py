"""
Tests for transformer architectures and attention mechanisms.

Tests the implementation of advanced transformer models, multi-modal processing,
sparse attention mechanisms, and retrieval-augmented generation.
"""

import pytest
import asyncio
import numpy as np
from typing import Dict, List, Any

from obsidian_os.core.transformer_architectures import (
    TransformerArchitectureManager,
    AdvancedTransformer,
    MultiModalTransformer,
    RetrievalAugmentedGeneration,
    SparseAttention,
    MultiHeadAttention,
    TransformerBlock,
    TransformerConfig,
    AttentionConfig,
    create_transformer_manager
)
from obsidian_os.core.config import SystemConfig


class TestSparseAttention:
    """Test sparse attention mechanisms."""
    
    def test_sparse_attention_initialization(self):
        """Test sparse attention initialization."""
        config = AttentionConfig(
            d_model=512,
            num_heads=8,
            sparse_attention=True,
            sparse_pattern="local",
            sparse_block_size=64
        )
        
        sparse_attention = SparseAttention(config)
        assert sparse_attention.config == config
        assert sparse_attention.logger is not None
    
    def test_create_sparse_mask_local(self):
        """Test local sparse attention mask creation."""
        config = AttentionConfig(sparse_block_size=4)
        sparse_attention = SparseAttention(config)
        
        mask = sparse_attention.create_sparse_mask(8, "local")
        
        assert mask.shape == (8, 8)
        assert mask.dtype == bool
        # Check that local attention pattern is created
        assert np.any(mask)
    
    def test_create_sparse_mask_strided(self):
        """Test strided sparse attention mask creation."""
        config = AttentionConfig(sparse_block_size=2)
        sparse_attention = SparseAttention(config)
        
        mask = sparse_attention.create_sparse_mask(8, "strided")
        
        assert mask.shape == (8, 8)
        # Check diagonal (self-attention) is always True
        assert np.all(np.diag(mask))
    
    def test_apply_sparse_attention(self):
        """Test sparse attention computation."""
        config = AttentionConfig(d_model=4, num_heads=1)
        sparse_attention = SparseAttention(config)
        
        # Create test inputs
        seq_len = 4
        d_k = 4
        query = np.random.randn(1, seq_len, d_k)
        key = np.random.randn(1, seq_len, d_k)
        value = np.random.randn(1, seq_len, d_k)
        mask = np.ones((seq_len, seq_len), dtype=bool)
        
        output, weights = sparse_attention.apply_sparse_attention(query, key, value, mask)
        
        assert output.shape == (1, seq_len, d_k)
        assert weights.shape == (1, seq_len, seq_len)
        assert np.allclose(np.sum(weights, axis=-1), 1.0)  # Attention weights sum to 1


class TestMultiHeadAttention:
    """Test multi-head attention mechanism."""
    
    def test_multihead_attention_initialization(self):
        """Test multi-head attention initialization."""
        config = AttentionConfig(d_model=512, num_heads=8)
        attention = MultiHeadAttention(config)
        
        assert attention.config == config
        assert attention.d_k == 64  # 512 / 8
        assert attention.num_heads == 8
    
    def test_multihead_attention_forward(self):
        """Test multi-head attention forward pass."""
        config = AttentionConfig(d_model=8, num_heads=2)
        attention = MultiHeadAttention(config)
        
        # Create test inputs
        batch_size, seq_len = 1, 4
        query = np.random.randn(batch_size, seq_len, config.d_model)
        key = np.random.randn(batch_size, seq_len, config.d_model)
        value = np.random.randn(batch_size, seq_len, config.d_model)
        
        output, weights = attention.forward(query, key, value)
        
        assert output.shape == (batch_size, seq_len, config.d_model)
        assert len(weights) == config.num_heads


class TestTransformerBlock:
    """Test transformer block implementation."""
    
    def test_transformer_block_initialization(self):
        """Test transformer block initialization."""
        config = TransformerConfig(d_model=512, num_heads=8, d_ff=2048)
        block = TransformerBlock(config)
        
        assert block.config == config
        assert block.attention is not None
    
    def test_transformer_block_forward(self):
        """Test transformer block forward pass."""
        config = TransformerConfig(d_model=8, num_heads=2, d_ff=16)
        block = TransformerBlock(config)
        
        # Create test input
        batch_size, seq_len = 1, 4
        x = np.random.randn(batch_size, seq_len, config.d_model)
        
        output = block.forward(x)
        
        assert output.shape == x.shape


class TestAdvancedTransformer:
    """Test advanced transformer model."""
    
    def test_transformer_initialization(self):
        """Test transformer initialization."""
        config = TransformerConfig(
            vocab_size=1000,
            d_model=64,
            num_layers=2,
            num_heads=4
        )
        
        transformer = AdvancedTransformer(config, "test_transformer")
        
        assert transformer.config == config
        assert transformer.component_id == "test_transformer"
        assert len(transformer.blocks) == config.num_layers
    
    @pytest.mark.asyncio
    async def test_transformer_encode(self):
        """Test transformer encoding."""
        config = TransformerConfig(
            vocab_size=1000,
            d_model=64,
            num_layers=2,
            num_heads=4,
            max_seq_length=10
        )
        
        transformer = AdvancedTransformer(config, "test_transformer")
        
        # Test encoding
        tokens = [1, 2, 3, 4, 5]
        embeddings = await transformer.encode(tokens)
        
        assert embeddings.shape == (1, len(tokens), config.d_model)
        assert transformer.inference_count == 1
    
    def test_transformer_metrics(self):
        """Test transformer performance metrics."""
        config = TransformerConfig(d_model=64, num_layers=1)
        transformer = AdvancedTransformer(config)
        
        # Simulate some inference
        transformer.inference_count = 5
        transformer.total_latency = 1.0
        
        metrics = transformer.get_performance_metrics()
        
        assert metrics["inference_count"] == 5
        assert metrics["average_latency"] == 0.2
        assert metrics["throughput"] == 5.0


class TestMultiModalTransformer:
    """Test multi-modal transformer."""
    
    def test_multimodal_initialization(self):
        """Test multi-modal transformer initialization."""
        text_config = TransformerConfig(d_model=64, num_layers=1)
        vision_config = TransformerConfig(d_model=64, num_layers=1)
        
        multimodal = MultiModalTransformer(text_config, vision_config, "test_multimodal")
        
        assert multimodal.component_id == "test_multimodal"
        assert multimodal.text_transformer is not None
        assert multimodal.vision_transformer is not None
    
    @pytest.mark.asyncio
    async def test_multimodal_processing(self):
        """Test multi-modal input processing."""
        text_config = TransformerConfig(d_model=64, num_layers=1, vocab_size=1000)
        
        multimodal = MultiModalTransformer(text_config, text_config, "test_multimodal")
        
        # Test processing
        text_tokens = [1, 2, 3]
        image_features = np.random.randn(10, 10, 3)
        
        results = await multimodal.process_multimodal_input(text_tokens, image_features)
        
        assert "text_embeddings" in results
        assert "vision_embeddings" in results
        assert "cross_modal_embeddings" in results


class TestRetrievalAugmentedGeneration:
    """Test retrieval-augmented generation."""
    
    def test_rag_initialization(self):
        """Test RAG initialization."""
        config = TransformerConfig(d_model=64, num_layers=1, vocab_size=1000)
        transformer = AdvancedTransformer(config)
        
        knowledge_base = {
            "doc1": {"text": "Test document 1"},
            "doc2": {"text": "Test document 2"}
        }
        
        rag = RetrievalAugmentedGeneration(transformer, knowledge_base, "test_rag")
        
        assert rag.component_id == "test_rag"
        assert rag.transformer == transformer
        assert len(rag.knowledge_base) == 2
    
    @pytest.mark.asyncio
    async def test_rag_generation(self):
        """Test RAG generation with retrieval."""
        config = TransformerConfig(d_model=64, num_layers=1, vocab_size=1000)
        transformer = AdvancedTransformer(config)
        
        knowledge_base = {
            "doc1": {"text": "ObsidianOS is an AI system"},
            "doc2": {"text": "Transformers are neural networks"}
        }
        
        rag = RetrievalAugmentedGeneration(transformer, knowledge_base, "test_rag")
        
        # Test generation
        query_tokens = [1, 2, 3]
        results = await rag.generate_with_retrieval(query_tokens, max_retrieved=1)
        
        assert "query_embeddings" in results
        assert "retrieved_knowledge" in results
        assert "augmented_tokens" in results
        assert "response_embeddings" in results


class TestTransformerArchitectureManager:
    """Test transformer architecture manager."""
    
    def test_manager_initialization(self):
        """Test manager initialization."""
        system_config = SystemConfig()
        manager = TransformerArchitectureManager(system_config)
        
        assert manager.system_config == system_config
        assert len(manager.transformers) == 0
        assert len(manager.multimodal_transformers) == 0
        assert len(manager.rag_systems) == 0
    
    @pytest.mark.asyncio
    async def test_manager_initialize(self):
        """Test manager initialization process."""
        system_config = SystemConfig()
        manager = TransformerArchitectureManager(system_config)
        
        await manager.initialize()
        
        assert "language_understanding" in manager.transformers
        assert "cross_domain" in manager.multimodal_transformers
        assert "knowledge_grounded" in manager.rag_systems
    
    @pytest.mark.asyncio
    async def test_process_natural_language(self):
        """Test natural language processing."""
        system_config = SystemConfig()
        manager = TransformerArchitectureManager(system_config)
        await manager.initialize()
        
        result = await manager.process_natural_language("Hello world")
        
        assert "embeddings" in result
        assert "tokens" in result
        assert "metrics" in result
    
    @pytest.mark.asyncio
    async def test_process_multimodal(self):
        """Test multi-modal processing."""
        system_config = SystemConfig()
        manager = TransformerArchitectureManager(system_config)
        await manager.initialize()
        
        result = await manager.process_multimodal("Hello world", None)
        
        assert "text_embeddings" in result
    
    @pytest.mark.asyncio
    async def test_generate_with_knowledge(self):
        """Test knowledge-grounded generation."""
        system_config = SystemConfig()
        manager = TransformerArchitectureManager(system_config)
        await manager.initialize()
        
        result = await manager.generate_with_knowledge("What is ObsidianOS?")
        
        assert "query_embeddings" in result
        assert "retrieved_knowledge" in result
    
    def test_get_system_metrics(self):
        """Test system metrics collection."""
        system_config = SystemConfig()
        manager = TransformerArchitectureManager(system_config)
        
        metrics = manager.get_system_metrics()
        
        assert "transformers" in metrics
        assert "performance_metrics" in metrics
        assert "active_models" in metrics
    
    @pytest.mark.asyncio
    async def test_create_transformer_manager(self):
        """Test transformer manager creation function."""
        system_config = SystemConfig()
        
        manager = await create_transformer_manager(system_config)
        
        assert isinstance(manager, TransformerArchitectureManager)
        assert len(manager.transformers) > 0


class TestIntegrationScenarios:
    """Test integration scenarios."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_processing(self):
        """Test end-to-end transformer processing."""
        system_config = SystemConfig()
        manager = await create_transformer_manager(system_config)
        
        # Test natural language understanding
        text_result = await manager.process_natural_language(
            "Create a new user account with email validation"
        )
        
        assert text_result["embeddings"] is not None
        assert len(text_result["tokens"]) > 0
        
        # Test knowledge-grounded generation
        knowledge_result = await manager.generate_with_knowledge(
            "How does ObsidianOS handle security?"
        )
        
        assert knowledge_result["retrieved_knowledge"] is not None
        
        # Test multi-modal processing
        multimodal_result = await manager.process_multimodal(
            "Analyze this image", None
        )
        
        assert multimodal_result["text_embeddings"] is not None
    
    @pytest.mark.asyncio
    async def test_performance_under_load(self):
        """Test transformer performance under load."""
        system_config = SystemConfig()
        manager = await create_transformer_manager(system_config)
        
        # Process multiple requests
        tasks = []
        for i in range(5):
            task = manager.process_natural_language(f"Request {i}")
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 5
        for result in results:
            assert "embeddings" in result
            assert "metrics" in result
    
    @pytest.mark.asyncio
    async def test_error_handling(self):
        """Test error handling in transformer processing."""
        system_config = SystemConfig()
        manager = TransformerArchitectureManager(system_config)
        
        # Test processing without initialization
        try:
            await manager.process_natural_language("test")
            assert False, "Should have raised an error"
        except ValueError:
            pass  # Expected error
        
        # Test with invalid component ID
        await manager.initialize()
        
        try:
            await manager.process_natural_language("test", "invalid_component")
            assert False, "Should have raised an error"
        except ValueError:
            pass  # Expected error


if __name__ == "__main__":
    pytest.main([__file__])