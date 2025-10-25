"""
Attestation and rollout system for ObsidianOS evolution pipeline.

Implements cryptographic signing and attestation for model changes, gradual rollout
system with canary deployment, automatic rollback triggers, and explainability
logging for all autonomous changes.
"""

import asyncio
import hashlib
import json
import os
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set
import threading
from concurrent.futures import ThreadPoolExecutor

from obsidian_os.core.config import get_config
from obsidian_os.security.cryptography import CryptographicKeyManager, KeyType, MutualAttestationSystem
from obsidian_os.utils.logging import get_component_logger


class RolloutStage(Enum):
    """Stages of the gradual rollout process."""
    PENDING = "pending"
    CANARY = "canary"
    COHORT = "cohort"
    FULL_DEPLOYMENT = "full_deployment"
    ROLLBACK = "rollback"
    COMPLETED = "completed"
    FAILED = "failed"


class AttestationLevel(Enum):
    """Levels of attestation required for different changes."""
    BASIC = "basic"          # Single component attestation
    ENHANCED = "enhanced"    # Multi-component consensus
    CRITICAL = "critical"    # External validation required


@dataclass
class ModelAttestation:
    """Cryptographic attestation for a model change."""
    attestation_id: str
    model_id: str
    model_hash: str
    attestation_level: AttestationLevel
    signatures: Dict[str, bytes] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    expires_at: Optional[float] = None
    
    def is_valid(self) -> bool:
        """Check if attestation is still valid."""
        if self.expires_at and time.time() > self.expires_at:
            return False
        return len(self.signatures) > 0
    
    def has_required_signatures(self, required_signers: Set[str]) -> bool:
        """Check if attestation has all required signatures."""
        return required_signers.issubset(set(self.signatures.keys()))


@dataclass
class RolloutPlan:
    """Plan for gradual rollout of a model change."""
    rollout_id: str
    model_id: str
    attestation_id: str
    stages: List[RolloutStage] = field(default_factory=lambda: [
        RolloutStage.CANARY, RolloutStage.COHORT, RolloutStage.FULL_DEPLOYMENT
    ])
    current_stage: RolloutStage = RolloutStage.PENDING
    stage_durations: Dict[RolloutStage, int] = field(default_factory=lambda: {
        RolloutStage.CANARY: 300,      # 5 minutes
        RolloutStage.COHORT: 1800,     # 30 minutes
        RolloutStage.FULL_DEPLOYMENT: 0  # Indefinite
    })
    traffic_percentages: Dict[RolloutStage, float] = field(default_factory=lambda: {
        RolloutStage.CANARY: 0.01,     # 1%
        RolloutStage.COHORT: 0.10,     # 10%
        RolloutStage.FULL_DEPLOYMENT: 1.0  # 100%
    })
    created_at: float = field(default_factory=time.time)
    stage_start_time: Optional[float] = None
    rollback_triggers: Dict[str, float] = field(default_factory=dict)
    
    def get_current_traffic_percentage(self) -> float:
        """Get current traffic percentage for the rollout."""
        return self.traffic_percentages.get(self.current_stage, 0.0)
    
    def should_advance_stage(self) -> bool:
        """Check if rollout should advance to next stage."""
        if not self.stage_start_time:
            return False
        
        duration = self.stage_durations.get(self.current_stage, 0)
        if duration == 0:  # Indefinite stage
            return False
        
        return time.time() - self.stage_start_time >= duration
    
    def get_next_stage(self) -> Optional[RolloutStage]:
        """Get the next stage in the rollout."""
        try:
            current_index = self.stages.index(self.current_stage)
            if current_index + 1 < len(self.stages):
                return self.stages[current_index + 1]
        except ValueError:
            pass
        return None


@dataclass
class PerformanceDegradation:
    """Represents performance degradation detection."""
    metric_name: str
    baseline_value: float
    current_value: float
    degradation_percentage: float
    threshold_exceeded: bool
    detected_at: float = field(default_factory=time.time)
    
    @property
    def severity(self) -> str:
        """Get severity level of degradation."""
        if self.degradation_percentage > 20:
            return "critical"
        elif self.degradation_percentage > 10:
            return "high"
        elif self.degradation_percentage > 5:
            return "medium"
        else:
            return "low"


