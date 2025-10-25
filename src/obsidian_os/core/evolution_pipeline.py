"""
Self-improvement and evolution pipeline for ObsidianOS.

Implements sandboxed evolution environment with Neural Architecture Search (NAS),
knowledge distillation, meta-learning, and continual learning within safety constraints.
"""

import asyncio
import hashlib
import json
import os
import pickle
import tempfile
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set
import threading
from concurrent.futures import ThreadPoolExecutor
import subprocess
import shutil

from obsidian_os.core.config import get_config
from obsidian_os.security.cryptography import CryptographicKeyManager, KeyType
from obsidian_os.utils.logging import get_component_logger


class EvolutionStage(Enum):
    """Stages of the evolution pipeline."""
    IDLE = "idle"
    ARCHITECTURE_SEARCH = "architecture_search"
    KNOWLEDGE_DISTILLATION = "knowledge_distillation"
    META_LEARNING = "meta_learning"
    CONTINUAL_LEARNING = "continual_learning"
    VALIDATION = "validation"
    DEPLOYMENT = "deployment"


class SafetyConstraint(Enum):
    """Safety constraints for evolution."""
    PERFORMANCE_THRESHOLD = "performance_threshold"
    RESOURCE_LIMIT = "resource_limit"
    SECURITY_VALIDATION = "security_validation"
    ROLLBACK_CAPABILITY = "rollback_capability"


@dataclass
class ModelCandidate:
    """Represents a candidate model from evolution."""
    model_id: str
    architecture: Dict[str, Any]
    performance_metrics: Dict[str, float]
    resource_usage: Dict[str, float]
    safety_score: float
    created_at: float
    parent_model_id: Optional[str] = None
    generation: int = 0
    
    def meets_safety_constraints(self, constraints: Dict[SafetyConstraint, float]) -> bool:
        """Check if model meets safety constraints."""
        # Performance threshold check
        if SafetyConstraint.PERFORMANCE_THRESHOLD in constraints:
            min_performance = constraints[SafetyConstraint.PERFORMANCE_THRESHOLD]
            if self.performance_metrics.get('accuracy', 0.0) < min_performance:
                return False
        
        # Resource limit check
        if SafetyConstraint.RESOURCE_LIMIT in constraints:
            max_resources = constraints[SafetyConstraint.RESOURCE_LIMIT]
            if self.resource_usage.get('memory_mb', 0.0) > max_resources:
                return False
        
        # Security validation check
        if SafetyConstraint.SECURITY_VALIDATION in constraints:
            min_security = constraints[SafetyConstraint.SECURITY_VALIDATION]
            if self.safety_score < min_security:
                return False
        
        return True


@dataclass
class EvolutionExperiment:
    """Represents an evolution experiment."""
    experiment_id: str
    stage: EvolutionStage
    start_time: float
    end_time: Optional[float] = None
    status: str = "running"
    candidates: List[ModelCandidate] = field(default_factory=list)
    best_candidate: Optional[ModelCandidate] = None
    safety_constraints: Dict[SafetyConstraint, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class SandboxedEnvironment:
    """
    Isolated sandbox environment for safe model evolution.
    
    Provides process isolation, resource limits, and security boundaries
    for running evolution experiments without affecting the main system.
    """
    
    def __init__(self, sandbox_id: str, resource_limits: Dict[str, Any]):
        """
        Initialize sandboxed environment.
        
        Args:
            sandbox_id: Unique identifier for this sandbox
            resource_limits: Resource constraints (memory, CPU, time)
        """
        self.sandbox_id = sandbox_id
        self.resource_limits = resource_limits
        self.logger = get_component_logger(f"sandbox_{sandbox_id[:8]}")
        
        # Sandbox directory
        self.sandbox_dir = os.path.join(tempfile.gettempdir(), f"obsidian_sandbox_{sandbox_id}")
        self.is_active = False
        
        # Process management
        self.processes: List[subprocess.Popen] = []
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix=f"sandbox_{sandbox_id}")
        
        # Security boundaries
        self.allowed_imports = {
            'numpy', 'torch', 'tensorflow', 'sklearn', 'pandas', 'matplotlib',
            'json', 'pickle', 'os', 'sys', 'time', 'math', 'random'
        }
        self.blocked_operations = {
            'network_access', 'file_system_write', 'subprocess_spawn'
        }
    
    async def initialize(self) -> bool:
        """
        Initialize the sandbox environment.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            # Create sandbox directory
            os.makedirs(self.sandbox_dir, exist_ok=True)
            
            # Set up security boundaries
            self._setup_security_boundaries()
            
            # Initialize resource monitoring
            self._setup_resource_monitoring()
            
            self.is_active = True
            self.logger.info(f"Sandbox {self.sandbox_id[:8]} initialized at {self.sandbox_dir}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize sandbox: {e}")
            return False
    
    def _setup_security_boundaries(self) -> None:
        """Set up security boundaries for the sandbox."""
        # Create restricted Python environment
        restricted_env = os.environ.copy()
        restricted_env['PYTHONPATH'] = self.sandbox_dir
        restricted_env['TMPDIR'] = self.sandbox_dir
        
        # Write security policy file
        policy_content = f"""
import sys
import os

# Restrict imports
original_import = __builtins__['__import__']

def restricted_import(name, *args, **kwargs):
    allowed_modules = {self.allowed_imports}
    if name.split('.')[0] not in allowed_modules:
        raise ImportError(f"Module '{{name}}' is not allowed in sandbox")
    return original_import(name, *args, **kwargs)

__builtins__['__import__'] = restricted_import

# Restrict file operations
original_open = open

def restricted_open(filename, mode='r', *args, **kwargs):
    sandbox_dir = "{self.sandbox_dir}"
    abs_path = os.path.abspath(filename)
    if not abs_path.startswith(sandbox_dir):
        raise PermissionError(f"File access outside sandbox not allowed: {{filename}}")
    return original_open(filename, mode, *args, **kwargs)

__builtins__['open'] = restricted_open
"""
        
        policy_file = os.path.join(self.sandbox_dir, "security_policy.py")
        with open(policy_file, 'w') as f:
            f.write(policy_content)
    
    def _setup_resource_monitoring(self) -> None:
        """Set up resource monitoring for the sandbox."""
        # Create resource monitor script
        monitor_script = f"""
import psutil
import time
import json
import os

def monitor_resources(pid, output_file):
    try:
        process = psutil.Process(pid)
        max_memory = {self.resource_limits.get('memory_mb', 1024)}
        max_cpu_time = {self.resource_limits.get('cpu_seconds', 300)}
        
        start_time = time.time()
        
        while process.is_running():
            # Check memory usage
            memory_mb = process.memory_info().rss / 1024 / 1024
            if memory_mb > max_memory:
                process.terminate()
                break
            
            # Check CPU time
            cpu_time = time.time() - start_time
            if cpu_time > max_cpu_time:
                process.terminate()
                break
            
            # Log resource usage
            stats = {{
                'timestamp': time.time(),
                'memory_mb': memory_mb,
                'cpu_percent': process.cpu_percent(),
                'cpu_time': cpu_time
            }}
            
            with open(output_file, 'a') as f:
                f.write(json.dumps(stats) + '\\n')
            
            time.sleep(1)
            
    except psutil.NoSuchProcess:
        pass
