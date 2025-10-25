"""
Demonstration of swarm intelligence and emergent behavior systems.

This demo showcases the various swarm intelligence algorithms,
emergent behavior patterns, collective decision making, and
self-organizing capabilities of ObsidianOS.
"""

import asyncio
import time
import json
from typing import Dict, Any

from obsidian_os.core.swarm_intelligence import (
    SwarmIntelligenceSystem,
    EmergentBehaviorSystem,
    CollectiveIntelligenceSystem,
    SelfOrganizingSystem,
    SwarmAlgorithm,
    EmergentBehaviorType,
    CollectiveDecisionType,
    SwarmConfiguration,
    SwarmAgent
)
from obsidian_os.core.evolution_pipeline import SandboxedEnvironment, SafetyConstraint
from obsidian_os.security.consensus import ByzantineFaultTolerantConsensus
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class SwarmIntelligenceDemo:
    """Demonstration of swarm intelligence capabilities."""
    
    def __init__(self):
        """Initialize the demo."""
        self.logger = get_component_logger("swarm_intelligence_demo")
        
        # Initialize systems
        self.sandbox = SandboxedEnvironment(
            sandbox_id="swarm_demo",
            resource_limits={
                'memory_mb': 512,
                'cpu_percent': 50,
                'timeout_seconds': 300
            }
        )
        self.swarm_system = SwarmIntelligenceSystem(self.sandbox)
        self.behavior_system = EmergentBehaviorSystem(self.sandbox)
        self.self_organizing_system = SelfOrganizingSystem(self.sandbox)
        
        # Initialize collective intelligence with mock consensus
        key_manager = CryptographicKeyManager()
        consensus_system = ByzantineFaultTolerantConsensus(key_manager, node_id=1)
        self.collective_system = CollectiveIntelligenceSystem(consensus_system)
    
    async def run_complete_demo(self) -> None:
        """Run the complete swarm intelligence demonstration."""
        self.logger.info("Starting Swarm Intelligence and Emergent Behavior Demo")
        
        print("=" * 80)
        print("OBSIDIAN OS - SWARM INTELLIGENCE & EMERGENT BEHAVIOR DEMO")
        print("=" * 80)
        
        # Demo 1: Swarm Optimization Algorithms
        await self.demo_swarm_optimization()
        
        # Demo 2: Emergent Behavior Patterns
        await self.demo_emergent_behaviors()
        
        # Demo 3: Collective Decision Making
        await self.demo_collective_intelligence()
        
        # Demo 4: Self-Organizing Systems
        await self.demo_self_organization()
        
        print("\n" + "=" * 80)
        print("DEMO COMPLETED SUCCESSFULLY")
        print("=" * 80)
    
    async def demo_swarm_optimization(self) -> None:
        """Demonstrate swarm optimization algorithms."""
        print("\n" + "-" * 60)
        print("1. SWARM OPTIMIZATION ALGORITHMS")
        print("-" * 60)
        
        # Particle Swarm Optimization
        print("\n🐝 Particle Swarm Optimization (PSO)")
        pso_config = SwarmConfiguration(
            algorithm=SwarmAlgorithm.PARTICLE_SWARM_OPTIMIZATION,
            population_size=30,
            dimensions=3,
            max_iterations=100
        )
        
        pso_result = await self.swarm_system.optimize_problem(
            "pso_demo",
            "sphere",
            pso_config,
            {SafetyConstraint.RESOURCE_LIMIT: 0.8}
        )
        
        if pso_result:
            print(f"   ✓ Best fitness: {pso_result['best_fitness']:.4f}")
            print(f"   ✓ Convergence rate: {pso_result['convergence_rate']:.4f}")
            print(f"   ✓ Algorithm efficiency: {pso_result['algorithm_efficiency']:.4f}")
        
        # Ant Colony Optimization
        print("\n🐜 Ant Colony Optimization (ACO)")
        aco_config = SwarmConfiguration(
            algorithm=SwarmAlgorithm.ANT_COLONY_OPTIMIZATION,
            population_size=25,
            dimensions=2,
            max_iterations=80
        )
        
        aco_result = await self.swarm_system.optimize_problem(
            "aco_demo",
            "rastrigin",
            aco_config,
            {SafetyConstraint.RESOURCE_LIMIT: 0.7}
        )
        
        if aco_result:
            print(f"   ✓ Best fitness: {aco_result['best_fitness']:.4f}")
            print(f"   ✓ Iterations completed: {aco_result['iterations_completed']}")
            print(f"   ✓ Optimization time: {aco_result['optimization_time']:.2f}s")
        
        # Bee Algorithm
        print("\n🐝 Bee Algorithm")
        bee_config = SwarmConfiguration(
            algorithm=SwarmAlgorithm.BEE_ALGORITHM,
            population_size=40,
            dimensions=2,
            max_iterations=60
        )
        
        bee_result = await self.swarm_system.optimize_problem(
            "bee_demo",
            "rosenbrock",
            bee_config,
            {SafetyConstraint.RESOURCE_LIMIT: 0.6}
        )
        
        if bee_result:
            print(f"   ✓ Best fitness: {bee_result['best_fitness']:.4f}")
            print(f"   ✓ Exploration-exploitation balance: {bee_result['exploration_exploitation_balance']:.4f}")
    
    async def demo_emergent_behaviors(self) -> None:
        """Demonstrate emergent behavior patterns."""
        print("\n" + "-" * 60)
        print("2. EMERGENT BEHAVIOR PATTERNS")
        print("-" * 60)
        
        # Flocking Behavior
        print("\n🦅 Flocking Behavior")
        flocking_result = await self.behavior_system.simulate_emergent_behavior(
            "flocking_demo",
            EmergentBehaviorType.FLOCKING,
            25,
            150,
            {SafetyConstraint.RESOURCE_LIMIT: 0.7}
        )
        
        if flocking_result:
            print(f"   ✓ Emergent score: {flocking_result['emergent_score']:.4f}")
            print(f"   ✓ Simulation steps: {flocking_result['simulation_steps']}")
            print(f"   ✓ Agents coordinated: {flocking_result['num_agents']}")
        
        # Clustering Behavior
        print("\n🔗 Clustering Behavior")
        clustering_result = await self.behavior_system.simulate_emergent_behavior(
            "clustering_demo",
            EmergentBehaviorType.CLUSTERING,
            20,
            100,
            {SafetyConstraint.RESOURCE_LIMIT: 0.6}
        )
        
        if clustering_result:
            print(f"   ✓ Emergent score: {clustering_result['emergent_score']:.4f}")
            print(f"   ✓ Simulation time: {clustering_result['simulation_time']:.2f}s")
        
        # Synchronization Behavior
        print("\n⚡ Synchronization Behavior")
        sync_result = await self.behavior_system.simulate_emergent_behavior(
            "sync_demo",
            EmergentBehaviorType.SYNCHRONIZATION,
            15,
            80,
            {SafetyConstraint.RESOURCE_LIMIT: 0.5}
        )
        
        if sync_result:
            print(f"   ✓ Emergent score: {sync_result['emergent_score']:.4f}")
            print(f"   ✓ Agents synchronized: {sync_result['num_agents']}")
    
    async def demo_collective_intelligence(self) -> None:
        """Demonstrate collective decision making."""
        print("\n" + "-" * 60)
        print("3. COLLECTIVE INTELLIGENCE & DECISION MAKING")
        print("-" * 60)
        
        # Register participants with different weights
        self.collective_system.register_participant("expert_ai", weight=3.0, expertise_domains=["AI", "Optimization"])
        self.collective_system.register_participant("security_expert", weight=2.5, expertise_domains=["Security"])
        self.collective_system.register_participant("regular_agent_1", weight=1.0)
        self.collective_system.register_participant("regular_agent_2", weight=1.0)
        self.collective_system.register_participant("regular_agent_3", weight=1.0)
        
        # Democratic Voting
        print("\n🗳️  Democratic Voting")
        democratic_result = await self.collective_system.make_collective_decision(
            "resource_allocation",
            CollectiveDecisionType.DEMOCRATIC_VOTING,
            ["increase_compute", "optimize_memory", "balance_resources"],
            ["expert_ai", "security_expert", "regular_agent_1", "regular_agent_2", "regular_agent_3"]
        )
        
        if democratic_result:
            print(f"   ✓ Selected option: {democratic_result['selected_option']}")
            print(f"   ✓ Confidence: {democratic_result['confidence']:.4f}")
            print(f"   ✓ Majority achieved: {democratic_result.get('majority_achieved', False)}")
        
        # Expert Consensus
        print("\n👨‍🔬 Expert Consensus")
        expert_result = await self.collective_system.make_collective_decision(
            "security_protocol",
            CollectiveDecisionType.EXPERT_CONSENSUS,
            ["enhanced_encryption", "multi_factor_auth", "behavioral_analysis"],
            ["expert_ai", "security_expert", "regular_agent_1"]
        )
        
        if expert_result:
            print(f"   ✓ Selected option: {expert_result['selected_option']}")
            print(f"   ✓ Confidence: {expert_result['confidence']:.4f}")
            print(f"   ✓ Expert consensus: {expert_result.get('expert_consensus', False)}")
        
        # Weighted Aggregation
        print("\n⚖️  Weighted Aggregation")
        weighted_result = await self.collective_system.make_collective_decision(
            "system_upgrade",
            CollectiveDecisionType.WEIGHTED_AGGREGATION,
            ["performance_upgrade", "security_upgrade", "stability_upgrade"],
            ["expert_ai", "security_expert", "regular_agent_1", "regular_agent_2"],
            weights={"expert_ai": 3.0, "security_expert": 2.5, "regular_agent_1": 1.0, "regular_agent_2": 1.0}
        )
        
        if weighted_result:
            print(f"   ✓ Selected option: {weighted_result['selected_option']}")
            print(f"   ✓ Confidence: {weighted_result['confidence']:.4f}")
            print(f"   ✓ Total weight: {weighted_result['total_weight']:.1f}")
    
    async def demo_self_organization(self) -> None:
        """Demonstrate self-organizing system capabilities."""
        print("\n" + "-" * 60)
        print("4. SELF-ORGANIZING SYSTEMS")
        print("-" * 60)
        
        # Simulate system performance data with issues
        print("\n🔄 System Structure Adaptation")
        
        # Scenario 1: Load imbalance
        performance_data_1 = {
            'system_efficiency': 0.65,
            'component_loads': {
                'component_alpha': 0.95,  # Overloaded
                'component_beta': 0.30,   # Underutilized
                'component_gamma': 0.40,  # Underutilized
                'component_delta': 0.85   # High load
            },
            'connection_latencies': {
                'alpha_beta': 0.02,
                'beta_gamma': 0.08,  # High latency
                'gamma_delta': 0.03
            }
        }
        
        adaptation_result_1 = await self.self_organizing_system.adapt_system_structure(
            performance_data_1,
            {SafetyConstraint.RESOURCE_LIMIT: 0.8}
        )
        
        if adaptation_result_1:
            print(f"   ✓ Adaptation successful: {adaptation_result_1['success']}")
            if adaptation_result_1['success']:
                strategy = adaptation_result_1['selected_strategy']
                print(f"   ✓ Strategy applied: {strategy['strategy']}")
                print(f"   ✓ Improvement score: {adaptation_result_1['improvement_score']:.4f}")
                print(f"   ✓ New efficiency: {adaptation_result_1['new_efficiency']:.4f}")
        
        # Wait for cooldown (simulate)
        print("\n⏳ Waiting for reorganization cooldown...")
        await asyncio.sleep(1)  # Simulate cooldown
        
        # Scenario 2: Performance degradation
        print("\n📉 Performance Degradation Response")
        performance_data_2 = {
            'system_efficiency': 0.45,  # Significant degradation
            'component_loads': {
                'component_alpha': 0.60,
                'component_beta': 0.55,
                'component_gamma': 0.70,
                'component_delta': 0.65
            },
            'connection_latencies': {
                'alpha_beta': 0.12,  # Very high latency
                'beta_gamma': 0.15,  # Very high latency
                'gamma_delta': 0.10
            }
        }
        
        # Temporarily reset cooldown for demo
        self.self_organizing_system.last_reorganization = 0.0
        
        adaptation_result_2 = await self.self_organizing_system.adapt_system_structure(
            performance_data_2,
            {SafetyConstraint.RESOURCE_LIMIT: 0.9}
        )
        
        if adaptation_result_2:
            print(f"   ✓ Adaptation successful: {adaptation_result_2['success']}")
            if adaptation_result_2['success']:
                strategy = adaptation_result_2['selected_strategy']
                print(f"   ✓ Strategy applied: {strategy['strategy']}")
                print(f"   ✓ Improvement score: {adaptation_result_2['improvement_score']:.4f}")
        
        # Display system structure info
        print("\n📊 System Structure Information")
        structure_info = self.self_organizing_system.get_system_structure_info()
        print(f"   ✓ Structure efficiency: {structure_info['structure_efficiency']:.4f}")
        print(f"   ✓ Adaptation history: {structure_info['adaptation_history_count']} events")
    
    def print_summary_statistics(self) -> None:
        """Print summary statistics from the demo."""
        print("\n" + "-" * 60)
        print("DEMO SUMMARY STATISTICS")
        print("-" * 60)
        
        # Swarm optimization statistics
        print(f"\n🔍 Swarm Optimizations Completed: {len(self.swarm_system.optimization_history)}")
        for swarm_id, result in self.swarm_system.optimization_history.items():
            print(f"   • {swarm_id}: {result['algorithm']} - fitness {result['best_fitness']:.4f}")
        
        # Emergent behavior statistics
        print(f"\n🌊 Emergent Behaviors Simulated: {len(self.behavior_system.behavior_history)}")
        for behavior in self.behavior_system.behavior_history:
            print(f"   • {behavior['behavior_id']}: {behavior['behavior_type']} - score {behavior['result']['emergent_score']:.4f}")
        
        # Collective decisions statistics
        print(f"\n🤝 Collective Decisions Made: {len(self.collective_system.decision_history)}")
        for decision in self.collective_system.decision_history:
            print(f"   • {decision['decision_id']}: {decision['decision_type']} - confidence {decision['result']['confidence']:.4f}")
        
        # Self-organization statistics
        print(f"\n🔄 System Adaptations: {len(self.self_organizing_system.organization_history)}")
        for adaptation in self.self_organizing_system.organization_history:
            if adaptation['changes_applied']:
                print(f"   • Successful adaptation with improvement score {adaptation['adaptation_result']['improvement_score']:.4f}")


async def main():
    """Run the swarm intelligence demo."""
    demo = SwarmIntelligenceDemo()
    
    try:
        await demo.run_complete_demo()
        demo.print_summary_statistics()
        
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
    except Exception as e:
        print(f"\nDemo failed with error: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())