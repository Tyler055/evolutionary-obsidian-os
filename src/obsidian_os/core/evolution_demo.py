"""
Demonstration of the evolution pipeline system.

This script shows how to use the evolution pipeline components together
to perform safe model evolution with attestation and recovery capabilities.
"""

import asyncio
import json
import time
from typing import Dict, Any

from obsidian_os.core.evolution_pipeline import EvolutionPipelineManager, SafetyConstraint
from obsidian_os.core.attestation_rollout import (
    CryptographicAttestationSystem, 
    GradualRolloutSystem, 
    ExplainabilityLogger,
    AttestationLevel
)
from obsidian_os.core.golden_image_recovery import (
    GoldenImageManager,
    RollbackSnapshotManager,
    SystemRecoveryManager,
    ImmutableAuditTrail,
    ExternalAuditInterface,
    AuditEventType
)
from obsidian_os.security.cryptography import (
    CryptographicKeyManager, 
    MutualAttestationSystem,
    IntegrityHashTracker
)
from obsidian_os.utils.logging import get_component_logger


class EvolutionPipelineDemo:
    """Demonstration of the complete evolution pipeline system."""
    
    def __init__(self):
        self.logger = get_component_logger("evolution_demo")
        
        # Initialize core components
        self.key_manager = CryptographicKeyManager()
        self.attestation_system = MutualAttestationSystem(self.key_manager)
        self.integrity_tracker = IntegrityHashTracker(self.key_manager)
        
        # Initialize evolution pipeline
        self.evolution_manager = EvolutionPipelineManager(self.key_manager)
        
        # Initialize attestation and rollout
        self.crypto_attestation = CryptographicAttestationSystem(
            self.key_manager, self.attestation_system
        )
        self.rollout_system = GradualRolloutSystem(self.crypto_attestation)
        self.explainability_logger = ExplainabilityLogger()
        
        # Initialize recovery system
        self.golden_image_manager = GoldenImageManager(
            self.key_manager, self.integrity_tracker
        )
        self.rollback_manager = RollbackSnapshotManager(self.golden_image_manager)
        self.audit_trail = ImmutableAuditTrail(self.key_manager)
        self.recovery_manager = SystemRecoveryManager(
            self.golden_image_manager, self.rollback_manager, self.audit_trail
        )
        self.external_audit = ExternalAuditInterface(
            self.audit_trail, self.golden_image_manager, 
            self.recovery_manager, self.key_manager
        )
    
    async def run_complete_demo(self) -> None:
        """Run a complete demonstration of the evolution pipeline."""
        self.logger.info("Starting evolution pipeline demonstration")
        
        try:
            # Step 1: Initialize the pipeline
            await self._demo_pipeline_initialization()
            
            # Step 2: Create golden image baseline
            await self._demo_golden_image_creation()
            
            # Step 3: Run evolution experiment
            await self._demo_evolution_experiment()
            
            # Step 4: Demonstrate attestation and rollout
            await self._demo_attestation_rollout()
            
            # Step 5: Demonstrate recovery capabilities
            await self._demo_recovery_system()
            
            # Step 6: Demonstrate external audit
            await self._demo_external_audit()
            
            self.logger.info("Evolution pipeline demonstration completed successfully")
            
        except Exception as e:
            self.logger.error(f"Demo failed: {e}")
            raise
        finally:
            await self._cleanup_demo()
    
    async def _demo_pipeline_initialization(self) -> None:
        """Demonstrate pipeline initialization."""
        self.logger.info("=== Pipeline Initialization Demo ===")
        
        # Initialize evolution pipeline
        success = await self.evolution_manager.initialize_pipeline()
        if not success:
            raise RuntimeError("Failed to initialize evolution pipeline")
        
        self.logger.info("Evolution pipeline initialized successfully")
        
        # Log initialization event
        await self.audit_trail.log_event(
            AuditEventType.SNAPSHOT_CREATED,
            "evolution_demo",
            {
                'action': 'pipeline_initialized',
                'components': ['evolution_manager', 'attestation_system', 'recovery_system']
            }
        )
    
    async def _demo_golden_image_creation(self) -> None:
        """Demonstrate golden image creation."""
        self.logger.info("=== Golden Image Creation Demo ===")
        
        # Create initial system state
        initial_system_state = {
            'version': '1.0.0',
            'components': {
                'super_ai_alpha': {'status': 'running', 'version': '1.0.0'},
                'super_ai_omega': {'status': 'running', 'version': '1.0.0'},
                'bridger': {'status': 'running', 'version': '1.0.0'}
            },
            'configuration': {
                'security_level': 'high',
                'performance_mode': 'balanced',
                'evolution_enabled': True
            },
            'timestamp': time.time()
        }
        
        # Create golden image
        golden_image_id = await self.golden_image_manager.create_golden_image(
            "Initial system baseline",
            initial_system_state,
            {'created_by': 'evolution_demo', 'purpose': 'baseline'}
        )
        
        self.logger.info(f"Created golden image: {golden_image_id}")
        
        # Verify golden image
        golden_image = self.golden_image_manager.get_active_golden_image()
        if golden_image and golden_image.is_valid():
            self.logger.info("Golden image verified successfully")
        else:
            raise RuntimeError("Golden image verification failed")
    
    async def _demo_evolution_experiment(self) -> None:
        """Demonstrate evolution experiment."""
        self.logger.info("=== Evolution Experiment Demo ===")
        
        # Create rollback snapshot before evolution
        current_state = {
            'pre_evolution_state': True,
            'timestamp': time.time(),
            'components_ready': True
        }
        
        rollback_id = await self.rollback_manager.create_rollback_snapshot(
            "Pre-evolution snapshot",
            current_state,
            {'experiment_type': 'nas_and_distillation'}
        )
        
        self.logger.info(f"Created rollback snapshot: {rollback_id}")
        
        # Configure evolution experiment
        experiment_config = {
            'enable_nas': True,
            'enable_distillation': True,
            'enable_meta_learning': True,
            'enable_continual_learning': False,  # Skip for demo
            'task_data': {
                'type': 'classification',
                'complexity': 2.0,
                'quality': 0.8,
                'size': 1000
            },
            'task_distribution': [
                {'complexity': 1.0, 'priority': 1.0},
                {'complexity': 2.0, 'priority': 0.8},
                {'complexity': 3.0, 'priority': 0.6}
            ],
            'constraints': {
                SafetyConstraint.PERFORMANCE_THRESHOLD: 0.7,
                SafetyConstraint.RESOURCE_LIMIT: 1000.0,
                SafetyConstraint.SECURITY_VALIDATION: 0.8
            }
        }
        
        # Run evolution experiment
        experiment = await self.evolution_manager.run_evolution_experiment(experiment_config)
        
        if experiment and experiment.status == "completed":
            self.logger.info(f"Evolution experiment completed: {experiment.experiment_id}")
            self.logger.info(f"Generated {len(experiment.candidates)} model candidates")
            
            if experiment.best_candidate:
                self.logger.info(f"Best candidate accuracy: {experiment.best_candidate.performance_metrics.get('accuracy', 0.0):.3f}")
        else:
            self.logger.warning("Evolution experiment failed or incomplete")
    
    async def _demo_attestation_rollout(self) -> None:
        """Demonstrate attestation and rollout system."""
        self.logger.info("=== Attestation and Rollout Demo ===")
        
        # Create a mock model for attestation
        model_data = json.dumps({
            'architecture': {'layers': 3, 'hidden_units': 128},
            'weights': 'mock_weights_data',
            'performance': {'accuracy': 0.85}
        }).encode('utf-8')
        
        # Create attestation
        attestation_id = await self.crypto_attestation.create_model_attestation(
            "demo_model_v1",
            model_data,
            AttestationLevel.ENHANCED,
            {'created_by': 'evolution_demo', 'purpose': 'rollout_demo'}
        )
        
        self.logger.info(f"Created model attestation: {attestation_id}")
        
        # Add additional signatures (simulated)
        await self.crypto_attestation.add_signature_to_attestation(
            attestation_id, "bridger", b"mock_bridger_signature_32_bytes_"
        )
        await self.crypto_attestation.add_signature_to_attestation(
            attestation_id, "super_ai_omega", b"mock_omega_signature_32_bytes__"
        )
        
        # Validate attestation
        if self.crypto_attestation.validate_attestation(attestation_id):
            self.logger.info("Model attestation validated successfully")
            
            # Start gradual rollout
            rollout_id = await self.rollout_system.start_rollout(
                "demo_model_v1",
                attestation_id,
                {
                    'stage_durations': {
                        'canary': 60,      # 1 minute for demo
                        'cohort': 120,     # 2 minutes for demo
                        'full_deployment': 0
                    }
                }
            )
            
            self.logger.info(f"Started gradual rollout: {rollout_id}")
            
            # Log explainability information
            await self.explainability_logger.log_autonomous_change(
                "model_rollout",
                "demo_model_v1",
                "Deploying improved model through gradual rollout",
                {
                    'primary_motivation': 'Performance improvement',
                    'performance_improvement': '+5% accuracy',
                    'risk_assessment': 'Low risk with gradual rollout'
                },
                {
                    'expected_performance_change': '+5% accuracy',
                    'resource_impact': 'Minimal',
                    'user_impact': 'Improved response quality'
                },
                0.85
            )
            
            # Monitor rollout for a short time
            await asyncio.sleep(5)
            
            rollout_status = self.rollout_system.get_rollout_status(rollout_id)
            if rollout_status:
                self.logger.info(f"Rollout status: {rollout_status['current_stage']} ({rollout_status['traffic_percentage']:.1%} traffic)")
        else:
            self.logger.error("Model attestation validation failed")
    
    async def _demo_recovery_system(self) -> None:
        """Demonstrate recovery system capabilities."""
        self.logger.info("=== Recovery System Demo ===")
        
        # Simulate a system issue requiring recovery
        self.logger.info("Simulating system issue requiring recovery...")
        
        # Initiate recovery to golden image
        recovery_id = await self.recovery_manager.initiate_recovery_to_golden_image(
            initiated_by="evolution_demo"
        )
        
        self.logger.info(f"Initiated recovery operation: {recovery_id}")
        
        # Monitor recovery progress
        for _ in range(10):  # Check for up to 10 seconds
            await asyncio.sleep(1)
            
            recovery_status = self.recovery_manager.get_recovery_status(recovery_id)
            if recovery_status:
                self.logger.info(f"Recovery progress: {recovery_status['progress_percentage']:.1f}% ({recovery_status['status']})")
                
                if recovery_status['status'] in ['completed', 'failed']:
                    break
        
        # Check final status
        final_status = self.recovery_manager.get_recovery_status(recovery_id)
        if final_status and final_status['status'] == 'completed':
            self.logger.info("Recovery completed successfully")
        else:
            self.logger.warning("Recovery did not complete as expected")
    
    async def _demo_external_audit(self) -> None:
        """Demonstrate external audit interface."""
        self.logger.info("=== External Audit Demo ===")
        
        # Create audit session
        auditor_credentials = {
            'certificate': 'mock_certificate',
            'signature': 'mock_signature',
            'timestamp': time.time()
        }
        
        session_id = await self.external_audit.create_audit_session(
            "auditor_demo_001",
            auditor_credentials
        )
        
        self.logger.info(f"Created audit session: {session_id}")
        
        try:
            # Generate audit report
            audit_report = await self.external_audit.get_audit_report(session_id)
            self.logger.info(f"Generated audit report with {audit_report['total_events']} events")
            
            # Get recovery history
            recovery_history = await self.external_audit.get_recovery_history(session_id)
            self.logger.info(f"Retrieved recovery history with {len(recovery_history)} operations")
            
            # Get system snapshots info
            snapshots_info = await self.external_audit.get_system_snapshots_info(session_id)
            self.logger.info(f"Retrieved snapshots info: {snapshots_info['summary']['total_golden_images']} golden images, {snapshots_info['summary']['total_rollback_snapshots']} rollback snapshots")
            
            # Verify system integrity
            integrity_results = await self.external_audit.verify_system_integrity(session_id)
            self.logger.info(f"System integrity verification: {integrity_results['integrity_status']} (score: {integrity_results['overall_integrity_score']:.2f})")
            
        finally:
            # Close audit session
            await self.external_audit.close_audit_session(session_id)
            self.logger.info("Closed audit session")
    
    async def _cleanup_demo(self) -> None:
        """Clean up demo resources."""
        self.logger.info("=== Demo Cleanup ===")
        
        try:
            # Shutdown rollout system
            await self.rollout_system.shutdown()
            
            # Cleanup evolution pipeline
            await self.evolution_manager.cleanup_pipeline()
            
            self.logger.info("Demo cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Cleanup error: {e}")


async def main():
    """Run the evolution pipeline demonstration."""
    demo = EvolutionPipelineDemo()
    await demo.run_complete_demo()


if __name__ == "__main__":
    asyncio.run(main())