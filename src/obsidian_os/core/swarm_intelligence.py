"""
Swarm Intelligence and Emergent Behavior Systems for ObsidianOS.

Implements swarm intelligence algorithms for distributed problem solving,
emergent behavior systems for complex adaptive responses, collective intelligence
mechanisms for group decision making, and self-organizing systems for autonomous
structure formation.
"""

import asyncio
import json
import time
import uuid
import numpy as np
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set, Callable
from concurrent.futures import ThreadPoolExecutor
import threading
import statistics
import random
import math

from obsidian_os.core.evolution_pipeline import (
    SandboxedEnvironment, ModelCandidate, SafetyConstraint
)
from obsidian_os.security.consensus import ByzantineFaultTolerantConsensus
from obsidian_os.components.base_component import BaseAIComponent, ComponentType
from obsidian_os.utils.logging import get_component_logger


class SwarmAlgorithm(Enum):
    """Types of swarm intelligence algorithms."""
    PARTICLE_SWARM_OPTIMIZATION = "pso"
    ANT_COLONY_OPTIMIZATION = "aco"
    BEE_ALGORITHM = "bee"
    FIREFLY_ALGORITHM = "firefly"
    GREY_WOLF_OPTIMIZER = "gwo"
    WHALE_OPTIMIZATION = "woa"


class EmergentBehaviorType(Enum):
    """Types of emergent behaviors."""
    FLOCKING = "flocking"
    SCHOOLING = "schooling"
    CLUSTERING = "clustering"
    SYNCHRONIZATION = "synchronization"
    PHASE_TRANSITION = "phase_transition"
    SELF_ORGANIZATION = "self_organization"


class CollectiveDecisionType(Enum):
    """Types of collective decision making."""
    CONSENSUS_VOTING = "consensus_voting"
    WEIGHTED_AGGREGATION = "weighted_aggregation"
    TOURNAMENT_SELECTION = "tournament_selection"
    DEMOCRATIC_VOTING = "democratic_voting"
    EXPERT_CONSENSUS = "expert_consensus"


@dataclass
class SwarmAgent:
    """Individual agent in a swarm system."""
    agent_id: str
    position: List[float]
    velocity: List[float]
    fitness: float = 0.0
    best_position: List[float] = field(default_factory=list)
    best_fitness: float = float('-inf')
    
    def __post_init__(self):
        if not self.best_position:
            self.best_position = self.position.copy()


@dataclass
class SwarmConfiguration:
    """Configuration for swarm intelligence algorithms."""
    algorithm: SwarmAlgorithm
    population_size: int = 50
    dimensions: int = 10
    max_iterations: int = 1000
    inertia_weight: float = 0.9
    cognitive_coefficient: float = 2.0
    social_coefficient: float = 2.0
    convergence_threshold: float = 1e-6


@dataclass
class EmergentBehaviorRule:
    """Rule for emergent behavior systems."""
    rule_id: str
    behavior_type: EmergentBehaviorType
    activation_threshold: float
    interaction_radius: float
    strength: float = 1.0
    enabled: bool = True


@dataclass
class CollectiveDecision:
    """Represents a collective decision process."""
    decision_id: str
    decision_type: CollectiveDecisionType
    options: List[Any]
    participants: List[str]
    weights: Optional[Dict[str, float]] = None
    votes: Dict[str, Any] = field(default_factory=dict)
    result: Optional[Any] = None
    confidence: float = 0.0


class SwarmIntelligenceSystem:
    """
    Swarm intelligence system for distributed problem solving.
    
    Implements various swarm algorithms including PSO, ACO, and others
    for optimization and distributed coordination tasks.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize swarm intelligence system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("swarm_intelligence_system")
        
        # Swarm configurations and populations
        self.swarm_populations: Dict[str, List[SwarmAgent]] = {}
        self.swarm_configurations: Dict[str, SwarmConfiguration] = {}
        self.global_best_positions: Dict[str, List[float]] = {}
        self.global_best_fitness: Dict[str, float] = {}
        
        # Optimization history
        self.optimization_history: List[Dict[str, Any]] = {}
        
        # Algorithm-specific parameters
        self.algorithm_parameters = {
            SwarmAlgorithm.PARTICLE_SWARM_OPTIMIZATION: {
                'inertia_weight': 0.9,
                'cognitive_coefficient': 2.0,
                'social_coefficient': 2.0,
                'velocity_clamp': 0.5
            },
            SwarmAlgorithm.ANT_COLONY_OPTIMIZATION: {
                'pheromone_evaporation': 0.1,
                'pheromone_deposit': 1.0,
                'alpha': 1.0,  # Pheromone importance
                'beta': 2.0    # Heuristic importance
            },
            SwarmAlgorithm.BEE_ALGORITHM: {
                'elite_sites': 5,
                'best_sites': 10,
                'elite_bees': 20,
                'best_bees': 10,
                'scout_bees': 15
            }
        }
    
    async def optimize_problem(self,
                             swarm_id: str,
                             objective_function: str,
                             configuration: SwarmConfiguration,
                             constraints: Dict[SafetyConstraint, float]) -> Optional[Dict[str, Any]]:
        """
        Solve optimization problem using swarm intelligence.
        
        Args:
            swarm_id: Unique identifier for this swarm
            objective_function: String representation of objective function
            configuration: Swarm algorithm configuration
            constraints: Safety constraints
            
        Returns:
            Optimization results or None if failed
        """
        self.logger.info(f"Starting swarm optimization for problem {swarm_id}")
        
        # Store configuration
        self.swarm_configurations[swarm_id] = configuration
        
        # Initialize swarm population
        self._initialize_swarm_population(swarm_id, configuration)
        
        # Generate optimization code
        optimization_code = self._generate_swarm_optimization_code(
            swarm_id, objective_function, configuration
        )
        
        # Execute optimization in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(
            optimization_code, timeout=600
        )
        
        if not success:
            self.logger.error(f"Swarm optimization failed: {output}")
            return None
        
        # Parse optimization results
        try:
            lines = output.strip().split('\n')
            result_line = [line for line in lines if line.startswith('SWARM_OPTIMIZATION_RESULT:')]
            if not result_line:
                return None
            
            result_str = result_line[0].replace('SWARM_OPTIMIZATION_RESULT:', '')
            optimization_result = json.loads(result_str)
            
            # Update global best
            if swarm_id not in self.global_best_fitness or optimization_result['best_fitness'] > self.global_best_fitness[swarm_id]:
                self.global_best_fitness[swarm_id] = optimization_result['best_fitness']
                self.global_best_positions[swarm_id] = optimization_result['best_position']
            
            # Store optimization history
            self.optimization_history[swarm_id] = optimization_result
            
            self.logger.info(f"Swarm optimization completed for {swarm_id}")
            return optimization_result
            
        except Exception as e:
            self.logger.error(f"Failed to parse swarm optimization results: {e}")
            return None
    
    def _initialize_swarm_population(self, swarm_id: str, configuration: SwarmConfiguration) -> None:
        """Initialize swarm population with random agents."""
        population = []
        
        for i in range(configuration.population_size):
            # Random position in search space
            position = [random.uniform(-10, 10) for _ in range(configuration.dimensions)]
            
            # Random initial velocity
            velocity = [random.uniform(-1, 1) for _ in range(configuration.dimensions)]
            
            agent = SwarmAgent(
                agent_id=f"{swarm_id}_agent_{i}",
                position=position,
                velocity=velocity
            )
            
            population.append(agent)
        
        self.swarm_populations[swarm_id] = population
        self.logger.debug(f"Initialized swarm {swarm_id} with {len(population)} agents")
    
    def _generate_swarm_optimization_code(self,
                                        swarm_id: str,
                                        objective_function: str,
                                        configuration: SwarmConfiguration) -> str:
        """Generate code for swarm optimization algorithm."""
        algorithm_params = self.algorithm_parameters.get(configuration.algorithm, {})
        
        config_data = {
            'algorithm': configuration.algorithm.value,
            'population_size': configuration.population_size,
            'dimensions': configuration.dimensions,
            'max_iterations': configuration.max_iterations,
            'convergence_threshold': configuration.convergence_threshold,
            **algorithm_params
        }
        
        code = f"""