"""
        
        monitor_file = os.path.join(self.sandbox_dir, "resource_monitor.py")
        with open(monitor_file, 'w') as f:
            f.write(monitor_script)
    
    async def execute_code(self, code: str, timeout: int = 300) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Execute code in the sandboxed environment.
        
        Args:
            code: Python code to execute
            timeout: Execution timeout in seconds
            
        Returns:
            Tuple of (success, output, resource_usage)
        """
        if not self.is_active:
            return False, "Sandbox not initialized", {}
        
        try:
            # Create execution script
            script_file = os.path.join(self.sandbox_dir, f"exec_{int(time.time())}.py")
            with open(script_file, 'w') as f:
                f.write("exec(open('security_policy.py').read())\n")
                f.write(code)
            
            # Create output files
            output_file = script_file.replace('.py', '_output.txt')
            resource_file = script_file.replace('.py', '_resources.jsonl')
            
            # Execute in subprocess
            process = subprocess.Popen(
                ['python', script_file],
                cwd=self.sandbox_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )
            
            self.processes.append(process)
            
            # Start resource monitoring
            monitor_process = subprocess.Popen(
                ['python', 'resource_monitor.py', str(process.pid), resource_file],
                cwd=self.sandbox_dir
            )
            
            # Wait for completion with timeout
            try:
                output, _ = process.communicate(timeout=timeout)
                success = process.returncode == 0
            except subprocess.TimeoutExpired:
                process.kill()
                monitor_process.kill()
                output = "Execution timed out"
                success = False
            
            # Read resource usage
            resource_usage = {}
            if os.path.exists(resource_file):
                with open(resource_file, 'r') as f:
                    lines = f.readlines()
                    if lines:
                        last_stats = json.loads(lines[-1])
                        resource_usage = {
                            'peak_memory_mb': max(json.loads(line)['memory_mb'] for line in lines),
                            'total_cpu_time': last_stats['cpu_time'],
                            'avg_cpu_percent': sum(json.loads(line)['cpu_percent'] for line in lines) / len(lines)
                        }
            
            # Cleanup
            self.processes.remove(process)
            
            return success, output, resource_usage
            
        except Exception as e:
            self.logger.error(f"Code execution failed: {e}")
            return False, str(e), {}
    
    async def cleanup(self) -> None:
        """Clean up the sandbox environment."""
        try:
            # Terminate any running processes
            for process in self.processes:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
            
            # Shutdown executor
            self.executor.shutdown(wait=True)
            
            # Remove sandbox directory
            if os.path.exists(self.sandbox_dir):
                shutil.rmtree(self.sandbox_dir)
            
            self.is_active = False
            self.logger.info(f"Sandbox {self.sandbox_id[:8]} cleaned up")
            
        except Exception as e:
            self.logger.error(f"Sandbox cleanup failed: {e}")


class NeuralArchitectureSearch:
    """
    Neural Architecture Search (NAS) implementation for discovering efficient model architectures.
    
    Searches for optimal neural network architectures within resource and performance constraints.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize NAS system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("neural_architecture_search")
        
        # Search space definition
        self.search_space = {
            'layers': [1, 2, 3, 4, 5],
            'hidden_units': [32, 64, 128, 256, 512],
            'activation': ['relu', 'tanh', 'sigmoid', 'gelu'],
            'dropout_rate': [0.0, 0.1, 0.2, 0.3, 0.5],
            'optimizer': ['adam', 'sgd', 'rmsprop'],
            'learning_rate': [0.001, 0.01, 0.1]
        }
        
        # Search parameters
        self.population_size = 10
        self.generations = 5
        self.mutation_rate = 0.1
        
        # Performance tracking
        self.search_history: List[Dict[str, Any]] = []
    
    async def search_architecture(self, 
                                task_data: Dict[str, Any],
                                constraints: Dict[SafetyConstraint, float]) -> List[ModelCandidate]:
        """
        Search for optimal architectures for a given task.
        
        Args:
            task_data: Training/validation data and task specification
            constraints: Safety constraints for the search
            
        Returns:
            List of candidate architectures sorted by performance
        """
        self.logger.info("Starting neural architecture search")
        
        # Initialize population
        population = self._initialize_population()
        candidates = []
        
        for generation in range(self.generations):
            self.logger.info(f"NAS Generation {generation + 1}/{self.generations}")
            
            # Evaluate population
            generation_candidates = []
            for i, architecture in enumerate(population):
                candidate = await self._evaluate_architecture(
                    architecture, task_data, constraints, generation, i
                )
                if candidate:
                    generation_candidates.append(candidate)
            
            candidates.extend(generation_candidates)
            
            # Select best architectures for next generation
            if generation < self.generations - 1:
                population = self._evolve_population(generation_candidates)
        
        # Sort candidates by performance
        candidates.sort(key=lambda c: c.performance_metrics.get('accuracy', 0.0), reverse=True)
        
        self.logger.info(f"NAS completed. Found {len(candidates)} valid candidates")
        return candidates[:5]  # Return top 5 candidates
    
    def _initialize_population(self) -> List[Dict[str, Any]]:
        """Initialize random population of architectures."""
        import random
        
        population = []
        for _ in range(self.population_size):
            architecture = {}
            for param, values in self.search_space.items():
                architecture[param] = random.choice(values)
            population.append(architecture)
        
        return population
    
    async def _evaluate_architecture(self, 
                                   architecture: Dict[str, Any],
                                   task_data: Dict[str, Any],
                                   constraints: Dict[SafetyConstraint, float],
                                   generation: int,
                                   individual: int) -> Optional[ModelCandidate]:
        """Evaluate a single architecture."""
        model_id = f"nas_gen{generation}_ind{individual}_{int(time.time())}"
        
        # Generate training code
        training_code = self._generate_training_code(architecture, task_data)
        
        # Execute in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(training_code, timeout=120)
        
        if not success:
            self.logger.warning(f"Architecture evaluation failed for {model_id}: {output}")
            return None
        
        # Parse results from output
        try:
            # Extract performance metrics from output
            lines = output.strip().split('\n')
            metrics_line = [line for line in lines if line.startswith('METRICS:')]
            if not metrics_line:
                return None
            
            metrics_str = metrics_line[0].replace('METRICS:', '')
            performance_metrics = json.loads(metrics_str)
            
            # Calculate safety score
            safety_score = self._calculate_safety_score(architecture, performance_metrics, resource_usage)
            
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
                self.logger.debug(f"Valid candidate: {model_id}, accuracy: {performance_metrics.get('accuracy', 0.0):.3f}")
                return candidate
            else:
                self.logger.debug(f"Candidate {model_id} failed safety constraints")
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to parse evaluation results for {model_id}: {e}")
            return None
    
    def _generate_training_code(self, architecture: Dict[str, Any], task_data: Dict[str, Any]) -> str:
        """Generate Python code for training the architecture."""
        code = f"""
