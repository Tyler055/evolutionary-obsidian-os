"""
Demonstration of transformer architectures and attention mechanisms in ObsidianOS.

This demo showcases:
1. Advanced transformer models for natural language understanding
2. Multi-modal transformers for cross-domain reasoning
3. Sparse attention mechanisms for computational efficiency
4. Retrieval-augmented generation for knowledge-grounded responses
"""

import asyncio
import time
import json
from typing import Dict, Any

from obsidian_os.core.config import SystemConfig
from obsidian_os.core.transformer_architectures import (
    create_transformer_manager,
    TransformerConfig,
    AttentionConfig
)
from obsidian_os.components.interpreter import InterpreterComponent
from obsidian_os.utils.logging import get_component_logger


class TransformerDemo:
    """Demonstration of transformer architectures."""
    
    def __init__(self):
        self.logger = get_component_logger("TransformerDemo")
        self.system_config = SystemConfig()
        self.transformer_manager = None
        self.interpreter = None
    
    async def initialize(self):
        """Initialize demo components."""
        try:
            self.logger.info("Initializing transformer demo...")
            
            # Initialize transformer manager
            self.transformer_manager = await create_transformer_manager(self.system_config)
            
            # Initialize interpreter with transformer support
            self.interpreter = InterpreterComponent("demo_interpreter")
            await self.interpreter.startup()
            
            self.logger.info("Transformer demo initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Demo initialization failed: {e}")
            raise
    
    async def demo_natural_language_understanding(self):
        """Demonstrate natural language understanding with transformers."""
        print("\n" + "="*60)
        print("NATURAL LANGUAGE UNDERSTANDING DEMO")
        print("="*60)
        
        test_texts = [
            "Create a new user account with email validation and password strength checking",
            "Analyze the performance metrics and generate a comprehensive report",
            "Delete all temporary files older than 30 days from the cache directory",
            "Implement a secure authentication system with multi-factor authentication"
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
    
    async def demo_multimodal_processing(self):
        """Demonstrate multi-modal transformer processing."""
        print("\n" + "="*60)
        print("MULTI-MODAL PROCESSING DEMO")
        print("="*60)
        
        test_scenarios = [
            {
                "text": "Analyze this user interface design for accessibility issues",
                "has_image": True,
                "description": "UI design analysis"
            },
            {
                "text": "Generate a caption for this technical diagram",
                "has_image": True,
                "description": "Technical diagram captioning"
            },
            {
                "text": "Compare the visual elements with the text description",
                "has_image": True,
                "description": "Cross-modal comparison"
            }
        ]
        
        for i, scenario in enumerate(test_scenarios, 1):
            print(f"\n{i}. Scenario: {scenario['description']}")
            print(f"   Text: '{scenario['text']}'")
            print(f"   Image: {'Present' if scenario['has_image'] else 'None'}")
            
            start_time = time.time()
            
            # Simulate image data
            image_data = b"fake_image_data" if scenario['has_image'] else None
            
            # Process multi-modal input
            result = await self.transformer_manager.process_multimodal(
                scenario['text'], image_data
            )
            
            processing_time = time.time() - start_time
            
            # Display results
            print(f"   Results:")
            print(f"     - Text embeddings: {result['text_embeddings'].shape}")
            if 'vision_embeddings' in result:
                print(f"     - Vision embeddings: {result['vision_embeddings'].shape}")
            if 'cross_modal_embeddings' in result:
                print(f"     - Cross-modal embeddings: {result['cross_modal_embeddings'].shape}")
            print(f"   Processing time: {processing_time:.3f}s")
    
    async def demo_retrieval_augmented_generation(self):
        """Demonstrate retrieval-augmented generation."""
        print("\n" + "="*60)
        print("RETRIEVAL-AUGMENTED GENERATION DEMO")
        print("="*60)
        
        test_queries = [
            "What is ObsidianOS and how does it work?",
            "How do transformer architectures improve language understanding?",
            "What are the benefits of adaptive fidelity in AI systems?",
            "Explain the security features of the system"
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
                print(f"     {j}. {knowledge['content']['text'][:60]}...")
                print(f"        Similarity: {knowledge['similarity']:.3f}")
            
            print(f"   Augmented tokens: {len(result['augmented_tokens'])}")
            print(f"   Processing time: {processing_time:.3f}s")
    
    async def demo_sparse_attention_efficiency(self):
        """Demonstrate sparse attention efficiency."""
        print("\n" + "="*60)
        print("SPARSE ATTENTION EFFICIENCY DEMO")
        print("="*60)
        
        # Test different attention patterns
        attention_patterns = ["local", "strided", "random"]
        test_text = "This is a longer text sequence that will be used to test the efficiency of different sparse attention patterns in the transformer architecture."
        
        for pattern in attention_patterns:
            print(f"\nTesting {pattern} attention pattern:")
            
            # Create transformer with specific attention pattern
            config = TransformerConfig(
                d_model=256,
                num_layers=2,
                num_heads=8,
                attention_config=AttentionConfig(
                    d_model=256,
                    num_heads=8,
                    sparse_attention=True,
                    sparse_pattern=pattern,
                    sparse_block_size=32
                )
            )
            
            from obsidian_os.core.transformer_architectures import AdvancedTransformer
            transformer = AdvancedTransformer(config, f"sparse_{pattern}")
            
            # Process text multiple times to get average
            times = []
            for _ in range(3):
                start_time = time.time()
                
                tokens = self.transformer_manager._text_to_tokens(test_text)
                await transformer.encode(tokens)
                
                times.append(time.time() - start_time)
            
            avg_time = sum(times) / len(times)
            metrics = transformer.get_performance_metrics()
            
            print(f"   Average processing time: {avg_time:.3f}s")
            print(f"   Throughput: {metrics['throughput']:.2f} req/s")
            print(f"   Pattern efficiency: {pattern}")
    
    async def demo_interpreter_integration(self):
        """Demonstrate interpreter integration with transformers."""
        print("\n" + "="*60)
        print("INTERPRETER INTEGRATION DEMO")
        print("="*60)
        
        test_requests = [
            {
                "content": "I need to create a secure user authentication system",
                "session_id": "demo_session_1",
                "operation": "understand_context"
            },
            {
                "text": "Analyze this code for security vulnerabilities",
                "image_data": None,
                "operation": "process_multimodal"
            },
            {
                "query": "How does the Ten-Minute Covenant protocol work?",
                "operation": "generate_knowledge_response"
            }
        ]
        
        for i, request in enumerate(test_requests, 1):
            operation = request.get('operation', 'understand_context')
            print(f"\n{i}. Operation: {operation}")
            
            start_time = time.time()
            
            # Process request through interpreter
            result = await self.interpreter.process_request(request)
            
            processing_time = time.time() - start_time
            
            # Display results based on operation type
            if operation == "understand_context":
                print(f"   Understanding confidence: {result.get('understanding_confidence', 0):.3f}")
                semantic = result.get('semantic_analysis', {})
                print(f"   Entities found: {len(semantic.get('entities', []))}")
                print(f"   Complexity level: {semantic.get('complexity_level', 'unknown')}")
                
            elif operation == "process_multimodal":
                if 'error' not in result:
                    print(f"   Multi-modal processing successful")
                    print(f"   Result keys: {list(result.keys())}")
                else:
                    print(f"   Error: {result['error']}")
                    
            elif operation == "generate_knowledge_response":
                if 'error' not in result:
                    print(f"   Knowledge generation successful")
                    print(f"   Retrieved items: {len(result.get('retrieved_knowledge', []))}")
                else:
                    print(f"   Error: {result['error']}")
            
            print(f"   Processing time: {processing_time:.3f}s")
    
    async def demo_performance_metrics(self):
        """Demonstrate performance metrics collection."""
        print("\n" + "="*60)
        print("PERFORMANCE METRICS DEMO")
        print("="*60)
        
        # Get system metrics
        system_metrics = self.transformer_manager.get_system_metrics()
        
        print("\nTransformer System Metrics:")
        print(f"Active models:")
        active_models = system_metrics['active_models']
        print(f"  - Transformers: {active_models['transformers']}")
        print(f"  - Multi-modal: {active_models['multimodal']}")
        print(f"  - RAG systems: {active_models['rag_systems']}")
        
        print(f"\nTransformer Performance:")
        for name, metrics in system_metrics['transformers'].items():
            print(f"  {name}:")
            print(f"    - Inference count: {metrics['inference_count']}")
            print(f"    - Average latency: {metrics['average_latency']:.3f}s")
            print(f"    - Throughput: {metrics['throughput']:.2f} req/s")
        
        # Get interpreter metrics
        interpreter_metrics = await self.interpreter.process_request({'operation': 'get_metrics'})
        
        print(f"\nInterpreter Metrics:")
        print(f"  - Requests processed: {interpreter_metrics['requests_processed']}")
        print(f"  - Context hits: {interpreter_metrics['context_hits']}")
        print(f"  - Context misses: {interpreter_metrics['context_misses']}")
        print(f"  - Average complexity: {interpreter_metrics['average_complexity']:.3f}")
        print(f"  - Transformer enabled: {interpreter_metrics['transformer_enabled']}")
    
    async def run_full_demo(self):
        """Run the complete transformer demo."""
        try:
            await self.initialize()
            
            print("ObsidianOS Transformer Architectures Demo")
            print("=" * 60)
            print("This demo showcases advanced transformer capabilities:")
            print("1. Natural Language Understanding")
            print("2. Multi-Modal Processing")
            print("3. Retrieval-Augmented Generation")
            print("4. Sparse Attention Efficiency")
            print("5. Interpreter Integration")
            print("6. Performance Metrics")
            
            # Run all demos
            await self.demo_natural_language_understanding()
            await self.demo_multimodal_processing()
            await self.demo_retrieval_augmented_generation()
            await self.demo_sparse_attention_efficiency()
            await self.demo_interpreter_integration()
            await self.demo_performance_metrics()
            
            print("\n" + "="*60)
            print("DEMO COMPLETE")
            print("="*60)
            print("All transformer architecture features demonstrated successfully!")
            
        except Exception as e:
            self.logger.error(f"Demo failed: {e}")
            print(f"\nDemo failed with error: {e}")
        
        finally:
            # Cleanup
            if self.transformer_manager:
                await self.transformer_manager.shutdown()
            if self.interpreter:
                await self.interpreter.shutdown()


async def main():
    """Run the transformer demo."""
    demo = TransformerDemo()
    await demo.run_full_demo()


if __name__ == "__main__":
    asyncio.run(main())