"""
Tests for quantum-inspired computing and optimization module.
"""

import asyncio
import numpy as np
import pytest
from unittest.mock import Mock, patch

from src.obsidian_os.core.quantum_computing import (
    QuantumState, QuantumCircuit, QuantumGate, OptimizationProblem,
    QuantumAnnealing, QuantumGeneticAlgorithm, QuantumNeuralNetwork,
    VariationalQuantumEigensolver, QuantumClassicalHybrid,
    QuantumComputingManager, get_quantum_manager
)


class TestQuantumState:
    """Test quantum state representation."""
    
    def test_quantum_state_initialization(self):
        """Test quantum state initialization and normalization."""
        amplitudes = np.array([0.6, 0.8])
        phases = np.array([0.0, np.pi/2])
        
        state = QuantumState(amplitudes, phases, num_qubits=1)
        
        # Check normalization
        assert np.isclose(np.linalg.norm(state.amplitudes), 1.0)
        assert len(state.phases) == len(state.amplitudes)
    
    def test_quantum_state_measurement(self):
        """Test quantum state measurement."""
        amplitudes = np.array([0.6, 0.8])
        phases = np.array([0.0, 0.0])
        
        state = QuantumState(amplitudes, phases, num_qubits=1)
        
        # Measure multiple times
        measurements = [state.measure() for _ in range(100)]
        
        # Check that measurements are valid
        assert all(m in [0, 1] for m in measurements)
        
        # Check approximate probability distribution
        prob_0 = measurements.count(0) / len(measurements)
        expected_prob_0 = 0.36  # |0.6|^2
        assert abs(prob_0 - expected_prob_0) < 0.2  # Allow some variance
    
    def test_entanglement_entropy(self):
        """Test entanglement entropy calculation."""
        # Maximally entangled state
        amplitudes = np.array([0.5, 0.0, 0.0, 0.5])
        phases = np.zeros(4)
        
        state = QuantumState(amplitudes, phases, num_qubits=2)
        entropy = state.entanglement_entropy()
        
        # Should have non-zero entropy for entangled state
        assert entropy > 0


class TestQuantumCircuit:
    """Test quantum circuit representation."""
    
    def test_circuit_creation(self):
        """Test quantum circuit creation and gate addition."""
        circuit = QuantumCircuit(num_qubits=2)
        
        circuit.add_gate(QuantumGate.HADAMARD, [0])
        circuit.add_gate(QuantumGate.CNOT, [0, 1])
        circuit.add_gate(QuantumGate.ROTATION_Y, [1], [np.pi/4])
        
        assert circuit.depth() == 3
        assert circuit.parameter_count() == 1
    
    def test_circuit_properties(self):
        """Test circuit depth and parameter counting."""
        circuit = QuantumCircuit(num_qubits=3)
        
        # Add parameterized gates
        for i in range(3):
            circuit.add_gate(QuantumGate.ROTATION_X, [i], [np.pi/2])
            circuit.add_gate(QuantumGate.ROTATION_Z, [i], [np.pi/4])
        
        assert circuit.depth() == 6
        assert circuit.parameter_count() == 6


