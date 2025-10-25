"""
Integration tests for quantum computing with ObsidianOS system.
"""

import asyncio
import numpy as np
import pytest
from unittest.mock import Mock, patch

from src.obsidian_os.core.quantum_computing import (
    get_quantum_manager, OptimizationProblem
)
from src.obsidian_os.core.system_integration import ObsidianOSIntegration


class TestQuantumIntegration:
    """Test quantum computing integration with ObsidianOS."""
    
    @pytest.mark.asyncio
    async def test_quantum_manager_initialization(self):
        """Test quantum manager initialization in system startup."""
        integration = ObsidianOSIntegration()
        
        # Mock the dependencies to avoid full system startup
        with patch.object(integration, '_startup_phase_security', return_value=True), \
             patch.object(integration, '_startup_phase_specialized', return_value=True), \
             patch.object(integration, '_startup_phase_interface', return_value=True), \
             patch.object(integration, '_startup_phase_communication', return_value=True), \
             patch.object(integration, '_startup_phase_verification', return_value=True), \
             patch.object(integration, '_start_system_monitoring'), \
             patch.object(integration, '_setup_signal_handlers'):
            
            # Mock Super AI components
            integration.super_ai_alpha = Mock()
            integration.super_ai_alpha.startup = Mock(return_value=True)
            integration.super_ai_omega = Mock()
            integration.super_ai_omega.startup = Mock(return_value=True)
            
            success = await integration.startup_system()
            
            assert success
            assert integration.quantum_manager is not None
    
    @pytest.mark.asyncio
    async def test_quantum_health_monitoring(self):
        """Test quantum computing health monitoring integration."""
        integration = ObsidianOSIntegration()
        
        # Initialize quantum manager directly
        integration.quantum_manager = await get_quantum_manager()
        
        # Create some quantum components
        await integration.quantum_manager.create_optimizer("annealing", 5)
        await integration.quantum_manager.create_quantum_network(3, [4], 2)
        
        # Perform health check
        health_results = await integration._perform_comprehensive_health_check()
        
        assert 'quantum_computing' in health_results
        assert health_results['quantum_computing'] > 0.0
        assert health_results['quantum_computing'] <= 1.0
    
    @pytest.mark.asyncio
    async def test_quantum_optimization_through_system(self):
        """Test quantum optimization through system integration."""
        # Get quantum manager
        quantum_manager = await get_quantum_manager()
        
        # Test knapsack problem solving
        problem_data = {
            'weights': np.array([2, 3, 4, 5]),
            'values': np.array([3, 4, 5, 6]),
            'capacity': 8
        }
        
        result = await quantum_manager.solve_optimization_problem(
            OptimizationProblem.KNAPSACK,
            problem_data
        )
        
        assert 'solution' in result
        assert 'value' in result
        assert 'weight' in result
        assert result['problem_type'] == 'knapsack'
        
        # Verify solution is valid
        solution = np.array(result['solution'])
        total_weight = np.sum(solution * problem_data['weights'])
        assert total_weight <= problem_data['capacity']
    
    @pytest.mark.asyncio
    async def test_quantum_neural_network_integration(self):
        """Test quantum neural network integration."""
        quantum_manager = await get_quantum_manager()
        
        # Create quantum neural network
        qnn = await quantum_manager.create_quantum_network(
            input_size=4,
            hidden_sizes=[6],
            output_size=3,
            num_qubits=5
        )
        
        # Test inference
        input_data = np.array([0.5, 0.3, 0.8, 0.2])
        output = await qnn.forward(input_data)
        
        assert len(output) == 3
        assert all(val >= 0 for val in output)
        assert np.isclose(np.sum(output), 1.0, atol=0.2)  # Should be approximately normalized
    
    @pytest.mark.asyncio
    async def test_quantum_vqe_integration(self):
        """Test VQE solver integration."""
        quantum_manager = await get_quantum_manager()
        
        # Create VQE solver
        vqe = await quantum_manager.create_vqe_solver(num_qubits=3)
        
        # Test optimization with simple Hamiltonian
        hamiltonian = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        
        energy, parameters = await vqe.solve_optimization(hamiltonian, max_iterations=50)
        
        assert isinstance(energy, float)
        assert parameters.shape == vqe.parameters.shape
        assert energy >= np.min(hamiltonian)  # Should be at least the minimum eigenvalue
    
    @pytest.mark.asyncio
    async def test_quantum_hybrid_network_integration(self):
        """Test quantum-classical hybrid network integration."""
        quantum_manager = await get_quantum_manager()
        
        # Create hybrid network
        hybrid = await quantum_manager.create_hybrid_network(
            classical_layers=[4, 6, 3],
            quantum_qubits=4
        )
        
        # Test forward pass
        input_data = np.array([1.0, 0.5, 0.0, 0.8])
        output = await hybrid.hybrid_forward(input_data)
        
        assert len(output) == 3
        assert np.isclose(np.sum(output), 1.0)  # Softmax output
        assert all(val >= 0 for val in output)
    
    @pytest.mark.asyncio
    async def test_quantum_system_metrics(self):
        """Test quantum system metrics collection."""
        quantum_manager = await get_quantum_manager()
        
        # Get initial metrics
        initial_metrics = await quantum_manager.get_system_metrics()
        
        # Create various quantum components
        await quantum_manager.create_optimizer("annealing", 10)
        await quantum_manager.create_optimizer("genetic", 8)
        await quantum_manager.create_quantum_network(5, [8], 3)
        await quantum_manager.create_vqe_solver(4)
        await quantum_manager.create_hybrid_network([6, 8, 4])
        
        # Get final metrics
        final_metrics = await quantum_manager.get_system_metrics()
        
        # Check that components were added
        assert final_metrics['active_optimizers'] == initial_metrics['active_optimizers'] + 2
        assert final_metrics['active_quantum_networks'] == initial_metrics['active_quantum_networks'] + 1
        assert final_metrics['active_vqe_solvers'] == initial_metrics['active_vqe_solvers'] + 1
        assert final_metrics['active_hybrid_networks'] == initial_metrics['active_hybrid_networks'] + 1
        assert final_metrics['total_quantum_components'] == initial_metrics['total_quantum_components'] + 5
    
    @pytest.mark.asyncio
    async def test_quantum_performance_benchmarks(self):
        """Test quantum computing performance benchmarks."""
        quantum_manager = await get_quantum_manager()
        
        # Benchmark optimizer creation
        import time
        
        start_time = time.time()
        optimizer = await quantum_manager.create_optimizer("annealing", 20)
        creation_time = time.time() - start_time
        
        assert creation_time < 1.0  # Should create quickly
        
        # Benchmark simple optimization
        def simple_objective(x):
            return np.sum(x ** 2)
        
        start_time = time.time()
        solution, cost = await optimizer.optimize(simple_objective, max_iterations=50)
        optimization_time = time.time() - start_time
        
        assert optimization_time < 10.0  # Should complete reasonably quickly
        assert len(solution) == 20
        assert isinstance(float(cost), float)  # Convert to ensure it's a float type
    
    @pytest.mark.asyncio
    async def test_quantum_error_handling(self):
        """Test quantum computing error handling."""
        quantum_manager = await get_quantum_manager()
        
        # Test invalid optimizer type
        with pytest.raises(ValueError):
            await quantum_manager.create_optimizer("invalid_type", 10)
        
        # Test invalid problem type
        with pytest.raises(ValueError):
            await quantum_manager.solve_optimization_problem(
                "invalid_problem",  # This should cause an error
                {}
            )
    
    @pytest.mark.asyncio
    async def test_quantum_concurrent_operations(self):
        """Test concurrent quantum operations."""
        quantum_manager = await get_quantum_manager()
        
        # Create multiple components concurrently
        tasks = [
            quantum_manager.create_optimizer("annealing", 5),
            quantum_manager.create_optimizer("genetic", 8),
            quantum_manager.create_quantum_network(4, [6], 2),
            quantum_manager.create_vqe_solver(3),
            quantum_manager.create_hybrid_network([3, 4, 2])
        ]
        
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 5
        assert all(result is not None for result in results)
        
        # Verify all components were created
        metrics = await quantum_manager.get_system_metrics()
        assert metrics['total_quantum_components'] >= 5


if __name__ == "__main__":
    pytest.main([__file__])