import numpy as np
import json
import time
import random

# Swarm optimization simulation
swarm_id = "{swarm_id}"
config = {config_data}
objective_function_str = "{objective_function}"

# Simulate swarm optimization process
np.random.seed(42)
random.seed(42)
start_time = time.time()

algorithm = config['algorithm']
population_size = config['population_size']
dimensions = config['dimensions']
max_iterations = config['max_iterations']
convergence_threshold = config['convergence_threshold']

# Initialize population
population = []
for i in range(population_size):
    position = [random.uniform(-10, 10) for _ in range(dimensions)]
    velocity = [random.uniform(-1, 1) for _ in range(dimensions)]
    
    agent = {{
        'id': f"{{swarm_id}}_agent_{{i}}",
        'position': position,
        'velocity': velocity,
        'fitness': 0.0,
        'best_position': position.copy(),
        'best_fitness': float('-inf')
    }}
    population.append(agent)

# Global best tracking
global_best_position = None
global_best_fitness = float('-inf')

# Fitness function (simplified - sphere function for demonstration)
def evaluate_fitness(position):
    if objective_function_str == "sphere":
        return -sum(x**2 for x in position)  # Negative for maximization
    elif objective_function_str == "rastrigin":
        A = 10
        n = len(position)
        return -(A * n + sum(x**2 - A * np.cos(2 * np.pi * x) for x in position))
    elif objective_function_str == "rosenbrock":
        return -sum(100 * (position[i+1] - position[i]**2)**2 + (1 - position[i])**2 
                   for i in range(len(position)-1))
    else:
        # Default: minimize sum of squares
        return -sum(x**2 for x in position)

# Algorithm-specific optimization
iteration_history = []
convergence_history = []

if algorithm == 'pso':
    # Particle Swarm Optimization
    inertia_weight = config.get('inertia_weight', 0.9)
    cognitive_coeff = config.get('cognitive_coefficient', 2.0)
    social_coeff = config.get('social_coefficient', 2.0)
    velocity_clamp = config.get('velocity_clamp', 0.5)
    
    for iteration in range(max_iterations):
        # Evaluate fitness for all particles
        for agent in population:
            fitness = evaluate_fitness(agent['position'])
            agent['fitness'] = fitness
            
            # Update personal best
            if fitness > agent['best_fitness']:
                agent['best_fitness'] = fitness
                agent['best_position'] = agent['position'].copy()
            
            # Update global best
            if fitness > global_best_fitness:
                global_best_fitness = fitness
                global_best_position = agent['position'].copy()
        
        # Update velocities and positions
        for agent in population:
            for d in range(dimensions):
                # PSO velocity update
                r1, r2 = random.random(), random.random()
                
                cognitive_component = cognitive_coeff * r1 * (agent['best_position'][d] - agent['position'][d])
                social_component = social_coeff * r2 * (global_best_position[d] - agent['position'][d])
                
                agent['velocity'][d] = (inertia_weight * agent['velocity'][d] + 
                                      cognitive_component + social_component)
                
                # Clamp velocity
                agent['velocity'][d] = max(-velocity_clamp, min(velocity_clamp, agent['velocity'][d]))
                
                # Update position
                agent['position'][d] += agent['velocity'][d]
                
                # Boundary handling
                agent['position'][d] = max(-10, min(10, agent['position'][d]))
        
        # Track convergence
        avg_fitness = np.mean([agent['fitness'] for agent in population])
        iteration_history.append({{
            'iteration': iteration,
            'best_fitness': global_best_fitness,
            'avg_fitness': avg_fitness,
            'diversity': np.std([agent['fitness'] for agent in population])
        }})
        
        # Check convergence
        if len(iteration_history) > 10:
            recent_improvement = abs(iteration_history[-1]['best_fitness'] - iteration_history[-10]['best_fitness'])
            if recent_improvement < convergence_threshold:
                break

