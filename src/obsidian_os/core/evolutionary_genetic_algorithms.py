"""
Advanced Evolutionary and Genetic Algorithms for ObsidianOS

This module implements advanced evolutionary and genetic algorithms including:
- Genetic programming for automatic code generation
- Evolutionary strategies for neural architecture evolution
- Co-evolutionary algorithms for competitive optimization
- Artificial life simulations for emergent behavior study

Requirements: 4.1, 4.2, 4.3
"""

import asyncio
import numpy as np
import random
import ast
import inspect
from typing import Dict, List, Optional, Tuple, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from abc import ABC, abstractmethod
import copy
import time
import json
from collections import defaultdict, deque

from obsidian_os.utils.logging import get_component_logger


class GeneticOperator(Enum):
    """Types of genetic operators"""
    CROSSOVER = "crossover"
    MUTATION = "mutation"
    SELECTION = "selection"
    REPRODUCTION = "reproduction"


@dataclass
class Individual:
    """Represents an individual in the genetic algorithm"""
    genome: Any
    fitness: float = 0.0
    age: int = 0
    generation: int = 0
    parent_ids: List[str] = field(default_factory=list)
    individual_id: str = ""
    
    def __post_init__(self):
        if not self.individual_id:
            self.individual_id = f"ind_{int(time.time() * 1000000) % 1000000}"


@dataclass
class Population:
    """Represents a population of individuals"""
    individuals: List[Individual]
    generation: int = 0
    population_size: int = 100
    elite_size: int = 10
    
    def get_best_individual(self) -> Individual:
        """Get the individual with highest fitness"""
        return max(self.individuals, key=lambda x: x.fitness)
    
    def get_average_fitness(self) -> float:
        """Get average fitness of population"""
        if not self.individuals:
            return 0.0
        return sum(ind.fitness for ind in self.individuals) / len(self.individuals)

