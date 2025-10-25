"""
Generative AI Systems Demo

Demonstrates the capabilities of the advanced generative AI systems including:
- Diffusion models for high-quality content generation
- GANs for data augmentation
- VAEs for latent space exploration
- Creative AI systems for novel solution generation
"""

import asyncio
import torch
import numpy as np
# import matplotlib.pyplot as plt  # Optional dependency
from pathlib import Path
import logging

from ..core.generative_ai_systems import (
    GenerativeAIManager,
    GenerativeConfig,
    DiffusionModel,
    GenerativeAdversarialNetwork,
    VariationalAutoencoder,
    CreativeAISystem
)
from ..core.config import SystemConfig
from ..utils.logging import get_component_logger


class GenerativeAIDemo:
    """Demo class for generative AI systems"""
    
    def __init__(self):
        self.logger = get_component_logger(self.__class__.__name__)
        self.system_config = SystemConfig()
        self.manager = GenerativeAIManager(self.system_config)
        
    async def run_demo(self):
        """Run complete generative AI demo"""
        self.logger.info("Starting Generative AI Systems Demo...")
        
        try:
            # Initialize the manager
            await self.manager.initialize(input_dim=784)  # MNIST-like data
            
            # Generate synthetic training data
            training_data = self._generate_synthetic_data()
            
            # Demo each component
            await self._demo_diffusion_model(training_data)
            await self._demo_gan_model(training_data)
            await self._demo_vae_model(training_data)
            await self._demo_creative_ai_system()
            await self._demo_ensemble_generation()
            
            # Show system status
            self._show_system_status()
            
            self.logger.info("Generative AI Demo completed successfully!")
            
        except Exception as e:
            self.logger.error(f"Demo failed: {e}")
            raise
    
    def _generate_synthetic_data(self, num_samples: int = 1000) -> torch.Tensor:
        """Generate synthetic training data for demo"""
        self.logger.info("Generating synthetic training data...")
        
        # Create simple 2D Gaussian mixture data
        data = []
        
        # Generate multiple clusters
        centers = [(0.2, 0.2), (0.8, 0.2), (0.5, 0.8), (0.2, 0.8)]
        samples_per_cluster = num_samples // len(centers)
        
        for center in centers:
            cluster_data = np.random.multivariate_normal(
                center, 
                [[0.05, 0], [0, 0.05]], 
                samples_per_cluster
            )
            data.append(cluster_data)
        
        # Flatten and pad to 784 dimensions (28x28 image-like)
        data = np.vstack(data)
        padded_data = np.zeros((data.shape[0], 784))
        padded_data[:, :2] = data
        
        # Add some structure to make it more interesting
        for i in range(data.shape[0]):
            # Create simple patterns
            pattern = np.sin(np.linspace(0, 4*np.pi, 782)) * 0.1
            padded_data[i, 2:] = pattern + np.random.normal(0, 0.01, 782)
        
        return torch.tensor(padded_data, dtype=torch.float32)
    
    async def _demo_diffusion_model(self, training_data: torch.Tensor):
        """Demo diffusion model capabilities"""
        self.logger.info("=== Diffusion Model Demo ===")
        
        diffusion_model = self.manager.models["diffusion"]
        
        # Train for a few steps
        self.logger.info("Training diffusion model...")
        for epoch in range(10):
            batch = training_data[torch.randperm(training_data.size(0))[:32]]
            losses = await diffusion_model.train_step(batch)
            if epoch % 5 == 0:
                self.logger.info(f"Epoch {epoch}: {losses}")
        
        # Generate samples
        self.logger.info("Generating samples with diffusion model...")
        generated_samples = await diffusion_model.generate(num_samples=5)
        
        self.logger.info(f"Generated {generated_samples.shape[0]} samples")
        self.logger.info(f"Sample statistics - Mean: {generated_samples.mean().item():.4f}, "
                        f"Std: {generated_samples.std().item():.4f}")
    
    async def _demo_gan_model(self, training_data: torch.Tensor):
        """Demo GAN model capabilities"""
        self.logger.info("=== GAN Model Demo ===")
        
        gan_model = self.manager.models["gan"]
        
        # Train for a few steps
        self.logger.info("Training GAN model...")
        for epoch in range(20):
            batch = training_data[torch.randperm(training_data.size(0))[:32]]
            losses = await gan_model.train_step(batch)
            if epoch % 10 == 0:
                self.logger.info(f"Epoch {epoch}: {losses}")
        
        # Generate samples
        self.logger.info("Generating samples with GAN...")
        generated_samples = await gan_model.generate(num_samples=5)
        
        self.logger.info(f"Generated {generated_samples.shape[0]} samples")
        self.logger.info(f"Sample statistics - Mean: {generated_samples.mean().item():.4f}, "
                        f"Std: {generated_samples.std().item():.4f}")
        
        # Demo data augmentation
        self.logger.info("Demonstrating data augmentation...")
        augmented_data = await gan_model.generate(num_samples=100)
        self.logger.info(f"Generated {augmented_data.shape[0]} augmented samples")
    
    async def _demo_vae_model(self, training_data: torch.Tensor):
        """Demo VAE model capabilities"""
        self.logger.info("=== VAE Model Demo ===")
        
        vae_model = self.manager.models["vae"]
        
        # Train for a few steps
        self.logger.info("Training VAE model...")
        for epoch in range(15):
            batch = training_data[torch.randperm(training_data.size(0))[:32]]
            losses = await vae_model.train_step(batch)
            if epoch % 7 == 0:
                self.logger.info(f"Epoch {epoch}: {losses}")
        
        # Generate samples
        self.logger.info("Generating samples with VAE...")
        generated_samples = await vae_model.generate(num_samples=5)
        
        self.logger.info(f"Generated {generated_samples.shape[0]} samples")
        
        # Demo latent space exploration
        self.logger.info("Exploring latent space...")
        
        # Encode some training samples
        sample_batch = training_data[:2]
        mu1, logvar1 = vae_model.encode(sample_batch[0:1])
        mu2, logvar2 = vae_model.encode(sample_batch[1:2])
        
        # Interpolate in latent space
        interpolated_codes = vae_model.interpolate_latent(mu1, mu2, steps=5)
        interpolated_samples = []
        
        for code in interpolated_codes:
            sample = await vae_model.generate(latent_code=code.unsqueeze(0))
            interpolated_samples.append(sample)
        
        self.logger.info(f"Generated {len(interpolated_samples)} interpolated samples")
    
    async def _demo_creative_ai_system(self):
        """Demo creative AI system capabilities"""
        self.logger.info("=== Creative AI System Demo ===")
        
        creative_ai = self.manager.models["creative"]
        
        # Test different creativity modes
        modes = ["exploration", "exploitation", "hybrid"]
        
        for mode in modes:
            self.logger.info(f"Testing creativity mode: {mode}")
            creative_ai.set_creativity_mode(mode)
            
            # Define a sample problem context
            problem_context = {
                "type": "optimization",
                "constraints": ["positive_values", "bounded_range"],
                "objectives": ["minimize_cost", "maximize_efficiency"],
                "domain": "resource_allocation"
            }
            
            # Generate creative solutions
            solutions = await creative_ai.generate_creative_solution(
                problem_context, 
                num_candidates=3
            )
            
            self.logger.info(f"Generated {len(solutions)} solutions in {mode} mode")
            for i, sol in enumerate(solutions):
                self.logger.info(f"  Solution {i+1}: Creativity={sol['creativity_score']:.3f}, "
                               f"Novelty={sol['novelty_score']:.3f}, "
                               f"Quality={sol['quality_score']:.3f}")
        
        # Show creativity statistics
        stats = creative_ai.get_creativity_statistics()
        self.logger.info(f"Creative AI Statistics: {stats}")
    
    async def _demo_ensemble_generation(self):
        """Demo ensemble generation capabilities"""
        self.logger.info("=== Ensemble Generation Demo ===")
        
        creative_ai = self.manager.models["creative"]
        
        problem_context = {
            "type": "design",
            "requirements": ["innovative", "practical", "efficient"],
            "constraints": ["resource_limited", "time_bounded"]
        }
        
        # Generate ensemble solution
        ensemble_solution = await creative_ai.ensemble_generation(
            problem_context,
            ensemble_size=2
        )
        
        self.logger.info("Ensemble solution generated:")
        self.logger.info(f"  Method: {ensemble_solution['generation_method']}")
        self.logger.info(f"  Ensemble Score: {ensemble_solution['ensemble_score']:.3f}")
        self.logger.info(f"  Novelty: {ensemble_solution['novelty_score']:.3f}")
        self.logger.info(f"  Quality: {ensemble_solution['quality_score']:.3f}")
        self.logger.info(f"  Ensemble Size: {ensemble_solution['ensemble_size']}")
    
    def _show_system_status(self):
        """Show system status and statistics"""
        self.logger.info("=== System Status ===")
        
        status = self.manager.get_system_status()
        
        self.logger.info(f"Initialized: {status['initialized']}")
        self.logger.info(f"Available Models: {status['models_available']}")
        self.logger.info(f"Configuration: {status['config']}")
        
        if status['creative_ai_stats']:
            stats = status['creative_ai_stats']
            self.logger.info(f"Creative AI Statistics:")
            self.logger.info(f"  Total Solutions: {stats['total_solutions_generated']}")
            self.logger.info(f"  Current Mode: {stats['current_creativity_mode']}")
            self.logger.info(f"  Database Size: {stats['database_size']}")
    
    async def demo_model_persistence(self):
        """Demo model saving and loading"""
        self.logger.info("=== Model Persistence Demo ===")
        
        # Create models directory
        models_dir = Path("models/generative_ai")
        models_dir.mkdir(parents=True, exist_ok=True)
        
        # Save models
        self.logger.info("Saving models...")
        await self.manager.save_all_models(models_dir)
        
        # Create new manager and load models
        self.logger.info("Loading models in new manager...")
        new_manager = GenerativeAIManager(self.system_config)
        await new_manager.load_all_models(models_dir)
        
        # Test loaded models
        self.logger.info("Testing loaded models...")
        test_generation = await new_manager.generate_content("diffusion", num_samples=1)
        self.logger.info(f"Loaded diffusion model generated sample with shape: {test_generation.shape}")
        
        self.logger.info("Model persistence demo completed")


async def run_generative_ai_demo():
    """Run the complete generative AI demo"""
    demo = GenerativeAIDemo()
    
    try:
        await demo.run_demo()
        await demo.demo_model_persistence()
        
    except Exception as e:
        logging.error(f"Demo failed: {e}")
        raise


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run demo
    asyncio.run(run_generative_ai_demo())