"""
Tests for Advanced Reasoning and Symbolic AI Integration

Tests the neuro-symbolic reasoning, knowledge graph embeddings,
causal inference, and probabilistic programming components.
"""

import pytest
import asyncio
import numpy as np
import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from obsidian_os.core.advanced_reasoning import (
    AdvancedReasoningSystem,
    NeuroSymbolicReasoner,
    KnowledgeGraphEmbedder,
    CausalInferenceEngine,
    ProbabilisticProgramming,
    ReasoningType,
    CausalRelationType,
    KnowledgeEntity,
    KnowledgeRelation,
    CausalEdge,
    ReasoningResult
)


class TestNeuroSymbolicReasoner:
    """Test neuro-symbolic reasoning functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.reasoner = NeuroSymbolicReasoner(embedding_dim=128, hidden_dim=256)
    
    def test_add_symbolic_rule(self):
        """Test adding symbolic rules."""
        rule_id = "test_rule"
        premise = "high load"
        conclusion = "performance decreases"
        
        self.reasoner.add_symbolic_rule(rule_id, premise, conclusion, confidence=0.9)
        
        assert rule_id in self.reasoner.symbolic_rules
        assert self.reasoner.symbolic_rules[rule_id]['premise'] == premise
        assert self.reasoner.symbolic_rules[rule_id]['conclusion'] == conclusion
        assert self.reasoner.symbolic_rules[rule_id]['confidence'] == 0.9
    
    def test_apply_symbolic_rules(self):
        """Test applying symbolic rules."""
        # Add a test rule
        self.reasoner.add_symbolic_rule(
            "load_rule",
            "high load",
            "System performance will decrease",
            confidence=0.8
        )
        
        premises = ["System is experiencing high load"]
        context = {"load_level": "high"}
        
        results = self.reasoner.apply_symbolic_rules(premises, context)
        
        assert len(results) == 1
        assert results[0].reasoning_type == ReasoningType.SYMBOLIC
        assert results[0].confidence == 0.8
        assert "System performance will decrease" in results[0].conclusion


class TestKnowledgeGraphEmbedder:
    """Test knowledge graph embedding functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.embedder = KnowledgeGraphEmbedder(embedding_dim=128)
    
    def test_add_entity(self):
        """Test adding entities to knowledge graph."""
        entity = KnowledgeEntity(
            id="test_entity",
            name="Test Entity",
            entity_type="concept",
            properties={"description": "Test entity for testing"}
        )
        
        success = self.embedder.add_entity(entity)
        
        assert success
        assert "test_entity" in self.embedder.entities
        assert self.embedder.entities["test_entity"].name == "Test Entity"
        assert entity.embedding is not None
        assert len(entity.embedding) == 128
    
    def test_add_relation(self):
        """Test adding relations to knowledge graph."""
        # First add entities
        entity1 = KnowledgeEntity("entity1", "Entity 1", "concept")
        entity2 = KnowledgeEntity("entity2", "Entity 2", "concept")
        
        self.embedder.add_entity(entity1)
        self.embedder.add_entity(entity2)
        
        # Add relation
        relation = KnowledgeRelation(
            id="test_relation",
            source_entity="entity1",
            target_entity="entity2",
            relation_type="related_to",
            weight=0.8
        )
        
        success = self.embedder.add_relation(relation)
        
        assert success
        assert "test_relation" in self.embedder.relations
        assert self.embedder.graph.has_edge("entity1", "entity2")
    
    def test_find_path(self):
        """Test finding paths between entities."""
        # Create a simple graph: A -> B -> C
        entities = [
            KnowledgeEntity("A", "Entity A", "concept"),
            KnowledgeEntity("B", "Entity B", "concept"),
            KnowledgeEntity("C", "Entity C", "concept")
        ]
        
        for entity in entities:
            self.embedder.add_entity(entity)
        
        relations = [
            KnowledgeRelation("rel1", "A", "B", "connects_to"),
            KnowledgeRelation("rel2", "B", "C", "connects_to")
        ]
        
        for relation in relations:
            self.embedder.add_relation(relation)
        
        paths = self.embedder.find_path("A", "C")
        
        assert len(paths) > 0
        assert ["A", "B", "C"] in paths
    
    def test_compute_entity_similarity(self):
        """Test computing entity similarity."""
        entity1 = KnowledgeEntity("entity1", "Entity 1", "concept")
        entity2 = KnowledgeEntity("entity2", "Entity 2", "concept")
        
        self.embedder.add_entity(entity1)
        self.embedder.add_entity(entity2)
        
        similarity = self.embedder.compute_entity_similarity("entity1", "entity2")
        
        assert isinstance(similarity, float)
        assert -1.1 <= similarity <= 1.1  # Allow for floating point precision