class GeneticProgramming:
    """
    Genetic Programming system for automatic code generation.
    
    Evolves programs represented as abstract syntax trees to solve
    computational problems automatically.
    """
    
    def __init__(self, function_set: List[str] = None, terminal_set: List[str] = None):
        self.logger = get_component_logger("GeneticProgramming")
        
        # Default function and terminal sets
        self.function_set = function_set or ['+', '-', '*', '/', 'if', 'and', 'or', 'not']
        self.terminal_set = terminal_set or ['x', 'y', 'z', '0', '1', '2', 'True', 'False']
        
        # GP parameters
        self.max_depth = 6
        self.population_size = 100
        self.crossover_rate = 0.8
        self.mutation_rate = 0.1
        self.tournament_size = 3
        
        # Evolution tracking
        self.generation_stats: List[Dict] = []
        self.best_programs: List[str] = []
        
    def generate_random_program(self, max_depth: int = None) -> ast.AST:
        """Generate a random program as an AST"""
        if max_depth is None:
            max_depth = self.max_depth
            
        return self._generate_tree(max_depth, is_root=True)
    
    def _generate_tree(self, depth: int, is_root: bool = False) -> ast.AST:
        """Recursively generate a random AST"""
        if depth <= 0 or (depth < self.max_depth and random.random() < 0.3):
            # Generate terminal
            terminal = random.choice(self.terminal_set)
            
            if terminal in ['True', 'False']:
                return ast.Constant(value=terminal == 'True')
            elif terminal.isdigit():
                return ast.Constant(value=int(terminal))
            else:
                return ast.Name(id=terminal, ctx=ast.Load())
        else:
            # Generate function
            func = random.choice(self.function_set)
            
            if func in ['+', '-', '*', '/']:
                left = self._generate_tree(depth - 1)
                right = self._generate_tree(depth - 1)
                
                op_map = {
                    '+': ast.Add(),
                    '-': ast.Sub(),
                    '*': ast.Mult(),
                    '/': ast.Div()
                }
                
                return ast.BinOp(left=left, op=op_map[func], right=right)
            
            elif func == 'if':
                test = self._generate_tree(depth - 1)
                body = self._generate_tree(depth - 1)
                orelse = self._generate_tree(depth - 1)
                
                return ast.IfExp(test=test, body=body, orelse=orelse)
            
            elif func in ['and', 'or']:
                left = self._generate_tree(depth - 1)
                right = self._generate_tree(depth - 1)
                
                op_map = {
                    'and': ast.And(),
                    'or': ast.Or()
                }
                
                return ast.BoolOp(op=op_map[func], values=[left, right])
            
            elif func == 'not':
                operand = self._generate_tree(depth - 1)
                return ast.UnaryOp(op=ast.Not(), operand=operand)
        
        # Fallback to constant
        return ast.Constant(value=1)
    
    def evaluate_program(self, program: ast.AST, test_cases: List[Dict]) -> float:
        """Evaluate a program against test cases"""
        try:
            # Compile the AST to code
            code = compile(ast.Expression(body=program), '<generated>', 'eval')
            
            correct = 0
            total = len(test_cases)
            
            for test_case in test_cases:
                try:
                    # Create local namespace with test inputs
                    local_vars = test_case['inputs'].copy()
                    
                    # Execute the program
                    result = eval(code, {"__builtins__": {}}, local_vars)
                    
                    # Check if result matches expected output
                    expected = test_case['expected']
                    if abs(result - expected) < 0.001:  # Allow small floating point errors
                        correct += 1
                        
                except Exception:
                    # Program failed on this test case
                    pass
            
            return correct / total if total > 0 else 0.0
            
        except Exception as e:
            self.logger.debug(f"Error evaluating program: {e}")
            return 0.0
    
    async def evolve_program(self, fitness_function: Callable, generations: int = 50) -> Individual:
        """Evolve a program using genetic programming"""
        try:
            # Initialize population
            population = []
            for _ in range(self.population_size):
                program = self.generate_random_program()
                fitness = fitness_function(program)
                individual = Individual(genome=program, fitness=fitness)
                population.append(individual)
            
            best_individual = max(population, key=lambda x: x.fitness)
            
            for generation in range(generations):
                # Selection, crossover, and mutation
                new_population = []
                
                # Elitism - keep best individuals
                elite = sorted(population, key=lambda x: x.fitness, reverse=True)[:10]
                new_population.extend(elite)
                
                # Generate rest of population
                while len(new_population) < self.population_size:
                    # Tournament selection
                    parent1 = self._tournament_selection(population)
                    parent2 = self._tournament_selection(population)
                    
                    # Simple crossover and mutation (simplified for demo)
                    child1_genome = copy.deepcopy(parent1.genome)
                    child2_genome = copy.deepcopy(parent2.genome)
                    
                    # Create new individuals
                    child1 = Individual(
                        genome=child1_genome,
                        fitness=fitness_function(child1_genome),
                        generation=generation
                    )
                    child2 = Individual(
                        genome=child2_genome,
                        fitness=fitness_function(child2_genome),
                        generation=generation
                    )
                    
                    new_population.extend([child1, child2])
                
                population = new_population[:self.population_size]
                current_best = max(population, key=lambda x: x.fitness)
                
                if current_best.fitness > best_individual.fitness:
                    best_individual = current_best
                
                # Track statistics
                avg_fitness = sum(ind.fitness for ind in population) / len(population)
                self.generation_stats.append({
                    'generation': generation,
                    'best_fitness': current_best.fitness,
                    'average_fitness': avg_fitness,
                    'population_size': len(population)
                })
                
                self.logger.debug(f"Generation {generation}: best={current_best.fitness:.3f}, avg={avg_fitness:.3f}")
            
            return best_individual
            
        except Exception as e:
            self.logger.error(f"Error in program evolution: {e}")
            return Individual(genome=self.generate_random_program(), fitness=0.0)
    
    def _tournament_selection(self, population: List[Individual]) -> Individual:
        """Tournament selection"""
        tournament = random.sample(population, min(self.tournament_size, len(population)))
        return max(tournament, key=lambda x: x.fitness)