elif algorithm == 'aco':
    # Ant Colony Optimization (simplified for continuous optimization)
    pheromone_evaporation = config.get('pheromone_evaporation', 0.1)
    pheromone_deposit = config.get('pheromone_deposit', 1.0)
    
    # Initialize pheromone matrix
    pheromone_matrix = np.ones((dimensions, 20))  # 20 discrete levels per dimension
    
    for iteration in range(max_iterations):
        # Construct solutions
        for agent in population:
            # Probabilistic solution construction
            for d in range(dimensions):
                # Select position based on pheromone levels
                probabilities = pheromone_matrix[d] / np.sum(pheromone_matrix[d])
                selected_level = np.random.choice(20, p=probabilities)
                agent['position'][d] = -10 + (selected_level / 19) * 20  # Map to [-10, 10]
            
            # Evaluate fitness
            fitness = evaluate_fitness(agent['position'])
            agent['fitness'] = fitness
            
            if fitness > global_best_fitness:
                global_best_fitness = fitness
                global_best_position = agent['position'].copy()
        
        # Update pheromones
        pheromone_matrix *= (1 - pheromone_evaporation)  # Evaporation
        
        # Deposit pheromones
        for agent in population:
            if agent['fitness'] > np.mean([a['fitness'] for a in population]):
                for d in range(dimensions):
                    level = int((agent['position'][d] + 10) / 20 * 19)
                    level = max(0, min(19, level))
                    pheromone_matrix[d][level] += pheromone_deposit * agent['fitness']
        
        # Track iteration
        avg_fitness = np.mean([agent['fitness'] for agent in population])
        iteration_history.append({{
            'iteration': iteration,
            'best_fitness': global_best_fitness,
            'avg_fitness': avg_fitness
        }})

elif algorithm == 'bee':
    # Bee Algorithm (simplified)
    elite_sites = config.get('elite_sites', 5)
    best_sites = config.get('best_sites', 10)
    
    for iteration in range(max_iterations):
        # Evaluate all agents
        for agent in population:
            fitness = evaluate_fitness(agent['position'])
            agent['fitness'] = fitness
            
            if fitness > global_best_fitness:
                global_best_fitness = fitness
                global_best_position = agent['position'].copy()
        
        # Sort by fitness
        population.sort(key=lambda x: x['fitness'], reverse=True)
        
        # Elite site exploitation
        for i in range(min(elite_sites, len(population))):
            agent = population[i]
            # Local search around elite sites
            for d in range(dimensions):
                perturbation = random.gauss(0, 0.1)
                agent['position'][d] += perturbation
                agent['position'][d] = max(-10, min(10, agent['position'][d]))
        
        # Random scouting for remaining agents
        for i in range(best_sites, len(population)):
            agent = population[i]
            agent['position'] = [random.uniform(-10, 10) for _ in range(dimensions)]
        
        # Track iteration
        avg_fitness = np.mean([agent['fitness'] for agent in population])
        iteration_history.append({{
            'iteration': iteration,
            'best_fitness': global_best_fitness,
            'avg_fitness': avg_fitness
        }})

# Calculate final metrics
final_fitness = global_best_fitness
convergence_rate = len(iteration_history) / max_iterations
diversity_maintained = np.mean([hist.get('diversity', 0) for hist in iteration_history[-10:]])

# Algorithm-specific metrics
algorithm_efficiency = final_fitness / (len(iteration_history) + 1)
exploration_exploitation_balance = diversity_maintained / (abs(final_fitness) + 1e-6)

optimization_time = time.time() - start_time

result = {{
    'swarm_id': swarm_id,
    'algorithm': algorithm,
    'best_position': global_best_position,
    'best_fitness': float(global_best_fitness),
    'convergence_rate': float(convergence_rate),
    'algorithm_efficiency': float(algorithm_efficiency),
    'exploration_exploitation_balance': float(exploration_exploitation_balance),
    'iterations_completed': len(iteration_history),
    'optimization_time': float(optimization_time),
    'final_population_size': len(population),
    'iteration_history': iteration_history[-20:]  # Last 20 iterations
}}