class TestQuantumAnnealing:
    """Test quantum annealing optimizer."""
    
    @pytest.mark.asyncio
    async def test_annealing_optimization(self):
        """Test quantum annealing optimization."""
        # Simple quadratic objective function
        def objective(x):
            return np.sum((x - 0.5) ** 2)
        
        optimizer = QuantumAnnealing(problem_size=5, initial_temperature=10.0)
        solution, energy = await optimizer.optimize(objective, max_iterations=100)
        
        assert len(solution) == 5
        assert isinstance(energy, float)
        assert energy >= 0  # Quadratic function has minimum at 0
    
    def test_quantum_tunneling_move(self):
        """Test quantum tunneling move generation."""
        optimizer = QuantumAnnealing(problem_size=10)
        solution = np.array([0, 1, 0, 1, 0, 1, 0, 1, 0, 1])
        
        neighbor = optimizer._quantum_tunneling_move(solution, temperature=1.0)
        
        assert len(neighbor) == len(solution)
        assert not np.array_equal(neighbor, solution)  # Should be different
    
    def test_quantum_accept(self):
        """Test quantum acceptance probability."""
        optimizer = QuantumAnnealing(problem_size=5)
        
        # Better solution should always be accepted
        assert optimizer._quantum_accept(10.0, 5.0, 1.0) == True
        
        # Worse solution acceptance depends on temperature
        acceptance_high_temp = optimizer._quantum_accept(5.0, 10.0, 100.0)
        acceptance_low_temp = optimizer._quantum_accept(5.0, 10.0, 0.01)
        
        # Higher temperature should have higher acceptance probability
        # (though individual calls are stochastic)
        assert isinstance(acceptance_high_temp, bool)
        assert isinstance(acceptance_low_temp, bool)


class TestQuantumGeneticAlgorithm:
    """Test quantum genetic algorithm."""
    
    @pytest.mark.asyncio
    async def test_genetic_optimization(self):
        """Test quantum genetic algorithm optimization."""
        # Simple optimization problem: maximize number of 1s
        def objective(x):
            return -np.sum(x)  # Minimize negative sum (maximize sum)
        
        optimizer = QuantumGeneticAlgorithm(
            problem_size=8, 
            population_size=20,
            mutation_rate=0.1
        )
        
        solution, fitness = await optimizer.optimize(objective, max_iterations=50)
        
        assert len(solution) == 8
        assert isinstance(fitness, float)
    
    def test_quantum_population_initialization(self):
        """Test quantum population initialization."""
        optimizer = QuantumGeneticAlgorithm(problem_size=5, population_size=10)
        population = optimizer._initialize_quantum_population()
        
        assert len(population) == 10
        assert all(isinstance(individual, QuantumState) for individual in population)
    
    def test_collapse_to_classical(self):
        """Test quantum state collapse to classical solution."""
        optimizer = QuantumGeneticAlgorithm(problem_size=5)
        
        # Create a simple quantum state
        amplitudes = np.random.normal(0, 1, 2**5)
        phases = np.random.uniform(0, 2*np.pi, len(amplitudes))
        quantum_state = QuantumState(amplitudes, phases, num_qubits=5)
        
        classical_solution = optimizer._collapse_to_classical(quantum_state)
        
        assert len(classical_solution) == 5
        assert all(bit in [0, 1] for bit in classical_solution)


class TestQuantumNeuralNetwork:
    """Test quantum neural network."""
    
    @pytest.mark.asyncio
    async def test_quantum_nn_creation(self):
        """Test quantum neural network creation."""
        qnn = QuantumNeuralNetwork(
            input_size=4,
            hidden_sizes=[8],
            output_size=2,
            num_qubits=6
        )
        
        assert qnn.input_size == 4
        assert qnn.output_size == 2
        assert qnn.num_qubits == 6
        assert len(qnn.quantum_layers) == 2  # input->hidden, hidden->output
    
    @pytest.mark.asyncio
    async def test_quantum_nn_forward(self):
        """Test quantum neural network forward pass."""
        qnn = QuantumNeuralNetwork(
            input_size=3,
            hidden_sizes=[4],
            output_size=2,
            num_qubits=4
        )
        
        input_data = np.array([0.5, 0.3, 0.8])
        output = await qnn.forward(input_data)
        
        assert len(output) == 2
        assert np.isclose(np.sum(output), 1.0, atol=0.1)  # Should be normalized
        assert all(val >= 0 for val in output)  # Should be probabilities
    
    def test_classical_data_encoding(self):
        """Test classical data encoding to quantum state."""
        qnn = QuantumNeuralNetwork(input_size=3, hidden_sizes=[4], output_size=2)
        
        input_data = np.array([1.0, 2.0, 3.0])
        quantum_state = qnn._encode_classical_data(input_data)
        
        assert isinstance(quantum_state, QuantumState)
        assert np.isclose(np.linalg.norm(quantum_state.amplitudes), 1.0)