class EvolutionaryStrategies:
    """
    Evolutionary Strategies for neural architecture evolution.
    
    Uses evolution strategies to optimize neural network architectures
    and hyperparameters.
    """
    
    def __init__(self, mu: int = 15, lambda_: int = 100):
        self.logger = get_component_logger("EvolutionaryStrategies")
        self.mu = mu  # Number of parents
        self.lambda_ = lambda_  # Number of offspring
        
        # Strategy parameters
        self.sigma = 0.1  # Step size
        self.tau = 1.0 / np.sqrt(2 * 10)  # Learning rate for step size
        
        # Architecture search space
        self.layer_types = ['dense', 'conv2d', 'lstm', 'attention', 'dropout', 'batch_norm']
        self.activation_functions = ['relu', 'tanh', 'sigmoid', 'gelu', 'swish']
        self.optimizers = ['adam', 'sgd', 'rmsprop', 'adagrad']
        
    def encode_architecture(self, architecture: Dict) -> np.ndarray:
        """Encode neural architecture as a vector"""
        try:
            # Simplified encoding - in practice this would be more sophisticated
            encoding = []
            
            # Number of layers
            encoding.append(architecture.get('num_layers', 3))
            
            # Layer sizes
            layer_sizes = architecture.get('layer_sizes', [64, 32, 16])
            encoding.extend(layer_sizes[:5])  # Limit to 5 layers
            
            # Activation function (one-hot encoded)
            activation = architecture.get('activation', 'relu')
            activation_encoding = [0] * len(self.activation_functions)
            if activation in self.activation_functions:
                activation_encoding[self.activation_functions.index(activation)] = 1
            encoding.extend(activation_encoding)
            
            # Learning rate
            encoding.append(architecture.get('learning_rate', 0.001))
            
            # Dropout rate
            encoding.append(architecture.get('dropout_rate', 0.1))
            
            # Batch size (log scale)
            encoding.append(np.log2(architecture.get('batch_size', 32)))
            
            return np.array(encoding, dtype=np.float32)
            
        except Exception as e:
            self.logger.error(f"Error encoding architecture: {e}")
            return np.zeros(20, dtype=np.float32)
    
    def decode_architecture(self, encoding: np.ndarray) -> Dict:
        """Decode vector back to neural architecture"""
        try:
            architecture = {}
            idx = 0
            
            # Number of layers
            architecture['num_layers'] = max(1, int(encoding[idx]))
            idx += 1
            
            # Layer sizes
            layer_sizes = []
            for i in range(5):
                if idx < len(encoding):
                    size = max(1, int(encoding[idx]))
                    layer_sizes.append(size)
                    idx += 1
            architecture['layer_sizes'] = layer_sizes[:architecture['num_layers']]
            
            # Activation function
            if idx + len(self.activation_functions) <= len(encoding):
                activation_probs = encoding[idx:idx + len(self.activation_functions)]
                activation_idx = np.argmax(activation_probs)
                architecture['activation'] = self.activation_functions[activation_idx]
                idx += len(self.activation_functions)
            
            # Learning rate
            if idx < len(encoding):
                architecture['learning_rate'] = max(0.0001, min(0.1, encoding[idx]))
                idx += 1
            
            # Dropout rate
            if idx < len(encoding):
                architecture['dropout_rate'] = max(0.0, min(0.5, encoding[idx]))
                idx += 1
            
            # Batch size
            if idx < len(encoding):
                batch_size = int(2 ** max(3, min(8, encoding[idx])))  # 8 to 256
                architecture['batch_size'] = batch_size
            
            return architecture
            
        except Exception as e:
            self.logger.error(f"Error decoding architecture: {e}")
            return {'num_layers': 2, 'layer_sizes': [64, 32], 'activation': 'relu'}
    
    async def evolve_architecture(self, fitness_function: Callable, generations: int = 30) -> Dict:
        """Evolve neural architecture using evolution strategies"""
        try:
            # Initialize population
            population = []
            sigmas = []
            
            for _ in range(self.mu):
                # Random initial architecture
                arch = {
                    'num_layers': random.randint(2, 5),
                    'layer_sizes': [random.randint(16, 128) for _ in range(5)],
                    'activation': random.choice(self.activation_functions),
                    'learning_rate': random.uniform(0.0001, 0.01),
                    'dropout_rate': random.uniform(0.0, 0.3),
                    'batch_size': random.choice([16, 32, 64, 128])
                }
                
                encoding = self.encode_architecture(arch)
                population.append(encoding)
                sigmas.append(self.sigma)
            
            best_fitness = -float('inf')
            best_architecture = None
            
            for generation in range(generations):
                # Evaluate population
                fitness_scores = []
                for individual in population:
                    arch = self.decode_architecture(individual)
                    fitness = fitness_function(arch)
                    fitness_scores.append(fitness)
                
                # Track best
                gen_best_idx = np.argmax(fitness_scores)
                if fitness_scores[gen_best_idx] > best_fitness:
                    best_fitness = fitness_scores[gen_best_idx]
                    best_architecture = self.decode_architecture(population[gen_best_idx])
                
                # Selection - keep best mu individuals
                sorted_indices = np.argsort(fitness_scores)[::-1]
                population = [population[i] for i in sorted_indices[:self.mu]]
                sigmas = [sigmas[i] for i in sorted_indices[:self.mu]]
                
                # Generate offspring with mutation
                offspring = []
                offspring_sigmas = []
                
                for _ in range(self.lambda_):
                    # Select parent
                    parent_idx = random.randint(0, self.mu - 1)
                    parent = population[parent_idx]
                    parent_sigma = sigmas[parent_idx]
                    
                    # Mutate
                    new_sigma = parent_sigma * np.exp(self.tau * np.random.normal(0, 1))
                    mutation = np.random.normal(0, new_sigma, size=parent.shape)
                    child = parent + mutation
                    
                    offspring.append(child)
                    offspring_sigmas.append(new_sigma)
                
                # Replace population with offspring
                population = offspring
                sigmas = offspring_sigmas
                
                avg_fitness = np.mean(fitness_scores)
                self.logger.debug(f"Generation {generation}: best={best_fitness:.3f}, avg={avg_fitness:.3f}")
            
            return best_architecture
            
        except Exception as e:
            self.logger.error(f"Error in architecture evolution: {e}")
            return {'num_layers': 2, 'layer_sizes': [64, 32], 'activation': 'relu'}