print(f"SWARM_OPTIMIZATION_RESULT:{{json.dumps(result)}}")
"""
        return code


class EmergentBehaviorSystem:
    """
    Emergent behavior system for complex adaptive responses.
    
    Implements various emergent behavior patterns including flocking,
    schooling, clustering, and self-organization mechanisms.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize emergent behavior system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("emergent_behavior_system")
        
        # Behavior rules and agents
        self.behavior_rules: Dict[str, List[EmergentBehaviorRule]] = {}
        self.behavior_agents: Dict[str, List[Dict[str, Any]]] = {}
        self.behavior_history: List[Dict[str, Any]] = []
        
        # Emergent behavior parameters
        self.behavior_parameters = {
            EmergentBehaviorType.FLOCKING: {
                'separation_radius': 2.0,
                'alignment_radius': 5.0,
                'cohesion_radius': 8.0,
                'separation_weight': 1.5,
                'alignment_weight': 1.0,
                'cohesion_weight': 1.0
            },
            EmergentBehaviorType.CLUSTERING: {
                'attraction_radius': 3.0,
                'repulsion_radius': 1.0,
                'cluster_threshold': 0.5,
                'merge_distance': 2.0
            },
            EmergentBehaviorType.SYNCHRONIZATION: {
                'coupling_strength': 0.1,
                'phase_threshold': 0.1,
                'frequency_adaptation': 0.05
            }
        }
    
    async def simulate_emergent_behavior(self,
                                       behavior_id: str,
                                       behavior_type: EmergentBehaviorType,
                                       num_agents: int,
                                       simulation_steps: int,
                                       constraints: Dict[SafetyConstraint, float]) -> Optional[Dict[str, Any]]:
        """
        Simulate emergent behavior patterns.
        
        Args:
            behavior_id: Unique identifier for this behavior simulation
            behavior_type: Type of emergent behavior to simulate
            num_agents: Number of agents in the simulation
            simulation_steps: Number of simulation steps
            constraints: Safety constraints
            
        Returns:
            Simulation results or None if failed
        """
        self.logger.info(f"Starting emergent behavior simulation {behavior_id}")
        
        # Initialize behavior agents
        self._initialize_behavior_agents(behavior_id, behavior_type, num_agents)
        
        # Generate simulation code
        simulation_code = self._generate_emergent_behavior_code(
            behavior_id, behavior_type, num_agents, simulation_steps
        )
        
        # Execute simulation in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(
            simulation_code, timeout=400
        )
        
        if not success:
            self.logger.error(f"Emergent behavior simulation failed: {output}")
            return None
        
        # Parse simulation results
        try:
            lines = output.strip().split('\n')
            result_line = [line for line in lines if line.startswith('EMERGENT_BEHAVIOR_RESULT:')]
            if not result_line:
                return None
            
            result_str = result_line[0].replace('EMERGENT_BEHAVIOR_RESULT:', '')
            behavior_result = json.loads(result_str)
            
            # Store behavior history
            self.behavior_history.append({
                'behavior_id': behavior_id,
                'behavior_type': behavior_type.value,
                'num_agents': num_agents,
                'simulation_steps': simulation_steps,
                'result': behavior_result,
                'timestamp': time.time()
            })
            
            self.logger.info(f"Emergent behavior simulation completed for {behavior_id}")
            return behavior_result
            
        except Exception as e:
            self.logger.error(f"Failed to parse emergent behavior results: {e}")
            return None
    
    def _initialize_behavior_agents(self, behavior_id: str, behavior_type: EmergentBehaviorType, num_agents: int) -> None:
        """Initialize agents for emergent behavior simulation."""
        agents = []
        
        for i in range(num_agents):
            agent = {
                'id': f"{behavior_id}_agent_{i}",
                'position': [random.uniform(-50, 50), random.uniform(-50, 50)],
                'velocity': [random.uniform(-2, 2), random.uniform(-2, 2)],
                'state': random.uniform(0, 2 * math.pi) if behavior_type == EmergentBehaviorType.SYNCHRONIZATION else 0.0,
                'cluster_id': None,
                'neighbors': []
            }
            agents.append(agent)
        
        self.behavior_agents[behavior_id] = agents
        self.logger.debug(f"Initialized {num_agents} agents for behavior {behavior_id}")
    
    def _generate_emergent_behavior_code(self,
                                       behavior_id: str,
                                       behavior_type: EmergentBehaviorType,
                                       num_agents: int,
                                       simulation_steps: int) -> str:
        """Generate code for emergent behavior simulation."""
        behavior_params = self.behavior_parameters.get(behavior_type, {})
        
        code = f"""
import numpy as np
import json
import time
import math
import random

# Emergent behavior simulation
behavior_id = "{behavior_id}"
behavior_type = "{behavior_type.value}"
num_agents = {num_agents}
simulation_steps = {simulation_steps}
behavior_params = {behavior_params}

# Simulate emergent behavior process
np.random.seed(42)
random.seed(42)
start_time = time.time()

# Initialize agents
agents = []
for i in range(num_agents):
    agent = {{
        'id': f"{{behavior_id}}_agent_{{i}}",
        'position': [random.uniform(-50, 50), random.uniform(-50, 50)],
        'velocity': [random.uniform(-2, 2), random.uniform(-2, 2)],
        'state': random.uniform(0, 2 * math.pi) if behavior_type == 'synchronization' else 0.0,
        'cluster_id': None,
        'neighbors': []
    }}
    agents.append(agent)

# Simulation metrics
step_history = []
emergent_properties = []

def distance(pos1, pos2):
    return math.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)

def normalize_vector(vec):
    magnitude = math.sqrt(vec[0]**2 + vec[1]**2)
    if magnitude > 0:
        return [vec[0] / magnitude, vec[1] / magnitude]
    return [0, 0]

# Behavior-specific simulation
if behavior_type == 'flocking':
    separation_radius = behavior_params.get('separation_radius', 2.0)
    alignment_radius = behavior_params.get('alignment_radius', 5.0)
    cohesion_radius = behavior_params.get('cohesion_radius', 8.0)
    separation_weight = behavior_params.get('separation_weight', 1.5)
    alignment_weight = behavior_params.get('alignment_weight', 1.0)
    cohesion_weight = behavior_params.get('cohesion_weight', 1.0)
    
    for step in range(simulation_steps):
        new_velocities = []
        
        for i, agent in enumerate(agents):
            separation_force = [0, 0]
            alignment_force = [0, 0]
            cohesion_force = [0, 0]
            
            neighbors = []
            
            # Find neighbors and calculate forces
            for j, other in enumerate(agents):
                if i != j:
                    dist = distance(agent['position'], other['position'])
                    
                    # Separation
                    if dist < separation_radius and dist > 0:
                        diff = [agent['position'][0] - other['position'][0],
                               agent['position'][1] - other['position'][1]]
                        diff = normalize_vector(diff)
                        separation_force[0] += diff[0] / dist
                        separation_force[1] += diff[1] / dist
                    
                    # Alignment and cohesion
                    if dist < alignment_radius:
                        neighbors.append(other)
                        alignment_force[0] += other['velocity'][0]
                        alignment_force[1] += other['velocity'][1]
                        
                        if dist < cohesion_radius:
                            cohesion_force[0] += other['position'][0]
                            cohesion_force[1] += other['position'][1]
            
            # Normalize forces
            if neighbors:
                alignment_force[0] /= len(neighbors)
                alignment_force[1] /= len(neighbors)
                alignment_force = normalize_vector(alignment_force)
                
                if len([n for n in neighbors if distance(agent['position'], n['position']) < cohesion_radius]) > 0:
                    cohesion_count = len([n for n in neighbors if distance(agent['position'], n['position']) < cohesion_radius])
                    cohesion_force[0] = (cohesion_force[0] / cohesion_count) - agent['position'][0]
                    cohesion_force[1] = (cohesion_force[1] / cohesion_count) - agent['position'][1]
                    cohesion_force = normalize_vector(cohesion_force)
            
            separation_force = normalize_vector(separation_force)
            
            # Combine forces
            new_velocity = [
                agent['velocity'][0] + separation_weight * separation_force[0] + 
                alignment_weight * alignment_force[0] + cohesion_weight * cohesion_force[0],
                agent['velocity'][1] + separation_weight * separation_force[1] + 
                alignment_weight * alignment_force[1] + cohesion_weight * cohesion_force[1]
            ]
            
            # Limit velocity
            speed = math.sqrt(new_velocity[0]**2 + new_velocity[1]**2)
            max_speed = 3.0
            if speed > max_speed:
                new_velocity[0] = (new_velocity[0] / speed) * max_speed
                new_velocity[1] = (new_velocity[1] / speed) * max_speed
            
            new_velocities.append(new_velocity)
        
        # Update positions and velocities
        for i, agent in enumerate(agents):
            agent['velocity'] = new_velocities[i]
            agent['position'][0] += agent['velocity'][0] * 0.1
            agent['position'][1] += agent['velocity'][1] * 0.1
            
            # Boundary conditions
            if abs(agent['position'][0]) > 100:
                agent['velocity'][0] *= -1
            if abs(agent['position'][1]) > 100:
                agent['velocity'][1] *= -1
        
        # Calculate emergent properties
        center_of_mass = [np.mean([a['position'][0] for a in agents]),
                         np.mean([a['position'][1] for a in agents])]
        avg_velocity = [np.mean([a['velocity'][0] for a in agents]),
                       np.mean([a['velocity'][1] for a in agents])]
        
        # Measure alignment (how similar are velocities)
        velocity_vectors = [[a['velocity'][0], a['velocity'][1]] for a in agents]
        alignment_measure = 0.0
        if len(velocity_vectors) > 1:
            for i in range(len(velocity_vectors)):
                for j in range(i+1, len(velocity_vectors)):
                    v1, v2 = velocity_vectors[i], velocity_vectors[j]
                    dot_product = v1[0]*v2[0] + v1[1]*v2[1]
                    mag1 = math.sqrt(v1[0]**2 + v1[1]**2)
                    mag2 = math.sqrt(v2[0]**2 + v2[1]**2)
                    if mag1 > 0 and mag2 > 0:
                        alignment_measure += dot_product / (mag1 * mag2)
            alignment_measure /= (len(velocity_vectors) * (len(velocity_vectors) - 1) / 2)
        
        step_data = {{
            'step': step,
            'center_of_mass': center_of_mass,
            'avg_velocity': avg_velocity,
            'alignment_measure': alignment_measure,
            'spread': np.std([distance(a['position'], center_of_mass) for a in agents])
        }}
        step_history.append(step_data)

elif behavior_type == 'clustering':
    attraction_radius = behavior_params.get('attraction_radius', 3.0)
    repulsion_radius = behavior_params.get('repulsion_radius', 1.0)
    
    for step in range(simulation_steps):
        # Update agent positions based on clustering forces
        for agent in enumerate(agents):
            force = [0, 0]
            
            for other in agents:
                if agent['id'] != other['id']:
                    dist = distance(agent['position'], other['position'])
                    
                    if dist < repulsion_radius and dist > 0:
                        # Repulsion
                        diff = [agent['position'][0] - other['position'][0],
                               agent['position'][1] - other['position'][1]]
                        diff = normalize_vector(diff)
                        force[0] += diff[0] / (dist**2)
                        force[1] += diff[1] / (dist**2)
                    elif dist < attraction_radius:
                        # Attraction
                        diff = [other['position'][0] - agent['position'][0],
                               other['position'][1] - agent['position'][1]]
                        diff = normalize_vector(diff)
                        force[0] += diff[0] * 0.1
                        force[1] += diff[1] * 0.1
            
            # Update position
            agent['position'][0] += force[0] * 0.1
            agent['position'][1] += force[1] * 0.1
        
        # Identify clusters
        clusters = []
        unassigned = agents.copy()
        
        while unassigned:
            cluster = [unassigned.pop(0)]
            changed = True
            
            while changed:
                changed = False
                for agent in unassigned[:]:
                    for cluster_agent in cluster:
                        if distance(agent['position'], cluster_agent['position']) < attraction_radius:
                            cluster.append(agent)
                            unassigned.remove(agent)
                            changed = True
                            break
            
            clusters.append(cluster)
        
        # Calculate clustering metrics
        num_clusters = len(clusters)
        avg_cluster_size = np.mean([len(c) for c in clusters]) if clusters else 0
        cluster_cohesion = 0.0
        
        if clusters:
            for cluster in clusters:
                if len(cluster) > 1:
                    cluster_center = [np.mean([a['position'][0] for a in cluster]),
                                    np.mean([a['position'][1] for a in cluster])]
                    cluster_distances = [distance(a['position'], cluster_center) for a in cluster]
                    cluster_cohesion += 1.0 / (1.0 + np.mean(cluster_distances))
            cluster_cohesion /= len(clusters)
        
        step_data = {{
            'step': step,
            'num_clusters': num_clusters,
            'avg_cluster_size': avg_cluster_size,
            'cluster_cohesion': cluster_cohesion,
            'largest_cluster_size': max([len(c) for c in clusters]) if clusters else 0
        }}
        step_history.append(step_data)

elif behavior_type == 'synchronization':
    coupling_strength = behavior_params.get('coupling_strength', 0.1)
    
    for step in range(simulation_steps):
        new_states = []
        
        for agent in agents:
            # Calculate coupling force from neighbors
            coupling_force = 0.0
            neighbor_count = 0
            
            for other in agents:
                if agent['id'] != other['id']:
                    dist = distance(agent['position'], other['position'])
                    if dist < 10.0:  # Coupling radius
                        phase_diff = other['state'] - agent['state']
                        coupling_force += math.sin(phase_diff)
                        neighbor_count += 1
            
            if neighbor_count > 0:
                coupling_force /= neighbor_count
            
            # Update state (phase)
            new_state = agent['state'] + 0.1 + coupling_strength * coupling_force
            new_states.append(new_state % (2 * math.pi))
        
        # Update agent states
        for i, agent in enumerate(agents):
            agent['state'] = new_states[i]
        
        # Calculate synchronization measure
        phases = [agent['state'] for agent in agents]
        # Order parameter for synchronization
        sum_cos = sum(math.cos(phase) for phase in phases)
        sum_sin = sum(math.sin(phase) for phase in phases)
        order_parameter = math.sqrt(sum_cos**2 + sum_sin**2) / len(phases)
        
        step_data = {{
            'step': step,
            'order_parameter': order_parameter,
            'phase_variance': np.var(phases),
            'avg_phase': np.mean(phases)
        }}
        step_history.append(step_data)

# Calculate final emergent properties
if behavior_type == 'flocking':
    final_alignment = step_history[-1]['alignment_measure'] if step_history else 0
    final_spread = step_history[-1]['spread'] if step_history else 0
    emergent_score = final_alignment / (1.0 + final_spread / 10.0)
    
elif behavior_type == 'clustering':
    final_clusters = step_history[-1]['num_clusters'] if step_history else 0
    final_cohesion = step_history[-1]['cluster_cohesion'] if step_history else 0
    emergent_score = final_cohesion * (1.0 / (1.0 + abs(final_clusters - num_agents/5)))
    
elif behavior_type == 'synchronization':
    final_order = step_history[-1]['order_parameter'] if step_history else 0
    emergent_score = final_order
    
else:
    emergent_score = 0.5  # Default

simulation_time = time.time() - start_time

result = {{
    'behavior_id': behavior_id,
    'behavior_type': behavior_type,
    'num_agents': num_agents,
    'simulation_steps': len(step_history),
    'emergent_score': float(emergent_score),
    'simulation_time': float(simulation_time),
    'step_history': step_history[-20:],  # Last 20 steps
    'final_state': {{
        'agent_positions': [[a['position'][0], a['position'][1]] for a in agents[:10]],  # First 10 agents
        'agent_states': [a.get('state', 0) for a in agents[:10]]
    }}
}}

print(f"EMERGENT_BEHAVIOR_RESULT:{{json.dumps(result)}}")
"""
        return code