@dataclass
class ExplainabilityLog:
    """Log entry for explainable autonomous changes."""
    log_id: str
    change_type: str
    model_id: str
    change_description: str
    reasoning: Dict[str, Any]
    impact_assessment: Dict[str, Any]
    confidence_score: float
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


class CryptographicAttestationSystem:
    """
    Cryptographic signing and attestation system for model changes.
    
    Provides secure attestation of model changes with multi-level validation
    and cryptographic proof of integrity.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager, attestation_system: MutualAttestationSystem):
        """
        Initialize attestation system.
        
        Args:
            key_manager: Cryptographic key manager
            attestation_system: Mutual attestation system
        """
        self.key_manager = key_manager
        self.attestation_system = attestation_system
        self.logger = get_component_logger("crypto_attestation")
        
        # Attestation storage
        self.attestations: Dict[str, ModelAttestation] = {}
        self.required_signers: Dict[AttestationLevel, Set[str]] = {
            AttestationLevel.BASIC: {"self"},
            AttestationLevel.ENHANCED: {"self", "bridger", "super_ai_omega"},
            AttestationLevel.CRITICAL: {"self", "bridger", "super_ai_omega", "external_validator"}
        }
        
        # Attestation keys
        self.attestation_key_id: Optional[str] = None
        self._initialize_attestation_keys()
    
    def _initialize_attestation_keys(self) -> None:
        """Initialize attestation keys."""
        self.attestation_key_id = self.key_manager.generate_key(
            KeyType.ATTESTATION,
            component_id=hash("attestation_system") & 0xFFFF
        )
        self.logger.info("Attestation keys initialized")
    
    async def create_model_attestation(self,
                                     model_id: str,
                                     model_data: bytes,
                                     attestation_level: AttestationLevel,
                                     metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Create cryptographic attestation for a model.
        
        Args:
            model_id: Unique model identifier
            model_data: Model data to attest
            attestation_level: Required attestation level
            metadata: Additional metadata
            
        Returns:
            Attestation ID
        """
        attestation_id = f"attest_{model_id}_{int(time.time())}"
        
        # Calculate model hash
        model_hash = hashlib.sha256(model_data).hexdigest()
        
        # Create attestation
        attestation = ModelAttestation(
            attestation_id=attestation_id,
            model_id=model_id,
            model_hash=model_hash,
            attestation_level=attestation_level,
            metadata=metadata or {},
            expires_at=time.time() + 86400  # 24 hours
        )
        
        # Self-sign the attestation
        self_signature = await self._sign_attestation(attestation)
        attestation.signatures["self"] = self_signature
        
        # Store attestation
        self.attestations[attestation_id] = attestation
        
        self.logger.info(f"Created attestation {attestation_id} for model {model_id}")
        return attestation_id
    
    async def _sign_attestation(self, attestation: ModelAttestation) -> bytes:
        """Sign an attestation with the system's attestation key."""
        if not self.attestation_key_id:
            raise ValueError("Attestation keys not initialized")
        
        attestation_key = self.key_manager.get_key(self.attestation_key_id)
        if not attestation_key:
            raise ValueError("Attestation key not found")
        
        # Create signature data
        signature_data = {
            'attestation_id': attestation.attestation_id,
            'model_id': attestation.model_id,
            'model_hash': attestation.model_hash,
            'attestation_level': attestation.attestation_level.value,
            'created_at': attestation.created_at
        }
        
        data_to_sign = json.dumps(signature_data, sort_keys=True).encode('utf-8')
        
        # Create HMAC signature
        import hmac
        signature = hmac.new(
            attestation_key.key_data,
            data_to_sign,
            hashlib.sha256
        ).digest()
        
        return signature
    
    async def add_signature_to_attestation(self,
                                         attestation_id: str,
                                         signer_id: str,
                                         signature: bytes) -> bool:
        """
        Add a signature to an existing attestation.
        
        Args:
            attestation_id: Attestation to sign
            signer_id: ID of the signing component
            signature: Cryptographic signature
            
        Returns:
            True if signature added successfully
        """
        if attestation_id not in self.attestations:
            self.logger.error(f"Attestation {attestation_id} not found")
            return False
        
        attestation = self.attestations[attestation_id]
        
        # Verify signature (simplified - in production, use proper verification)
        if await self._verify_signature(attestation, signer_id, signature):
            attestation.signatures[signer_id] = signature
            self.logger.info(f"Added signature from {signer_id} to attestation {attestation_id}")
            return True
        else:
            self.logger.error(f"Invalid signature from {signer_id} for attestation {attestation_id}")
            return False
    
    async def _verify_signature(self,
                              attestation: ModelAttestation,
                              signer_id: str,
                              signature: bytes) -> bool:
        """Verify a signature on an attestation."""
        # In production, this would verify against the signer's public key
        # For now, we'll do a simplified verification
        return len(signature) == 32  # Valid HMAC-SHA256 length
    
    def validate_attestation(self, attestation_id: str) -> bool:
        """
        Validate that an attestation meets its required signature threshold.
        
        Args:
            attestation_id: Attestation to validate
            
        Returns:
            True if attestation is valid and complete
        """
        if attestation_id not in self.attestations:
            return False
        
        attestation = self.attestations[attestation_id]
        
        # Check if attestation is still valid
        if not attestation.is_valid():
            return False
        
        # Check required signatures
        required_signers = self.required_signers.get(attestation.attestation_level, set())
        return attestation.has_required_signatures(required_signers)
    
    def get_attestation(self, attestation_id: str) -> Optional[ModelAttestation]:
        """Get an attestation by ID."""
        return self.attestations.get(attestation_id)
    
    def cleanup_expired_attestations(self) -> int:
        """Remove expired attestations."""
        expired_ids = []
        
        for attestation_id, attestation in self.attestations.items():
            if not attestation.is_valid():
                expired_ids.append(attestation_id)
        
        for attestation_id in expired_ids:
            del self.attestations[attestation_id]
        
        if expired_ids:
            self.logger.info(f"Cleaned up {len(expired_ids)} expired attestations")
        
        return len(expired_ids)