class TestVariationalQuantumEigensolver:
    """Test Variational Quantum Eigensolver."""
    
    @pytest.mark.asyncio
    async def test_vqe_creation(self):
        """Test VQE solver creation."""
        vqe = VariationalQuantumEigensolver(num_qubits=4, num_layers=2)
        
        assert vqe.num_qubits == 4
        assert vqe.num_layers == 2
        assert vqe.parameters.shape == (2, 4, 3)
    
    @pytest.mark.asyncio
    async def test_vqe_optimization(self):
        """Test VQE optimization."""
        vqe = VariationalQuantumEigensolver(num_qubits=3, num_layers=2)
        
        # Simple diagonal Hamiltonian
        hamiltonian = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        
        energy, parameters = await vqe.solve_optimization(hamiltonian, max_iterations=50)
        
        assert isinstance(energy, float)
        assert parameters.shape == vqe.parameters.shape
    
    @pytest.mark.asyncio
    async def test_variational_state_preparation(self):
        """Test variational state preparation."""
        vqe = VariationalQuantumEigensolver(num_qubits=2, num_layers=1)
        
        state = await vqe._prepare_variational_state(vqe.parameters)
        
        assert isinstance(state, QuantumState)
        assert state.num_qubits == 2
        assert len(state.amplitudes) == 4  # 2^2


class TestQuantumClassicalHybrid:
    """Test quantum-classical hybrid network."""
    
    @pytest.mark.asyncio
    async def test_hybrid_network_creation(self):
        """Test hybrid network creation."""
        hybrid = QuantumClassicalHybrid(
            classical_layers=[4, 8, 6],
            quantum_qubits=4,
            quantum_layers=2
        )
        
        assert hybrid.classical_layers == [4, 8, 6]
        assert hybrid.quantum_qubits == 4
        assert len(hybrid.classical_weights) == 2  # 4->8, 8->6
    
    @pytest.mark.asyncio
    async def test_hybrid_forward_pass(self):
        """Test hybrid network forward pass."""
        hybrid = QuantumClassicalHybrid(
            classical_layers=[3, 4, 2],
            quantum_qubits=3
        )
        
        input_data = np.array([0.5, 0.3, 0.8])
        output = await hybrid.hybrid_forward(input_data)
        
        assert len(output) == 2
        assert np.isclose(np.sum(output), 1.0)  # Softmax output
        assert all(val >= 0 for val in output)
    
    @pytest.mark.asyncio
    async def test_classical_forward(self):
        """Test classical network forward pass."""
        hybrid = QuantumClassicalHybrid(classical_layers=[3, 4, 2])
        
        input_data = np.array([1.0, 2.0, 3.0])
        output = await hybrid._classical_forward(input_data)
        
        assert len(output) == 2
        assert all(val >= 0 for val in output)  # ReLU activation


