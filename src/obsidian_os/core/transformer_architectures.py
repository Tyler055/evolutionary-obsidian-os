"""
Transformer-based architectures and attention mechanisms for ObsidianOS.

This module implements advanced transformer models for natural language understanding,
multi-modal reasoning, sparse attention mechanisms, and retrieval-augmented generation.
Integrates with the adaptive fidelity system for efficient resource utilization.
"""

import asyncio
import math
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass
from abc import ABC, abstractmethod
import logging
import hashlib
import json

from obsidian_os.core.config import SystemConfig
from obsidian_os.security.binary_frame import BinaryFrame
from obsidian_os.utils.logging import get_component_logger
# Cache management will be handled internally
from obsidian_os.core.adaptive_fidelity import AdaptiveFidelitySystem


@dataclass
class AttentionConfig:
    """Configuration for attention mechanisms."""
    d_model: int = 512
    num_heads: int = 8
    dropout: float = 0.1
    max_seq_length: int = 2048
    sparse_attention: bool = True
    sparse_pattern: str = "local"  # local, strided, random
    sparse_block_size: int = 64


@dataclass
class TransformerConfig:
    """Configuration for transformer models."""
    vocab_size: int = 50000
    d_model: int = 512
    num_layers: int = 6
    num_heads: int = 8
    d_ff: int = 2048
    dropout: float = 0.1
    max_seq_length: int = 2048
    attention_config: AttentionConfig = None
    
    def __post_init__(self):
        if self.attention_config is None:
            self.attention_config = AttentionConfig(
                d_model=self.d_model,
                num_heads=self.num_heads,
                dropout=self.dropout,
                max_seq_length=self.max_seq_length
            )


