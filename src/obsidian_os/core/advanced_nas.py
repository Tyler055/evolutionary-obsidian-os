"""
Advanced Neural Architecture Search (NAS) implementation for ObsidianOS.

Implements sophisticated NAS algorithms including multi-objective optimization,
progressive search with early stopping, and automated hyperparameter tuning.
"""

import asyncio
import json
import time
import uuid
import numpy as np
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set
from concurrent.futures import ThreadPoolExecutor
import threading

from obsidian_os.core.evolution_pipeline import (
    SandboxedEnvironment, ModelCandidate, SafetyConstraint, EvolutionStage
)
from obsidian_os.utils.logging import get_component_logger


class OptimizationObjective(Enum):
    """Multi-objective optimization objectives."""
    ACCURACY = "accuracy"
    SPEED = "speed"
    RESOURCE_USAGE = "resource_usage"
    ENERGY_EFFICIENCY = "energy_efficiency"
    MODEL_SIZE = "model_size"


@dataclass
class MultiObjectiveScore:
    """Multi-objective optimization score."""
    accuracy: float
    speed: float
    resource_usage: float
    energy_efficiency: float
    model_size: float
    
    def weighted_score(self, weights: Dict[OptimizationObjective, float]) -> float:
        """Calculate weighted score across objectives."""
        return (
            weights.get(OptimizationObjective.ACCURACY, 0.4) * self.accuracy +
            weights.get(OptimizationObjective.SPEED, 0.2) * self.speed +
            weights.get(OptimizationObjective.RESOURCE_USAGE, 0.2) * (1.0 - self.resource_usage) +
            weights.get(OptimizationObjective.ENERGY_EFFICIENCY, 0.1) * self.energy_efficiency +
            weights.get(OptimizationObjective.MODEL_SIZE, 0.1) * (1.0 - self.model_size)
        )


@dataclass
class ProgressiveSearchState:
    """State for progressive neural architecture search."""
    current_stage: int
    max_stages: int
    early_stop_patience: int
    best_score: float
    patience_counter: int
    stage_architectures: List[Dict[str, Any]]
    pruned_search_space: Dict[str, List[Any]]


