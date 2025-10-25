"""
Advanced Reasoning System Demo

This demo showcases the advanced reasoning and symbolic AI integration capabilities:
1. Neuro-symbolic reasoning for logical inference
2. Knowledge graph embeddings for structured reasoning
3. Causal inference for understanding cause-effect relationships
4. Probabilistic programming for uncertainty quantification

Requirements addressed: 1.1, 4.1, 4.2, 4.3
"""

import asyncio
import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from obsidian_os.core.advanced_reasoning import (
    AdvancedReasoningSystem,
    ReasoningType,
    KnowledgeEntity,
    KnowledgeRelation,
    CausalEdge,
    CausalRelationType
)


async def demo_neuro_symbolic_reasoning():
    """Demonstrate neuro-symbolic reasoning capabilities."""
    print("=== Neuro-Symbolic Reasoning Demo ===")
    
    reasoning_system = AdvancedReasoningSystem()
    await reasoning_system.initialize()
    
    # Add some symbolic rules
    reasoning_system.neuro_symbolic.add_symbolic_rule(
        "performance_rule",
        "high load",
        "Performance decreases when load is high",
        confidence=0.9
    )
    
    reasoning_system.neuro_symbolic.add_symbolic_rule(
        "security_rule", 
        "security threat",
        "System should activate security protocols",
        confidence=0.95
    )
    
    # Test symbolic reasoning
    test_cases = [
        {
            'query': "System is experiencing high load",
            'context': {
                'premises': ["System is experiencing high load"],
                'load_level': 'high'
            }
        },
        {
            'query': "Security threat detected",
            'context': {
                'premises': ["Security threat detected"],
                'threat_level': 'medium'
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test_case['query']}")
        result = await reasoning_system.reason(
            test_case['query'],
            test_case['context'],
            [ReasoningType.SYMBOLIC]
        )
        print(f"Conclusion: {result.conclusion}")
        print(f"Confidence: {result.confidence:.3f}")
        print(f"Evidence: {result.evidence}")
    
    await reasoning_system.shutdown()


async def demo_knowledge_graph_reasoning():
    """Demonstrate knowledge graph embedding and reasoning."""
    print("\n=== Knowledge Graph Reasoning Demo ===")
    
    reasoning_system = AdvancedReasoningSystem()
    await reasoning_system.initialize()
    
    # Add additional entities and relations
    entities = [
        KnowledgeEntity("cpu", "CPU", "hardware", {"type": "processor", "cores": 8}),
        KnowledgeEntity("memory", "Memory", "hardware", {"type": "RAM", "size": "16GB"}),
        KnowledgeEntity("optimization", "Optimization", "process", {"type": "AI-driven"}),
        KnowledgeEntity("workload", "Workload", "concept", {"intensity": "variable"})
    ]
    
    for entity in entities:
        reasoning_system.knowledge_graph.add_entity(entity)
    
    relations = [
        KnowledgeRelation("rel5", "cpu", "performance", "affects"),
        KnowledgeRelation("rel6", "memory", "performance", "affects"),
        KnowledgeRelation("rel7", "optimization", "performance", "improves"),
        KnowledgeRelation("rel8", "workload", "cpu", "utilizes"),
        KnowledgeRelation("rel9", "workload", "memory", "utilizes")
    ]
    
    for relation in relations:
        reasoning_system.knowledge_graph.add_relation(relation)
    
    # Test knowledge graph queries
    print("\n1. Finding paths between entities:")
    paths = reasoning_system.knowledge_graph.find_path("workload", "performance")
    for path in paths:
        print(f"Path: {' -> '.join(path)}")
    
    print("\n2. Entity similarity:")
    similarity = reasoning_system.knowledge_graph.compute_entity_similarity("cpu", "memory")
    print(f"CPU-Memory similarity: {similarity:.3f}")
    
    print("\n3. Entity neighbors:")
    neighbors = reasoning_system.knowledge_graph.get_entity_neighbors("performance")
    print(f"Performance neighbors: {neighbors}")
    
    await reasoning_system.shutdown()


async def demo_causal_inference():
    """Demonstrate causal inference capabilities."""
    print("\n=== Causal Inference Demo ===")
    
    reasoning_system = AdvancedReasoningSystem()
    await reasoning_system.initialize()
    
    # Add observational data
    import numpy as np
    
    # Simulate some data
    n_samples = 100
    user_load = np.random.uniform(0, 1, n_samples)
    ai_optimization = np.random.uniform(0, 1, n_samples)
    
    # Performance is negatively affected by load, positively by optimization
    performance = 0.8 - 0.6 * user_load + 0.4 * ai_optimization + np.random.normal(0, 0.1, n_samples)
    performance = np.clip(performance, 0, 1)
    
    # Add observations
    for i in range(n_samples):
        reasoning_system.causal_inference.add_observation("user_load", user_load[i])
        reasoning_system.causal_inference.add_observation("ai_optimization", ai_optimization[i])
        reasoning_system.causal_inference.add_observation("system_performance", performance[i])
    
    # Discover causal relationships
    print("\n1. Discovering causal relationships:")
    variables = ["user_load", "ai_optimization", "system_performance"]
    discovered_edges = reasoning_system.causal_inference.discover_causal_relationships(
        variables, significance_threshold=0.1
    )
    
    for edge in discovered_edges:
        print(f"Causal edge: {edge.cause} -> {edge.effect}")
        print(f"  Strength: {edge.strength:.3f}, Confidence: {edge.confidence:.3f}")
        print(f"  Evidence: {edge.evidence}")
    
    # Test causal inference
    print("\n2. Causal inference test:")
    result = await reasoning_system.reason(
        "What causes system performance changes?",
        {
            'variables': ['user_load', 'system_performance']
        },
        [ReasoningType.CAUSAL]
    )
    print(f"Conclusion: {result.conclusion}")
    print(f"Confidence: {result.confidence:.3f}")
    
    # Test intervention
    print("\n3. Intervention analysis:")
    effect, confidence = reasoning_system.causal_inference.infer_causal_effect(
        "user_load", "system_performance", 0.8  # High load intervention
    )
    print(f"Expected performance with high load (0.8): {effect:.3f} (confidence: {confidence:.3f})")
    
    await reasoning_system.shutdown()


async def demo_probabilistic_programming():
    """Demonstrate probabilistic programming capabilities."""
    print("\n=== Probabilistic Programming Demo ===")
    
    reasoning_system = AdvancedReasoningSystem()
    await reasoning_system.initialize()
    
    # Define additional probabilistic variables
    reasoning_system.probabilistic.define_variable(
        "threat_level",
        "beta",
        {"alpha": 2, "beta": 8}  # Low threat prior
    )
    
    reasoning_system.probabilistic.define_variable(
        "response_time",
        "normal",
        {"mean": 0.5, "std": 0.2},
        dependencies=["system_reliability", "threat_level"]
    )
    
    # Test probabilistic reasoning
    print("\n1. Prior sampling:")
    samples = reasoning_system.probabilistic.sample_variable("system_reliability", 1000)
    print(f"System reliability samples - Mean: {samples.mean():.3f}, Std: {samples.std():.3f}")
    
    print("\n2. Posterior inference:")
    evidence = {"performance_score": 0.9}  # High performance observed
    posterior = reasoning_system.probabilistic.compute_posterior("system_reliability", evidence)
    print(f"Posterior mean: {posterior['mean']:.3f}")
    print(f"Posterior std: {posterior['std']:.3f}")
    print(f"95% credible interval: [{posterior['credible_interval'][0]:.3f}, {posterior['credible_interval'][1]:.3f}]")
    
    print("\n3. Mutual information:")
    mi = reasoning_system.probabilistic.compute_mutual_information("system_reliability", "threat_level")
    print(f"Mutual information between reliability and threat level: {mi:.3f}")
    
    # Test probabilistic reasoning query
    print("\n4. Probabilistic reasoning test:")
    result = await reasoning_system.reason(
        "What is the probability of system reliability given high performance?",
        {
            'evidence': {'performance_score': 0.9}
        },
        [ReasoningType.PROBABILISTIC]
    )
    print(f"Conclusion: {result.conclusion}")
    print(f"Confidence: {result.confidence:.3f}")
    if result.uncertainty:
        print(f"Uncertainty details: {result.uncertainty}")
    
    await reasoning_system.shutdown()


async def demo_integrated_reasoning():
    """Demonstrate integrated reasoning across all modalities."""
    print("\n=== Integrated Reasoning Demo ===")
    
    reasoning_system = AdvancedReasoningSystem()
    await reasoning_system.initialize()
    
    # Add symbolic rules
    reasoning_system.neuro_symbolic.add_symbolic_rule(
        "integrated_rule",
        "performance degradation",
        "System should investigate causes and apply optimizations",
        confidence=0.85
    )
    
    # Test integrated reasoning
    test_scenarios = [
        {
            'query': "System performance is degrading due to high user load",
            'context': {
                'premises': ["Performance degradation observed", "High user load detected"],
                'variables': ['user_load', 'system_performance'],
                'evidence': {'system_reliability': 0.7}
            }
        },
        {
            'query': "Analyze the likelihood of system failure under current conditions",
            'context': {
                'premises': ["Multiple warning signals detected"],
                'variables': ['threat_level', 'system_performance'],
                'evidence': {'performance_score': 0.4, 'threat_level': 0.8}
            }
        }
    ]
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\nScenario {i}: {scenario['query']}")
        result = await reasoning_system.reason(
            scenario['query'],
            scenario['context']
        )
        print(f"Conclusion: {result.conclusion}")
        print(f"Confidence: {result.confidence:.3f}")
        print(f"Reasoning type: {result.reasoning_type.value}")
        print(f"Evidence: {result.evidence}")
        print(f"Steps: {result.intermediate_steps}")
        if result.uncertainty:
            print(f"Uncertainty: {result.uncertainty}")
    
    # Show final statistics
    print("\n=== System Statistics ===")
    stats = reasoning_system.get_reasoning_statistics()
    for key, value in stats.items():
        if isinstance(value, list):
            print(f"{key}: {len(value)} items")
        else:
            print(f"{key}: {value}")
    
    await reasoning_system.shutdown()


async def main():
    """Run all advanced reasoning demos."""
    print("Advanced Reasoning and Symbolic AI Integration Demo")
    print("=" * 60)
    
    try:
        await demo_neuro_symbolic_reasoning()
        await demo_knowledge_graph_reasoning()
        await demo_causal_inference()
        await demo_probabilistic_programming()
        await demo_integrated_reasoning()
        
        print("\n" + "=" * 60)
        print("All advanced reasoning demos completed successfully!")
        
    except Exception as e:
        print(f"Demo failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())