class GradualRolloutSystem:
    """
    Gradual rollout system with canary deployment and automatic progression.
    
    Manages staged deployment of model changes with traffic splitting and
    automatic advancement through deployment stages.
    """
    
    def __init__(self, attestation_system: CryptographicAttestationSystem):
        """
        Initialize gradual rollout system.
        
        Args:
            attestation_system: Cryptographic attestation system
        """
        self.attestation_system = attestation_system
        self.logger = get_component_logger("gradual_rollout")
        
        # Rollout management
        self.active_rollouts: Dict[str, RolloutPlan] = {}
        self.rollout_history: List[RolloutPlan] = []
        
        # Performance monitoring
        self.performance_baselines: Dict[str, Dict[str, float]] = {}
        self.current_metrics: Dict[str, Dict[str, float]] = {}
        
        # Rollback thresholds
        self.rollback_thresholds = {
            'accuracy_drop': 5.0,      # 5% accuracy drop
            'latency_increase': 20.0,   # 20% latency increase
            'error_rate_increase': 10.0, # 10% error rate increase
            'memory_increase': 50.0     # 50% memory increase
        }
        
        # Background monitoring task
        self._monitoring_task: Optional[asyncio.Task] = None
        self._shutdown_event = asyncio.Event()
    
    async def start_rollout(self,
                          model_id: str,
                          attestation_id: str,
                          custom_plan: Optional[Dict[str, Any]] = None) -> str:
        """
        Start a gradual rollout for an attested model.
        
        Args:
            model_id: Model to roll out
            attestation_id: Valid attestation for the model
            custom_plan: Custom rollout plan parameters
            
        Returns:
            Rollout ID
        """
        # Validate attestation
        if not self.attestation_system.validate_attestation(attestation_id):
            raise ValueError(f"Invalid or incomplete attestation: {attestation_id}")
        
        rollout_id = f"rollout_{model_id}_{int(time.time())}"
        
        # Create rollout plan
        rollout_plan = RolloutPlan(
            rollout_id=rollout_id,
            model_id=model_id,
            attestation_id=attestation_id
        )
        
        # Apply custom plan parameters
        if custom_plan:
            if 'stage_durations' in custom_plan:
                rollout_plan.stage_durations.update(custom_plan['stage_durations'])
            if 'traffic_percentages' in custom_plan:
                rollout_plan.traffic_percentages.update(custom_plan['traffic_percentages'])
            if 'rollback_triggers' in custom_plan:
                rollout_plan.rollback_triggers.update(custom_plan['rollback_triggers'])
        
        # Set baseline performance metrics
        await self._establish_performance_baseline(model_id)
        
        # Start with canary stage
        rollout_plan.current_stage = RolloutStage.CANARY
        rollout_plan.stage_start_time = time.time()
        
        # Store rollout
        self.active_rollouts[rollout_id] = rollout_plan
        
        # Start monitoring if not already running
        if not self._monitoring_task:
            self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        
        self.logger.info(f"Started rollout {rollout_id} for model {model_id} (canary: {rollout_plan.get_current_traffic_percentage():.1%})")
        return rollout_id
    
    async def _establish_performance_baseline(self, model_id: str) -> None:
        """Establish performance baseline for rollback detection."""
        # In production, this would collect actual metrics
        # For now, we'll simulate baseline metrics
        baseline_metrics = {
            'accuracy': 0.85,
            'latency_ms': 100.0,
            'error_rate': 0.02,
            'memory_mb': 512.0,
            'throughput_qps': 1000.0
        }
        
        self.performance_baselines[model_id] = baseline_metrics
        self.current_metrics[model_id] = baseline_metrics.copy()
        
        self.logger.debug(f"Established performance baseline for model {model_id}")
    
    async def _monitoring_loop(self) -> None:
        """Background monitoring loop for active rollouts."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                for rollout_id in list(self.active_rollouts.keys()):
                    await self._monitor_rollout(rollout_id)
                
                # Stop monitoring if no active rollouts
                if not self.active_rollouts:
                    break
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
        
        self._monitoring_task = None
    
    async def _monitor_rollout(self, rollout_id: str) -> None:
        """Monitor a specific rollout for progression and rollback conditions."""
        if rollout_id not in self.active_rollouts:
            return
        
        rollout_plan = self.active_rollouts[rollout_id]
        
        # Update current metrics (simulated)
        await self._update_current_metrics(rollout_plan.model_id)
        
        # Check for performance degradation
        degradation = self._detect_performance_degradation(rollout_plan.model_id)
        
        if degradation and degradation.threshold_exceeded:
            self.logger.warning(f"Performance degradation detected in rollout {rollout_id}: {degradation.metric_name}")
            await self._trigger_rollback(rollout_id, f"Performance degradation: {degradation.metric_name}")
            return
        
        # Check for stage advancement
        if rollout_plan.should_advance_stage():
            next_stage = rollout_plan.get_next_stage()
            if next_stage:
                await self._advance_rollout_stage(rollout_id, next_stage)
            else:
                await self._complete_rollout(rollout_id)
    
    async def _update_current_metrics(self, model_id: str) -> None:
        """Update current performance metrics (simulated)."""
        import random
        
        if model_id not in self.current_metrics:
            return
        
        # Simulate metric fluctuations
        current = self.current_metrics[model_id]
        
        # Add small random variations
        current['accuracy'] += random.uniform(-0.01, 0.01)
        current['latency_ms'] += random.uniform(-5, 10)
        current['error_rate'] += random.uniform(-0.001, 0.002)
        current['memory_mb'] += random.uniform(-10, 20)
        current['throughput_qps'] += random.uniform(-50, 30)
        
        # Ensure reasonable bounds
        current['accuracy'] = max(0.0, min(1.0, current['accuracy']))
        current['latency_ms'] = max(10.0, current['latency_ms'])
        current['error_rate'] = max(0.0, min(1.0, current['error_rate']))
        current['memory_mb'] = max(100.0, current['memory_mb'])
        current['throughput_qps'] = max(100.0, current['throughput_qps'])
    
    def _detect_performance_degradation(self, model_id: str) -> Optional[PerformanceDegradation]:
        """Detect performance degradation against baseline."""
        if (model_id not in self.performance_baselines or 
            model_id not in self.current_metrics):
            return None
        
        baseline = self.performance_baselines[model_id]
        current = self.current_metrics[model_id]
        
        # Check each metric for degradation
        for metric_name, threshold in self.rollback_thresholds.items():
            baseline_value = baseline.get(self._get_baseline_metric_name(metric_name))
            current_value = current.get(self._get_baseline_metric_name(metric_name))
            
            if baseline_value is None or current_value is None:
                continue
            
            # Calculate degradation percentage
            if metric_name in ['accuracy_drop']:
                # For accuracy, degradation is a decrease
                degradation_pct = ((baseline_value - current_value) / baseline_value) * 100
            else:
                # For latency, error rate, memory - degradation is an increase
                degradation_pct = ((current_value - baseline_value) / baseline_value) * 100
            
            if degradation_pct > threshold:
                return PerformanceDegradation(
                    metric_name=metric_name,
                    baseline_value=baseline_value,
                    current_value=current_value,
                    degradation_percentage=degradation_pct,
                    threshold_exceeded=True
                )
        
        return None
    
    def _get_baseline_metric_name(self, threshold_name: str) -> str:
        """Map threshold names to baseline metric names."""
        mapping = {
            'accuracy_drop': 'accuracy',
            'latency_increase': 'latency_ms',
            'error_rate_increase': 'error_rate',
            'memory_increase': 'memory_mb'
        }
        return mapping.get(threshold_name, threshold_name)
    
    async def _advance_rollout_stage(self, rollout_id: str, next_stage: RolloutStage) -> None:
        """Advance rollout to the next stage."""
        rollout_plan = self.active_rollouts[rollout_id]
        previous_stage = rollout_plan.current_stage
        
        rollout_plan.current_stage = next_stage
        rollout_plan.stage_start_time = time.time()
        
        traffic_pct = rollout_plan.get_current_traffic_percentage()
        
        self.logger.info(f"Advanced rollout {rollout_id} from {previous_stage.value} to {next_stage.value} (traffic: {traffic_pct:.1%})")
    
    async def _trigger_rollback(self, rollout_id: str, reason: str) -> None:
        """Trigger automatic rollback of a rollout."""
        if rollout_id not in self.active_rollouts:
            return
        
        rollout_plan = self.active_rollouts[rollout_id]
        rollout_plan.current_stage = RolloutStage.ROLLBACK
        
        # Move to history
        self.rollout_history.append(rollout_plan)
        del self.active_rollouts[rollout_id]
        
        self.logger.error(f"Triggered rollback for rollout {rollout_id}: {reason}")
    
    async def _complete_rollout(self, rollout_id: str) -> None:
        """Complete a successful rollout."""
        if rollout_id not in self.active_rollouts:
            return
        
        rollout_plan = self.active_rollouts[rollout_id]
        rollout_plan.current_stage = RolloutStage.COMPLETED
        
        # Move to history
        self.rollout_history.append(rollout_plan)
        del self.active_rollouts[rollout_id]
        
        self.logger.info(f"Completed rollout {rollout_id} successfully")
    
    def get_rollout_status(self, rollout_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a rollout."""
        # Check active rollouts
        if rollout_id in self.active_rollouts:
            rollout_plan = self.active_rollouts[rollout_id]
            return {
                'rollout_id': rollout_id,
                'model_id': rollout_plan.model_id,
                'current_stage': rollout_plan.current_stage.value,
                'traffic_percentage': rollout_plan.get_current_traffic_percentage(),
                'stage_start_time': rollout_plan.stage_start_time,
                'status': 'active'
            }
        
        # Check history
        for rollout_plan in self.rollout_history:
            if rollout_plan.rollout_id == rollout_id:
                return {
                    'rollout_id': rollout_id,
                    'model_id': rollout_plan.model_id,
                    'current_stage': rollout_plan.current_stage.value,
                    'status': 'completed' if rollout_plan.current_stage == RolloutStage.COMPLETED else 'failed'
                }
        
        return None
    
    async def shutdown(self) -> None:
        """Shutdown the rollout system."""
        self._shutdown_event.set()
        
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Gradual rollout system shutdown")


