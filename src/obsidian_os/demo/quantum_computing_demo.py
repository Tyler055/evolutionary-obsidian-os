"""
Demonstration of quantum-inspired computing capabilities in ObsidianOS.

This demo showcases quantum-inspired optimization algorithms, quantum neural networks,
variational quantum algorithms, and quantum-classical hybrid architectures.
"""

import asyncio
import numpy as np
import time
from typing import Dict, Any

from obsidian_os.core.quantum_computing import (
    QuantumComputingManager, OptimizationProblem, QuantumState,
    QuantumAnnealing, QuantumGeneticAlgorithm, QuantumNeuralNetwork,
    VariationalQuantumEigensolver, QuantumClassicalHybrid
)
from obsidian_os.utils.logging import get_component_logger


class QuantumComputingDemo:
    """Demonstration of quantum computing capabilities."""
    
    def __init__(self):
        self.logger = get_component_logger("quantum_demo")
        self.manager = None
    
    async def initialize(self):
        """Initialize the quantum computing manager."""
        self.manager = QuantumComputingManager()
        self.logger.info("Quantum computing demo initialized")
    
    async def run_full_demo(self):
        """Run the complete quantum computing demonstration."""
        await self.initialize()
        
        print("=" * 60)
        print("ObsidianOS Quantum-Inspired Computing Demonstration")
        print("=" * 60)
        
        # Demonstrate quantum-inspired optimization
        await self.demo_quantum_optimization()
        
        # Demonstrate quantum neural networks
        await self.demo_quantum_neural_networks()
        
        # Demonstrate variational quantum algorithms
        await self.demo_variational_quantum_algorithms()
        
        # Demonstrate quantum-classical hybrid computing
        await self.demo_hybrid_computing()
        
        # Show system metrics
        await self.demo_system_metrics()
        
        print("\n" + "=" * 60)
        print("Quantum Computing Demo Complete!")
        print("=" * 60)
    
    async def demo_quantum_optimization(self):
        """Demonstrate quantum-inspired optimization algorithms."""
        print("\n🔬 Quantum-Inspired Optimization Algorithms")
        print("-" * 50)
        
        # Traveling Salesman Problem
        print("\n1. Traveling Salesman Problem (TSP)")
        distance_matrix = [
            [0, 29, 20, 21],
            [29, 0, 15, 17],
            [20, 15, 0, 28],
            [21, 17, 28, 0]
        ]
        
        start_time = time.time()
        tsp_result = await self.manager.solve_optimization_problem(
            OptimizationProblem.TRAVELING_SALESMAN,
            {'distance_matrix': distance_matrix}
        )
        tsp_time = time.time() - start_time
        
        print(f"   Solution: {tsp_result['solution']}")
        print(f"   Total Distance: {tsp_result['cost']:.2f}")
        print(f"   Solve Time: {tsp_time:.3f}s")
        
        # Knapsack Problem
        print("\n2. Knapsack Problem")
        weights = np.array([10, 20, 30])
        values = np.array([60, 100, 120])
        capacity = 50
        
        start_time = time.time()
        knapsack_result = await self.manager.solve_optimization_problem(
            OptimizationProblem.KNAPSACK,
            {'weights': weights, 'values': values, 'capacity': capacity}
        )
        knapsack_time = time.time() - start_time
        
        print(f"   Items Selected: {knapsack_result['solution']}")
        print(f"   Total Value: {knapsack_result['value']:.2f}")
        print(f"   Total Weight: {knapsack_result['weight']:.2f}/{capacity}")
        print(f"   Solve Time: {knapsack_time:.3f}s")
        
        # Maximum Cut Problem
        print("\n3. Maximum Cut Problem")
        adjacency_matrix = [
            [0, 1, 1, 0],
            [1, 0, 1, 1],
            [1, 1, 0, 1],
            [0, 1, 1, 0]
        ]
        
        start_time = time.time()
        maxcut_result = await self.manager.solve_optimization_problem(
            OptimizationProblem.MAX_CUT,
            {'adjacency_matrix': adjacency_matrix}
        )
        maxcut_time = time.time() - start_time
        
        print(f"   Cut Assignment: {maxcut_result['cut_assignment']}")
        print(f"   Cut Value: {maxcut_result['cut_value']:.2f}")
        print(f"   Solve Time: {maxcut_time:.3f}s")
        
        # Compare optimization algorithms
        print("\n4. Algorithm Comparison")
        await self._compare_optimization_algorithms()
    
    async def _compare_optimization_algorithms(self):
        """Compare different quantum-inspired optimization algorithms."""
        # Simple quadratic optimization problem
        def quadratic_objective(x):
            return np.sum((x - 0.7) ** 2)
        
        problem_size = 10
        max_iterations = 200
        
        # Quantum Annealing
        print("   Quantum Annealing:")
        annealing_optimizer = await self.manager.create_optimizer(
            "annealing", problem_size, 
            initial_temperature=50.0, cooling_rate=0.95
        )
        
        start_time = time.time()
        annealing_solution, annealing_cost = await annealing_optimizer.optimize(
            quadratic_objective, max_iterations
        )
        annealing_time = time.time() - start_time
        
        print(f"     Best Cost: {annealing_cost:.4f}")
        print(f"     Time: {annealing_time:.3f}s")
        
        # Quantum Genetic Algorithm
        print("   Quantum Genetic Algorithm:")
        genetic_optimizer = await self.manager.create_optimizer(
            "genetic", problem_size,
            population_size=30, mutation_rate=0.15
        )
        
        start_time = time.time()
        genetic_solution, genetic_cost = await genetic_optimizer.optimize(
            quadratic_objective, max_iterations
        )
        genetic_time = time.time() - start_time
        
        print(f"     Best Cost: {genetic_cost:.4f}")
        print(f"     Time: {genetic_time:.3f}s")
        
        # Performance comparison
        if annealing_cost < genetic_cost:
            print("   Winner: Quantum Annealing (better solution)")
        elif genetic_cost < annealing_cost:
            print("   Winner: Quantum Genetic Algorithm (better solution)")
        else:
            print("   Result: Tie (similar solution quality)")
    
    async def demo_quantum_neural_networks(self):
        """Demonstrate quantum neural networks."""
        print("\n🧠 Quantum Neural Networks")
        print("-" * 50)
        
        # Create quantum neural network
        qnn = await self.manager.create_quantum_network(
            input_size=4,
            hidden_sizes=[8, 6],
            output_size=3,
            num_qubits=6
        )
        
        print(f"Network Architecture: 4 → [8, 6] → 3 (Quantum Qubits: 6)")
        
        # Test pattern recognition
        print("\n1. Pattern Recognition Test")
        test_patterns = [
            np.array([1.0, 0.0, 1.0, 0.0]),  # Pattern A
            np.array([0.0, 1.0, 0.0, 1.0]),  # Pattern B
            np.array([1.0, 1.0, 0.0, 0.0]),  # Pattern C
            np.array([0.5, 0.5, 0.5, 0.5]),  # Mixed pattern
        ]
        
        for i, pattern in enumerate(test_patterns):
            start_time = time.time()
            output = await qnn.forward(pattern)
            inference_time = time.time() - start_time
            
            predicted_class = np.argmax(output)
            confidence = output[predicted_class]
            
            print(f"   Pattern {chr(65+i)}: {pattern}")
            print(f"     Output: {output}")
            print(f"     Predicted Class: {predicted_class} (confidence: {confidence:.3f})")
            print(f"     Inference Time: {inference_time:.4f}s")
        
        # Quantum state analysis
        print("\n2. Quantum State Analysis")
        sample_input = np.array([0.8, 0.6, 0.4, 0.2])
        quantum_state = qnn._encode_classical_data(sample_input)
        
        print(f"   Input Data: {sample_input}")
        print(f"   Quantum State Amplitudes: {quantum_state.amplitudes[:8]}")  # Show first 8
        print(f"   Entanglement Entropy: {quantum_state.entanglement_entropy():.4f}")
        
        # Multiple measurements for statistics
        measurements = [quantum_state.measure() for _ in range(100)]
        measurement_probs = np.bincount(measurements, minlength=len(quantum_state.amplitudes))
        measurement_probs = measurement_probs / len(measurements)
        
        print(f"   Measurement Statistics: {measurement_probs[:8]}")  # Show first 8
    
    async def demo_variational_quantum_algorithms(self):
        """Demonstrate variational quantum algorithms."""
        print("\n⚛️  Variational Quantum Algorithms")
        print("-" * 50)
        
        # Create VQE solver
        vqe_solver = await self.manager.create_vqe_solver(
            num_qubits=4,
            num_layers=3
        )
        
        print(f"VQE Configuration: 4 qubits, 3 layers")
        print(f"Parameters: {vqe_solver.parameters.shape}")
        
        # Solve different Hamiltonians
        print("\n1. Ground State Energy Problems")
        
        # Simple diagonal Hamiltonian
        print("   Problem A: Diagonal Hamiltonian")
        hamiltonian_a = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 
                                 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0])
        
        start_time = time.time()
        energy_a, params_a = await vqe_solver.solve_optimization(
            hamiltonian_a, max_iterations=100
        )
        solve_time_a = time.time() - start_time
        
        print(f"     Ground State Energy: {energy_a:.4f}")
        print(f"     Theoretical Minimum: {np.min(hamiltonian_a):.4f}")
        print(f"     Solve Time: {solve_time_a:.3f}s")
        
        # Random Hamiltonian
        print("   Problem B: Random Hamiltonian")
        np.random.seed(42)  # For reproducibility
        hamiltonian_b = np.random.uniform(-5, 5, 16)
        
        start_time = time.time()
        energy_b, params_b = await vqe_solver.solve_optimization(
            hamiltonian_b, max_iterations=100
        )
        solve_time_b = time.time() - start_time
        
        print(f"     Ground State Energy: {energy_b:.4f}")
        print(f"     Theoretical Minimum: {np.min(hamiltonian_b):.4f}")
        print(f"     Solve Time: {solve_time_b:.3f}s")
        
        # Parameter evolution analysis
        print("\n2. Parameter Evolution Analysis")
        initial_params = np.random.uniform(0, 2*np.pi, (3, 4, 3))
        final_params = params_a
        
        param_change = np.linalg.norm(final_params - initial_params)
        print(f"   Parameter Change Magnitude: {param_change:.4f}")
        print(f"   Average Parameter Value: {np.mean(final_params):.4f}")
        print(f"   Parameter Standard Deviation: {np.std(final_params):.4f}")
    
    async def demo_hybrid_computing(self):
        """Demonstrate quantum-classical hybrid computing."""
        print("\n🔗 Quantum-Classical Hybrid Computing")
        print("-" * 50)
        
        # Create hybrid network
        hybrid_network = await self.manager.create_hybrid_network(
            classical_layers=[6, 8, 4],
            quantum_qubits=5,
            quantum_layers=2
        )
        
        print(f"Hybrid Architecture:")
        print(f"  Classical: 6 → 8 → 4")
        print(f"  Quantum: 5 qubits, 2 layers")
        print(f"  Integration: Classical → Quantum → Classical")
        
        # Test hybrid inference
        print("\n1. Hybrid Inference Test")
        test_inputs = [
            np.array([1.0, 0.5, 0.0, 0.8, 0.3, 0.7]),
            np.array([0.2, 0.9, 0.4, 0.1, 0.6, 0.5]),
            np.array([0.7, 0.3, 0.8, 0.2, 0.9, 0.1]),
        ]
        
        for i, input_data in enumerate(test_inputs):
            start_time = time.time()
            output = await hybrid_network.hybrid_forward(input_data)
            inference_time = time.time() - start_time
            
            print(f"   Input {i+1}: {input_data}")
            print(f"     Output: {output}")
            print(f"     Inference Time: {inference_time:.4f}s")
        
        # Demonstrate training capability
        print("\n2. Hybrid Training Demonstration")
        
        # Generate synthetic training data
        training_data = []
        for _ in range(10):
            input_vec = np.random.uniform(0, 1, 6)
            # Simple target: classify based on sum of elements
            target_class = 0 if np.sum(input_vec) < 3.0 else 1
            target_vec = np.zeros(4)
            target_vec[target_class] = 1.0
            training_data.append((input_vec, target_vec))
        
        print(f"   Training Data: {len(training_data)} samples")
        
        start_time = time.time()
        training_metrics = await hybrid_network.train_hybrid(
            training_data, epochs=20
        )
        training_time = time.time() - start_time
        
        print(f"   Training Time: {training_time:.3f}s")
        print(f"   Final Loss: {training_metrics['loss_history'][-1]:.4f}")
        print(f"   Final Accuracy: {training_metrics['accuracy_history'][-1]:.4f}")
        
        # Performance comparison
        print("\n3. Classical vs Quantum-Classical Comparison")
        
        # Classical-only inference
        classical_input = np.array([0.5, 0.5, 0.5, 0.5, 0.5, 0.5])
        
        start_time = time.time()
        classical_output = await hybrid_network._classical_forward(classical_input)
        classical_time = time.time() - start_time
        
        start_time = time.time()
        hybrid_output = await hybrid_network.hybrid_forward(classical_input)
        hybrid_time = time.time() - start_time
        
        print(f"   Classical-only Time: {classical_time:.4f}s")
        print(f"   Hybrid Time: {hybrid_time:.4f}s")
        print(f"   Quantum Overhead: {(hybrid_time - classical_time):.4f}s")
        print(f"   Output Difference: {np.linalg.norm(hybrid_output - classical_output[:len(hybrid_output)]):.4f}")
    
    async def demo_system_metrics(self):
        """Demonstrate system metrics and monitoring."""
        print("\n📊 System Metrics and Monitoring")
        print("-" * 50)
        
        metrics = await self.manager.get_system_metrics()
        
        print("Current System State:")
        print(f"  Active Optimizers: {metrics['active_optimizers']}")
        print(f"  Active Quantum Networks: {metrics['active_quantum_networks']}")
        print(f"  Active VQE Solvers: {metrics['active_vqe_solvers']}")
        print(f"  Active Hybrid Networks: {metrics['active_hybrid_networks']}")
        print(f"  Total Quantum Components: {metrics['total_quantum_components']}")
        
        # Performance benchmarks
        print("\nPerformance Benchmarks:")
        
        # Optimization benchmark
        start_time = time.time()
        optimizer = await self.manager.create_optimizer("annealing", 20)
        creation_time = time.time() - start_time
        print(f"  Optimizer Creation: {creation_time:.4f}s")
        
        # Network benchmark
        start_time = time.time()
        network = await self.manager.create_quantum_network(8, [12], 4)
        creation_time = time.time() - start_time
        print(f"  Quantum Network Creation: {creation_time:.4f}s")
        
        # VQE benchmark
        start_time = time.time()
        vqe = await self.manager.create_vqe_solver(6)
        creation_time = time.time() - start_time
        print(f"  VQE Solver Creation: {creation_time:.4f}s")
        
        # Memory usage estimation
        total_components = (
            len(self.manager.optimizers) + 
            len(self.manager.quantum_networks) +
            len(self.manager.vqe_solvers) + 
            len(self.manager.hybrid_networks)
        )
        
        estimated_memory = total_components * 10  # MB per component (rough estimate)
        print(f"  Estimated Memory Usage: {estimated_memory} MB")
        
        # Final metrics
        final_metrics = await self.manager.get_system_metrics()
        print(f"\nFinal Component Count: {final_metrics['total_quantum_components']}")


async def main():
    """Run the quantum computing demonstration."""
    demo = QuantumComputingDemo()
    await demo.run_full_demo()


if __name__ == "__main__":
    asyncio.run(main())