class CollectiveIntelligenceSystem:
    """
    Collective intelligence system for group decision making.
    
    Implements various collective decision-making mechanisms including
    consensus voting, weighted aggregation, and expert consensus.
    """
    
    def __init__(self, consensus_system: ByzantineFaultTolerantConsensus):
        """
        Initialize collective intelligence system.
        
        Args:
            consensus_system: Byzantine fault-tolerant consensus system
        """
        self.consensus_system = consensus_system
        self.logger = get_component_logger("collective_intelligence_system")
        
        # Decision tracking
        self.collective_decisions: Dict[str, CollectiveDecision] = {}
        self.decision_history: List[Dict[str, Any]] = []
        
        # Participant weights and expertise
        self.participant_weights: Dict[str, float] = {}
        self.expertise_domains: Dict[str, List[str]] = {}
    
    async def make_collective_decision(self,
                                     decision_id: str,
                                     decision_type: CollectiveDecisionType,
                                     options: List[Any],
                                     participants: List[str],
                                     weights: Optional[Dict[str, float]] = None) -> Optional[Dict[str, Any]]:
        """
        Make a collective decision using specified mechanism.
        
        Args:
            decision_id: Unique identifier for this decision
            decision_type: Type of collective decision mechanism
            options: Available options to choose from
            participants: List of participant identifiers
            weights: Optional weights for participants
            
        Returns:
            Decision result or None if failed
        """
        self.logger.info(f"Starting collective decision {decision_id}")
        
        # Create decision object
        decision = CollectiveDecision(
            decision_id=decision_id,
            decision_type=decision_type,
            options=options,
            participants=participants,
            weights=weights or {}
        )
        
        self.collective_decisions[decision_id] = decision
        
        # Simulate voting process
        await self._simulate_voting_process(decision)
        
        # Calculate result based on decision type
        result = await self._calculate_decision_result(decision)
        
        if result:
            decision.result = result['selected_option']
            decision.confidence = result['confidence']
            
            # Store decision history
            self.decision_history.append({
                'decision_id': decision_id,
                'decision_type': decision_type.value,
                'num_participants': len(participants),
                'num_options': len(options),
                'result': result,
                'timestamp': time.time()
            })
            
            self.logger.info(f"Collective decision {decision_id} completed")
            return result
        
        return None
    
    async def _simulate_voting_process(self, decision: CollectiveDecision) -> None:
        """Simulate the voting process for participants."""
        # Simulate votes from participants
        for participant in decision.participants:
            # Simulate participant preference (in real system, this would be actual votes)
            if decision.decision_type == CollectiveDecisionType.CONSENSUS_VOTING:
                # Consensus requires agreement, so bias towards first option
                vote = decision.options[0] if random.random() < 0.7 else random.choice(decision.options)
            elif decision.decision_type == CollectiveDecisionType.DEMOCRATIC_VOTING:
                # Democratic voting - random choice
                vote = random.choice(decision.options)
            elif decision.decision_type == CollectiveDecisionType.EXPERT_CONSENSUS:
                # Expert consensus - weighted by expertise
                expertise_weight = self.participant_weights.get(participant, 1.0)
                # Experts more likely to choose optimal option (assume first is optimal)
                if expertise_weight > 1.5:
                    vote = decision.options[0] if random.random() < 0.8 else random.choice(decision.options)
                else:
                    vote = random.choice(decision.options)
            else:
                vote = random.choice(decision.options)
            
            decision.votes[participant] = vote
    
    async def _calculate_decision_result(self, decision: CollectiveDecision) -> Optional[Dict[str, Any]]:
        """Calculate the result of a collective decision."""
        if not decision.votes:
            return None
        
        if decision.decision_type == CollectiveDecisionType.CONSENSUS_VOTING:
            return self._calculate_consensus_result(decision)
        elif decision.decision_type == CollectiveDecisionType.WEIGHTED_AGGREGATION:
            return self._calculate_weighted_result(decision)
        elif decision.decision_type == CollectiveDecisionType.DEMOCRATIC_VOTING:
            return self._calculate_democratic_result(decision)
        elif decision.decision_type == CollectiveDecisionType.EXPERT_CONSENSUS:
            return self._calculate_expert_consensus_result(decision)
        else:
            return self._calculate_democratic_result(decision)  # Default
    
    def _calculate_consensus_result(self, decision: CollectiveDecision) -> Dict[str, Any]:
        """Calculate consensus voting result."""
        vote_counts = {}
        for vote in decision.votes.values():
            vote_counts[str(vote)] = vote_counts.get(str(vote), 0) + 1
        
        # Check for unanimous consensus
        if len(vote_counts) == 1:
            selected_option = list(decision.votes.values())[0]
            confidence = 1.0
        else:
            # Partial consensus - select majority
            max_votes = max(vote_counts.values())
            majority_options = [opt for opt, count in vote_counts.items() if count == max_votes]
            
            if len(majority_options) == 1:
                selected_option = majority_options[0]
                confidence = max_votes / len(decision.votes)
            else:
                # Tie - select first option
                selected_option = decision.options[0]
                confidence = 0.5
        
        return {
            'selected_option': selected_option,
            'confidence': confidence,
            'vote_distribution': vote_counts,
            'consensus_achieved': len(vote_counts) == 1
        }
    
    def _calculate_weighted_result(self, decision: CollectiveDecision) -> Dict[str, Any]:
        """Calculate weighted aggregation result."""
        weighted_scores = {}
        total_weight = 0.0
        
        for participant, vote in decision.votes.items():
            weight = decision.weights.get(participant, 1.0)
            total_weight += weight
            
            vote_str = str(vote)
            if vote_str not in weighted_scores:
                weighted_scores[vote_str] = 0.0
            weighted_scores[vote_str] += weight
        
        # Normalize scores
        for option in weighted_scores:
            weighted_scores[option] /= total_weight
        
        # Select option with highest weighted score
        selected_option = max(weighted_scores.keys(), key=lambda x: weighted_scores[x])
        confidence = weighted_scores[selected_option]
        
        return {
            'selected_option': selected_option,
            'confidence': confidence,
            'weighted_scores': weighted_scores,
            'total_weight': total_weight
        }
    
    def _calculate_democratic_result(self, decision: CollectiveDecision) -> Dict[str, Any]:
        """Calculate democratic voting result."""
        vote_counts = {}
        for vote in decision.votes.values():
            vote_counts[str(vote)] = vote_counts.get(str(vote), 0) + 1
        
        # Select option with most votes
        selected_option = max(vote_counts.keys(), key=lambda x: vote_counts[x])
        confidence = vote_counts[selected_option] / len(decision.votes)
        
        return {
            'selected_option': selected_option,
            'confidence': confidence,
            'vote_distribution': vote_counts,
            'majority_achieved': confidence > 0.5
        }
    
    def _calculate_expert_consensus_result(self, decision: CollectiveDecision) -> Dict[str, Any]:
        """Calculate expert consensus result."""
        expert_votes = {}
        expert_weights = {}
        
        for participant, vote in decision.votes.items():
            expertise_weight = self.participant_weights.get(participant, 1.0)
            if expertise_weight > 1.0:  # Consider as expert
                vote_str = str(vote)
                if vote_str not in expert_votes:
                    expert_votes[vote_str] = 0.0
                    expert_weights[vote_str] = 0.0
                
                expert_votes[vote_str] += 1
                expert_weights[vote_str] += expertise_weight
        
        if expert_votes:
            # Weight by expertise
            for option in expert_votes:
                expert_votes[option] = expert_weights[option] / expert_votes[option]
            
            selected_option = max(expert_votes.keys(), key=lambda x: expert_votes[x])
            confidence = min(1.0, expert_votes[selected_option] / 2.0)  # Normalize
        else:
            # Fallback to democratic if no experts
            return self._calculate_democratic_result(decision)
        
        return {
            'selected_option': selected_option,
            'confidence': confidence,
            'expert_weights': expert_weights,
            'expert_consensus': True
        }
    
    def register_participant(self, participant_id: str, weight: float = 1.0, expertise_domains: Optional[List[str]] = None) -> None:
        """Register a participant with weight and expertise."""
        self.participant_weights[participant_id] = weight
        if expertise_domains:
            self.expertise_domains[participant_id] = expertise_domains
        
        self.logger.debug(f"Registered participant {participant_id} with weight {weight}")