class AdvancedNeuralArchitectureSearch:
    """
    Advanced Neural Architecture Search with multi-objective optimization,
    progressive search, and automated hyperparameter tuning.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize advanced NAS system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("advanced_nas")
        
        # Enhanced search space with more sophisticated options
        self.search_space = {
            'architecture_type': ['feedforward', 'residual', 'densenet', 'mobilenet'],
            'layers': list(range(1, 8)),
            'hidden_units': [32, 64, 128, 256, 512, 1024],
            'activation': ['relu', 'gelu', 'swish', 'mish', 'leaky_relu'],
            'normalization': ['batch_norm', 'layer_norm', 'group_norm', 'none'],
            'dropout_rate': [0.0, 0.1, 0.2, 0.3, 0.4, 0.5],
            'optimizer': ['adam', 'adamw', 'sgd', 'rmsprop', 'adagrad'],
            'learning_rate': [0.0001, 0.001, 0.01, 0.1],
            'batch_size': [16, 32, 64, 128, 256],
            'weight_decay': [0.0, 0.0001, 0.001, 0.01],
            'scheduler': ['cosine', 'step', 'exponential', 'none']
        }
        
        # Multi-objective optimization parameters
        self.population_size = 20
        self.max_generations = 10
        self.mutation_rate = 0.15
        self.crossover_rate = 0.8
        
        # Progressive search parameters
        self.progressive_stages = 3
        self.early_stop_patience = 3
        self.stage_population_growth = 1.5
        
        # Hyperparameter tuning parameters
        self.hyperparameter_trials = 10
        self.bayesian_optimization_enabled = True
        
        # Search history and statistics
        self.search_history: List[Dict[str, Any]] = []
        self.pareto_front: List[ModelCandidate] = []
        self.hyperparameter_history: Dict[str, List[Dict[str, Any]]] = {}
    
    async def multi_objective_search(self,
                                   task_data: Dict[str, Any],
                                   objectives: Dict[OptimizationObjective, float],
                                   constraints: Dict[SafetyConstraint, float]) -> List[ModelCandidate]:
        """
        Perform multi-objective neural architecture search.
        
        Args:
            task_data: Training/validation data and task specification
            objectives: Weights for different optimization objectives
            constraints: Safety constraints for the search
            
        Returns:
            Pareto-optimal set of architecture candidates
        """
        self.logger.info("Starting multi-objective neural architecture search")
        
        # Initialize population with diverse architectures
        population = self._initialize_diverse_population()
        all_candidates = []
        
        for generation in range(self.max_generations):
            self.logger.info(f"Multi-objective NAS Generation {generation + 1}/{self.max_generations}")
            
            # Evaluate population with multi-objective scoring
            generation_candidates = []
            for i, architecture in enumerate(population):
                candidate = await self._evaluate_multi_objective_architecture(
                    architecture, task_data, objectives, constraints, generation, i
                )
                if candidate:
                    generation_candidates.append(candidate)
            
            all_candidates.extend(generation_candidates)
            
            # Update Pareto front
            self._update_pareto_front(generation_candidates)
            
            # Evolve population using NSGA-II inspired selection
            if generation < self.max_generations - 1:
                population = self._nsga_selection(generation_candidates, objectives)
        
        self.logger.info(f"Multi-objective NAS completed. Pareto front size: {len(self.pareto_front)}")
        return self.pareto_front
    
    async def progressive_architecture_search(self,
                                            task_data: Dict[str, Any],
                                            objectives: Dict[OptimizationObjective, float],
                                            constraints: Dict[SafetyConstraint, float]) -> List[ModelCandidate]:
        """
        Perform progressive neural architecture search with early stopping.
        
        Args:
            task_data: Training/validation data and task specification
            objectives: Weights for different optimization objectives
            constraints: Safety constraints for the search
            
        Returns:
            Best architecture candidates from progressive search
        """
        self.logger.info("Starting progressive neural architecture search")
        
        # Initialize progressive search state
        search_state = ProgressiveSearchState(
            current_stage=0,
            max_stages=self.progressive_stages,
            early_stop_patience=self.early_stop_patience,
            best_score=0.0,
            patience_counter=0,
            stage_architectures=[],
            pruned_search_space=self.search_space.copy()
        )
        
        best_candidates = []
        
        for stage in range(self.progressive_stages):
            self.logger.info(f"Progressive NAS Stage {stage + 1}/{self.progressive_stages}")
            search_state.current_stage = stage
            
            # Adjust population size for current stage
            stage_population_size = int(self.population_size * (self.stage_population_growth ** stage))
            
            # Generate stage population from pruned search space
            stage_population = self._generate_stage_population(
                search_state.pruned_search_space, stage_population_size
            )
            
            # Evaluate stage population
            stage_candidates = []
            for i, architecture in enumerate(stage_population):
                candidate = await self._evaluate_progressive_architecture(
                    architecture, task_data, objectives, constraints, stage, i
                )
                if candidate:
                    stage_candidates.append(candidate)
            
            # Select best candidates from stage
            stage_candidates.sort(
                key=lambda c: MultiObjectiveScore(
                    accuracy=c.performance_metrics.get('accuracy', 0.0),
                    speed=c.performance_metrics.get('inference_speed', 0.0),
                    resource_usage=c.resource_usage.get('peak_memory_mb', 0.0) / 1000.0,
                    energy_efficiency=c.performance_metrics.get('energy_efficiency', 0.0),
                    model_size=c.performance_metrics.get('model_size_mb', 0.0) / 100.0
                ).weighted_score(objectives),
                reverse=True
            )
            
            best_stage_score = stage_candidates[0].performance_metrics.get('accuracy', 0.0) if stage_candidates else 0.0
            
            # Early stopping check
            if best_stage_score > search_state.best_score:
                search_state.best_score = best_stage_score
                search_state.patience_counter = 0
                best_candidates.extend(stage_candidates[:5])  # Keep top 5 from each stage
            else:
                search_state.patience_counter += 1
                
            if search_state.patience_counter >= search_state.early_stop_patience:
                self.logger.info(f"Early stopping triggered at stage {stage + 1}")
                break
            
            # Prune search space based on stage results
            search_state.pruned_search_space = self._prune_search_space(
                search_state.pruned_search_space, stage_candidates
            )
        
        self.logger.info(f"Progressive NAS completed. Found {len(best_candidates)} candidates")
        return best_candidates[:10]  # Return top 10 overall
    
    async def automated_hyperparameter_tuning(self,
                                             architecture: Dict[str, Any],
                                             task_data: Dict[str, Any],
                                             constraints: Dict[SafetyConstraint, float]) -> Dict[str, Any]:
        """
        Perform automated hyperparameter tuning for a discovered architecture.
        
        Args:
            architecture: Base architecture to tune
            task_data: Training/validation data
            constraints: Safety constraints
            
        Returns:
            Optimized hyperparameters
        """
        self.logger.info(f"Starting automated hyperparameter tuning")
        
        # Define hyperparameter search space
        hyperparameter_space = {
            'learning_rate': [0.0001, 0.0005, 0.001, 0.005, 0.01, 0.05],
            'batch_size': [16, 32, 64, 128, 256],
            'weight_decay': [0.0, 0.0001, 0.0005, 0.001, 0.005, 0.01],
            'dropout_rate': [0.0, 0.1, 0.2, 0.3, 0.4, 0.5],
            'optimizer': ['adam', 'adamw', 'sgd', 'rmsprop'],
            'scheduler': ['cosine', 'step', 'exponential', 'none'],
            'warmup_epochs': [0, 5, 10, 20],
            'gradient_clip': [0.0, 0.5, 1.0, 2.0, 5.0]
        }
        
        best_hyperparameters = None
        best_performance = 0.0
        tuning_history = []
        
        if self.bayesian_optimization_enabled:
            # Use Bayesian optimization for efficient hyperparameter search
            hyperparameters = await self._bayesian_hyperparameter_optimization(
                architecture, hyperparameter_space, task_data, constraints
            )
        else:
            # Use random search as fallback
            hyperparameters = await self._random_hyperparameter_search(
                architecture, hyperparameter_space, task_data, constraints
            )
        
        # Store tuning history
        arch_key = self._architecture_key(architecture)
        if arch_key not in self.hyperparameter_history:
            self.hyperparameter_history[arch_key] = []
        
        self.hyperparameter_history[arch_key].append({
            'hyperparameters': hyperparameters,
            'timestamp': time.time()
        })
        
        self.logger.info("Automated hyperparameter tuning completed")
        return hyperparameters
    
    def _initialize_diverse_population(self) -> List[Dict[str, Any]]:
        """Initialize a diverse population of architectures."""
        import random
        
        population = []
        
        # Ensure diversity by sampling from different architecture types
        arch_types = self.search_space['architecture_type']
        
        for i in range(self.population_size):
            architecture = {}
            
            # Ensure even distribution of architecture types
            architecture['architecture_type'] = arch_types[i % len(arch_types)]
            
            # Sample other parameters
            for param, values in self.search_space.items():
                if param != 'architecture_type':
                    architecture[param] = random.choice(values)
            
            # Ensure architectural constraints are met
            architecture = self._enforce_architectural_constraints(architecture)
            population.append(architecture)
        
        return population
    
    def _enforce_architectural_constraints(self, architecture: Dict[str, Any]) -> Dict[str, Any]:
        """Enforce architectural constraints based on architecture type."""
        arch_type = architecture.get('architecture_type', 'feedforward')
        
        if arch_type == 'mobilenet':
            # MobileNet constraints: fewer layers, specific activations
            architecture['layers'] = min(architecture['layers'], 5)
            if architecture['activation'] not in ['relu', 'swish']:
                architecture['activation'] = 'relu'
        elif arch_type == 'residual':
            # ResNet constraints: minimum layers for residual connections
            architecture['layers'] = max(architecture['layers'], 3)
        elif arch_type == 'densenet':
            # DenseNet constraints: moderate layer count, batch norm preferred
            architecture['layers'] = min(architecture['layers'], 6)
            architecture['normalization'] = 'batch_norm'
        
        return architecture
    
    async def _evaluate_multi_objective_architecture(self,
                                                   architecture: Dict[str, Any],
                                                   task_data: Dict[str, Any],
                                                   objectives: Dict[OptimizationObjective, float],
                                                   constraints: Dict[SafetyConstraint, float],
                                                   generation: int,
                                                   individual: int) -> Optional[ModelCandidate]:
        """Evaluate architecture with multi-objective scoring."""
        model_id = f"mo_nas_gen{generation}_ind{individual}_{int(time.time())}"
        
        # Generate enhanced training code with multi-objective metrics
        training_code = self._generate_multi_objective_training_code(architecture, task_data)
        
        # Execute in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(training_code, timeout=180)
        
        if not success:
            self.logger.warning(f"Multi-objective evaluation failed for {model_id}: {output}")
            return None
        
        # Parse multi-objective results
        try:
            lines = output.strip().split('\n')
            metrics_line = [line for line in lines if line.startswith('MO_METRICS:')]
            if not metrics_line:
                return None
            
            metrics_str = metrics_line[0].replace('MO_METRICS:', '')
            performance_metrics = json.loads(metrics_str)
            
            # Calculate multi-objective safety score
            mo_score = MultiObjectiveScore(
                accuracy=performance_metrics.get('accuracy', 0.0),
                speed=performance_metrics.get('inference_speed', 0.0),
                resource_usage=resource_usage.get('peak_memory_mb', 0.0) / 1000.0,
                energy_efficiency=performance_metrics.get('energy_efficiency', 0.0),
                model_size=performance_metrics.get('model_size_mb', 0.0) / 100.0
            )
            
            safety_score = mo_score.weighted_score(objectives)
            
            candidate = ModelCandidate(
                model_id=model_id,
                architecture=architecture,
                performance_metrics=performance_metrics,
                resource_usage=resource_usage,
                safety_score=safety_score,
                created_at=time.time(),
                generation=generation
            )
            
            # Check safety constraints
            if candidate.meets_safety_constraints(constraints):
                return candidate
            else:
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to parse multi-objective evaluation results: {e}")
            return None
    
    def _generate_multi_objective_training_code(self, 
                                              architecture: Dict[str, Any], 
                                              task_data: Dict[str, Any]) -> str:
        """Generate training code with multi-objective metrics."""
        code = f"""