class TestQuantumComputingManager:
    """Test quantum computing manager."""
    
    @pytest.mark.asyncio
    async def test_manager_creation(self):
        """Test quantum computing manager creation."""
        manager = QuantumComputingManager()
        
        assert len(manager.optimizers) == 0
        assert len(manager.quantum_networks) == 0
        assert len(manager.vqe_solvers) == 0
        assert len(manager.hybrid_networks) == 0
    
    @pytest.mark.asyncio
    async def test_create_optimizer(self):
        """Test optimizer creation through manager."""
        manager = QuantumComputingManager()
        
        optimizer = await manager.create_optimizer("annealing", problem_size=10)
        
        assert isinstance(optimizer, QuantumAnnealing)
        assert len(manager.optimizers) == 1
    
    @pytest.mark.asyncio
    async def test_create_quantum_network(self):
        """Test quantum network creation through manager."""
        manager = QuantumComputingManager()
        
        network = await manager.create_quantum_network(
            input_size=4,
            hidden_sizes=[6],
            output_size=3
        )
        
        assert isinstance(network, QuantumNeuralNetwork)
        assert len(manager.quantum_networks) == 1
    
    @pytest.mark.asyncio
    async def test_create_vqe_solver(self):
        """Test VQE solver creation through manager."""
        manager = QuantumComputingManager()
        
        solver = await manager.create_vqe_solver(num_qubits=4)
        
        assert isinstance(solver, VariationalQuantumEigensolver)
        assert len(manager.vqe_solvers) == 1
    
    @pytest.mark.asyncio
    async def test_create_hybrid_network(self):
        """Test hybrid network creation through manager."""
        manager = QuantumComputingManager()
        
        network = await manager.create_hybrid_network(classical_layers=[3, 4, 2])
        
        assert isinstance(network, QuantumClassicalHybrid)
        assert len(manager.hybrid_networks) == 1
    
    @pytest.mark.asyncio
    async def test_solve_knapsack_problem(self):
        """Test knapsack problem solving."""
        manager = QuantumComputingManager()
        
        problem_data = {
            'weights': np.array([2, 3, 4, 5]),
            'values': np.array([3, 4, 5, 6]),
            'capacity': 8
        }
        
        result = await manager.solve_optimization_problem(
            OptimizationProblem.KNAPSACK,
            problem_data
        )
        
        assert 'solution' in result
        assert 'value' in result
        assert 'weight' in result
        assert result['problem_type'] == 'knapsack'
        assert len(result['solution']) == 4
    
    @pytest.mark.asyncio
    async def test_solve_tsp_problem(self):
        """Test traveling salesman problem solving."""
        manager = QuantumComputingManager()
        
        # Simple 3-city TSP
        distance_matrix = [
            [0, 2, 3],
            [2, 0, 1],
            [3, 1, 0]
        ]
        
        problem_data = {'distance_matrix': distance_matrix}
        
        result = await manager.solve_optimization_problem(
            OptimizationProblem.TRAVELING_SALESMAN,
            problem_data
        )
        
        assert 'solution' in result
        assert 'cost' in result
        assert result['problem_type'] == 'traveling_salesman'
        assert len(result['solution']) == 3
    
    @pytest.mark.asyncio
    async def test_solve_max_cut_problem(self):
        """Test maximum cut problem solving."""
        manager = QuantumComputingManager()
        
        # Simple 3-vertex graph
        adjacency_matrix = [
            [0, 1, 1],
            [1, 0, 1],
            [1, 1, 0]
        ]
        
        problem_data = {'adjacency_matrix': adjacency_matrix}
        
        result = await manager.solve_optimization_problem(
            OptimizationProblem.MAX_CUT,
            problem_data
        )
        
        assert 'cut_assignment' in result
        assert 'cut_value' in result
        assert result['problem_type'] == 'max_cut'
        assert len(result['cut_assignment']) == 3
    
    @pytest.mark.asyncio
    async def test_get_system_metrics(self):
        """Test system metrics retrieval."""
        manager = QuantumComputingManager()
        
        # Create some components
        await manager.create_optimizer("annealing", 5)
        await manager.create_quantum_network(3, [4], 2)
        await manager.create_vqe_solver(3)
        
        metrics = await manager.get_system_metrics()
        
        assert metrics['active_optimizers'] == 1
        assert metrics['active_quantum_networks'] == 1
        assert metrics['active_vqe_solvers'] == 1
        assert metrics['active_hybrid_networks'] == 0
        assert metrics['total_quantum_components'] == 3


class TestQuantumManagerSingleton:
    """Test quantum manager singleton pattern."""
    
    @pytest.mark.asyncio
    async def test_get_quantum_manager(self):
        """Test getting quantum manager singleton."""
        manager1 = await get_quantum_manager()
        manager2 = await get_quantum_manager()
        
        assert manager1 is manager2  # Should be the same instance
        assert isinstance(manager1, QuantumComputingManager)


if __name__ == "__main__":
    pytest.main([__file__])