import numpy as np
import json
import time

# Simulate model training with given architecture
architecture = {architecture}
task_data = {task_data}

# Simulate training process
np.random.seed(42)
start_time = time.time()

# Mock training based on architecture complexity
layers = architecture['layers']
hidden_units = architecture['hidden_units']
dropout_rate = architecture['dropout_rate']

# Simulate performance based on architecture
base_accuracy = 0.7
complexity_penalty = (layers * hidden_units) / 10000
dropout_bonus = dropout_rate * 0.1
noise = np.random.normal(0, 0.05)

accuracy = base_accuracy - complexity_penalty + dropout_bonus + noise
accuracy = max(0.0, min(1.0, accuracy))

# Simulate other metrics
precision = accuracy * (0.9 + np.random.normal(0, 0.05))
recall = accuracy * (0.85 + np.random.normal(0, 0.05))
f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

training_time = time.time() - start_time

metrics = {{
    'accuracy': float(accuracy),
    'precision': float(precision),
    'recall': float(recall),
    'f1_score': float(f1_score),
    'training_time': float(training_time),
    'model_size_mb': float(layers * hidden_units * 0.001)
}}

print(f"METRICS:{{json.dumps(metrics)}}")
"""
        return code
    
    def _calculate_safety_score(self, 
                              architecture: Dict[str, Any],
                              performance_metrics: Dict[str, float],
                              resource_usage: Dict[str, float]) -> float:
        """Calculate safety score for an architecture."""
        # Base score from performance
        accuracy = performance_metrics.get('accuracy', 0.0)
        base_score = accuracy
        
        # Penalty for high resource usage
        memory_penalty = min(0.2, resource_usage.get('peak_memory_mb', 0) / 1000)
        cpu_penalty = min(0.2, resource_usage.get('total_cpu_time', 0) / 100)
        
        # Bonus for stable architectures (fewer layers, moderate complexity)
        layers = architecture.get('layers', 1)
        stability_bonus = max(0, 0.1 - (layers - 3) * 0.02)
        
        safety_score = base_score - memory_penalty - cpu_penalty + stability_bonus
        return max(0.0, min(1.0, safety_score))
    
    def _evolve_population(self, candidates: List[ModelCandidate]) -> List[Dict[str, Any]]:
        """Evolve population for next generation using genetic algorithm."""
        import random
        
        if not candidates:
            return self._initialize_population()
        
        # Sort by performance
        candidates.sort(key=lambda c: c.performance_metrics.get('accuracy', 0.0), reverse=True)
        
        # Select top performers for breeding
        elite_size = max(2, len(candidates) // 3)
        elite = candidates[:elite_size]
        
        new_population = []
        
        # Keep elite
        for candidate in elite:
            new_population.append(candidate.architecture.copy())
        
        # Generate offspring through crossover and mutation
        while len(new_population) < self.population_size:
            parent1 = random.choice(elite)
            parent2 = random.choice(elite)
            
            child = self._crossover(parent1.architecture, parent2.architecture)
            child = self._mutate(child)
            
            new_population.append(child)
        
        return new_population
    
    def _crossover(self, parent1: Dict[str, Any], parent2: Dict[str, Any]) -> Dict[str, Any]:
        """Create offspring through crossover."""
        import random
        
        child = {}
        for param in self.search_space.keys():
            child[param] = random.choice([parent1[param], parent2[param]])
        
        return child
    
    def _mutate(self, architecture: Dict[str, Any]) -> Dict[str, Any]:
        """Apply mutation to architecture."""
        import random
        
        mutated = architecture.copy()
        
        for param, values in self.search_space.items():
            if random.random() < self.mutation_rate:
                mutated[param] = random.choice(values)
        
        return mutated


class KnowledgeDistillationPipeline:
    """
    Knowledge distillation pipeline for updating student models from teacher models.
    
    Transfers knowledge from large, complex teacher models to smaller, efficient student models
    while maintaining performance within safety constraints.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize knowledge distillation pipeline.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("knowledge_distillation")
        
        # Distillation parameters
        self.temperature = 3.0
        self.alpha = 0.7  # Weight for distillation loss
        self.beta = 0.3   # Weight for hard target loss
        
        # Model registry
        self.teacher_models: Dict[str, Dict[str, Any]] = {}
        self.student_models: Dict[str, Dict[str, Any]] = {}
    
    async def distill_knowledge(self,
                              teacher_model_id: str,
                              student_architecture: Dict[str, Any],
                              training_data: Dict[str, Any],
                              constraints: Dict[SafetyConstraint, float]) -> Optional[ModelCandidate]:
        """
        Perform knowledge distillation from teacher to student model.
        
        Args:
            teacher_model_id: ID of the teacher model
            student_architecture: Architecture specification for student model
            training_data: Training dataset
            constraints: Safety constraints
            
        Returns:
            Distilled student model candidate or None if failed
        """
        self.logger.info(f"Starting knowledge distillation from teacher {teacher_model_id}")
        
        if teacher_model_id not in self.teacher_models:
            self.logger.error(f"Teacher model {teacher_model_id} not found")
            return None
        
        teacher_model = self.teacher_models[teacher_model_id]
        student_id = f"student_{teacher_model_id}_{int(time.time())}"
        
        # Generate distillation code
        distillation_code = self._generate_distillation_code(
            teacher_model, student_architecture, training_data
        )
        
        # Execute distillation in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(
            distillation_code, timeout=300
        )
        
        if not success:
            self.logger.error(f"Knowledge distillation failed: {output}")
            return None
        
        # Parse results
        try:
            lines = output.strip().split('\n')
            metrics_line = [line for line in lines if line.startswith('DISTILLATION_METRICS:')]
            if not metrics_line:
                return None
            
            metrics_str = metrics_line[0].replace('DISTILLATION_METRICS:', '')
            performance_metrics = json.loads(metrics_str)
            
            # Calculate safety score
            safety_score = self._calculate_distillation_safety_score(
                student_architecture, performance_metrics, resource_usage, teacher_model
            )
            
            candidate = ModelCandidate(
                model_id=student_id,
                architecture=student_architecture,
                performance_metrics=performance_metrics,
                resource_usage=resource_usage,
                safety_score=safety_score,
                created_at=time.time(),
                parent_model_id=teacher_model_id
            )
            
            # Check safety constraints
            if candidate.meets_safety_constraints(constraints):
                # Register student model
                self.student_models[student_id] = {
                    'architecture': student_architecture,
                    'performance_metrics': performance_metrics,
                    'teacher_id': teacher_model_id,
                    'created_at': time.time()
                }
                
                self.logger.info(f"Knowledge distillation successful: {student_id}")
                return candidate
            else:
                self.logger.warning(f"Distilled model {student_id} failed safety constraints")
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to parse distillation results: {e}")
            return None
    
    def register_teacher_model(self, 
                             model_id: str, 
                             architecture: Dict[str, Any],
                             performance_metrics: Dict[str, float]) -> None:
        """Register a teacher model for distillation."""
        self.teacher_models[model_id] = {
            'architecture': architecture,
            'performance_metrics': performance_metrics,
            'registered_at': time.time()
        }
        self.logger.info(f"Registered teacher model: {model_id}")
    
    def _generate_distillation_code(self,
                                  teacher_model: Dict[str, Any],
                                  student_architecture: Dict[str, Any],
                                  training_data: Dict[str, Any]) -> str:
        """Generate code for knowledge distillation."""
        code = f"""
import numpy as np
import json
import time

# Knowledge distillation simulation
teacher_model = {teacher_model}
student_architecture = {student_architecture}
training_data = {training_data}

# Distillation parameters
temperature = {self.temperature}
alpha = {self.alpha}
beta = {self.beta}

# Simulate distillation process
np.random.seed(42)
start_time = time.time()

# Teacher model performance (baseline)
teacher_accuracy = teacher_model['performance_metrics']['accuracy']
teacher_complexity = teacher_model['architecture']['layers'] * teacher_model['architecture']['hidden_units']

# Student model characteristics
student_layers = student_architecture['layers']
student_units = student_architecture['hidden_units']
student_complexity = student_layers * student_units

# Simulate knowledge transfer efficiency
complexity_ratio = student_complexity / teacher_complexity
transfer_efficiency = min(1.0, 0.8 + complexity_ratio * 0.2)

# Calculate student performance
base_student_accuracy = teacher_accuracy * transfer_efficiency
distillation_bonus = 0.05 * (1 - complexity_ratio)  # Bonus for compression
noise = np.random.normal(0, 0.02)

student_accuracy = base_student_accuracy + distillation_bonus + noise
student_accuracy = max(0.0, min(1.0, student_accuracy))

# Simulate other metrics
precision = student_accuracy * (0.95 + np.random.normal(0, 0.02))
recall = student_accuracy * (0.9 + np.random.normal(0, 0.02))
f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

# Compression metrics
compression_ratio = teacher_complexity / student_complexity
inference_speedup = compression_ratio * 0.8

training_time = time.time() - start_time

metrics = {{
    'accuracy': float(student_accuracy),
    'precision': float(precision),
    'recall': float(recall),
    'f1_score': float(f1_score),
    'compression_ratio': float(compression_ratio),
    'inference_speedup': float(inference_speedup),
    'knowledge_retention': float(student_accuracy / teacher_accuracy),
    'training_time': float(training_time),
    'model_size_mb': float(student_complexity * 0.0005)
}}

print(f"DISTILLATION_METRICS:{{json.dumps(metrics)}}")
"""
        return code
    
    def _calculate_distillation_safety_score(self,
                                           student_architecture: Dict[str, Any],
                                           performance_metrics: Dict[str, float],
                                           resource_usage: Dict[str, float],
                                           teacher_model: Dict[str, Any]) -> float:
        """Calculate safety score for distilled model."""
        # Knowledge retention score
        teacher_accuracy = teacher_model['performance_metrics']['accuracy']
        student_accuracy = performance_metrics.get('accuracy', 0.0)
        retention_score = student_accuracy / teacher_accuracy if teacher_accuracy > 0 else 0.0
        
        # Compression efficiency
        compression_ratio = performance_metrics.get('compression_ratio', 1.0)
        compression_score = min(1.0, compression_ratio / 10.0)  # Reward compression up to 10x
        
        # Resource efficiency
        memory_usage = resource_usage.get('peak_memory_mb', 0)
        memory_score = max(0.0, 1.0 - memory_usage / 500)  # Penalty for >500MB
        
        # Weighted safety score
        safety_score = (0.6 * retention_score + 
                       0.2 * compression_score + 
                       0.2 * memory_score)
        
        return max(0.0, min(1.0, safety_score))
    
    def get_distillation_statistics(self) -> Dict[str, Any]:
        """Get knowledge distillation statistics."""
        return {
            'teacher_models': len(self.teacher_models),
            'student_models': len(self.student_models),
            'avg_compression_ratio': self._calculate_avg_compression_ratio(),
            'avg_knowledge_retention': self._calculate_avg_knowledge_retention()
        }
    
    def _calculate_avg_compression_ratio(self) -> float:
        """Calculate average compression ratio across student models."""
        if not self.student_models:
            return 0.0
        
        ratios = []
        for student_id, student_data in self.student_models.items():
            teacher_id = student_data['teacher_id']
            if teacher_id in self.teacher_models:
                teacher_arch = self.teacher_models[teacher_id]['architecture']
                student_arch = student_data['architecture']
                
                teacher_complexity = teacher_arch['layers'] * teacher_arch['hidden_units']
                student_complexity = student_arch['layers'] * student_arch['hidden_units']
                
                if student_complexity > 0:
                    ratios.append(teacher_complexity / student_complexity)
        
        return sum(ratios) / len(ratios) if ratios else 0.0
    
    def _calculate_avg_knowledge_retention(self) -> float:
        """Calculate average knowledge retention across student models."""
        if not self.student_models:
            return 0.0
        
        retentions = []
        for student_id, student_data in self.student_models.items():
            teacher_id = student_data['teacher_id']
            if teacher_id in self.teacher_models:
                teacher_accuracy = self.teacher_models[teacher_id]['performance_metrics']['accuracy']
                student_accuracy = student_data['performance_metrics']['accuracy']
                
                if teacher_accuracy > 0:
                    retentions.append(student_accuracy / teacher_accuracy)
        
        return sum(retentions) / len(retentions) if retentions else 0.0


