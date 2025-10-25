"""
Integration tests for Generative AI Systems with ObsidianOS

Tests the integration of generative AI capabilities with the overall system architecture.
"""

import pytest
import asyncio
import torch
from pathlib import Path
import tempfile
import shutil

from src.obsidian_os.core.system_integration import ObsidianOSIntegration, SystemState
from src.obsidian_os.core.generative_ai_systems import GenerativeAIManager
from src.obsidian_os.core.config import SystemConfig


@pytest.fixture
def temp_dir():
    """Create temporary directory for testing"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


class TestGenerativeAIIntegration:
    """Test generative AI integration with ObsidianOS"""
    
    @pytest.mark.asyncio
    async def test_generative_ai_initialization_in_system(self):
        """Test that generative AI systems initialize properly within ObsidianOS"""
        system = ObsidianOSIntegration()
        
        # Mock the startup process for core components only
        system.system_state = SystemState.INITIALIZING
        
        # Initialize generative AI manager directly
        system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await system.generative_ai_manager.initialize(input_dim=784)
        
        # Verify initialization
        assert system.generative_ai_manager is not None
        assert system.generative_ai_manager.is_initialized
        
        # Check system status
        status = system.get_generative_ai_status()
        assert status['initialized']
        assert 'diffusion' in status['models_available']
        assert 'gan' in status['models_available']
        assert 'vae' in status['models_available']
        assert 'creative' in status['models_available']
    
    @pytest.mark.asyncio
    async def test_creative_content_generation_through_system(self):
        """Test creative content generation through system integration"""
        system = ObsidianOSIntegration()
        system.system_state = SystemState.RUNNING
        
        # Initialize generative AI manager
        system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await system.generative_ai_manager.initialize(input_dim=784)
        
        # Test different content types
        content_types = ["diffusion", "gan", "vae"]
        
        for content_type in content_types:
            response = await system.generate_creative_content(
                content_type, 
                num_samples=2
            )
            
            assert 'content' in response
            assert 'content_type' in response
            assert response['content_type'] == content_type
            assert 'generation_timestamp' in response
            assert 'system_state' in response
            
            # Verify content shape
            content = response['content']
            assert content.shape == (2, 784)
    
    @pytest.mark.asyncio
    async def test_creative_ai_solution_generation(self):
        """Test creative AI solution generation through system"""
        system = ObsidianOSIntegration()
        system.system_state = SystemState.RUNNING
        
        # Initialize generative AI manager
        system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await system.generative_ai_manager.initialize(input_dim=784)
        
        # Test creative solution generation
        problem_context = {
            "type": "optimization",
            "domain": "resource_allocation",
            "constraints": ["budget_limited", "time_bounded"],
            "objectives": ["maximize_efficiency", "minimize_cost"]
        }
        
        response = await system.generate_creative_content(
            "creative",
            problem_context=problem_context,
            num_candidates=3
        )
        
        assert 'content' in response
        assert 'content_type' in response
        assert response['content_type'] == "creative"
        
        # Verify creative solutions structure
        solutions = response['content']
        assert len(solutions) == 3
        
        for solution in solutions:
            assert 'solution' in solution
            assert 'novelty_score' in solution
            assert 'quality_score' in solution
            assert 'creativity_score' in solution
            assert 'generation_method' in solution
    
    @pytest.mark.asyncio
    async def test_system_health_includes_generative_ai(self):
        """Test that system health monitoring includes generative AI"""
        system = ObsidianOSIntegration()
        
        # Initialize generative AI manager
        system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await system.generative_ai_manager.initialize(input_dim=784)
        
        # Perform health check
        health_results = await system._perform_comprehensive_health_check()
        
        # Verify generative AI is included in health check
        assert 'generative_ai' in health_results
        assert isinstance(health_results['generative_ai'], float)
        assert 0.0 <= health_results['generative_ai'] <= 1.0
    
    @pytest.mark.asyncio
    async def test_error_handling_when_system_not_ready(self):
        """Test error handling when system is not ready"""
        system = ObsidianOSIntegration()
        system.system_state = SystemState.INITIALIZING  # Not running
        
        # Initialize generative AI manager
        system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await system.generative_ai_manager.initialize(input_dim=784)
        
        # Try to generate content when system not ready
        response = await system.generate_creative_content("diffusion")
        
        assert 'error' in response
        assert 'system_state' in response
        assert "not ready" in response['error'].lower()
    
    @pytest.mark.asyncio
    async def test_error_handling_when_generative_ai_not_available(self):
        """Test error handling when generative AI is not available"""
        system = ObsidianOSIntegration()
        system.system_state = SystemState.RUNNING
        # Don't initialize generative AI manager
        
        # Try to generate content without generative AI
        response = await system.generate_creative_content("diffusion")
        
        assert 'error' in response
        assert "not available" in response['error'].lower()
    
    @pytest.mark.asyncio
    async def test_generative_ai_model_training_integration(self):
        """Test model training through system integration"""
        system = ObsidianOSIntegration()
        system.system_state = SystemState.RUNNING
        
        # Initialize generative AI manager
        system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await system.generative_ai_manager.initialize(input_dim=784)
        
        # Create synthetic training data
        training_data = torch.randn(50, 784)
        
        # Train models through the manager
        await system.generative_ai_manager.train_models(training_data, epochs=3)
        
        # Verify models can still generate after training
        response = await system.generate_creative_content("diffusion", num_samples=1)
        
        assert 'content' in response
        assert response['content'].shape == (1, 784)
    
    @pytest.mark.asyncio
    async def test_generative_ai_persistence_integration(self, temp_dir):
        """Test model persistence through system integration"""
        system = ObsidianOSIntegration()
        
        # Initialize generative AI manager
        system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await system.generative_ai_manager.initialize(input_dim=784)
        
        # Save models
        models_path = temp_dir / "generative_models"
        await system.generative_ai_manager.save_all_models(models_path)
        
        # Verify files were created
        assert (models_path / "diffusion_model.pt").exists()
        assert (models_path / "gan_model.pt").exists()
        assert (models_path / "vae_model.pt").exists()
        
        # Create new system and load models
        new_system = ObsidianOSIntegration()
        new_system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await new_system.generative_ai_manager.load_all_models(models_path)
        
        # Verify loaded system can generate content
        new_system.system_state = SystemState.RUNNING
        response = await new_system.generate_creative_content("vae", num_samples=1)
        
        assert 'content' in response
        assert response['content'].shape == (1, 784)
    
    @pytest.mark.asyncio
    async def test_concurrent_content_generation(self):
        """Test concurrent content generation requests"""
        system = ObsidianOSIntegration()
        system.system_state = SystemState.RUNNING
        
        # Initialize generative AI manager
        system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await system.generative_ai_manager.initialize(input_dim=784)
        
        # Create multiple concurrent generation tasks
        tasks = []
        content_types = ["diffusion", "gan", "vae"]
        
        for content_type in content_types:
            task = system.generate_creative_content(content_type, num_samples=1)
            tasks.append(task)
        
        # Wait for all tasks to complete
        responses = await asyncio.gather(*tasks)
        
        # Verify all responses are valid
        assert len(responses) == 3
        
        for i, response in enumerate(responses):
            assert 'content' in response
            assert response['content_type'] == content_types[i]
            assert response['content'].shape == (1, 784)
    
    @pytest.mark.asyncio
    async def test_generative_ai_system_diagnostics(self):
        """Test system diagnostics include generative AI information"""
        system = ObsidianOSIntegration()
        
        # Initialize generative AI manager
        system.generative_ai_manager = GenerativeAIManager(SystemConfig())
        await system.generative_ai_manager.initialize(input_dim=784)
        
        # Get system diagnostics
        diagnostics = system.get_system_diagnostics()
        
        # Verify structure
        assert 'system_state' in diagnostics
        assert 'component_count' in diagnostics
        assert 'health_status' in diagnostics
        
        # Get generative AI specific status
        gen_ai_status = system.get_generative_ai_status()
        
        assert 'initialized' in gen_ai_status
        assert 'models_available' in gen_ai_status
        assert 'config' in gen_ai_status
        assert gen_ai_status['initialized']


@pytest.mark.asyncio
async def test_end_to_end_generative_workflow():
    """Test complete end-to-end generative AI workflow"""
    system = ObsidianOSIntegration()
    system.system_state = SystemState.RUNNING
    
    # Initialize generative AI manager
    system.generative_ai_manager = GenerativeAIManager(SystemConfig())
    await system.generative_ai_manager.initialize(input_dim=784)
    
    # Step 1: Generate training data using GAN
    gan_response = await system.generate_creative_content("gan", num_samples=10)
    training_data = gan_response['content']
    
    # Step 2: Train models on generated data
    await system.generative_ai_manager.train_models(training_data, epochs=2)
    
    # Step 3: Generate creative solutions
    problem_context = {
        "type": "design_optimization",
        "requirements": ["innovative", "efficient", "scalable"]
    }
    
    creative_response = await system.generate_creative_content(
        "creative",
        problem_context=problem_context,
        num_candidates=3
    )
    
    # Step 4: Use VAE for latent space exploration
    vae_response = await system.generate_creative_content("vae", num_samples=5)
    
    # Step 5: Generate high-quality content with diffusion
    diffusion_response = await system.generate_creative_content("diffusion", num_samples=3)
    
    # Verify all steps completed successfully
    assert 'content' in gan_response
    assert 'content' in creative_response
    assert 'content' in vae_response
    assert 'content' in diffusion_response
    
    # Verify content shapes and types
    assert gan_response['content'].shape == (10, 784)
    assert len(creative_response['content']) == 3
    assert vae_response['content'].shape == (5, 784)
    assert diffusion_response['content'].shape == (3, 784)
    
    # Verify system health after workflow
    health_results = await system._perform_comprehensive_health_check()
    assert health_results['generative_ai'] > 0.0


if __name__ == "__main__":
    pytest.main([__file__])