import numpy as np
import json
import time

# Multi-objective architecture evaluation
architecture = {architecture}
task_data = {task_data}

# Simulate training with enhanced metrics
np.random.seed(42)
start_time = time.time()

# Architecture characteristics
arch_type = architecture['architecture_type']
layers = architecture['layers']
hidden_units = architecture['hidden_units']
dropout_rate = architecture['dropout_rate']
batch_size = architecture['batch_size']

# Base performance calculation
base_accuracy = 0.75
complexity = layers * hidden_units

# Architecture type bonuses/penalties
type_multipliers = {{
    'feedforward': 1.0,
    'residual': 1.1,
    'densenet': 1.05,
    'mobilenet': 0.95
}}

accuracy_multiplier = type_multipliers.get(arch_type, 1.0)
complexity_penalty = complexity / 20000
dropout_bonus = dropout_rate * 0.08

accuracy = base_accuracy * accuracy_multiplier - complexity_penalty + dropout_bonus
accuracy = max(0.0, min(1.0, accuracy + np.random.normal(0, 0.03)))

# Speed metrics (inversely related to complexity)
base_inference_time = 10.0  # milliseconds
inference_time = base_inference_time * (complexity / 1000) / batch_size
inference_speed = 1.0 / max(0.1, inference_time / 100)  # Normalized speed score