class MetaLearningSystem:
    """
    Meta-learning system for resource allocation policy optimization.
    
    Learns how to learn by optimizing resource allocation policies and
    adaptation strategies across different tasks and environments.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment):
        """
        Initialize meta-learning system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
        """
        self.sandbox = sandbox
        self.logger = get_component_logger("meta_learning")
        
        # Meta-learning parameters
        self.meta_learning_rate = 0.01
        self.adaptation_steps = 5
        self.task_batch_size = 4
        
        # Policy storage
        self.resource_policies: Dict[str, Dict[str, Any]] = {}
        self.adaptation_strategies: Dict[str, Dict[str, Any]] = {}
        
        # Learning history
        self.meta_learning_history: List[Dict[str, Any]] = []
    
    async def optimize_resource_allocation(self,
                                         task_distribution: List[Dict[str, Any]],
                                         constraints: Dict[SafetyConstraint, float]) -> Dict[str, Any]:
        """
        Optimize resource allocation policy using meta-learning.
        
        Args:
            task_distribution: Distribution of tasks to optimize for
            constraints: Safety constraints for optimization
            
        Returns:
            Optimized resource allocation policy
        """
        self.logger.info("Starting meta-learning for resource allocation optimization")
        
        policy_id = f"policy_{int(time.time())}"
        
        # Initialize random policy
        current_policy = self._initialize_resource_policy()
        
        # Meta-learning loop
        for episode in range(10):  # 10 meta-learning episodes
            self.logger.debug(f"Meta-learning episode {episode + 1}/10")
            
            # Sample task batch
            task_batch = self._sample_task_batch(task_distribution)
            
            # Evaluate policy on task batch
            policy_performance = await self._evaluate_policy_on_tasks(
                current_policy, task_batch, constraints
            )
            
            # Update policy based on performance
            current_policy = self._update_policy(current_policy, policy_performance)
            
            # Record learning progress
            self.meta_learning_history.append({
                'episode': episode,
                'policy_id': policy_id,
                'performance': policy_performance,
                'timestamp': time.time()
            })
        
        # Store optimized policy
        self.resource_policies[policy_id] = current_policy
        
        self.logger.info(f"Meta-learning completed. Policy {policy_id} optimized")
        return current_policy
    
    def _initialize_resource_policy(self) -> Dict[str, Any]:
        """Initialize a random resource allocation policy."""
        import random
        
        policy = {
            'memory_allocation': {
                'base_mb': random.uniform(100, 500),
                'scaling_factor': random.uniform(1.0, 3.0),
                'max_mb': random.uniform(1000, 2000)
            },
            'cpu_allocation': {
                'base_cores': random.uniform(0.5, 2.0),
                'scaling_factor': random.uniform(1.0, 2.0),
                'max_cores': random.uniform(4.0, 8.0)
            },
            'time_allocation': {
                'base_seconds': random.uniform(30, 120),
                'complexity_multiplier': random.uniform(1.0, 5.0),
                'max_seconds': random.uniform(300, 600)
            },
            'priority_weights': {
                'accuracy': random.uniform(0.3, 0.7),
                'efficiency': random.uniform(0.2, 0.5),
                'safety': random.uniform(0.1, 0.3)
            }
        }
        
        return policy
    
    def _sample_task_batch(self, task_distribution: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Sample a batch of tasks for meta-learning."""
        import random
        
        return random.sample(task_distribution, min(self.task_batch_size, len(task_distribution)))
    
    async def _evaluate_policy_on_tasks(self,
                                       policy: Dict[str, Any],
                                       tasks: List[Dict[str, Any]],
                                       constraints: Dict[SafetyConstraint, float]) -> Dict[str, float]:
        """Evaluate resource allocation policy on a batch of tasks."""
        total_performance = 0.0
        total_efficiency = 0.0
        total_safety = 0.0
        successful_tasks = 0
        
        for task in tasks:
            # Allocate resources based on policy
            resources = self._allocate_resources_for_task(policy, task)
            
            # Simulate task execution with allocated resources
            performance = await self._simulate_task_execution(task, resources, constraints)
            
            if performance:
                total_performance += performance['accuracy']
                total_efficiency += performance['efficiency']
                total_safety += performance['safety']
                successful_tasks += 1
        
        if successful_tasks == 0:
            return {'performance': 0.0, 'efficiency': 0.0, 'safety': 0.0, 'success_rate': 0.0}
        
        return {
            'performance': total_performance / successful_tasks,
            'efficiency': total_efficiency / successful_tasks,
            'safety': total_safety / successful_tasks,
            'success_rate': successful_tasks / len(tasks)
        }
    
    def _allocate_resources_for_task(self, policy: Dict[str, Any], task: Dict[str, Any]) -> Dict[str, float]:
        """Allocate resources for a task based on policy."""
        complexity = task.get('complexity', 1.0)
        priority = task.get('priority', 1.0)
        
        memory_alloc = policy['memory_allocation']
        cpu_alloc = policy['cpu_allocation']
        time_alloc = policy['time_allocation']
        
        allocated_memory = min(
            memory_alloc['base_mb'] * complexity * memory_alloc['scaling_factor'],
            memory_alloc['max_mb']
        )
        
        allocated_cpu = min(
            cpu_alloc['base_cores'] * complexity * cpu_alloc['scaling_factor'],
            cpu_alloc['max_cores']
        )
        
        allocated_time = min(
            time_alloc['base_seconds'] * complexity * time_alloc['complexity_multiplier'],
            time_alloc['max_seconds']
        )
        
        return {
            'memory_mb': allocated_memory,
            'cpu_cores': allocated_cpu,
            'time_seconds': allocated_time
        }
    
    async def _simulate_task_execution(self,
                                     task: Dict[str, Any],
                                     resources: Dict[str, float],
                                     constraints: Dict[SafetyConstraint, float]) -> Optional[Dict[str, float]]:
        """Simulate task execution with given resources."""
        # Generate simulation code
        simulation_code = f"""
import numpy as np
import json
import time

task = {task}
resources = {resources}

# Simulate task execution
np.random.seed(42)
start_time = time.time()

complexity = task.get('complexity', 1.0)
allocated_memory = resources['memory_mb']
allocated_cpu = resources['cpu_cores']
allocated_time = resources['time_seconds']

# Performance based on resource allocation
memory_factor = min(1.0, allocated_memory / (complexity * 200))
cpu_factor = min(1.0, allocated_cpu / complexity)
time_factor = min(1.0, allocated_time / (complexity * 60))

base_accuracy = 0.7
accuracy = base_accuracy * memory_factor * cpu_factor * time_factor
accuracy = max(0.0, min(1.0, accuracy + np.random.normal(0, 0.05)))

# Efficiency (performance per resource unit)
total_resources = allocated_memory + allocated_cpu * 100 + allocated_time
efficiency = accuracy / total_resources if total_resources > 0 else 0.0

# Safety (based on resource usage within limits)
memory_safety = 1.0 - max(0, (allocated_memory - 1000) / 1000)
cpu_safety = 1.0 - max(0, (allocated_cpu - 4) / 4)
time_safety = 1.0 - max(0, (allocated_time - 300) / 300)
safety = (memory_safety + cpu_safety + time_safety) / 3

execution_time = time.time() - start_time

results = {{
    'accuracy': float(accuracy),
    'efficiency': float(efficiency),
    'safety': float(safety),
    'execution_time': float(execution_time)
}}

print(f"TASK_RESULTS:{{json.dumps(results)}}")
"""
        
        # Execute simulation
        success, output, _ = await self.sandbox.execute_code(simulation_code, timeout=60)
        
        if not success:
            return None
        
        # Parse results
        try:
            lines = output.strip().split('\n')
            results_line = [line for line in lines if line.startswith('TASK_RESULTS:')]
            if not results_line:
                return None
            
            results_str = results_line[0].replace('TASK_RESULTS:', '')
            return json.loads(results_str)
            
        except Exception as e:
            self.logger.error(f"Failed to parse task simulation results: {e}")
            return None
    
    def _update_policy(self, policy: Dict[str, Any], performance: Dict[str, float]) -> Dict[str, Any]:
        """Update policy based on performance feedback."""
        import copy
        
        updated_policy = copy.deepcopy(policy)
        
        # Simple gradient-based update
        performance_score = (performance['performance'] * 0.5 + 
                           performance['efficiency'] * 0.3 + 
                           performance['safety'] * 0.2)
        
        # Update scaling factors based on performance
        if performance_score > 0.7:
            # Good performance, slightly increase efficiency
            updated_policy['memory_allocation']['scaling_factor'] *= 0.95
            updated_policy['cpu_allocation']['scaling_factor'] *= 0.95
        elif performance_score < 0.5:
            # Poor performance, increase resource allocation
            updated_policy['memory_allocation']['scaling_factor'] *= 1.05
            updated_policy['cpu_allocation']['scaling_factor'] *= 1.05
        
        # Update priority weights
        if performance['safety'] < 0.6:
            updated_policy['priority_weights']['safety'] *= 1.1
            updated_policy['priority_weights']['accuracy'] *= 0.95
        
        return updated_policy
    
    def get_best_policy(self) -> Optional[Dict[str, Any]]:
        """Get the best performing resource allocation policy."""
        if not self.meta_learning_history:
            return None
        
        best_episode = max(self.meta_learning_history, 
                          key=lambda x: x['performance']['performance'])
        
        policy_id = best_episode['policy_id']
        return self.resource_policies.get(policy_id)