class CoevolutionaryAlgorithm:
    """
    Co-evolutionary algorithms for competitive optimization.
    
    Implements competitive coevolution where multiple populations
    evolve in response to each other.
    """
    
    def __init__(self, num_populations: int = 2):
        self.logger = get_component_logger("CoevolutionaryAlgorithm")
        self.num_populations = num_populations
        self.populations: List[Population] = []
        self.interaction_matrix: np.ndarray = None
        
        # Coevolution parameters
        self.population_size = 50
        self.elite_size = 5
        self.tournament_size = 3
        self.crossover_rate = 0.8
        self.mutation_rate = 0.1
        
    def initialize_populations(self, genome_generators: List[Callable]) -> None:
        """Initialize multiple populations"""
        try:
            self.populations = []
            
            for i, generator in enumerate(genome_generators):
                individuals = []
                for _ in range(self.population_size):
                    genome = generator()
                    individual = Individual(genome=genome, generation=0)
                    individuals.append(individual)
                
                population = Population(
                    individuals=individuals,
                    generation=0,
                    population_size=self.population_size,
                    elite_size=self.elite_size
                )
                self.populations.append(population)
            
            # Initialize interaction matrix
            self.interaction_matrix = np.zeros((self.num_populations, self.num_populations))
            
            self.logger.info(f"Initialized {len(self.populations)} populations")
            
        except Exception as e:
            self.logger.error(f"Error initializing populations: {e}")
    
    async def coevolve(self, interaction_function: Callable, mutation_function: Callable,
                      crossover_function: Callable, generations: int = 50) -> List[Individual]:
        """Run coevolutionary algorithm"""
        try:
            best_individuals = []
            
            for generation in range(generations):
                # Evaluate interactions between populations
                for population in self.populations:
                    for individual in population.individuals:
                        individual.fitness = 0.0
                
                # Simple interaction evaluation
                for i, pop1 in enumerate(self.populations):
                    for j, pop2 in enumerate(self.populations):
                        if i != j:
                            # Sample interactions
                            for ind1 in random.sample(pop1.individuals, min(5, len(pop1.individuals))):
                                for ind2 in random.sample(pop2.individuals, min(5, len(pop2.individuals))):
                                    score = interaction_function(ind1.genome, ind2.genome, i, j)
                                    ind1.fitness += score
                                    ind2.fitness -= score  # Competitive
                
                # Evolve each population
                for pop_idx, population in enumerate(self.populations):
                    new_individuals = []
                    
                    # Elitism
                    elite = sorted(population.individuals, key=lambda x: x.fitness, reverse=True)
                    new_individuals.extend(elite[:population.elite_size])
                    
                    # Generate offspring
                    while len(new_individuals) < population.population_size:
                        parent1 = self._tournament_selection(population.individuals)
                        parent2 = self._tournament_selection(population.individuals)
                        
                        # Simple reproduction with mutation
                        child1_genome = mutation_function(copy.deepcopy(parent1.genome), pop_idx)
                        child2_genome = mutation_function(copy.deepcopy(parent2.genome), pop_idx)
                        
                        child1 = Individual(genome=child1_genome, generation=generation + 1)
                        child2 = Individual(genome=child2_genome, generation=generation + 1)
                        
                        new_individuals.extend([child1, child2])
                    
                    population.individuals = new_individuals[:population.population_size]
                    population.generation += 1
                
                # Track best individuals
                generation_best = []
                for population in self.populations:
                    best = population.get_best_individual()
                    generation_best.append(best)
                
                best_fitness = [best.fitness for best in generation_best]
                self.logger.debug(f"Generation {generation}: best_fitness={best_fitness}")
            
            # Return final best individuals
            for population in self.populations:
                best_individuals.append(population.get_best_individual())
            
            return best_individuals
            
        except Exception as e:
            self.logger.error(f"Error in coevolution: {e}")
            return []
    
    def _tournament_selection(self, individuals: List[Individual]) -> Individual:
        """Tournament selection"""
        tournament = random.sample(individuals, min(self.tournament_size, len(individuals)))
        return max(tournament, key=lambda x: x.fitness)