class ExplainabilityLogger:
    """
    Explainability logging system for autonomous changes.
    
    Provides comprehensive logging and reasoning capture for all autonomous
    system changes to enable audit, review, and understanding.
    """
    
    def __init__(self, log_directory: str = "explainability_logs"):
        """
        Initialize explainability logger.
        
        Args:
            log_directory: Directory to store explainability logs
        """
        self.log_directory = log_directory
        self.logger = get_component_logger("explainability_logger")
        
        # In-memory log storage
        self.logs: Dict[str, ExplainabilityLog] = {}
        self.log_index: Dict[str, List[str]] = {}  # Index by model_id
        
        # Ensure log directory exists
        os.makedirs(log_directory, exist_ok=True)
        
        # Log file handles
        self._log_files: Dict[str, Any] = {}
    
    async def log_autonomous_change(self,
                                  change_type: str,
                                  model_id: str,
                                  change_description: str,
                                  reasoning: Dict[str, Any],
                                  impact_assessment: Dict[str, Any],
                                  confidence_score: float,
                                  metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Log an autonomous change with full explainability information.
        
        Args:
            change_type: Type of change (e.g., "model_update", "architecture_change")
            model_id: ID of the affected model
            change_description: Human-readable description of the change
            reasoning: Detailed reasoning for the change
            impact_assessment: Assessment of expected impact
            confidence_score: Confidence in the change (0.0-1.0)
            metadata: Additional metadata
            
        Returns:
            Log entry ID
        """
        log_id = f"log_{change_type}_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        # Create log entry
        log_entry = ExplainabilityLog(
            log_id=log_id,
            change_type=change_type,
            model_id=model_id,
            change_description=change_description,
            reasoning=reasoning,
            impact_assessment=impact_assessment,
            confidence_score=confidence_score,
            metadata=metadata or {}
        )
        
        # Store in memory
        self.logs[log_id] = log_entry
        
        # Update index
        if model_id not in self.log_index:
            self.log_index[model_id] = []
        self.log_index[model_id].append(log_id)
        
        # Write to persistent storage
        await self._write_log_to_file(log_entry)
        
        self.logger.info(f"Logged autonomous change: {log_id} ({change_type} for {model_id})")
        return log_id
    
    async def _write_log_to_file(self, log_entry: ExplainabilityLog) -> None:
        """Write log entry to persistent file storage."""
        # Create daily log file
        date_str = time.strftime("%Y-%m-%d", time.localtime(log_entry.timestamp))
        log_file_path = os.path.join(self.log_directory, f"explainability_{date_str}.jsonl")
        
        # Serialize log entry
        log_data = {
            'log_id': log_entry.log_id,
            'change_type': log_entry.change_type,
            'model_id': log_entry.model_id,
            'change_description': log_entry.change_description,
            'reasoning': log_entry.reasoning,
            'impact_assessment': log_entry.impact_assessment,
            'confidence_score': log_entry.confidence_score,
            'timestamp': log_entry.timestamp,
            'metadata': log_entry.metadata
        }
        
        # Write to file
        try:
            with open(log_file_path, 'a') as f:
                f.write(json.dumps(log_data) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to write log to file: {e}")
    
    def get_logs_for_model(self, model_id: str) -> List[ExplainabilityLog]:
        """Get all explainability logs for a specific model."""
        log_ids = self.log_index.get(model_id, [])
        return [self.logs[log_id] for log_id in log_ids if log_id in self.logs]
    
    def get_logs_by_type(self, change_type: str) -> List[ExplainabilityLog]:
        """Get all logs of a specific change type."""
        return [log for log in self.logs.values() if log.change_type == change_type]
    
    def get_recent_logs(self, hours: int = 24) -> List[ExplainabilityLog]:
        """Get logs from the last N hours."""
        cutoff_time = time.time() - (hours * 3600)
        return [log for log in self.logs.values() if log.timestamp >= cutoff_time]
    
    def generate_change_summary(self, model_id: str) -> Dict[str, Any]:
        """Generate a summary of all changes for a model."""
        model_logs = self.get_logs_for_model(model_id)
        
        if not model_logs:
            return {'model_id': model_id, 'total_changes': 0}
        
        # Sort by timestamp
        model_logs.sort(key=lambda x: x.timestamp)
        
        # Analyze changes
        change_types = {}
        confidence_scores = []
        
        for log in model_logs:
            change_types[log.change_type] = change_types.get(log.change_type, 0) + 1
            confidence_scores.append(log.confidence_score)
        
        avg_confidence = sum(confidence_scores) / len(confidence_scores)
        
        return {
            'model_id': model_id,
            'total_changes': len(model_logs),
            'change_types': change_types,
            'average_confidence': avg_confidence,
            'first_change': model_logs[0].timestamp,
            'last_change': model_logs[-1].timestamp,
            'recent_changes': len([log for log in model_logs if log.timestamp >= time.time() - 86400])
        }
    
    def search_logs(self, 
                   query: str, 
                   change_type: Optional[str] = None,
                   model_id: Optional[str] = None,
                   min_confidence: Optional[float] = None) -> List[ExplainabilityLog]:
        """Search logs with various filters."""
        results = []
        
        for log in self.logs.values():
            # Apply filters
            if change_type and log.change_type != change_type:
                continue
            if model_id and log.model_id != model_id:
                continue
            if min_confidence and log.confidence_score < min_confidence:
                continue
            
            # Text search in description and reasoning
            if query.lower() in log.change_description.lower():
                results.append(log)
                continue
            
            # Search in reasoning values
            reasoning_text = json.dumps(log.reasoning).lower()
            if query.lower() in reasoning_text:
                results.append(log)
        
        return results
    
    def get_audit_trail(self, model_id: str) -> Dict[str, Any]:
        """Generate complete audit trail for a model."""
        model_logs = self.get_logs_for_model(model_id)
        model_logs.sort(key=lambda x: x.timestamp)
        
        audit_trail = {
            'model_id': model_id,
            'audit_generated_at': time.time(),
            'total_changes': len(model_logs),
            'changes': []
        }
        
        for log in model_logs:
            change_record = {
                'timestamp': log.timestamp,
                'change_type': log.change_type,
                'description': log.change_description,
                'confidence': log.confidence_score,
                'reasoning_summary': self._summarize_reasoning(log.reasoning),
                'impact_summary': self._summarize_impact(log.impact_assessment)
            }
            audit_trail['changes'].append(change_record)
        
        return audit_trail
    
    def _summarize_reasoning(self, reasoning: Dict[str, Any]) -> str:
        """Create a summary of reasoning data."""
        key_points = []
        
        if 'primary_motivation' in reasoning:
            key_points.append(f"Motivation: {reasoning['primary_motivation']}")
        
        if 'performance_improvement' in reasoning:
            key_points.append(f"Performance: {reasoning['performance_improvement']}")
        
        if 'risk_assessment' in reasoning:
            key_points.append(f"Risk: {reasoning['risk_assessment']}")
        
        return "; ".join(key_points) if key_points else "No summary available"
    
    def _summarize_impact(self, impact_assessment: Dict[str, Any]) -> str:
        """Create a summary of impact assessment."""
        impacts = []
        
        if 'expected_performance_change' in impact_assessment:
            impacts.append(f"Performance: {impact_assessment['expected_performance_change']}")
        
        if 'resource_impact' in impact_assessment:
            impacts.append(f"Resources: {impact_assessment['resource_impact']}")
        
        if 'user_impact' in impact_assessment:
            impacts.append(f"Users: {impact_assessment['user_impact']}")
        
        return "; ".join(impacts) if impacts else "No impact summary available"