class SparseAttention:
    """Sparse attention mechanism for computational efficiency."""
    
    def __init__(self, config: AttentionConfig):
        self.config = config
        self.logger = get_component_logger("SparseAttention")
        
    def create_sparse_mask(self, seq_length: int, pattern: str = "local") -> np.ndarray:
        """Create sparse attention mask based on pattern."""
        mask = np.zeros((seq_length, seq_length), dtype=bool)
        
        if pattern == "local":
            # Local attention pattern - attend to nearby tokens
            window_size = self.config.sparse_block_size
            for i in range(seq_length):
                start = max(0, i - window_size // 2)
                end = min(seq_length, i + window_size // 2 + 1)
                mask[i, start:end] = True
                
        elif pattern == "strided":
            # Strided attention pattern - attend to every k-th token
            stride = self.config.sparse_block_size
            for i in range(seq_length):
                mask[i, ::stride] = True
                mask[i, i] = True  # Always attend to self
                
        elif pattern == "random":
            # Random sparse attention
            sparsity = 0.1  # 10% of connections
            num_connections = int(seq_length * sparsity)
            for i in range(seq_length):
                indices = np.random.choice(seq_length, num_connections, replace=False)
                mask[i, indices] = True
                mask[i, i] = True  # Always attend to self
                
        return mask
    
    def apply_sparse_attention(self, query: np.ndarray, key: np.ndarray, 
                             value: np.ndarray, mask: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Apply sparse attention computation."""
        # Handle batch dimensions properly
        if len(query.shape) == 3:  # (batch, seq, d_k)
            batch_size, seq_len, d_k = query.shape
            
            # Compute attention scores for each batch item
            scores = np.zeros((batch_size, seq_len, seq_len))
            
            for b in range(batch_size):
                scores[b] = np.matmul(query[b], key[b].T) / math.sqrt(d_k)
        else:  # 2D case (seq, d_k)
            scores = np.matmul(query, key.T) / math.sqrt(query.shape[-1])
        
        # Apply sparse mask
        scores = np.where(mask, scores, -np.inf)
        
        # Apply softmax
        attention_weights = self._softmax(scores)
        
        # Apply attention to values
        if len(query.shape) == 3:
            output = np.zeros_like(value)
            for b in range(batch_size):
                output[b] = np.matmul(attention_weights[b], value[b])
        else:
            output = np.matmul(attention_weights, value)
        
        return output, attention_weights
    
    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """Numerically stable softmax."""
        exp_x = np.exp(x - np.max(x, axis=-1, keepdims=True))
        return exp_x / np.sum(exp_x, axis=-1, keepdims=True)


class MultiHeadAttention:
    """Multi-head attention mechanism with sparse attention support."""
    
    def __init__(self, config: AttentionConfig):
        self.config = config
        self.sparse_attention = SparseAttention(config)
        self.logger = get_component_logger("MultiHeadAttention")
        
        # Initialize weight matrices (simplified for demonstration)
        self.d_k = config.d_model // config.num_heads
        self.num_heads = config.num_heads
        
    def forward(self, query: np.ndarray, key: np.ndarray, value: np.ndarray,
                mask: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
        """Forward pass through multi-head attention."""
        batch_size, seq_length, d_model = query.shape
        
        # Ensure d_model is divisible by num_heads
        if d_model % self.num_heads != 0:
            self.logger.warning(f"d_model ({d_model}) not divisible by num_heads ({self.num_heads}), adjusting")
            self.d_k = d_model // self.num_heads
            self.num_heads = d_model // self.d_k
        
        # Reshape for multi-head attention
        try:
            query = query.reshape(batch_size, seq_length, self.num_heads, self.d_k)
            key = key.reshape(batch_size, seq_length, self.num_heads, self.d_k)
            value = value.reshape(batch_size, seq_length, self.num_heads, self.d_k)
        except ValueError as e:
            self.logger.error(f"Reshape error: {e}, shapes: query={query.shape}, expected=({batch_size}, {seq_length}, {self.num_heads}, {self.d_k})")
            # Fall back to simple attention without multi-head
            return self._simple_attention(query, key, value, mask)
        
        # Transpose for attention computation
        query = query.transpose(0, 2, 1, 3)  # (batch, heads, seq, d_k)
        key = key.transpose(0, 2, 1, 3)
        value = value.transpose(0, 2, 1, 3)
        
        # Create sparse mask if enabled
        if self.config.sparse_attention and mask is None:
            mask = self.sparse_attention.create_sparse_mask(
                seq_length, self.config.sparse_pattern
            )
        
        # Apply attention for each head
        attention_outputs = []
        attention_weights_list = []
        
        for head in range(self.num_heads):
            head_query = query[:, head, :, :]
            head_key = key[:, head, :, :]
            head_value = value[:, head, :, :]
            
            if mask is not None:
                output, weights = self.sparse_attention.apply_sparse_attention(
                    head_query, head_key, head_value, mask
                )
            else:
                # Standard attention
                scores = np.matmul(head_query, head_key.transpose(-2, -1)) / math.sqrt(self.d_k)
                weights = self.sparse_attention._softmax(scores)
                output = np.matmul(weights, head_value)
            
            attention_outputs.append(output)
            attention_weights_list.append(weights)
        
        # Concatenate heads
        concatenated = np.concatenate(attention_outputs, axis=-1)
        
        # Reshape back to original dimensions
        output = concatenated.reshape(batch_size, seq_length, d_model)
        
        return output, attention_weights_list
    
    def _simple_attention(self, query: np.ndarray, key: np.ndarray, value: np.ndarray,
                         mask: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
        """Simple attention fallback when multi-head reshaping fails."""
        batch_size, seq_length, d_model = query.shape
        
        # Create mask if needed
        if self.config.sparse_attention and mask is None:
            mask = self.sparse_attention.create_sparse_mask(
                seq_length, self.config.sparse_pattern
            )
        
        # Apply simple attention
        if mask is not None:
            output, weights = self.sparse_attention.apply_sparse_attention(
                query, key, value, mask
            )
        else:
            # Standard attention computation
            scores = np.matmul(query, key.transpose(0, 2, 1)) / math.sqrt(d_model)
            weights = self.sparse_attention._softmax(scores)
            output = np.matmul(weights, value)
        
        return output, [weights]  # Return as list for consistency


class TransformerBlock:
    """Single transformer block with attention and feed-forward layers."""
    
    def __init__(self, config: TransformerConfig):
        self.config = config
        self.attention = MultiHeadAttention(config.attention_config)
        self.logger = get_component_logger("TransformerBlock")
        
    def forward(self, x: np.ndarray, mask: Optional[np.ndarray] = None) -> np.ndarray:
        """Forward pass through transformer block."""
        # Multi-head attention with residual connection
        attention_output, _ = self.attention.forward(x, x, x, mask)
        x = x + attention_output  # Residual connection
        x = self._layer_norm(x)   # Layer normalization
        
        # Feed-forward network with residual connection
        ff_output = self._feed_forward(x)
        x = x + ff_output  # Residual connection
        x = self._layer_norm(x)   # Layer normalization
        
        return x
    
    def _feed_forward(self, x: np.ndarray) -> np.ndarray:
        """Feed-forward network."""
        # Simplified feed-forward implementation
        # In practice, this would use proper weight matrices
        hidden = np.maximum(0, x @ np.random.randn(x.shape[-1], self.config.d_ff))  # ReLU
        output = hidden @ np.random.randn(self.config.d_ff, x.shape[-1])
        return output
    
    def _layer_norm(self, x: np.ndarray, epsilon: float = 1e-6) -> np.ndarray:
        """Layer normalization."""
        mean = np.mean(x, axis=-1, keepdims=True)
        variance = np.var(x, axis=-1, keepdims=True)
        return (x - mean) / np.sqrt(variance + epsilon)


class AdvancedTransformer:
    """Advanced transformer model for natural language understanding."""
    
    def __init__(self, config: TransformerConfig, component_id: str = "transformer"):
        self.config = config
        self.component_id = component_id
        self.logger = get_component_logger(f"AdvancedTransformer-{component_id}")
        
        # Initialize transformer blocks
        self.blocks = [TransformerBlock(config) for _ in range(config.num_layers)]
        
        # Initialize embeddings (simplified)
        self.embedding_dim = config.d_model
        self.vocab_size = config.vocab_size
        
        # Performance tracking
        self.inference_count = 0
        self.total_latency = 0.0
        
    async def encode(self, input_tokens: List[int], 
                    attention_mask: Optional[np.ndarray] = None) -> np.ndarray:
        """Encode input tokens to contextual representations."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Convert tokens to embeddings
            embeddings = self._embed_tokens(input_tokens)
            
            # Add positional encodings
            embeddings = self._add_positional_encoding(embeddings)
            
            # Pass through transformer blocks
            hidden_states = embeddings
            for block in self.blocks:
                hidden_states = block.forward(hidden_states, attention_mask)
            
            # Update performance metrics
            self.inference_count += 1
            latency = asyncio.get_event_loop().time() - start_time
            self.total_latency += latency
            
            self.logger.debug(f"Encoded sequence of length {len(input_tokens)} in {latency:.3f}s")
            
            return hidden_states
            
        except Exception as e:
            self.logger.error(f"Error during encoding: {e}")
            raise
    
    def _embed_tokens(self, tokens: List[int]) -> np.ndarray:
        """Convert tokens to embeddings."""
        # Simplified embedding lookup
        batch_size = 1
        seq_length = len(tokens)
        
        # Random embeddings for demonstration
        embeddings = np.random.randn(batch_size, seq_length, self.embedding_dim) * 0.1
        
        return embeddings
    
    def _add_positional_encoding(self, embeddings: np.ndarray) -> np.ndarray:
        """Add positional encodings to embeddings."""
        batch_size, seq_length, d_model = embeddings.shape
        
        # Create positional encoding matrix
        pos_encoding = np.zeros((seq_length, d_model))
        
        for pos in range(seq_length):
            for i in range(0, d_model, 2):
                pos_encoding[pos, i] = math.sin(pos / (10000 ** (i / d_model)))
                if i + 1 < d_model:
                    pos_encoding[pos, i + 1] = math.cos(pos / (10000 ** (i / d_model)))
        
        # Add to embeddings
        embeddings += pos_encoding[np.newaxis, :, :]
        
        return embeddings
    
    def get_performance_metrics(self) -> Dict[str, float]:
        """Get performance metrics for monitoring."""
        avg_latency = self.total_latency / max(1, self.inference_count)
        
        return {
            "inference_count": self.inference_count,
            "average_latency": avg_latency,
            "total_latency": self.total_latency,
            "throughput": self.inference_count / max(0.001, self.total_latency)
        }


class MultiModalTransformer:
    """Multi-modal transformer for cross-domain reasoning."""
    
    def __init__(self, text_config: TransformerConfig, 
                 vision_config: Optional[TransformerConfig] = None,
                 component_id: str = "multimodal"):
        self.component_id = component_id
        self.logger = get_component_logger(f"MultiModalTransformer-{component_id}")
        
        # Text transformer
        self.text_transformer = AdvancedTransformer(text_config, f"{component_id}-text")
        
        # Vision transformer (if provided)
        self.vision_transformer = None
        if vision_config:
            self.vision_transformer = AdvancedTransformer(vision_config, f"{component_id}-vision")
        
        # Cross-modal attention
        self.cross_modal_attention = MultiHeadAttention(text_config.attention_config)
        
    async def process_multimodal_input(self, text_tokens: List[int],
                                     image_features: Optional[np.ndarray] = None) -> Dict[str, np.ndarray]:
        """Process multi-modal input and return cross-domain representations."""
        results = {}
        
        # Process text
        text_embeddings = await self.text_transformer.encode(text_tokens)
        results["text_embeddings"] = text_embeddings
        
        # Process vision if available
        if image_features is not None and self.vision_transformer:
            # Convert image features to token-like representation
            image_tokens = self._image_to_tokens(image_features)
            vision_embeddings = await self.vision_transformer.encode(image_tokens)
            results["vision_embeddings"] = vision_embeddings
            
            # Cross-modal attention
            cross_modal_output, _ = self.cross_modal_attention.forward(
                text_embeddings, vision_embeddings, vision_embeddings
            )
            results["cross_modal_embeddings"] = cross_modal_output
        
        return results
    
    def _image_to_tokens(self, image_features: np.ndarray) -> List[int]:
        """Convert image features to token representation."""
        # Simplified image tokenization
        # In practice, this would use proper image tokenization methods
        flattened = image_features.flatten()
        # Limit to reasonable number of tokens and ensure they're within vocab size
        max_tokens = min(100, len(flattened))
        tokens = [int(abs(x * 1000)) % self.text_transformer.vocab_size for x in flattened[:max_tokens]]
        return tokens


class RetrievalAugmentedGeneration:
    """Retrieval-augmented generation for knowledge-grounded responses."""
    
    def __init__(self, transformer: AdvancedTransformer, 
                 knowledge_base: Optional[Dict[str, Any]] = None,
                 component_id: str = "rag"):
        self.transformer = transformer
        self.component_id = component_id
        self.logger = get_component_logger(f"RAG-{component_id}")
        
        # Knowledge base for retrieval
        self.knowledge_base = knowledge_base or {}
        self.knowledge_embeddings = {}
        
        # Cache for retrieved knowledge (simple dict for now)
        self.knowledge_cache = {}
        
    async def generate_with_retrieval(self, query_tokens: List[int],
                                    max_retrieved: int = 5) -> Dict[str, Any]:
        """Generate response with retrieved knowledge augmentation."""
        try:
            # Encode query
            query_embeddings = await self.transformer.encode(query_tokens)
            
            # Retrieve relevant knowledge
            retrieved_knowledge = await self._retrieve_knowledge(
                query_embeddings, max_retrieved
            )
            
            # Augment query with retrieved knowledge
            augmented_tokens = self._augment_query(query_tokens, retrieved_knowledge)
            
            # Generate response with augmented context
            response_embeddings = await self.transformer.encode(augmented_tokens)
            
            return {
                "query_embeddings": query_embeddings,
                "retrieved_knowledge": retrieved_knowledge,
                "augmented_tokens": augmented_tokens,
                "response_embeddings": response_embeddings
            }
            
        except Exception as e:
            self.logger.error(f"Error in retrieval-augmented generation: {e}")
            raise
    
    async def _retrieve_knowledge(self, query_embeddings: np.ndarray,
                                max_retrieved: int) -> List[Dict[str, Any]]:
        """Retrieve relevant knowledge from knowledge base."""
        if not self.knowledge_base:
            return []
        
        # Compute similarity scores (simplified)
        similarities = []
        
        for doc_id, doc_content in self.knowledge_base.items():
            # Get or compute document embeddings
            if doc_id not in self.knowledge_embeddings:
                doc_tokens = self._text_to_tokens(doc_content.get("text", ""))
                doc_embeddings = await self.transformer.encode(doc_tokens)
                self.knowledge_embeddings[doc_id] = doc_embeddings
            
            doc_embeddings = self.knowledge_embeddings[doc_id]
            
            # Compute cosine similarity
            similarity = self._cosine_similarity(
                query_embeddings.mean(axis=1),  # Average over sequence
                doc_embeddings.mean(axis=1)
            )
            
            similarities.append({
                "doc_id": doc_id,
                "content": doc_content,
                "similarity": similarity
            })
        
        # Sort by similarity and return top results
        similarities.sort(key=lambda x: x["similarity"], reverse=True)
        return similarities[:max_retrieved]
    
    def _augment_query(self, query_tokens: List[int], 
                      retrieved_knowledge: List[Dict[str, Any]]) -> List[int]:
        """Augment query with retrieved knowledge."""
        augmented_tokens = query_tokens.copy()
        
        # Add retrieved knowledge as context
        for knowledge in retrieved_knowledge:
            knowledge_text = knowledge["content"].get("text", "")
            knowledge_tokens = self._text_to_tokens(knowledge_text)
            augmented_tokens.extend(knowledge_tokens[:100])  # Limit context length
        
        return augmented_tokens
    
    def _text_to_tokens(self, text: str) -> List[int]:
        """Convert text to tokens (simplified tokenization)."""
        # Simplified tokenization - in practice use proper tokenizer
        words = text.lower().split()
        tokens = [hash(word) % self.transformer.vocab_size for word in words]
        return tokens
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Compute cosine similarity between two vectors."""
        dot_product = np.dot(a.flatten(), b.flatten())
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        return dot_product / (norm_a * norm_b)


class TransformerArchitectureManager:
    """Manager for transformer architectures in ObsidianOS."""
    
    def __init__(self, system_config: SystemConfig):
        self.system_config = system_config
        self.logger = get_component_logger("TransformerArchitectureManager")
        
        # Initialize transformer models
        self.transformers: Dict[str, AdvancedTransformer] = {}
        self.multimodal_transformers: Dict[str, MultiModalTransformer] = {}
        self.rag_systems: Dict[str, RetrievalAugmentedGeneration] = {}
        
        # Adaptive fidelity integration
        self.adaptive_fidelity = AdaptiveFidelitySystem()
        
        # Performance tracking
        self.performance_metrics = {}
        
    async def initialize(self):
        """Initialize transformer architectures."""
        try:
            self.logger.info("Initializing transformer architectures...")
            
            # Create default transformer configurations
            default_config = TransformerConfig(
                vocab_size=50000,
                d_model=512,
                num_layers=6,
                num_heads=8,
                d_ff=2048,
                dropout=0.1,
                max_seq_length=2048
            )
            
            # Initialize language understanding transformer
            self.transformers["language_understanding"] = AdvancedTransformer(
                default_config, "language_understanding"
            )
            
            # Initialize multi-modal transformer
            self.multimodal_transformers["cross_domain"] = MultiModalTransformer(
                default_config, default_config, "cross_domain"
            )
            
            # Initialize RAG system
            self.rag_systems["knowledge_grounded"] = RetrievalAugmentedGeneration(
                self.transformers["language_understanding"], 
                self._load_knowledge_base(),
                "knowledge_grounded"
            )
            
            self.logger.info("Transformer architectures initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize transformer architectures: {e}")
            raise
    
    async def process_natural_language(self, text: str, 
                                     component_id: str = "language_understanding") -> Dict[str, Any]:
        """Process natural language input using transformer."""
        if component_id not in self.transformers:
            raise ValueError(f"Transformer {component_id} not found")
        
        transformer = self.transformers[component_id]
        
        # Convert text to tokens
        tokens = self._text_to_tokens(text)
        
        # Process with transformer
        embeddings = await transformer.encode(tokens)
        
        # Update performance metrics
        metrics = transformer.get_performance_metrics()
        self.performance_metrics[component_id] = metrics
        
        return {
            "embeddings": embeddings,
            "tokens": tokens,
            "metrics": metrics
        }
    
    async def process_multimodal(self, text: str, image_data: Optional[bytes] = None,
                               component_id: str = "cross_domain") -> Dict[str, Any]:
        """Process multi-modal input."""
        if component_id not in self.multimodal_transformers:
            raise ValueError(f"Multi-modal transformer {component_id} not found")
        
        transformer = self.multimodal_transformers[component_id]
        
        # Convert inputs
        text_tokens = self._text_to_tokens(text)
        image_features = self._process_image(image_data) if image_data else None
        
        # Process multi-modal input
        results = await transformer.process_multimodal_input(text_tokens, image_features)
        
        return results
    
    async def generate_with_knowledge(self, query: str,
                                    component_id: str = "knowledge_grounded") -> Dict[str, Any]:
        """Generate response with knowledge retrieval."""
        if component_id not in self.rag_systems:
            raise ValueError(f"RAG system {component_id} not found")
        
        rag_system = self.rag_systems[component_id]
        
        # Convert query to tokens
        query_tokens = self._text_to_tokens(query)
        
        # Generate with retrieval
        results = await rag_system.generate_with_retrieval(query_tokens)
        
        return results
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get comprehensive system metrics."""
        return {
            "transformers": {
                name: transformer.get_performance_metrics()
                for name, transformer in self.transformers.items()
            },
            "performance_metrics": self.performance_metrics,
            "active_models": {
                "transformers": len(self.transformers),
                "multimodal": len(self.multimodal_transformers),
                "rag_systems": len(self.rag_systems)
            }
        }
    
    def _text_to_tokens(self, text: str) -> List[int]:
        """Convert text to tokens."""
        # Simplified tokenization
        words = text.lower().split()
        tokens = [hash(word) % 50000 for word in words]
        return tokens[:2048]  # Limit sequence length
    
    def _process_image(self, image_data: bytes) -> np.ndarray:
        """Process image data to features."""
        # Simplified image processing
        # In practice, this would use proper image processing
        return np.random.randn(224, 224, 3)  # Dummy image features
    
    def _load_knowledge_base(self) -> Dict[str, Any]:
        """Load knowledge base for RAG."""
        # Simplified knowledge base
        return {
            "doc1": {"text": "ObsidianOS is a self-optimizing AI operating system"},
            "doc2": {"text": "The system uses transformer architectures for language understanding"},
            "doc3": {"text": "Adaptive fidelity enables efficient resource utilization"}
        }
    
    async def shutdown(self):
        """Shutdown transformer architectures."""
        self.logger.info("Shutting down transformer architectures...")
        
        # Clear models to free memory
        self.transformers.clear()
        self.multimodal_transformers.clear()
        self.rag_systems.clear()
        
        self.logger.info("Transformer architectures shutdown complete")


# Integration with ObsidianOS components
async def create_transformer_manager(system_config: SystemConfig) -> TransformerArchitectureManager:
    """Create and initialize transformer architecture manager."""
    manager = TransformerArchitectureManager(system_config)
    await manager.initialize()
    return manager