class SelfOrganizingSystem:
    """
    Self-organizing system for autonomous structure formation.
    
    Implements self-organization mechanisms that allow the system
    to autonomously form and adapt its structure based on environmental
    conditions and performance requirements.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize self-organizing system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("self_organizing_system")
        
        # System structure and components
        self.system_components: Dict[str, BaseAIComponent] = {}
        self.component_connections: Dict[str, List[str]] = {}
        self.organization_history: List[Dict[str, Any]] = []
        
        # Self-organization parameters
        self.adaptation_threshold = 0.1
        self.reorganization_cooldown = 300  # 5 minutes
        self.last_reorganization = 0.0
        
        # Performance tracking
        self.performance_metrics: Dict[str, float] = {}
        self.structure_efficiency: float = 1.0
    
    async def adapt_system_structure(self,
                                   performance_data: Dict[str, Any],
                                   constraints: Dict[SafetyConstraint, float]) -> Optional[Dict[str, Any]]:
        """
        Adapt system structure based on performance data.
        
        Args:
            performance_data: Current system performance metrics
            constraints: Safety constraints for adaptation
            
        Returns:
            Adaptation results or None if failed
        """
        self.logger.info("Starting system structure adaptation")
        
        # Check if reorganization is allowed (cooldown period)
        current_time = time.time()
        if current_time - self.last_reorganization < self.reorganization_cooldown:
            self.logger.debug("Reorganization on cooldown")
            return None
        
        # Analyze current performance
        adaptation_needed = self._analyze_adaptation_need(performance_data)
        
        if not adaptation_needed:
            self.logger.debug("No adaptation needed")
            return None
        
        # Generate adaptation strategy
        adaptation_code = self._generate_adaptation_code(performance_data)
        
        # Execute adaptation in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(
            adaptation_code, timeout=300
        )
        
        if not success:
            self.logger.error(f"System adaptation failed: {output}")
            return None
        
        # Parse adaptation results
        try:
            lines = output.strip().split('\n')
            result_line = [line for line in lines if line.startswith('ADAPTATION_RESULT:')]
            if not result_line:
                return None
            
            result_str = result_line[0].replace('ADAPTATION_RESULT:', '')
            adaptation_result = json.loads(result_str)
            
            # Update system structure if adaptation is beneficial
            if adaptation_result.get('improvement_score', 0) > 0.1:
                await self._apply_structural_changes(adaptation_result)
                self.last_reorganization = current_time
            
            # Store organization history
            self.organization_history.append({
                'timestamp': current_time,
                'performance_data': performance_data,
                'adaptation_result': adaptation_result,
                'changes_applied': adaptation_result.get('improvement_score', 0) > 0.1
            })
            
            self.logger.info("System structure adaptation completed")
            return adaptation_result
            
        except Exception as e:
            self.logger.error(f"Failed to parse adaptation results: {e}")
            return None
    
    def _analyze_adaptation_need(self, performance_data: Dict[str, Any]) -> bool:
        """Analyze if system adaptation is needed."""
        # Check performance degradation
        current_efficiency = performance_data.get('system_efficiency', 1.0)
        
        if current_efficiency < self.structure_efficiency - self.adaptation_threshold:
            self.logger.info(f"Performance degradation detected: {current_efficiency} < {self.structure_efficiency}")
            return True
        
        # Check for bottlenecks
        component_loads = performance_data.get('component_loads', {})
        if component_loads:
            max_load = max(component_loads.values())
            avg_load = statistics.mean(component_loads.values())
            
            if max_load > avg_load * 2.0:  # Significant load imbalance
                self.logger.info(f"Load imbalance detected: max={max_load}, avg={avg_load}")
                return True
        
        return False
    
    def _generate_adaptation_code(self, performance_data: Dict[str, Any]) -> str:
        """Generate code for system structure adaptation."""
        code = f"""