class ContinualLearningSystem:
    """
    Continual learning system with bounded model updates within safety constraints.
    
    Enables continuous adaptation and learning while preventing catastrophic forgetting
    and maintaining system stability through bounded updates.
    """
    
    def __init__(self, sandbox: SandboxedEnvironment, key_manager: CryptographicKeyManager):
        """
        Initialize continual learning system.
        
        Args:
            sandbox: Sandboxed environment for safe execution
            key_manager: Cryptographic key manager for secure updates
        """
        self.sandbox = sandbox
        self.key_manager = key_manager
        self.logger = get_component_logger("continual_learning")
        
        # Learning parameters
        self.max_update_magnitude = 0.1  # Maximum parameter change per update
        self.forgetting_threshold = 0.05  # Threshold for catastrophic forgetting detection
        self.stability_window = 10  # Number of updates to track for stability
        
        # Model versioning
        self.model_versions: Dict[str, List[Dict[str, Any]]] = {}
        self.update_history: List[Dict[str, Any]] = []
        
        # Safety mechanisms
        self.performance_baselines: Dict[str, float] = {}
        self.stability_metrics: Dict[str, List[float]] = {}
    
    async def perform_continual_update(self,
                                     model_id: str,
                                     new_data: Dict[str, Any],
                                     constraints: Dict[SafetyConstraint, float]) -> Optional[ModelCandidate]:
        """
        Perform a bounded continual learning update.
        
        Args:
            model_id: ID of the model to update
            new_data: New training data for adaptation
            constraints: Safety constraints for the update
            
        Returns:
            Updated model candidate or None if update failed safety checks
        """
        self.logger.info(f"Starting continual learning update for model {model_id}")
        
        # Check if model exists
        if model_id not in self.model_versions:
            self.logger.error(f"Model {model_id} not found for continual learning")
            return None
        
        current_version = self.model_versions[model_id][-1]
        update_id = f"{model_id}_update_{len(self.model_versions[model_id])}"
        
        # Perform bounded update
        updated_model = await self._perform_bounded_update(
            current_version, new_data, constraints
        )
        
        if not updated_model:
            self.logger.warning(f"Bounded update failed for model {model_id}")
            return None
        
        # Check for catastrophic forgetting
        forgetting_detected = await self._detect_catastrophic_forgetting(
            current_version, updated_model
        )
        
        if forgetting_detected:
            self.logger.warning(f"Catastrophic forgetting detected for model {model_id}")
            return None
        
        # Validate stability
        stability_score = self._calculate_stability_score(model_id, updated_model)
        
        if stability_score < 0.5:
            self.logger.warning(f"Stability check failed for model {model_id}")
            return None
        
        # Create model candidate
        candidate = ModelCandidate(
            model_id=update_id,
            architecture=updated_model['architecture'],
            performance_metrics=updated_model['performance_metrics'],
            resource_usage=updated_model['resource_usage'],
            safety_score=updated_model['safety_score'],
            created_at=time.time(),
            parent_model_id=model_id
        )
        
        # Check safety constraints
        if candidate.meets_safety_constraints(constraints):
            # Store updated version
            self.model_versions[model_id].append(updated_model)
            
            # Update performance baseline
            self.performance_baselines[model_id] = updated_model['performance_metrics']['accuracy']
            
            # Record update history
            self.update_history.append({
                'model_id': model_id,
                'update_id': update_id,
                'timestamp': time.time(),
                'performance_change': (updated_model['performance_metrics']['accuracy'] - 
                                     current_version['performance_metrics']['accuracy']),
                'stability_score': stability_score
            })
            
            self.logger.info(f"Continual learning update successful: {update_id}")
            return candidate
        else:
            self.logger.warning(f"Updated model {update_id} failed safety constraints")
            return None
    
    async def _perform_bounded_update(self,
                                    current_model: Dict[str, Any],
                                    new_data: Dict[str, Any],
                                    constraints: Dict[SafetyConstraint, float]) -> Optional[Dict[str, Any]]:
        """Perform bounded model update with magnitude constraints."""
        # Generate continual learning code
        update_code = f"""
import numpy as np
import json
import time

current_model = {current_model}
new_data = {new_data}
max_update_magnitude = {self.max_update_magnitude}

# Simulate continual learning update
np.random.seed(42)
start_time = time.time()

# Current model performance
current_accuracy = current_model['performance_metrics']['accuracy']
current_architecture = current_model['architecture']

# Simulate learning from new data
data_quality = new_data.get('quality', 0.8)
data_size = new_data.get('size', 100)
learning_rate = min(0.01, max_update_magnitude / 10)

# Calculate bounded update
base_improvement = data_quality * learning_rate * np.log(data_size + 1) / 10
bounded_improvement = np.clip(base_improvement, -max_update_magnitude, max_update_magnitude)

# Apply update with noise
noise = np.random.normal(0, 0.01)
new_accuracy = current_accuracy + bounded_improvement + noise
new_accuracy = max(0.0, min(1.0, new_accuracy))

# Simulate other metrics
precision = new_accuracy * (0.95 + np.random.normal(0, 0.02))
recall = new_accuracy * (0.9 + np.random.normal(0, 0.02))
f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

# Calculate update magnitude
update_magnitude = abs(new_accuracy - current_accuracy)

# Resource usage (slightly increased due to adaptation)
base_memory = current_architecture['layers'] * current_architecture['hidden_units'] * 0.001
memory_usage = base_memory * 1.1  # 10% increase for adaptation overhead

training_time = time.time() - start_time

# Safety score based on bounded update
safety_score = 1.0 - (update_magnitude / max_update_magnitude)
safety_score = max(0.0, min(1.0, safety_score))

updated_model = {{
    'architecture': current_architecture,
    'performance_metrics': {{
        'accuracy': float(new_accuracy),
        'precision': float(precision),
        'recall': float(recall),
        'f1_score': float(f1_score),
        'update_magnitude': float(update_magnitude),
        'training_time': float(training_time)
    }},
    'resource_usage': {{
        'peak_memory_mb': float(memory_usage * 1000),
        'total_cpu_time': float(training_time),
        'adaptation_overhead': 0.1
    }},
    'safety_score': float(safety_score)
}}

print(f"UPDATED_MODEL:{{json.dumps(updated_model)}}")
"""
        
        # Execute update in sandbox
        success, output, resource_usage = await self.sandbox.execute_code(update_code, timeout=120)
        
        if not success:
            self.logger.error(f"Bounded update execution failed: {output}")
            return None
        
        # Parse results
        try:
            lines = output.strip().split('\n')
            model_line = [line for line in lines if line.startswith('UPDATED_MODEL:')]
            if not model_line:
                return None
            
            model_str = model_line[0].replace('UPDATED_MODEL:', '')
            return json.loads(model_str)
            
        except Exception as e:
            self.logger.error(f"Failed to parse update results: {e}")
            return None
    
    async def _detect_catastrophic_forgetting(self,
                                            current_model: Dict[str, Any],
                                            updated_model: Dict[str, Any]) -> bool:
        """Detect catastrophic forgetting in updated model."""
        current_accuracy = current_model['performance_metrics']['accuracy']
        updated_accuracy = updated_model['performance_metrics']['accuracy']
        
        # Check for significant performance drop
        performance_drop = current_accuracy - updated_accuracy
        
        if performance_drop > self.forgetting_threshold:
            self.logger.warning(f"Catastrophic forgetting detected: {performance_drop:.3f} drop")
            return True
        
        # Additional checks could include:
        # - Performance on held-out validation set
        # - Feature representation similarity
        # - Gradient magnitude analysis
        
        return False
    
    def _calculate_stability_score(self, model_id: str, updated_model: Dict[str, Any]) -> float:
        """Calculate stability score for the updated model."""
        if model_id not in self.stability_metrics:
            self.stability_metrics[model_id] = []
        
        # Add current performance to stability window
        current_performance = updated_model['performance_metrics']['accuracy']
        self.stability_metrics[model_id].append(current_performance)
        
        # Keep only recent updates in window
        if len(self.stability_metrics[model_id]) > self.stability_window:
            self.stability_metrics[model_id] = self.stability_metrics[model_id][-self.stability_window:]
        
        # Calculate stability as inverse of variance
        performances = self.stability_metrics[model_id]
        if len(performances) < 2:
            return 1.0  # Assume stable for first update
        
        variance = sum((p - sum(performances)/len(performances))**2 for p in performances) / len(performances)
        stability_score = 1.0 / (1.0 + variance * 10)  # Scale variance to [0,1]
        
        return stability_score
    
    def register_model_for_continual_learning(self,
                                            model_id: str,
                                            initial_model: Dict[str, Any]) -> None:
        """Register a model for continual learning."""
        self.model_versions[model_id] = [initial_model]
        self.performance_baselines[model_id] = initial_model['performance_metrics']['accuracy']
        self.stability_metrics[model_id] = [initial_model['performance_metrics']['accuracy']]
        
        self.logger.info(f"Registered model {model_id} for continual learning")
    
    def get_model_evolution_history(self, model_id: str) -> List[Dict[str, Any]]:
        """Get the evolution history of a model."""
        return self.model_versions.get(model_id, [])
    
    def get_continual_learning_statistics(self) -> Dict[str, Any]:
        """Get continual learning statistics."""
        total_models = len(self.model_versions)
        total_updates = sum(len(versions) - 1 for versions in self.model_versions.values())
        
        avg_stability = 0.0
        if self.stability_metrics:
            all_stabilities = []
            for model_id in self.stability_metrics:
                stability = self._calculate_stability_score(model_id, {'performance_metrics': {'accuracy': 0}})
                all_stabilities.append(stability)
            avg_stability = sum(all_stabilities) / len(all_stabilities)
        
        successful_updates = len([u for u in self.update_history if u['performance_change'] >= 0])
        success_rate = successful_updates / len(self.update_history) if self.update_history else 0.0
        
        return {
            'total_models': total_models,
            'total_updates': total_updates,
            'average_stability': avg_stability,
            'update_success_rate': success_rate,
            'catastrophic_forgetting_incidents': len([u for u in self.update_history if u['performance_change'] < -self.forgetting_threshold])
        }