class TestCausalInferenceEngine:
    """Test causal inference functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.engine = CausalInferenceEngine()
    
    def test_add_causal_edge(self):
        """Test adding causal edges."""
        edge = CausalEdge(
            cause="load",
            effect="performance",
            relation_type=CausalRelationType.DIRECT_CAUSE,
            strength=-0.7,
            confidence=0.8
        )
        
        success = self.engine.add_causal_edge(edge)
        
        assert success
        assert "load->performance" in self.engine.causal_edges
        assert self.engine.causal_graph.has_edge("load", "performance")
    
    def test_add_observation(self):
        """Test adding observations."""
        self.engine.add_observation("variable1", 0.5)
        self.engine.add_observation("variable1", 0.7)
        
        assert len(self.engine.observations["variable1"]) == 2
        assert self.engine.observations["variable1"] == [0.5, 0.7]
    
    def test_discover_causal_relationships(self):
        """Test causal relationship discovery."""
        # Add correlated observations
        n_samples = 50
        x = np.random.normal(0, 1, n_samples)
        y = 0.8 * x + np.random.normal(0, 0.1, n_samples)  # Strong correlation
        
        for i in range(n_samples):
            self.engine.add_observation("x", x[i])
            self.engine.add_observation("y", y[i])
        
        discovered_edges = self.engine.discover_causal_relationships(
            ["x", "y"], significance_threshold=0.1
        )
        
        assert len(discovered_edges) > 0
        # Should discover x->y relationship
        edge_found = any(edge.cause == "x" and edge.effect == "y" for edge in discovered_edges)
        assert edge_found
    
    def test_find_causal_path(self):
        """Test finding causal paths."""
        # Create causal chain: A -> B -> C
        edges = [
            CausalEdge("A", "B", CausalRelationType.DIRECT_CAUSE, 0.5, 0.8),
            CausalEdge("B", "C", CausalRelationType.DIRECT_CAUSE, 0.6, 0.7)
        ]
        
        for edge in edges:
            self.engine.add_causal_edge(edge)
        
        path = self.engine.find_causal_path("A", "C")
        
        assert path is not None
        assert path == ["A", "B", "C"]


class TestProbabilisticProgramming:
    """Test probabilistic programming functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.prob_prog = ProbabilisticProgramming()
    
    def test_define_variable(self):
        """Test defining probabilistic variables."""
        self.prob_prog.define_variable(
            "test_var",
            "normal",
            {"mean": 0.5, "std": 0.1}
        )
        
        assert "test_var" in self.prob_prog.variables
        assert self.prob_prog.variables["test_var"]["distribution_type"] == "normal"
        assert self.prob_prog.variables["test_var"]["parameters"]["mean"] == 0.5
    
    def test_sample_variable(self):
        """Test sampling from probabilistic variables."""
        self.prob_prog.define_variable(
            "normal_var",
            "normal",
            {"mean": 0.0, "std": 1.0}
        )
        
        samples = self.prob_prog.sample_variable("normal_var", 1000)
        
        assert len(samples) == 1000
        assert abs(samples.mean()) < 0.1  # Should be close to 0
        assert abs(samples.std() - 1.0) < 0.1  # Should be close to 1
    
    def test_compute_posterior(self):
        """Test posterior computation."""
        # Define variables
        self.prob_prog.define_variable(
            "prior_var",
            "normal",
            {"mean": 0.5, "std": 0.2}
        )
        
        self.prob_prog.define_variable(
            "evidence_var",
            "normal",
            {"mean": 0.0, "std": 0.1},
            dependencies=["prior_var"]
        )
        
        evidence = {"evidence_var": 0.1}
        posterior = self.prob_prog.compute_posterior("prior_var", evidence, num_samples=1000)
        
        assert "mean" in posterior
        assert "std" in posterior
        assert "credible_interval" in posterior
        assert isinstance(posterior["mean"], float)
        assert isinstance(posterior["std"], float)
    
    def test_compute_mutual_information(self):
        """Test mutual information computation."""
        # Define two variables
        self.prob_prog.define_variable("var1", "normal", {"mean": 0, "std": 1})
        self.prob_prog.define_variable("var2", "normal", {"mean": 0, "std": 1})
        
        mi = self.prob_prog.compute_mutual_information("var1", "var2", num_samples=1000)
        
        assert isinstance(mi, float)
        assert mi >= 0  # MI is always non-negative