# Energy efficiency (related to architecture type and size)
energy_base = 1.0
energy_penalty = complexity / 50000
energy_bonus = 0.2 if arch_type == 'mobilenet' else 0.0
energy_efficiency = max(0.0, energy_base - energy_penalty + energy_bonus)

# Model size estimation
param_count = complexity * 1.5  # Rough parameter count
model_size_mb = param_count * 4 / (1024 * 1024)  # 4 bytes per parameter

# Additional metrics
precision = accuracy * (0.92 + np.random.normal(0, 0.02))
recall = accuracy * (0.88 + np.random.normal(0, 0.02))
f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

training_time = time.time() - start_time

metrics = {{
    'accuracy': float(accuracy),
    'precision': float(precision),
    'recall': float(recall),
    'f1_score': float(f1_score),
    'inference_speed': float(inference_speed),
    'energy_efficiency': float(energy_efficiency),
    'model_size_mb': float(model_size_mb),
    'parameter_count': int(param_count),
    'training_time': float(training_time),
    'architecture_type': arch_type
}}

print(f"MO_METRICS:{{json.dumps(metrics)}}")
"""
        return code
    
    def _update_pareto_front(self, candidates: List[ModelCandidate]) -> None:
        """Update Pareto front with new candidates."""
        all_candidates = self.pareto_front + candidates
        
        # Calculate dominance relationships
        pareto_candidates = []
        
        for candidate in all_candidates:
            is_dominated = False
            
            for other in all_candidates:
                if other.model_id == candidate.model_id:
                    continue
                
                if self._dominates(other, candidate):
                    is_dominated = True
                    break
            
            if not is_dominated:
                pareto_candidates.append(candidate)
        
        # Remove duplicates and limit size
        seen_ids = set()
        unique_pareto = []
        for candidate in pareto_candidates:
            if candidate.model_id not in seen_ids:
                unique_pareto.append(candidate)
                seen_ids.add(candidate.model_id)
        
        # Keep only top candidates if Pareto front is too large
        if len(unique_pareto) > 20:
            unique_pareto.sort(key=lambda c: c.safety_score, reverse=True)
            unique_pareto = unique_pareto[:20]
        
        self.pareto_front = unique_pareto
    
    def _dominates(self, candidate1: ModelCandidate, candidate2: ModelCandidate) -> bool:
        """Check if candidate1 dominates candidate2 in multi-objective space."""
        metrics1 = candidate1.performance_metrics
        metrics2 = candidate2.performance_metrics
        
        # Extract objectives (higher is better for all)
        obj1 = [
            metrics1.get('accuracy', 0.0),
            metrics1.get('inference_speed', 0.0),
            1.0 - min(1.0, candidate1.resource_usage.get('peak_memory_mb', 0.0) / 1000.0),
            metrics1.get('energy_efficiency', 0.0),
            1.0 - min(1.0, metrics1.get('model_size_mb', 0.0) / 100.0)
        ]
        
        obj2 = [
            metrics2.get('accuracy', 0.0),
            metrics2.get('inference_speed', 0.0),
            1.0 - min(1.0, candidate2.resource_usage.get('peak_memory_mb', 0.0) / 1000.0),
            metrics2.get('energy_efficiency', 0.0),
            1.0 - min(1.0, metrics2.get('model_size_mb', 0.0) / 100.0)
        ]
        
        # Check dominance: all objectives >= and at least one >
        all_geq = all(o1 >= o2 for o1, o2 in zip(obj1, obj2))
        any_greater = any(o1 > o2 for o1, o2 in zip(obj1, obj2))
        
        return all_geq and any_greater
    
    def _nsga_selection(self, 
                      candidates: List[ModelCandidate], 
                      objectives: Dict[OptimizationObjective, float]) -> List[Dict[str, Any]]:
        """NSGA-II inspired selection for next generation."""
        if not candidates:
            return self._initialize_diverse_population()
        
        # Sort by weighted multi-objective score
        candidates.sort(
            key=lambda c: MultiObjectiveScore(
                accuracy=c.performance_metrics.get('accuracy', 0.0),
                speed=c.performance_metrics.get('inference_speed', 0.0),
                resource_usage=c.resource_usage.get('peak_memory_mb', 0.0) / 1000.0,
                energy_efficiency=c.performance_metrics.get('energy_efficiency', 0.0),
                model_size=c.performance_metrics.get('model_size_mb', 0.0) / 100.0
            ).weighted_score(objectives),
            reverse=True
        )
        
        # Select top performers for breeding
        elite_size = max(4, len(candidates) // 2)
        elite = candidates[:elite_size]
        
        new_population = []
        
        # Keep elite architectures
        for candidate in elite[:self.population_size // 4]:
            new_population.append(candidate.architecture.copy())
        
        # Generate offspring through crossover and mutation
        import random
        while len(new_population) < self.population_size:
            if random.random() < self.crossover_rate and len(elite) >= 2:
                parent1 = random.choice(elite)
                parent2 = random.choice(elite)
                child = self._advanced_crossover(parent1.architecture, parent2.architecture)
            else:
                parent = random.choice(elite)
                child = parent.architecture.copy()
            
            child = self._advanced_mutation(child)
            child = self._enforce_architectural_constraints(child)
            new_population.append(child)
        
        return new_population
    
    def _advanced_crossover(self, parent1: Dict[str, Any], parent2: Dict[str, Any]) -> Dict[str, Any]:
        """Advanced crossover with architecture-aware blending."""
        import random
        
        child = {}
        
        # Architecture type from better parent (based on complexity)
        p1_complexity = parent1.get('layers', 1) * parent1.get('hidden_units', 32)
        p2_complexity = parent2.get('layers', 1) * parent2.get('hidden_units', 32)
        
        if p1_complexity < p2_complexity:  # Prefer simpler architectures
            child['architecture_type'] = parent1['architecture_type']
        else:
            child['architecture_type'] = parent2['architecture_type']
        
        # Blend numerical parameters
        numerical_params = ['layers', 'hidden_units', 'dropout_rate', 'learning_rate', 'batch_size', 'weight_decay']
        for param in numerical_params:
            if param in parent1 and param in parent2:
                # Weighted average with some randomness
                alpha = random.uniform(0.3, 0.7)
                if isinstance(parent1[param], int):
                    child[param] = int(alpha * parent1[param] + (1 - alpha) * parent2[param])
                else:
                    child[param] = alpha * parent1[param] + (1 - alpha) * parent2[param]
        
        # Categorical parameters from random parent
        categorical_params = ['activation', 'normalization', 'optimizer', 'scheduler']
        for param in categorical_params:
            if param in parent1 and param in parent2:
                child[param] = random.choice([parent1[param], parent2[param]])
        
        return child
    
    def _advanced_mutation(self, architecture: Dict[str, Any]) -> Dict[str, Any]:
        """Advanced mutation with parameter-specific strategies."""
        import random
        
        mutated = architecture.copy()
        
        for param, values in self.search_space.items():
            if random.random() < self.mutation_rate:
                if param in ['layers', 'hidden_units', 'batch_size']:
                    # Gaussian mutation for structural parameters
                    current_idx = values.index(mutated[param]) if mutated[param] in values else 0
                    mutation_strength = max(1, len(values) // 10)
                    new_idx = current_idx + random.randint(-mutation_strength, mutation_strength)
                    new_idx = max(0, min(len(values) - 1, new_idx))
                    mutated[param] = values[new_idx]
                elif param in ['learning_rate', 'weight_decay', 'dropout_rate']:
                    # Log-scale mutation for rate parameters
                    current_idx = values.index(mutated[param]) if mutated[param] in values else 0
                    new_idx = current_idx + random.randint(-1, 1)
                    new_idx = max(0, min(len(values) - 1, new_idx))
                    mutated[param] = values[new_idx]
                else:
                    # Random mutation for categorical parameters
                    mutated[param] = random.choice(values)
        
        return mutated
    
    async def _evaluate_progressive_architecture(self,
                                               architecture: Dict[str, Any],
                                               task_data: Dict[str, Any],
                                               objectives: Dict[OptimizationObjective, float],
                                               constraints: Dict[SafetyConstraint, float],
                                               stage: int,
                                               individual: int) -> Optional[ModelCandidate]:
        """Evaluate architecture in progressive search context."""
        model_id = f"prog_nas_s{stage}_ind{individual}_{int(time.time())}"
        
        # Generate progressive training code with stage-specific evaluation
        training_code = self._generate_progressive_training_code(architecture, task_data, stage)
        
        # Adjust timeout based on stage (later stages get more time)
        timeout = 120 + (stage * 60)
        
        # Execute in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(training_code, timeout=timeout)
        
        if not success:
            return None
        
        # Parse results
        try:
            lines = output.strip().split('\n')
            metrics_line = [line for line in lines if line.startswith('PROG_METRICS:')]
            if not metrics_line:
                return None
            
            metrics_str = metrics_line[0].replace('PROG_METRICS:', '')
            performance_metrics = json.loads(metrics_str)
            
            # Calculate progressive safety score
            safety_score = self._calculate_progressive_safety_score(
                architecture, performance_metrics, resource_usage, stage
            )
            
            candidate = ModelCandidate(
                model_id=model_id,
                architecture=architecture,
                performance_metrics=performance_metrics,
                resource_usage=resource_usage,
                safety_score=safety_score,
                created_at=time.time(),
                generation=stage
            )
            
            if candidate.meets_safety_constraints(constraints):
                return candidate
            else:
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to parse progressive evaluation results: {e}")
            return None
    
    def _generate_progressive_training_code(self, 
                                          architecture: Dict[str, Any], 
                                          task_data: Dict[str, Any],
                                          stage: int) -> str:
        """Generate training code for progressive search."""
        code = f"""
