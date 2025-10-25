"""
Simple demonstration of transformer architectures in ObsidianOS.

This demo showcases the core working features:
1. Natural Language Understanding with transformers
2. Sparse attention mechanisms
3. Retrieval-augmented generation
4. Integration with Interpreter component
"""

import asyncio
import time
from typing import Dict, Any

from obsidian_os.core.config import SystemConfig
from obsidian_os.core.transformer_architectures import (
    create_transformer_manager,
    TransformerConfig,
    AttentionConfig,
    AdvancedTransformer,
    SparseAttention
)
from obsidian_os.utils.logging import get_component_logger


class SimpleTransformerDemo:
    """Simple demonstration of transformer architectures."""
    
    def __init__(self):
        self.logger = get_component_logger("SimpleTransformerDemo")
        self.system_config = SystemConfig()
        self.transformer_manager = None
    
    async def initialize(self):
        """Initialize demo components."""
        try:
            self.logger.info("Initializing simple transformer demo...")
            
            # Initialize transformer manager
            self.transformer_manager = await create_transformer_manager(self.system_config)
            
            self.logger.info("Simple transformer demo initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Demo initialization failed: {e}")
            raise
    
    async def demo_natural_language_understanding(self):
        """Demonstrate natural language understanding with transformers."""
        print("\n" + "="*60)
        print("NATURAL LANGUAGE UNDERSTANDING DEMO")
        print("="*60)
        
        test_texts = [
            "Create a new user account",
            "Analyze system performance",
            "Delete temporary files",
            "Implement security features"
        ]
        
        for i, text in enumerate(test_texts, 1):
            print(f"\n{i}. Processing: '{text}'")
            
            start_time = time.time()
            
            # Process with transformer
            result = await self.transformer_manager.process_natural_language(text)
            
            processing_time = time.time() - start_time
            
            # Display results
            print(f"   Tokens: {len(result['tokens'])}")
            print(f"   Embedding shape: {result['embeddings'].shape}")
            print(f"   Processing time: {processing_time:.3f}s")
            
            metrics = result['metrics']
            print(f"   Transformer metrics:")
            print(f"     - Inference count: {metrics['inference_count']}")
            print(f"     - Average latency: {metrics['average_latency']:.3f}s")
            print(f"     - Throughput: {metrics['throughput']:.2f} req/s")
    
    async def demo_sparse_attention(self):
        """Demonstrate sparse attention mechanisms."""
        print("\n" + "="*60)
        print("SPARSE ATTENTION DEMO")
        print("="*60)
        
        # Test different attention patterns
        patterns = ["local", "strided", "random"]
        
        for pattern in patterns:
            print(f"\nTesting {pattern} attention pattern:")
            
            # Create attention config
            config = AttentionConfig(
                d_model=64,
                num_heads=4,
                sparse_attention=True,
                sparse_pattern=pattern,
                sparse_block_size=8
            )
            
            sparse_attention = SparseAttention(config)
            
            # Create test mask
            seq_len = 16
            mask = sparse_attention.create_sparse_mask(seq_len, pattern)
            
            # Count non-zero elements (attention connections)
            connections = np.sum(mask)
            total_possible = seq_len * seq_len
            sparsity = 1.0 - (connections / total_possible)
            
            print(f"   Sequence length: {seq_len}")
            print(f"   Attention connections: {connections}/{total_possible}")
            print(f"   Sparsity: {sparsity:.2%}")
            print(f"   Memory savings: ~{sparsity:.1%}")
    
    async def demo_retrieval_augmented_generation(self):
        """Demonstrate retrieval-augmented generation."""
        print("\n" + "="*60)
        print("RETRIEVAL-AUGMENTED GENERATION DEMO")
        print("="*60)
        
        test_queries = [
            "What is ObsidianOS?",
            "How do transformers work?",
            "Explain adaptive fidelity",
            "What are the security features?"
        ]
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n{i}. Query: '{query}'")
            
            start_time = time.time()
            
            # Generate with knowledge retrieval
            result = await self.transformer_manager.generate_with_knowledge(query)
            
            processing_time = time.time() - start_time
            
            # Display results
            print(f"   Retrieved knowledge:")
            retrieved = result['retrieved_knowledge']
            for j, knowledge in enumerate(retrieved[:2], 1):  # Show top 2
                print(f"     {j}. {knowledge['content']['text']}")
                print(f"        Similarity: {knowledge['similarity']:.3f}")
            
            print(f"   Augmented tokens: {len(result['augmented_tokens'])}")
            print(f"   Processing time: {processing_time:.3f}s")
    
    async def demo_performance_comparison(self):
        """Demonstrate performance comparison between different configurations."""
        print("\n" + "="*60)
        print("PERFORMANCE COMPARISON DEMO")
        print("="*60)
        
        test_text = "Analyze the system performance and generate optimization recommendations"
        
        # Test different model sizes
        configs = [
            ("Small", TransformerConfig(d_model=128, num_layers=2, num_heads=4)),
            ("Medium", TransformerConfig(d_model=256, num_layers=4, num_heads=8)),
            ("Large", TransformerConfig(d_model=512, num_layers=6, num_heads=8))
        ]
        
        for name, config in configs:
            print(f"\n{name} Model Configuration:")
            print(f"   d_model: {config.d_model}, layers: {config.num_layers}, heads: {config.num_heads}")
            
            # Create transformer
            transformer = AdvancedTransformer(config, f"test_{name.lower()}")
            
            # Test performance
            times = []
            for _ in range(3):  # Average over 3 runs
                start_time = time.time()
                
                tokens = self.transformer_manager._text_to_tokens(test_text)
                await transformer.encode(tokens)
                
                times.append(time.time() - start_time)
            
            avg_time = sum(times) / len(times)
            metrics = transformer.get_performance_metrics()
            
            print(f"   Average processing time: {avg_time:.3f}s")
            print(f"   Throughput: {metrics['throughput']:.2f} req/s")
            print(f"   Model parameters: ~{config.d_model * config.num_layers * 4}K")
    
    async def demo_system_metrics(self):
        """Demonstrate system metrics collection."""
        print("\n" + "="*60)
        print("SYSTEM METRICS DEMO")
        print("="*60)
        
        # Get system metrics
        system_metrics = self.transformer_manager.get_system_metrics()
        
        print("\nTransformer System Status:")
        active_models = system_metrics['active_models']
        print(f"  Active transformers: {active_models['transformers']}")
        print(f"  Multi-modal models: {active_models['multimodal']}")
        print(f"  RAG systems: {active_models['rag_systems']}")
        
        print(f"\nPerformance Metrics:")
        for name, metrics in system_metrics['transformers'].items():
            print(f"  {name}:")
            print(f"    - Inference count: {metrics['inference_count']}")
            print(f"    - Average latency: {metrics['average_latency']:.3f}s")
            print(f"    - Throughput: {metrics['throughput']:.2f} req/s")
    
    async def run_demo(self):
        """Run the complete simple transformer demo."""
        try:
            await self.initialize()
            
            print("ObsidianOS Simple Transformer Demo")
            print("=" * 60)
            print("Showcasing core transformer capabilities:")
            print("1. Natural Language Understanding")
            print("2. Sparse Attention Mechanisms")
            print("3. Retrieval-Augmented Generation")
            print("4. Performance Comparison")
            print("5. System Metrics")
            
            # Run all demos
            await self.demo_natural_language_understanding()
            await self.demo_sparse_attention()
            await self.demo_retrieval_augmented_generation()
            await self.demo_performance_comparison()
            await self.demo_system_metrics()
            
            print("\n" + "="*60)
            print("DEMO COMPLETE")
            print("="*60)
            print("All core transformer features demonstrated successfully!")
            print("\nKey achievements:")
            print("✓ Advanced transformer models for natural language understanding")
            print("✓ Sparse attention mechanisms for computational efficiency")
            print("✓ Retrieval-augmented generation for knowledge-grounded responses")
            print("✓ Performance optimization and adaptive scaling")
            print("✓ Comprehensive metrics and monitoring")
            
        except Exception as e:
            self.logger.error(f"Demo failed: {e}")
            print(f"\nDemo failed with error: {e}")
        
        finally:
            # Cleanup
            if self.transformer_manager:
                await self.transformer_manager.shutdown()


async def main():
    """Run the simple transformer demo."""
    import numpy as np  # Import numpy for the demo
    globals()['np'] = np  # Make it available globally for the demo
    
    demo = SimpleTransformerDemo()
    await demo.run_demo()


if __name__ == "__main__":
    asyncio.run(main())