import numpy as np
import json
import time
import random

# System adaptation simulation
performance_data = {performance_data}

# Simulate adaptation process
np.random.seed(42)
random.seed(42)
start_time = time.time()

current_efficiency = performance_data.get('system_efficiency', 1.0)
component_loads = performance_data.get('component_loads', {{}})
connection_latencies = performance_data.get('connection_latencies', {{}})

# Analyze current structure
num_components = len(component_loads) if component_loads else 5
avg_load = np.mean(list(component_loads.values())) if component_loads else 0.5
max_load = max(component_loads.values()) if component_loads else 0.8
load_variance = np.var(list(component_loads.values())) if component_loads else 0.1

# Generate adaptation strategies
adaptation_strategies = []

# Strategy 1: Load balancing through component redistribution
if max_load > avg_load * 1.5:
    load_balancing_benefit = min(0.3, (max_load - avg_load) * 0.5)
    adaptation_strategies.append({{
        'strategy': 'load_balancing',
        'benefit': load_balancing_benefit,
        'cost': 0.1,
        'description': 'Redistribute workload among components'
    }})

# Strategy 2: Add new components for high-load areas
if max_load > 0.8:
    scaling_benefit = min(0.4, max_load - 0.8)
    adaptation_strategies.append({{
        'strategy': 'horizontal_scaling',
        'benefit': scaling_benefit,
        'cost': 0.2,
        'description': 'Add new components to handle high load'
    }})