import numpy as np
import json
import time

# Progressive architecture evaluation
architecture = {architecture}
task_data = {task_data}
stage = {stage}

# Simulate progressive training
np.random.seed(42 + stage)
start_time = time.time()

# Stage-specific evaluation depth
evaluation_depth = (stage + 1) * 0.3  # More thorough evaluation in later stages

# Architecture characteristics
layers = architecture['layers']
hidden_units = architecture['hidden_units']
arch_type = architecture['architecture_type']

# Progressive performance calculation
base_accuracy = 0.72 + (stage * 0.02)  # Higher baseline in later stages
complexity = layers * hidden_units

# Stage-specific bonuses
stage_bonus = stage * 0.01  # Small bonus for surviving to later stages
evaluation_noise = 0.05 / (stage + 1)  # Less noise in later stages

accuracy = base_accuracy - (complexity / 25000) + stage_bonus
accuracy = max(0.0, min(1.0, accuracy + np.random.normal(0, evaluation_noise)))

# Progressive metrics become more accurate
precision = accuracy * (0.9 + stage * 0.02 + np.random.normal(0, evaluation_noise))
recall = accuracy * (0.85 + stage * 0.02 + np.random.normal(0, evaluation_noise))
f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

# Stability increases with stage
stability_score = min(1.0, 0.7 + stage * 0.1)

