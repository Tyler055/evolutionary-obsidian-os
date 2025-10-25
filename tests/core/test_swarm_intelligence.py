"""
Tests for swarm intelligence and emergent behavior systems.
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, AsyncMock

from obsidian_os.core.swarm_intelligence import (
    SwarmIntelligenceSystem,
    EmergentBehaviorSystem,
    CollectiveIntelligenceSystem,
    SelfOrganizingSystem,
    SwarmAlgorithm,
    EmergentBehaviorType,
    CollectiveDecisionType,
    SwarmConfiguration,
    SwarmAgent,
    EmergentBehaviorRule,
    CollectiveDecision
)
from obsidian_os.core.evolution_pipeline import SandboxedEnvironment, SafetyConstraint
from obsidian_os.security.consensus import ByzantineFaultTolerantConsensus


class TestSwarmIntelligenceSystem:
    """Test swarm intelligence algorithms."""
    
    @pytest.fixture
    def mock_sandbox(self):
        """Create mock sandboxed environment."""
        sandbox = Mock(spec=SandboxedEnvironment)
        sandbox.execute_code = AsyncMock()
        return sandbox
    
    @pytest.fixture
    def swarm_system(self, mock_sandbox):
        """Create swarm intelligence system."""
        return SwarmIntelligenceSystem(mock_sandbox)
    
    def test_swarm_system_initialization(self, swarm_system):
        """Test swarm system initialization."""
        assert swarm_system.swarm_populations == {}
        assert swarm_system.swarm_configurations == {}
        assert swarm_system.global_best_positions == {}
        assert swarm_system.global_best_fitness == {}
    
    @pytest.mark.asyncio
    async def test_particle_swarm_optimization(self, swarm_system, mock_sandbox):
        """Test particle swarm optimization."""
        # Mock successful execution
        mock_output = '''
SWARM_OPTIMIZATION_RESULT:{"swarm_id": "test_pso", "algorithm": "pso", "best_position": [1.0, 2.0], "best_fitness": 0.95, "convergence_rate": 0.8, "algorithm_efficiency": 0.9, "exploration_exploitation_balance": 0.7, "iterations_completed": 100, "optimization_time": 5.2, "final_population_size": 50, "iteration_history": []}
        '''
        mock_sandbox.execute_code.return_value = (True, mock_output, {})
        
        # Create configuration
        config = SwarmConfiguration(
            algorithm=SwarmAlgorithm.PARTICLE_SWARM_OPTIMIZATION,
            population_size=50,
            dimensions=2,
            max_iterations=100
        )
        
        # Run optimization
        result = await swarm_system.optimize_problem(
            "test_pso",
            "sphere",
            config,
            {SafetyConstraint.RESOURCE_LIMIT: 0.8}
        )
        
        # Verify results
        assert result is not None
        assert result['algorithm'] == 'pso'
        assert result['best_fitness'] == 0.95
        assert result['convergence_rate'] == 0.8
        assert "test_pso" in swarm_system.optimization_history
    
    @pytest.mark.asyncio
    async def test_ant_colony_optimization(self, swarm_system, mock_sandbox):
        """Test ant colony optimization."""
        mock_output = '''
SWARM_OPTIMIZATION_RESULT:{"swarm_id": "test_aco", "algorithm": "aco", "best_position": [0.5, -1.2], "best_fitness": 0.87, "convergence_rate": 0.75, "algorithm_efficiency": 0.85, "exploration_exploitation_balance": 0.6, "iterations_completed": 80, "optimization_time": 4.8, "final_population_size": 30, "iteration_history": []}
        '''
        mock_sandbox.execute_code.return_value = (True, mock_output, {})
        
        config = SwarmConfiguration(
            algorithm=SwarmAlgorithm.ANT_COLONY_OPTIMIZATION,
            population_size=30,
            dimensions=2,
            max_iterations=100
        )
        
        result = await swarm_system.optimize_problem(
            "test_aco",
            "rastrigin",
            config,
            {SafetyConstraint.RESOURCE_LIMIT: 0.7}
        )
        
        assert result is not None
        assert result['algorithm'] == 'aco'
        assert result['best_fitness'] == 0.87


class TestEmergentBehaviorSystem:
    """Test emergent behavior systems."""
    
    @pytest.fixture
    def mock_sandbox(self):
        """Create mock sandboxed environment."""
        sandbox = Mock(spec=SandboxedEnvironment)
        sandbox.execute_code = AsyncMock()
        return sandbox
    
    @pytest.fixture
    def behavior_system(self, mock_sandbox):
        """Create emergent behavior system."""
        return EmergentBehaviorSystem(mock_sandbox)
    
    @pytest.mark.asyncio
    async def test_flocking_behavior(self, behavior_system, mock_sandbox):
        """Test flocking emergent behavior."""
        mock_output = '''
EMERGENT_BEHAVIOR_RESULT:{"behavior_id": "test_flocking", "behavior_type": "flocking", "num_agents": 20, "simulation_steps": 100, "emergent_score": 0.85, "simulation_time": 3.2, "step_history": [], "final_state": {"agent_positions": [], "agent_states": []}}
        '''
        mock_sandbox.execute_code.return_value = (True, mock_output, {})
        
        result = await behavior_system.simulate_emergent_behavior(
            "test_flocking",
            EmergentBehaviorType.FLOCKING,
            20,
            100,
            {SafetyConstraint.RESOURCE_LIMIT: 0.6}
        )
        
        assert result is not None
        assert result['behavior_type'] == 'flocking'
        assert result['emergent_score'] == 0.85
        assert result['num_agents'] == 20
    
    @pytest.mark.asyncio
    async def test_clustering_behavior(self, behavior_system, mock_sandbox):
        """Test clustering emergent behavior."""
        mock_output = '''
EMERGENT_BEHAVIOR_RESULT:{"behavior_id": "test_clustering", "behavior_type": "clustering", "num_agents": 15, "simulation_steps": 50, "emergent_score": 0.72, "simulation_time": 2.1, "step_history": [], "final_state": {"agent_positions": [], "agent_states": []}}
        '''
        mock_sandbox.execute_code.return_value = (True, mock_output, {})
        
        result = await behavior_system.simulate_emergent_behavior(
            "test_clustering",
            EmergentBehaviorType.CLUSTERING,
            15,
            50,
            {SafetyConstraint.RESOURCE_LIMIT: 0.5}
        )
        
        assert result is not None
        assert result['behavior_type'] == 'clustering'
        assert result['emergent_score'] == 0.72


class TestCollectiveIntelligenceSystem:
    """Test collective intelligence and decision making."""
    
    @pytest.fixture
    def mock_consensus(self):
        """Create mock consensus system."""
        return Mock(spec=ByzantineFaultTolerantConsensus)
    
    @pytest.fixture
    def collective_system(self, mock_consensus):
        """Create collective intelligence system."""
        return CollectiveIntelligenceSystem(mock_consensus)
    
    @pytest.mark.asyncio
    async def test_democratic_voting(self, collective_system):
        """Test democratic voting mechanism."""
        result = await collective_system.make_collective_decision(
            "test_decision",
            CollectiveDecisionType.DEMOCRATIC_VOTING,
            ["option_a", "option_b", "option_c"],
            ["participant_1", "participant_2", "participant_3", "participant_4"]
        )
        
        assert result is not None
        assert 'selected_option' in result
        assert 'confidence' in result
        assert 'vote_distribution' in result
        assert result['selected_option'] in ["option_a", "option_b", "option_c"]
    
    @pytest.mark.asyncio
    async def test_consensus_voting(self, collective_system):
        """Test consensus voting mechanism."""
        result = await collective_system.make_collective_decision(
            "consensus_test",
            CollectiveDecisionType.CONSENSUS_VOTING,
            ["unanimous_choice", "alternative"],
            ["voter_1", "voter_2", "voter_3"]
        )
        
        assert result is not None
        assert 'consensus_achieved' in result
        assert result['selected_option'] in ["unanimous_choice", "alternative"]
    
    def test_participant_registration(self, collective_system):
        """Test participant registration with weights."""
        collective_system.register_participant("expert_1", weight=2.0, expertise_domains=["AI", "Security"])
        collective_system.register_participant("regular_1", weight=1.0)
        
        assert collective_system.participant_weights["expert_1"] == 2.0
        assert collective_system.participant_weights["regular_1"] == 1.0
        assert collective_system.expertise_domains["expert_1"] == ["AI", "Security"]


class TestSelfOrganizingSystem:
    """Test self-organizing system capabilities."""
    
    @pytest.fixture
    def mock_sandbox(self):
        """Create mock sandboxed environment."""
        sandbox = Mock(spec=SandboxedEnvironment)
        sandbox.execute_code = AsyncMock()
        return sandbox
    
    @pytest.fixture
    def self_organizing_system(self, mock_sandbox):
        """Create self-organizing system."""
        return SelfOrganizingSystem(mock_sandbox)
    
    @pytest.mark.asyncio
    async def test_system_adaptation(self, self_organizing_system, mock_sandbox):
        """Test system structure adaptation."""
        mock_output = '''
ADAPTATION_RESULT:{"success": true, "selected_strategy": {"strategy": "load_balancing", "benefit": 0.3, "cost": 0.1}, "improvement_score": 0.2, "new_efficiency": 0.9, "new_component_loads": {"comp1": 0.5, "comp2": 0.6}, "adaptation_time": 1.5}
        '''
        mock_sandbox.execute_code.return_value = (True, mock_output, {})
        
        performance_data = {
            'system_efficiency': 0.7,
            'component_loads': {'comp1': 0.9, 'comp2': 0.3, 'comp3': 0.5},
            'connection_latencies': {'conn1': 0.02, 'conn2': 0.08}
        }
        
        result = await self_organizing_system.adapt_system_structure(
            performance_data,
            {SafetyConstraint.RESOURCE_LIMIT: 0.8}
        )
        
        assert result is not None
        assert result['success'] is True
        assert result['improvement_score'] == 0.2
        assert result['selected_strategy']['strategy'] == 'load_balancing'
    
    def test_adaptation_need_analysis(self, self_organizing_system):
        """Test analysis of adaptation needs."""
        # Performance degradation case
        performance_data = {'system_efficiency': 0.5}
        self_organizing_system.structure_efficiency = 0.8
        
        needs_adaptation = self_organizing_system._analyze_adaptation_need(performance_data)
        assert needs_adaptation is True
        
        # Load imbalance case
        performance_data = {
            'system_efficiency': 0.8,
            'component_loads': {'comp1': 0.9, 'comp2': 0.1, 'comp3': 0.2}  # max/avg = 0.9/0.4 = 2.25 > 2.0
        }
        
        needs_adaptation = self_organizing_system._analyze_adaptation_need(performance_data)
        assert needs_adaptation is True
        
        # No adaptation needed
        performance_data = {
            'system_efficiency': 0.85,
            'component_loads': {'comp1': 0.5, 'comp2': 0.6, 'comp3': 0.4}
        }
        
        needs_adaptation = self_organizing_system._analyze_adaptation_need(performance_data)
        assert needs_adaptation is False
    
    def test_system_structure_info(self, self_organizing_system):
        """Test system structure information retrieval."""
        info = self_organizing_system.get_system_structure_info()
        
        assert 'num_components' in info
        assert 'num_connections' in info
        assert 'structure_efficiency' in info
        assert 'last_reorganization' in info
        assert 'adaptation_history_count' in info
        assert 'performance_metrics' in info


class TestSwarmDataStructures:
    """Test swarm intelligence data structures."""
    
    def test_swarm_agent_creation(self):
        """Test swarm agent creation and initialization."""
        agent = SwarmAgent(
            agent_id="test_agent",
            position=[1.0, 2.0, 3.0],
            velocity=[0.1, 0.2, 0.3]
        )
        
        assert agent.agent_id == "test_agent"
        assert agent.position == [1.0, 2.0, 3.0]
        assert agent.velocity == [0.1, 0.2, 0.3]
        assert agent.fitness == 0.0
        assert agent.best_position == [1.0, 2.0, 3.0]  # Should copy position
        assert agent.best_fitness == float('-inf')
    
    def test_swarm_configuration(self):
        """Test swarm configuration creation."""
        config = SwarmConfiguration(
            algorithm=SwarmAlgorithm.PARTICLE_SWARM_OPTIMIZATION,
            population_size=100,
            dimensions=5,
            max_iterations=500
        )
        
        assert config.algorithm == SwarmAlgorithm.PARTICLE_SWARM_OPTIMIZATION
        assert config.population_size == 100
        assert config.dimensions == 5
        assert config.max_iterations == 500
    
    def test_emergent_behavior_rule(self):
        """Test emergent behavior rule creation."""
        rule = EmergentBehaviorRule(
            rule_id="flocking_rule",
            behavior_type=EmergentBehaviorType.FLOCKING,
            activation_threshold=0.5,
            interaction_radius=3.0,
            strength=1.2
        )
        
        assert rule.rule_id == "flocking_rule"
        assert rule.behavior_type == EmergentBehaviorType.FLOCKING
        assert rule.activation_threshold == 0.5
        assert rule.interaction_radius == 3.0
        assert rule.strength == 1.2
        assert rule.enabled is True
    
    def test_collective_decision(self):
        """Test collective decision creation."""
        decision = CollectiveDecision(
            decision_id="test_decision",
            decision_type=CollectiveDecisionType.DEMOCRATIC_VOTING,
            options=["A", "B", "C"],
            participants=["voter1", "voter2", "voter3"]
        )
        
        assert decision.decision_id == "test_decision"
        assert decision.decision_type == CollectiveDecisionType.DEMOCRATIC_VOTING
        assert decision.options == ["A", "B", "C"]
        assert decision.participants == ["voter1", "voter2", "voter3"]
        assert decision.votes == {}
        assert decision.result is None
        assert decision.confidence == 0.0


if __name__ == "__main__":
    pytest.main([__file__])