# Strategy 3: Optimize connections to reduce latency
avg_latency = np.mean(list(connection_latencies.values())) if connection_latencies else 0.1
if avg_latency > 0.05:
    connection_benefit = min(0.2, avg_latency * 2)
    adaptation_strategies.append({{
        'strategy': 'connection_optimization',
        'benefit': connection_benefit,
        'cost': 0.05,
        'description': 'Optimize inter-component connections'
    }})

# Strategy 4: Component specialization
if load_variance > 0.2:
    specialization_benefit = min(0.25, load_variance)
    adaptation_strategies.append({{
        'strategy': 'component_specialization',
        'benefit': specialization_benefit,
        'cost': 0.15,
        'description': 'Specialize components for specific tasks'
    }})

# Select best strategy
if adaptation_strategies:
    # Calculate net benefit for each strategy
    for strategy in adaptation_strategies:
        strategy['net_benefit'] = strategy['benefit'] - strategy['cost']
    
    # Select strategy with highest net benefit
    best_strategy = max(adaptation_strategies, key=lambda x: x['net_benefit'])
    
    # Simulate implementation
    implementation_success = random.random() < 0.8  # 80% success rate
    
    if implementation_success and best_strategy['net_benefit'] > 0:
        improvement_score = best_strategy['net_benefit']
        new_efficiency = min(1.0, current_efficiency + improvement_score)
        
        # Simulate new structure metrics
        new_component_loads = {{}}
        if best_strategy['strategy'] == 'load_balancing':
            # More balanced loads
            balanced_load = avg_load
            for comp in component_loads:
                new_component_loads[comp] = balanced_load + random.uniform(-0.1, 0.1)
        elif best_strategy['strategy'] == 'horizontal_scaling':
            # Add new components, distribute load
            for comp in component_loads:
                new_component_loads[comp] = component_loads[comp] * 0.7  # Reduced load
            new_component_loads['new_component'] = avg_load * 0.6
        else:
            # Slight improvements
            for comp in component_loads:
                new_component_loads[comp] = component_loads[comp] * 0.9
        
        adaptation_result = {{
            'success': True,
            'selected_strategy': best_strategy,
            'improvement_score': improvement_score,
            'new_efficiency': new_efficiency,
            'new_component_loads': new_component_loads,
            'all_strategies': adaptation_strategies
        }}
    else:
        adaptation_result = {{
            'success': False,
            'selected_strategy': best_strategy if adaptation_strategies else None,
            'improvement_score': 0.0,
            'reason': 'Implementation failed' if not implementation_success else 'No beneficial strategy'
        }}
else:
    adaptation_result = {{
        'success': False,
        'improvement_score': 0.0,
        'reason': 'No adaptation strategies generated'
    }}

adaptation_time = time.time() - start_time
adaptation_result['adaptation_time'] = adaptation_time

print(f"ADAPTATION_RESULT:{{json.dumps(adaptation_result)}}")
"""
        return code
    
    async def _apply_structural_changes(self, adaptation_result: Dict[str, Any]) -> None:
        """Apply structural changes based on adaptation results."""
        strategy = adaptation_result.get('selected_strategy', {})
        strategy_type = strategy.get('strategy', '')
        
        self.logger.info(f"Applying structural changes: {strategy_type}")
        
        if strategy_type == 'load_balancing':
            # Simulate load balancing
            new_loads = adaptation_result.get('new_component_loads', {})
            self.performance_metrics.update(new_loads)
            
        elif strategy_type == 'horizontal_scaling':
            # Simulate adding new components
            self.logger.info("Adding new component for horizontal scaling")
            
        elif strategy_type == 'connection_optimization':
            # Simulate connection optimization
            self.logger.info("Optimizing inter-component connections")
            
        elif strategy_type == 'component_specialization':
            # Simulate component specialization
            self.logger.info("Specializing components for improved performance")
        
        # Update system efficiency
        self.structure_efficiency = adaptation_result.get('new_efficiency', self.structure_efficiency)
    
    def get_system_structure_info(self) -> Dict[str, Any]:
        """Get current system structure information."""
        return {
            'num_components': len(self.system_components),
            'num_connections': sum(len(connections) for connections in self.component_connections.values()),
            'structure_efficiency': self.structure_efficiency,
            'last_reorganization': self.last_reorganization,
            'adaptation_history_count': len(self.organization_history),
            'performance_metrics': self.performance_metrics.copy()
        }