training_time = time.time() - start_time

metrics = {{
    'accuracy': float(accuracy),
    'precision': float(precision),
    'recall': float(recall),
    'f1_score': float(f1_score),
    'stability_score': float(stability_score),
    'stage': int(stage),
    'evaluation_depth': float(evaluation_depth),
    'training_time': float(training_time)
}}

print(f"PROG_METRICS:{{json.dumps(metrics)}}")
"""
        return code
    
    def _generate_stage_population(self, 
                                 pruned_search_space: Dict[str, List[Any]], 
                                 population_size: int) -> List[Dict[str, Any]]:
        """Generate population for a specific progressive stage."""
        import random
        
        population = []
        
        for _ in range(population_size):
            architecture = {}
            for param, values in pruned_search_space.items():
                architecture[param] = random.choice(values)
            
            architecture = self._enforce_architectural_constraints(architecture)
            population.append(architecture)
        
        return population
    
    def _prune_search_space(self, 
                          search_space: Dict[str, List[Any]], 
                          candidates: List[ModelCandidate]) -> Dict[str, List[Any]]:
        """Prune search space based on stage results."""
        if not candidates:
            return search_space
        
        # Sort candidates by performance
        candidates.sort(key=lambda c: c.performance_metrics.get('accuracy', 0.0), reverse=True)
        
        # Keep top 50% of candidates for analysis
        top_candidates = candidates[:len(candidates) // 2]
        
        pruned_space = {}
        
        for param, values in search_space.items():
            # Count frequency of each value in top candidates
            value_counts = {}
            for candidate in top_candidates:
                value = candidate.architecture.get(param)
                if value in values:
                    value_counts[value] = value_counts.get(value, 0) + 1
            
            # Keep values that appear in top candidates or are adjacent to them
            if value_counts:
                # Keep top 70% of values by frequency
                sorted_values = sorted(value_counts.items(), key=lambda x: x[1], reverse=True)
                keep_count = max(2, int(len(sorted_values) * 0.7))
                kept_values = [v for v, _ in sorted_values[:keep_count]]
                
                # Add adjacent values for numerical parameters
                if param in ['layers', 'hidden_units', 'batch_size']:
                    for value in kept_values.copy():
                        idx = values.index(value)
                        if idx > 0 and values[idx - 1] not in kept_values:
                            kept_values.append(values[idx - 1])
                        if idx < len(values) - 1 and values[idx + 1] not in kept_values:
                            kept_values.append(values[idx + 1])
                
                pruned_space[param] = [v for v in values if v in kept_values]
            else:
                # Keep original space if no good candidates
                pruned_space[param] = values
        
        return pruned_space
    
    def _calculate_progressive_safety_score(self,
                                          architecture: Dict[str, Any],
                                          performance_metrics: Dict[str, float],
                                          resource_usage: Dict[str, float],
                                          stage: int) -> float:
        """Calculate safety score for progressive search."""
        base_score = performance_metrics.get('accuracy', 0.0)
        
        # Stage progression bonus
        stage_bonus = stage * 0.05
        
        # Stability bonus
        stability_bonus = performance_metrics.get('stability_score', 0.7) * 0.2
        
        # Resource efficiency
        memory_usage = resource_usage.get('peak_memory_mb', 0)
        memory_penalty = min(0.3, memory_usage / 1000)
        
        safety_score = base_score + stage_bonus + stability_bonus - memory_penalty
        return max(0.0, min(1.0, safety_score))
    
    async def _bayesian_hyperparameter_optimization(self,
                                                   architecture: Dict[str, Any],
                                                   hyperparameter_space: Dict[str, List[Any]],
                                                   task_data: Dict[str, Any],
                                                   constraints: Dict[SafetyConstraint, float]) -> Dict[str, Any]:
        """Perform Bayesian optimization for hyperparameter tuning."""
        # Simplified Bayesian optimization using random sampling with history
        best_hyperparameters = None
        best_performance = 0.0
        
        # Use history to inform initial sampling
        arch_key = self._architecture_key(architecture)
        historical_configs = self.hyperparameter_history.get(arch_key, [])
        
        for trial in range(self.hyperparameter_trials):
            if trial < len(historical_configs) and trial < 3:
                # Start with historical configurations
                hyperparameters = historical_configs[trial]['hyperparameters'].copy()
            else:
                # Sample new configuration
                hyperparameters = self._sample_hyperparameters(hyperparameter_space)
            
            # Evaluate hyperparameters
            performance = await self._evaluate_hyperparameters(
                architecture, hyperparameters, task_data, constraints
            )
            
            if performance and performance > best_performance:
                best_performance = performance
                best_hyperparameters = hyperparameters.copy()
        
        return best_hyperparameters or self._sample_hyperparameters(hyperparameter_space)
    
    async def _random_hyperparameter_search(self,
                                          architecture: Dict[str, Any],
                                          hyperparameter_space: Dict[str, List[Any]],
                                          task_data: Dict[str, Any],
                                          constraints: Dict[SafetyConstraint, float]) -> Dict[str, Any]:
        """Perform random search for hyperparameter tuning."""
        best_hyperparameters = None
        best_performance = 0.0
        
        for trial in range(self.hyperparameter_trials):
            hyperparameters = self._sample_hyperparameters(hyperparameter_space)
            
            performance = await self._evaluate_hyperparameters(
                architecture, hyperparameters, task_data, constraints
            )
            
            if performance and performance > best_performance:
                best_performance = performance
                best_hyperparameters = hyperparameters.copy()
        
        return best_hyperparameters or self._sample_hyperparameters(hyperparameter_space)
    
    def _sample_hyperparameters(self, hyperparameter_space: Dict[str, List[Any]]) -> Dict[str, Any]:
        """Sample random hyperparameters from search space."""
        import random
        
        hyperparameters = {}
        for param, values in hyperparameter_space.items():
            hyperparameters[param] = random.choice(values)
        
        return hyperparameters
    
    async def _evaluate_hyperparameters(self,
                                      architecture: Dict[str, Any],
                                      hyperparameters: Dict[str, Any],
                                      task_data: Dict[str, Any],
                                      constraints: Dict[SafetyConstraint, float]) -> Optional[float]:
        """Evaluate hyperparameter configuration."""
        # Generate hyperparameter evaluation code
        eval_code = f"""