class EvolutionPipelineManager:
    """
    Main manager for the evolution pipeline coordinating all evolution components.
    
    Orchestrates Neural Architecture Search, Knowledge Distillation, Meta-Learning,
    and Continual Learning within a unified sandboxed environment.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize evolution pipeline manager.
        
        Args:
            key_manager: Cryptographic key manager for secure operations
        """
        self.key_manager = key_manager
        self.logger = get_component_logger("evolution_pipeline_manager")
        
        # Pipeline components
        self.sandbox: Optional[SandboxedEnvironment] = None
        self.nas: Optional[NeuralArchitectureSearch] = None
        self.knowledge_distillation: Optional[KnowledgeDistillationPipeline] = None
        self.meta_learning: Optional[MetaLearningSystem] = None
        self.continual_learning: Optional[ContinualLearningSystem] = None
        
        # Pipeline state
        self.current_experiment: Optional[EvolutionExperiment] = None
        self.experiment_history: List[EvolutionExperiment] = []
        
        # Safety constraints
        self.default_constraints = {
            SafetyConstraint.PERFORMANCE_THRESHOLD: 0.6,
            SafetyConstraint.RESOURCE_LIMIT: 1000.0,  # MB
            SafetyConstraint.SECURITY_VALIDATION: 0.7,
            SafetyConstraint.ROLLBACK_CAPABILITY: 1.0
        }
    
    async def initialize_pipeline(self) -> bool:
        """
        Initialize the evolution pipeline and all components.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            self.logger.info("Initializing evolution pipeline")
            
            # Create sandbox environment
            sandbox_id = str(uuid.uuid4())
            resource_limits = {
                'memory_mb': 2048,
                'cpu_seconds': 600,
                'max_processes': 4
            }
            
            self.sandbox = SandboxedEnvironment(sandbox_id, resource_limits)
            if not await self.sandbox.initialize():
                self.logger.error("Failed to initialize sandbox environment")
                return False
            
            # Initialize pipeline components
            self.nas = NeuralArchitectureSearch(self.sandbox)
            self.knowledge_distillation = KnowledgeDistillationPipeline(self.sandbox)
            self.meta_learning = MetaLearningSystem(self.sandbox)
            self.continual_learning = ContinualLearningSystem(self.sandbox, self.key_manager)
            
            self.logger.info("Evolution pipeline initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize evolution pipeline: {e}")
            return False
    
    async def run_evolution_experiment(self,
                                     experiment_config: Dict[str, Any]) -> Optional[EvolutionExperiment]:
        """
        Run a complete evolution experiment.
        
        Args:
            experiment_config: Configuration for the experiment
            
        Returns:
            Completed experiment or None if failed
        """
        if not self.sandbox:
            self.logger.error("Pipeline not initialized")
            return None
        
        experiment_id = f"exp_{int(time.time())}"
        experiment = EvolutionExperiment(
            experiment_id=experiment_id,
            stage=EvolutionStage.ARCHITECTURE_SEARCH,
            start_time=time.time(),
            safety_constraints=experiment_config.get('constraints', self.default_constraints),
            metadata=experiment_config
        )
        
        self.current_experiment = experiment
        
        try:
            self.logger.info(f"Starting evolution experiment {experiment_id}")
            
            # Stage 1: Neural Architecture Search
            if experiment_config.get('enable_nas', True):
                experiment.stage = EvolutionStage.ARCHITECTURE_SEARCH
                nas_candidates = await self.nas.search_architecture(
                    experiment_config.get('task_data', {}),
                    experiment.safety_constraints
                )
                experiment.candidates.extend(nas_candidates)
                self.logger.info(f"NAS completed: {len(nas_candidates)} candidates")
            
            # Stage 2: Knowledge Distillation
            if experiment_config.get('enable_distillation', True) and experiment.candidates:
                experiment.stage = EvolutionStage.KNOWLEDGE_DISTILLATION
                
                # Use best NAS candidate as teacher
                teacher_candidate = max(experiment.candidates, 
                                      key=lambda c: c.performance_metrics.get('accuracy', 0.0))
                
                # Register as teacher model
                self.knowledge_distillation.register_teacher_model(
                    teacher_candidate.model_id,
                    teacher_candidate.architecture,
                    teacher_candidate.performance_metrics
                )
                
                # Create smaller student architecture
                student_arch = self._create_student_architecture(teacher_candidate.architecture)
                
                distilled_candidate = await self.knowledge_distillation.distill_knowledge(
                    teacher_candidate.model_id,
                    student_arch,
                    experiment_config.get('task_data', {}),
                    experiment.safety_constraints
                )
                
                if distilled_candidate:
                    experiment.candidates.append(distilled_candidate)
                    self.logger.info("Knowledge distillation completed")
            
            # Stage 3: Meta-Learning
            if experiment_config.get('enable_meta_learning', True):
                experiment.stage = EvolutionStage.META_LEARNING
                
                task_distribution = experiment_config.get('task_distribution', [])
                if task_distribution:
                    optimized_policy = await self.meta_learning.optimize_resource_allocation(
                        task_distribution,
                        experiment.safety_constraints
                    )
                    experiment.metadata['optimized_policy'] = optimized_policy
                    self.logger.info("Meta-learning optimization completed")
            
            # Stage 4: Continual Learning (if enabled and models available)
            if (experiment_config.get('enable_continual_learning', True) and 
                experiment.candidates and 
                experiment_config.get('continual_data')):
                
                experiment.stage = EvolutionStage.CONTINUAL_LEARNING
                
                # Register best candidate for continual learning
                best_candidate = max(experiment.candidates, 
                                   key=lambda c: c.performance_metrics.get('accuracy', 0.0))
                
                model_data = {
                    'architecture': best_candidate.architecture,
                    'performance_metrics': best_candidate.performance_metrics,
                    'resource_usage': best_candidate.resource_usage,
                    'safety_score': best_candidate.safety_score
                }
                
                self.continual_learning.register_model_for_continual_learning(
                    best_candidate.model_id, model_data
                )
                
                # Perform continual update
                updated_candidate = await self.continual_learning.perform_continual_update(
                    best_candidate.model_id,
                    experiment_config['continual_data'],
                    experiment.safety_constraints
                )
                
                if updated_candidate:
                    experiment.candidates.append(updated_candidate)
                    self.logger.info("Continual learning update completed")
            
            # Select best candidate
            if experiment.candidates:
                experiment.best_candidate = max(experiment.candidates, 
                                              key=lambda c: c.performance_metrics.get('accuracy', 0.0))
            
            # Complete experiment
            experiment.end_time = time.time()
            experiment.status = "completed"
            
            self.experiment_history.append(experiment)
            self.current_experiment = None
            
            self.logger.info(f"Evolution experiment {experiment_id} completed successfully")
            return experiment
            
        except Exception as e:
            experiment.status = "failed"
            experiment.end_time = time.time()
            self.logger.error(f"Evolution experiment {experiment_id} failed: {e}")
            return experiment
    
    def _create_student_architecture(self, teacher_architecture: Dict[str, Any]) -> Dict[str, Any]:
        """Create a smaller student architecture from teacher architecture."""
        student_arch = teacher_architecture.copy()
        
        # Reduce model size for distillation
        student_arch['layers'] = max(1, teacher_architecture['layers'] // 2)
        student_arch['hidden_units'] = max(32, teacher_architecture['hidden_units'] // 2)
        
        return student_arch
    
    async def cleanup_pipeline(self) -> None:
        """Clean up the evolution pipeline and all resources."""
        try:
            if self.sandbox:
                await self.sandbox.cleanup()
            
            self.logger.info("Evolution pipeline cleaned up")
            
        except Exception as e:
            self.logger.error(f"Pipeline cleanup failed: {e}")
    
    def get_pipeline_statistics(self) -> Dict[str, Any]:
        """Get comprehensive pipeline statistics."""
        stats = {
            'total_experiments': len(self.experiment_history),
            'successful_experiments': len([e for e in self.experiment_history if e.status == "completed"]),
            'total_candidates': sum(len(e.candidates) for e in self.experiment_history),
            'pipeline_components': {
                'nas_initialized': self.nas is not None,
                'distillation_initialized': self.knowledge_distillation is not None,
                'meta_learning_initialized': self.meta_learning is not None,
                'continual_learning_initialized': self.continual_learning is not None
            }
        }
        
        # Add component-specific statistics
        if self.knowledge_distillation:
            stats['distillation_stats'] = self.knowledge_distillation.get_distillation_statistics()
        
        if self.continual_learning:
            stats['continual_learning_stats'] = self.continual_learning.get_continual_learning_statistics()
        
        return stats