class TestAdvancedReasoningSystem:
    """Test the integrated advanced reasoning system."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.system = AdvancedReasoningSystem(embedding_dim=128)
    
    @pytest.mark.asyncio
    async def test_initialization(self):
        """Test system initialization."""
        success = await self.system.initialize()
        
        assert success
        assert self.system.is_initialized
        assert len(self.system.knowledge_graph.entities) > 0
        assert len(self.system.causal_inference.causal_edges) > 0
        assert len(self.system.probabilistic.variables) > 0
    
    @pytest.mark.asyncio
    async def test_symbolic_reasoning(self):
        """Test symbolic reasoning integration."""
        await self.system.initialize()
        
        # Add a test rule
        self.system.neuro_symbolic.add_symbolic_rule(
            "test_rule",
            "high load",
            "Performance will decrease",
            confidence=0.9
        )
        
        result = await self.system.reason(
            "System experiencing high load",
            {"premises": ["System experiencing high load"]},
            [ReasoningType.SYMBOLIC]
        )
        
        assert isinstance(result, ReasoningResult)
        assert result.confidence > 0
        assert "Performance will decrease" in result.conclusion
    
    @pytest.mark.asyncio
    async def test_causal_reasoning(self):
        """Test causal reasoning integration."""
        await self.system.initialize()
        
        result = await self.system.reason(
            "What causes system performance to decrease?",
            {"variables": ["user_load", "system_performance"]},
            [ReasoningType.CAUSAL]
        )
        
        assert isinstance(result, ReasoningResult)
        assert result.reasoning_type == ReasoningType.CAUSAL
    
    @pytest.mark.asyncio
    async def test_probabilistic_reasoning(self):
        """Test probabilistic reasoning integration."""
        await self.system.initialize()
        
        result = await self.system.reason(
            "What is the probability of high reliability?",
            {"evidence": {"performance_score": 0.8}},
            [ReasoningType.PROBABILISTIC]
        )
        
        assert isinstance(result, ReasoningResult)
        assert result.reasoning_type == ReasoningType.PROBABILISTIC
        assert result.uncertainty is not None
    
    @pytest.mark.asyncio
    async def test_combined_reasoning(self):
        """Test combined reasoning across modalities."""
        await self.system.initialize()
        
        # Add a symbolic rule to ensure we get some reasoning results
        self.system.neuro_symbolic.add_symbolic_rule(
            "load_analysis_rule",
            "high load",
            "System should analyze performance degradation",
            confidence=0.8
        )
        
        result = await self.system.reason(
            "Analyze system performance under high load",
            {
                "premises": ["High load detected"],
                "variables": ["user_load", "system_performance"],
                "evidence": {"system_reliability": 0.8}
            }
        )
        
        assert isinstance(result, ReasoningResult)
        assert result.confidence > 0
        assert len(result.evidence) > 0
    
    @pytest.mark.asyncio
    async def test_reasoning_cache(self):
        """Test reasoning result caching."""
        await self.system.initialize()
        
        query = "Test query for caching"
        context = {"test": "context"}
        
        # First call
        result1 = await self.system.reason(query, context)
        
        # Second call (should use cache)
        result2 = await self.system.reason(query, context)
        
        assert result1.conclusion == result2.conclusion
        assert self.system.reasoning_stats['cache_hits'] > 0
    
    @pytest.mark.asyncio
    async def test_statistics(self):
        """Test reasoning statistics collection."""
        await self.system.initialize()
        
        # Perform some reasoning
        await self.system.reason("Test query 1", {})
        await self.system.reason("Test query 2", {})
        
        stats = self.system.get_reasoning_statistics()
        
        assert stats['total_queries'] >= 2
        assert 'confidence_scores' in stats
        assert len(stats['confidence_scores']) >= 2
    
    @pytest.mark.asyncio
    async def test_shutdown(self):
        """Test system shutdown."""
        await self.system.initialize()
        await self.system.shutdown()
        
        assert not self.system.is_initialized
        assert len(self.system.reasoning_cache) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])