import numpy as np
import json
import time

architecture = {architecture}
hyperparameters = {hyperparameters}
task_data = {task_data}

# Simulate training with specific hyperparameters
np.random.seed(42)
start_time = time.time()

# Base performance from architecture
base_accuracy = 0.75
complexity = architecture['layers'] * architecture['hidden_units']

# Hyperparameter effects
lr_effect = 1.0
if hyperparameters['learning_rate'] < 0.001:
    lr_effect = 0.95  # Too low
elif hyperparameters['learning_rate'] > 0.01:
    lr_effect = 0.9   # Too high
else:
    lr_effect = 1.05  # Good range

batch_effect = 1.0
if hyperparameters['batch_size'] < 32:
    batch_effect = 0.98  # Small batch
elif hyperparameters['batch_size'] > 128:
    batch_effect = 0.96  # Large batch
else:
    batch_effect = 1.02  # Good range

optimizer_effects = {{
    'adam': 1.0,
    'adamw': 1.02,
    'sgd': 0.95,
    'rmsprop': 0.98
}}
opt_effect = optimizer_effects.get(hyperparameters['optimizer'], 1.0)

# Calculate final performance
performance = base_accuracy * lr_effect * batch_effect * opt_effect
performance = max(0.0, min(1.0, performance + np.random.normal(0, 0.02)))

