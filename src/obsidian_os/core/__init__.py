"""
Core ObsidianOS components.

This module provides the core system components including evolution pipeline,
attestation and rollout systems, and golden image recovery capabilities.
"""

from .evolution_pipeline import (
    EvolutionPipelineManager,
    SandboxedEnvironment,
    NeuralArchitectureSearch,
    KnowledgeDistillationPipeline,
    MetaLearningSystem,
    ContinualLearningSystem,
    EvolutionStage,
    SafetyConstraint,
    ModelCandidate,
    EvolutionExperiment
)

from .attestation_rollout import (
    CryptographicAttestationSystem,
    GradualRolloutSystem,
    ExplainabilityLogger,
    ModelAttestation,
    RolloutPlan,
    RolloutStage,
    AttestationLevel,
    PerformanceDegradation,
    ExplainabilityLog
)

from .golden_image_recovery import (
    GoldenImageManager,
    RollbackSnapshotManager,
    SystemRecoveryManager,
    ImmutableAuditTrail,
    ExternalAuditInterface,
    SystemSnapshot,
    RecoveryOperation,
    AuditEvent,
    SnapshotType,
    RecoveryStatus,
    AuditEventType
)

__all__ = [
    # Evolution Pipeline
    'EvolutionPipelineManager',
    'SandboxedEnvironment',
    'NeuralArchitectureSearch',
    'KnowledgeDistillationPipeline',
    'MetaLearningSystem',
    'ContinualLearningSystem',
    'EvolutionStage',
    'SafetyConstraint',
    'ModelCandidate',
    'EvolutionExperiment',
    
    # Attestation and Rollout
    'CryptographicAttestationSystem',
    'GradualRolloutSystem',
    'ExplainabilityLogger',
    'ModelAttestation',
    'RolloutPlan',
    'RolloutStage',
    'AttestationLevel',
    'PerformanceDegradation',
    'ExplainabilityLog',
    
    # Golden Image Recovery
    'GoldenImageManager',
    'RollbackSnapshotManager',
    'SystemRecoveryManager',
    'ImmutableAuditTrail',
    'ExternalAuditInterface',
    'SystemSnapshot',
    'RecoveryOperation',
    'AuditEvent',
    'SnapshotType',
    'RecoveryStatus',
    'AuditEventType'
]