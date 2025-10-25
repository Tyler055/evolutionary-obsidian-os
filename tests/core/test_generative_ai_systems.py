"""
Tests for Generative AI Systems

Tests the functionality of diffusion models, GANs, VAEs, and creative AI systems.
"""

import pytest
import torch
import numpy as np
import asyncio
from pathlib import Path
import tempfile
import shutil

from src.obsidian_os.core.generative_ai_systems import (
    GenerativeConfig,
    DiffusionModel,
    GenerativeAdversarialNetwork,
    VariationalAutoencoder,
    CreativeAISystem,
    GenerativeAIManager
)
from src.obsidian_os.core.config import SystemConfig


@pytest.fixture
def config():
    """Create test configuration"""
    return GenerativeConfig(
        diffusion_steps=100,  # Reduced for testing
        gan_latent_dim=32,
        vae_latent_dim=16,
        creativity_threshold=0.5,
        generation_batch_size=4,
        max_generation_time=10.0
    )


@pytest.fixture
def sample_data():
    """Create sample training data"""
    return torch.randn(50, 784)  # Small dataset for testing


@pytest.fixture
def temp_dir():
    """Create temporary directory for model saving/loading"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


class TestDiffusionModel:
    """Test diffusion model functionality"""
    
    def test_initialization(self, config):
        """Test diffusion model initialization"""
        model = DiffusionModel(config, input_dim=784)
        
        assert model.input_dim == 784
        assert model.timesteps == config.diffusion_steps
        assert model.model is not None
        assert len(model.betas) == config.diffusion_steps
    
    def test_noise_schedule(self, config):
        """Test noise schedule properties"""
        model = DiffusionModel(config, input_dim=784)
        
        # Check beta schedule
        assert torch.all(model.betas > 0)
        assert torch.all(model.betas < 1)
        assert model.betas[0] < model.betas[-1]  # Increasing schedule
        
        # Check alpha properties
        assert torch.all(model.alphas > 0)
        assert torch.all(model.alphas < 1)
        assert torch.all(model.alphas_cumprod > 0)
    
    def test_add_noise(self, config, sample_data):
        """Test noise addition process"""
        model = DiffusionModel(config, input_dim=784)
        
        batch = sample_data[:4]
        t = torch.randint(0, model.timesteps, (batch.shape[0],))
        
        noisy_x, noise = model.add_noise(batch, t)
        
        assert noisy_x.shape == batch.shape
        assert noise.shape == batch.shape
        assert not torch.allclose(noisy_x, batch)  # Should be different due to noise
    
    @pytest.mark.asyncio
    async def test_generation(self, config):
        """Test sample generation"""
        model = DiffusionModel(config, input_dim=784)
        
        generated = await model.generate(num_samples=2)
        
        assert generated.shape == (2, 784)
        assert torch.isfinite(generated).all()
    
    @pytest.mark.asyncio
    async def test_training_step(self, config, sample_data):
        """Test training step"""
        model = DiffusionModel(config, input_dim=784)
        
        batch = sample_data[:4]
        losses = await model.train_step(batch)
        
        assert "diffusion_loss" in losses
        assert isinstance(losses["diffusion_loss"], float)
        assert losses["diffusion_loss"] >= 0
    
    def test_model_persistence(self, config, temp_dir):
        """Test model saving and loading"""
        model = DiffusionModel(config, input_dim=784)
        
        # Save model
        save_path = temp_dir / "diffusion_test.pt"
        model.save_model(save_path)
        assert save_path.exists()
        
        # Load model
        new_model = DiffusionModel(config, input_dim=784)
        new_model.load_model(save_path)
        assert new_model.is_trained


class TestGenerativeAdversarialNetwork:
    """Test GAN functionality"""
    
    def test_initialization(self, config):
        """Test GAN initialization"""
        gan = GenerativeAdversarialNetwork(config, input_dim=784)
        
        assert gan.input_dim == 784
        assert gan.latent_dim == config.gan_latent_dim
        assert gan.generator is not None
        assert gan.discriminator is not None
    
    @pytest.mark.asyncio
    async def test_generation(self, config):
        """Test GAN generation"""
        gan = GenerativeAdversarialNetwork(config, input_dim=784)
        
        generated = await gan.generate(num_samples=3)
        
        assert generated.shape == (3, 784)
        assert torch.isfinite(generated).all()
        assert torch.all(generated >= -1) and torch.all(generated <= 1)  # Tanh output
    
    @pytest.mark.asyncio
    async def test_training_step(self, config, sample_data):
        """Test GAN training step"""
        gan = GenerativeAdversarialNetwork(config, input_dim=784)
        
        batch = sample_data[:4]
        losses = await gan.train_step(batch)
        
        assert "generator_loss" in losses
        assert "discriminator_loss" in losses
        assert isinstance(losses["generator_loss"], float)
        assert isinstance(losses["discriminator_loss"], float)
    
    def test_model_persistence(self, config, temp_dir):
        """Test GAN model saving and loading"""
        gan = GenerativeAdversarialNetwork(config, input_dim=784)
        
        # Save model
        save_path = temp_dir / "gan_test.pt"
        gan.save_model(save_path)
        assert save_path.exists()
        
        # Load model
        new_gan = GenerativeAdversarialNetwork(config, input_dim=784)
        new_gan.load_model(save_path)
        assert new_gan.is_trained


class TestVariationalAutoencoder:
    """Test VAE functionality"""
    
    def test_initialization(self, config):
        """Test VAE initialization"""
        vae = VariationalAutoencoder(config, input_dim=784)
        
        assert vae.input_dim == 784
        assert vae.latent_dim == config.vae_latent_dim
        assert vae.encoder is not None
        assert vae.decoder is not None
    
    def test_encoding_decoding(self, config, sample_data):
        """Test VAE encoding and decoding"""
        vae = VariationalAutoencoder(config, input_dim=784)
        
        batch = sample_data[:2]
        
        # Test encoding
        mu, logvar = vae.encode(batch)
        assert mu.shape == (2, config.vae_latent_dim)
        assert logvar.shape == (2, config.vae_latent_dim)
        
        # Test reparameterization
        z = vae.reparameterize(mu, logvar)
        assert z.shape == (2, config.vae_latent_dim)
        
        # Test decoding
        reconstructed = vae.decode(z)
        assert reconstructed.shape == batch.shape
    
    def test_latent_interpolation(self, config):
        """Test latent space interpolation"""
        vae = VariationalAutoencoder(config, input_dim=784)
        
        z1 = torch.randn(1, config.vae_latent_dim)
        z2 = torch.randn(1, config.vae_latent_dim)
        
        interpolated = vae.interpolate_latent(z1, z2, steps=5)
        
        assert interpolated.shape == (5, 1, config.vae_latent_dim)
        assert torch.allclose(interpolated[0], z1)
        assert torch.allclose(interpolated[-1], z2)
    
    @pytest.mark.asyncio
    async def test_generation(self, config):
        """Test VAE generation"""
        vae = VariationalAutoencoder(config, input_dim=784)
        
        generated = await vae.generate(num_samples=3)
        
        assert generated.shape == (3, 784)
        assert torch.isfinite(generated).all()
    
    @pytest.mark.asyncio
    async def test_training_step(self, config, sample_data):
        """Test VAE training step"""
        vae = VariationalAutoencoder(config, input_dim=784)
        
        batch = sample_data[:4]
        losses = await vae.train_step(batch)
        
        assert "vae_total_loss" in losses
        assert "reconstruction_loss" in losses
        assert "kl_divergence" in losses
        assert all(isinstance(v, float) for v in losses.values())


class TestCreativeAISystem:
    """Test creative AI system functionality"""
    
    @pytest.mark.asyncio
    async def test_initialization(self, config):
        """Test creative AI system initialization"""
        creative_ai = CreativeAISystem(config)
        
        await creative_ai.initialize_models(input_dim=784)
        
        assert creative_ai.diffusion_model is not None
        assert creative_ai.gan_model is not None
        assert creative_ai.vae_model is not None
        assert len(creative_ai.creativity_modes) == 3
    
    def test_creativity_mode_setting(self, config):
        """Test creativity mode setting"""
        creative_ai = CreativeAISystem(config)
        
        # Test valid modes
        for mode in ["exploration", "exploitation", "hybrid"]:
            creative_ai.set_creativity_mode(mode)
            assert creative_ai.current_mode == mode
        
        # Test invalid mode
        with pytest.raises(ValueError):
            creative_ai.set_creativity_mode("invalid_mode")
    
    def test_novelty_calculation(self, config):
        """Test novelty score calculation"""
        creative_ai = CreativeAISystem(config)
        
        # Empty database should return 1.0
        solution = torch.randn(1, 784)
        novelty = creative_ai.calculate_novelty_score(solution)
        assert novelty == 1.0
        
        # Add solution to database
        creative_ai.solution_database.append(solution.detach().cpu().numpy())
        
        # Same solution should have low novelty
        same_novelty = creative_ai.calculate_novelty_score(solution)
        assert same_novelty < 1.0
        
        # Different solution should have higher novelty
        different_solution = torch.randn(1, 784) + 5.0
        different_novelty = creative_ai.calculate_novelty_score(different_solution)
        assert different_novelty > same_novelty
    
    @pytest.mark.asyncio
    async def test_creative_solution_generation(self, config):
        """Test creative solution generation"""
        creative_ai = CreativeAISystem(config)
        await creative_ai.initialize_models(input_dim=784)
        
        problem_context = {
            "type": "test_problem",
            "constraints": ["test_constraint"],
            "objectives": ["test_objective"]
        }
        
        solutions = await creative_ai.generate_creative_solution(
            problem_context, 
            num_candidates=3
        )
        
        assert len(solutions) == 3
        
        for solution in solutions:
            assert "solution" in solution
            assert "novelty_score" in solution
            assert "quality_score" in solution
            assert "creativity_score" in solution
            assert "generation_method" in solution
            assert "timestamp" in solution
            
            # Check score ranges
            assert 0 <= solution["novelty_score"] <= 1
            assert 0 <= solution["quality_score"] <= 1
            assert 0 <= solution["creativity_score"] <= 1
    
    @pytest.mark.asyncio
    async def test_ensemble_generation(self, config):
        """Test ensemble generation"""
        creative_ai = CreativeAISystem(config)
        await creative_ai.initialize_models(input_dim=784)
        
        problem_context = {"type": "ensemble_test"}
        
        ensemble_solution = await creative_ai.ensemble_generation(
            problem_context,
            ensemble_size=2
        )
        
        assert "solution" in ensemble_solution
        assert "generation_method" in ensemble_solution
        assert ensemble_solution["generation_method"] == "ensemble"
        assert "ensemble_size" in ensemble_solution
        assert ensemble_solution["ensemble_size"] >= 0
    
    def test_creativity_statistics(self, config):
        """Test creativity statistics"""
        creative_ai = CreativeAISystem(config)
        
        stats = creative_ai.get_creativity_statistics()
        
        assert "total_solutions_generated" in stats
        assert "current_creativity_mode" in stats
        assert "novelty_threshold" in stats
        assert "available_models" in stats
        assert "database_size" in stats


class TestGenerativeAIManager:
    """Test generative AI manager functionality"""
    
    @pytest.mark.asyncio
    async def test_initialization(self):
        """Test manager initialization"""
        system_config = SystemConfig()
        manager = GenerativeAIManager(system_config)
        
        assert not manager.is_initialized
        
        await manager.initialize(input_dim=784)
        
        assert manager.is_initialized
        assert len(manager.models) == 4  # diffusion, gan, vae, creative
    
    @pytest.mark.asyncio
    async def test_content_generation(self):
        """Test content generation through manager"""
        system_config = SystemConfig()
        manager = GenerativeAIManager(system_config)
        await manager.initialize(input_dim=784)
        
        # Test different content types
        content_types = ["diffusion", "gan", "vae"]
        
        for content_type in content_types:
            content = await manager.generate_content(content_type, num_samples=2)
            assert content.shape == (2, 784)
        
        # Test creative content generation
        creative_content = await manager.generate_content(
            "creative",
            problem_context={"type": "test"},
            num_candidates=2
        )
        assert len(creative_content) == 2
    
    @pytest.mark.asyncio
    async def test_model_training(self, sample_data):
        """Test model training through manager"""
        system_config = SystemConfig()
        manager = GenerativeAIManager(system_config)
        await manager.initialize(input_dim=784)
        
        # Train for a few epochs
        await manager.train_models(sample_data, epochs=5)
        
        # Should complete without errors
        assert manager.is_initialized
    
    def test_system_status(self):
        """Test system status reporting"""
        system_config = SystemConfig()
        manager = GenerativeAIManager(system_config)
        
        status = manager.get_system_status()
        
        assert "initialized" in status
        assert "models_available" in status
        assert "creative_ai_stats" in status
        assert "config" in status
        assert not status["initialized"]  # Not initialized yet
    
    @pytest.mark.asyncio
    async def test_model_persistence(self, temp_dir):
        """Test model saving and loading through manager"""
        system_config = SystemConfig()
        manager = GenerativeAIManager(system_config)
        await manager.initialize(input_dim=784)
        
        # Save models
        await manager.save_all_models(temp_dir)
        
        # Check files exist
        assert (temp_dir / "diffusion_model.pt").exists()
        assert (temp_dir / "gan_model.pt").exists()
        assert (temp_dir / "vae_model.pt").exists()
        
        # Load models in new manager
        new_manager = GenerativeAIManager(system_config)
        await new_manager.load_all_models(temp_dir)
        
        assert new_manager.is_initialized


@pytest.mark.asyncio
async def test_integration_workflow():
    """Test complete integration workflow"""
    system_config = SystemConfig()
    manager = GenerativeAIManager(system_config)
    
    # Initialize
    await manager.initialize(input_dim=784)
    
    # Generate training data
    training_data = torch.randn(100, 784)
    
    # Train models briefly
    await manager.train_models(training_data, epochs=3)
    
    # Generate content with each model
    diffusion_content = await manager.generate_content("diffusion", num_samples=1)
    gan_content = await manager.generate_content("gan", num_samples=1)
    vae_content = await manager.generate_content("vae", num_samples=1)
    
    # Generate creative solutions
    creative_solutions = await manager.generate_content(
        "creative",
        problem_context={"type": "integration_test"},
        num_candidates=2
    )
    
    # Verify all generations
    assert diffusion_content.shape == (1, 784)
    assert gan_content.shape == (1, 784)
    assert vae_content.shape == (1, 784)
    assert len(creative_solutions) == 2
    
    # Check system status
    status = manager.get_system_status()
    assert status["initialized"]
    assert len(status["models_available"]) == 4


if __name__ == "__main__":
    pytest.main([__file__])