print(f"HP_PERFORMANCE:{{performance}}")
"""
        
        # Execute evaluation
        success, output, _ = await self.sandbox.execute_code(eval_code, timeout=60)
        
        if not success:
            return None
        
        # Parse performance
        try:
            lines = output.strip().split('\n')
            perf_line = [line for line in lines if line.startswith('HP_PERFORMANCE:')]
            if perf_line:
                return float(perf_line[0].replace('HP_PERFORMANCE:', ''))
        except:
            pass
        
        return None
    
    def _architecture_key(self, architecture: Dict[str, Any]) -> str:
        """Generate a key for architecture for history lookup."""
        key_parts = [
            architecture.get('architecture_type', 'unknown'),
            str(architecture.get('layers', 0)),
            str(architecture.get('hidden_units', 0))
        ]
        return '_'.join(key_parts)
    
    def get_search_statistics(self) -> Dict[str, Any]:
        """Get comprehensive search statistics."""
        return {
            'total_searches': len(self.search_history),
            'pareto_front_size': len(self.pareto_front),
            'hyperparameter_configs': sum(len(configs) for configs in self.hyperparameter_history.values()),
            'best_accuracy': max((c.performance_metrics.get('accuracy', 0.0) for c in self.pareto_front), default=0.0),
            'avg_model_size': sum(c.performance_metrics.get('model_size_mb', 0.0) for c in self.pareto_front) / len(self.pareto_front) if self.pareto_front else 0.0,
            'architecture_types_explored': len(set(c.architecture.get('architecture_type') for c in self.pareto_front))
        }