class ArtificialLifeSimulation:
    """
    Artificial life simulations for emergent behavior study.
    
    Simulates artificial organisms with simple rules that can lead
    to complex emergent behaviors.
    """
    
    def __init__(self, world_size: Tuple[int, int] = (50, 50)):
        self.logger = get_component_logger("ArtificialLife")
        self.world_size = world_size
        self.world = np.zeros(world_size, dtype=np.int32)
        
        # Organism properties
        self.organisms: List[Dict] = []
        self.max_organisms = 500
        self.energy_decay = 0.1
        self.reproduction_threshold = 80
        
        # Environment
        self.food_sources: List[Tuple[int, int]] = []
        
        # Simulation state
        self.time_step = 0
        self.population_history: List[int] = []
        
    def initialize_world(self, num_organisms: int = 20, num_food: int = 100):
        """Initialize the artificial life world"""
        try:
            # Clear world
            self.world.fill(0)
            self.organisms.clear()
            self.food_sources.clear()
            
            # Place food sources randomly
            for _ in range(num_food):
                x = random.randint(0, self.world_size[0] - 1)
                y = random.randint(0, self.world_size[1] - 1)
                self.food_sources.append((x, y))
                self.world[x, y] = 1  # Food marker
            
            # Create initial organisms
            for i in range(num_organisms):
                organism = self._create_random_organism(i)
                self.organisms.append(organism)
                
                # Place in world
                x, y = organism['position']
                self.world[x, y] = 2  # Organism marker
            
            self.logger.info(f"Initialized world with {num_organisms} organisms and {num_food} food sources")
            
        except Exception as e:
            self.logger.error(f"Error initializing world: {e}")
    
    def _create_random_organism(self, organism_id: int) -> Dict:
        """Create a random organism"""
        return {
            'id': organism_id,
            'position': (
                random.randint(0, self.world_size[0] - 1),
                random.randint(0, self.world_size[1] - 1)
            ),
            'energy': random.randint(40, 80),
            'age': 0,
            'genome': {
                'speed': random.uniform(0.5, 2.0),
                'efficiency': random.uniform(0.5, 1.5),
                'mutation_rate': random.uniform(0.01, 0.1)
            },
            'offspring_count': 0
        }
    
    async def run_simulation(self, steps: int = 500) -> Dict[str, Any]:
        """Run the artificial life simulation"""
        try:
            results = []
            
            for step in range(steps):
                # Update organisms
                organisms_to_remove = []
                new_organisms = []
                
                for organism in self.organisms:
                    # Age organism
                    organism['age'] += 1
                    organism['energy'] -= self.energy_decay
                    
                    # Check if organism dies
                    if organism['energy'] <= 0 or organism['age'] > 500:
                        organisms_to_remove.append(organism)
                        continue
                    
                    # Simple movement towards food
                    self._update_organism_behavior(organism)
                    
                    # Check for reproduction
                    if organism['energy'] > self.reproduction_threshold and len(self.organisms) < self.max_organisms:
                        offspring = self._reproduce_organism(organism)
                        if offspring:
                            new_organisms.append(offspring)
                
                # Remove dead organisms
                for organism in organisms_to_remove:
                    self.organisms.remove(organism)
                    x, y = organism['position']
                    if self.world[x, y] == 2:
                        self.world[x, y] = 0
                
                # Add new organisms
                self.organisms.extend(new_organisms)
                
                # Replenish food occasionally
                if step % 25 == 0:
                    self._replenish_food(5)
                
                # Record statistics
                step_result = {
                    'time_step': step,
                    'population': len(self.organisms),
                    'food_sources': len(self.food_sources),
                    'average_energy': np.mean([org['energy'] for org in self.organisms]) if self.organisms else 0,
                    'average_age': np.mean([org['age'] for org in self.organisms]) if self.organisms else 0
                }
                
                results.append(step_result)
                self.population_history.append(len(self.organisms))
                
                # Log progress periodically
                if step % 50 == 0:
                    self.logger.debug(f"Step {step}: population={len(self.organisms)}")
                
                # Stop if population dies out
                if len(self.organisms) == 0:
                    self.logger.info(f"Population extinct at step {step}")
                    break
                
                self.time_step = step
            
            return {
                'total_steps': len(results),
                'final_population': results[-1].get('population', 0) if results else 0,
                'max_population': max(r.get('population', 0) for r in results) if results else 0,
                'population_history': self.population_history,
                'simulation_results': results
            }
            
        except Exception as e:
            self.logger.error(f"Error running simulation: {e}")
            return {'error': str(e)}
    
    def _update_organism_behavior(self, organism: Dict):
        """Update organism behavior"""
        try:
            x, y = organism['position']
            
            # Find nearest food
            nearest_food = self._find_nearest_food(x, y)
            
            if nearest_food:
                fx, fy = nearest_food
                
                # Move towards food
                dx = 1 if fx > x else -1 if fx < x else 0
                dy = 1 if fy > y else -1 if fy < y else 0
                
                # Apply speed from genome
                if random.random() < organism['genome']['speed'] * 0.5:
                    new_x = max(0, min(self.world_size[0] - 1, x + dx))
                    new_y = max(0, min(self.world_size[1] - 1, y + dy))
                    
                    # Update position if cell is empty or has food
                    if self.world[new_x, new_y] != 2:  # No other organism
                        self.world[x, y] = 0  # Clear old position
                        organism['position'] = (new_x, new_y)
                        
                        # Check if reached food
                        if (new_x, new_y) in self.food_sources:
                            self._consume_food(organism, (new_x, new_y))
                        else:
                            self.world[new_x, new_y] = 2  # Mark new position
            
        except Exception as e:
            self.logger.debug(f"Error updating organism behavior: {e}")
    
    def _find_nearest_food(self, x: int, y: int) -> Optional[Tuple[int, int]]:
        """Find nearest food source"""
        if not self.food_sources:
            return None
        
        min_distance = float('inf')
        nearest = None
        
        for fx, fy in self.food_sources:
            distance = abs(fx - x) + abs(fy - y)  # Manhattan distance
            if distance < min_distance:
                min_distance = distance
                nearest = (fx, fy)
        
        return nearest
    
    def _consume_food(self, organism: Dict, food_position: Tuple[int, int]):
        """Organism consumes food"""
        if food_position in self.food_sources:
            self.food_sources.remove(food_position)
            
            # Gain energy based on efficiency
            efficiency = organism['genome']['efficiency']
            energy_gain = int(15 * efficiency)
            organism['energy'] += energy_gain
            
            # Mark organism position
            x, y = food_position
            self.world[x, y] = 2  # Organism is now at this position
    
    def _reproduce_organism(self, parent: Dict) -> Optional[Dict]:
        """Create offspring from parent organism"""
        try:
            # Cost of reproduction
            parent['energy'] -= 30
            parent['offspring_count'] += 1
            
            # Create offspring with mutated genome
            offspring_genome = {}
            mutation_rate = parent['genome']['mutation_rate']
            
            for trait, value in parent['genome'].items():
                if random.random() < mutation_rate:
                    # Mutate trait
                    if trait == 'mutation_rate':
                        offspring_genome[trait] = max(0.001, min(0.2, value + random.uniform(-0.02, 0.02)))
                    else:
                        offspring_genome[trait] = max(0.1, min(2.0, value + random.uniform(-0.2, 0.2)))
                else:
                    offspring_genome[trait] = value
            
            # Find empty position near parent
            px, py = parent['position']
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    if dx == 0 and dy == 0:
                        continue
                    
                    new_x = max(0, min(self.world_size[0] - 1, px + dx))
                    new_y = max(0, min(self.world_size[1] - 1, py + dy))
                    
                    if self.world[new_x, new_y] == 0:  # Empty cell
                        offspring = {
                            'id': len(self.organisms) + 1000,  # Unique ID
                            'position': (new_x, new_y),
                            'energy': 25,
                            'age': 0,
                            'genome': offspring_genome,
                            'offspring_count': 0
                        }
                        
                        self.world[new_x, new_y] = 2  # Mark position
                        return offspring
            
            return None  # No empty space for offspring
            
        except Exception as e:
            self.logger.debug(f"Error in reproduction: {e}")
            return None
    
    def _replenish_food(self, amount: int):
        """Add new food sources to the world"""
        for _ in range(amount):
            # Find empty position
            attempts = 0
            while attempts < 20:  # Limit attempts
                x = random.randint(0, self.world_size[0] - 1)
                y = random.randint(0, self.world_size[1] - 1)
                
                if self.world[x, y] == 0:  # Empty cell
                    self.food_sources.append((x, y))
                    self.world[x, y] = 1  # Food marker
                    break
                
                attempts += 1


# Factory functions for easy instantiation
def create_genetic_programming_system() -> GeneticProgramming:
    """Create and return a new genetic programming system"""
    return GeneticProgramming()


def create_evolutionary_strategies_system() -> EvolutionaryStrategies:
    """Create and return a new evolutionary strategies system"""
    return EvolutionaryStrategies()


def create_coevolutionary_system(num_populations: int = 2) -> CoevolutionaryAlgorithm:
    """Create and return a new coevolutionary algorithm system"""
    return CoevolutionaryAlgorithm(num_populations)


def create_artificial_life_simulation(world_size: Tuple[int, int] = (50, 50)) -> ArtificialLifeSimulation:
    """Create and return a new artificial life simulation"""
    return ArtificialLifeSimulation(world_size)