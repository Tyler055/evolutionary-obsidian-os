"""
Hardware-Aware Resource Management for ObsidianOS.

Implements dynamic voltage and frequency scaling, hardware accelerator routing,
heterogeneous compute scheduling, and thermal-aware performance management.
"""

import asyncio
import time
import threading
import psutil
import platform
import numpy as np
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Dict, List, Optional, Any, Tuple, Union, Set
from concurrent.futures import ThreadPoolExecutor

from obsidian_os.core.config import get_config
from obsidian_os.utils.logging import get_component_logger


class AcceleratorType(Enum):
    """Types of hardware accelerators."""
    CPU = "cpu"
    GPU = "gpu"
    NPU = "npu"
    EDGE_TPU = "edge_tpu"
    FPGA = "fpga"
    SPECIALIZED_CORE = "specialized_core"


class ThermalState(IntEnum):
    """Thermal states for performance management."""
    COOL = 0      # < 60°C
    WARM = 1      # 60-70°C
    HOT = 2       # 70-80°C
    CRITICAL = 3  # > 80°C


class PowerState(Enum):
    """Power management states."""
    HIGH_PERFORMANCE = "high_performance"
    BALANCED = "balanced"
    POWER_SAVER = "power_saver"
    THERMAL_THROTTLE = "thermal_throttle"


@dataclass
class HardwareCapabilities:
    """Hardware capabilities and specifications."""
    accelerator_type: AcceleratorType
    compute_units: int
    memory_mb: int
    peak_performance_gflops: float
    power_consumption_watts: float
    thermal_design_power: float
    supported_precisions: List[str]
    
    # Dynamic state
    current_utilization: float = 0.0
    current_temperature: float = 25.0
    current_power_draw: float = 0.0
    available_memory_mb: int = 0
    
    def __post_init__(self):
        self.available_memory_mb = self.memory_mb


@dataclass
class ComputeTask:
    """Compute task for hardware scheduling."""
    task_id: str
    task_type: str
    estimated_gflops: float
    memory_requirement_mb: int
    precision_requirement: str
    latency_budget_ms: float
    energy_budget_joules: float
    priority: int = 1  # 1-5 scale
    
    # Accelerator preferences
    preferred_accelerators: List[AcceleratorType] = field(default_factory=list)
    excluded_accelerators: List[AcceleratorType] = field(default_factory=list)
    
    # Thermal constraints
    max_temperature_increase: float = 10.0  # °C


@dataclass
class SchedulingResult:
    """Result of hardware scheduling decision."""
    task_id: str
    assigned_accelerator: str
    estimated_completion_time: float
    estimated_energy_consumption: float
    estimated_temperature_increase: float
    scheduling_confidence: float
    
    # Performance predictions
    predicted_utilization: float
    predicted_memory_usage: int
    thermal_impact: ThermalState


class DVFSController:
    """
    Dynamic Voltage and Frequency Scaling controller.
    
    Manages CPU/GPU frequency and voltage based on predicted workload
    to optimize power consumption and thermal characteristics.
    """
    
    def __init__(self):
        self.logger = get_component_logger("dvfs_controller")
        
        # Frequency scaling parameters
        self.min_frequency_mhz = 800
        self.max_frequency_mhz = 3800
        self.current_frequency_mhz = 2400
        
        # Voltage scaling parameters (normalized 0.0-1.0)
        self.min_voltage = 0.6
        self.max_voltage = 1.0
        self.current_voltage = 0.8
        
        # Performance profiles
        self.frequency_profiles = {
            PowerState.HIGH_PERFORMANCE: 1.0,    # 100% max frequency
            PowerState.BALANCED: 0.7,            # 70% max frequency
            PowerState.POWER_SAVER: 0.4,         # 40% max frequency
            PowerState.THERMAL_THROTTLE: 0.3     # 30% max frequency
        }
        
        # Workload prediction
        self.workload_history: List[Tuple[float, float]] = []  # (timestamp, utilization)
        self.prediction_window = 60.0  # seconds
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def predict_workload(self, time_horizon_seconds: float = 10.0) -> float:
        """
        Predict future workload based on historical patterns.
        
        Args:
            time_horizon_seconds: How far ahead to predict
            
        Returns:
            Predicted utilization (0.0-1.0)
        """
        with self.lock:
            if len(self.workload_history) < 3:
                return 0.5  # Default moderate utilization
            
            # Simple moving average with trend analysis
            recent_samples = [util for _, util in self.workload_history[-10:]]
            avg_utilization = sum(recent_samples) / len(recent_samples)
            
            # Calculate trend
            if len(recent_samples) >= 3:
                trend = (recent_samples[-1] - recent_samples[0]) / len(recent_samples)
                predicted_utilization = avg_utilization + (trend * time_horizon_seconds / 10.0)
            else:
                predicted_utilization = avg_utilization
            
            return max(0.0, min(1.0, predicted_utilization))
    
    def select_power_state(self, 
                          predicted_load: float,
                          thermal_state: ThermalState,
                          energy_budget: Optional[float] = None) -> PowerState:
        """
        Select optimal power state based on conditions.
        
        Args:
            predicted_load: Predicted workload (0.0-1.0)
            thermal_state: Current thermal state
            energy_budget: Available energy budget in Joules
            
        Returns:
            Optimal power state
        """
        # Thermal constraints override everything
        if thermal_state >= ThermalState.CRITICAL:
            return PowerState.THERMAL_THROTTLE
        elif thermal_state >= ThermalState.HOT:
            return PowerState.POWER_SAVER
        
        # Energy budget constraints
        if energy_budget is not None and energy_budget < 10.0:  # Low energy budget
            return PowerState.POWER_SAVER
        
        # Load-based selection
        if predicted_load >= 0.8:
            return PowerState.HIGH_PERFORMANCE
        elif predicted_load >= 0.4:
            return PowerState.BALANCED
        else:
            return PowerState.POWER_SAVER
    
    def calculate_frequency_voltage(self, power_state: PowerState) -> Tuple[int, float]:
        """
        Calculate target frequency and voltage for power state.
        
        Args:
            power_state: Target power state
            
        Returns:
            Tuple of (frequency_mhz, voltage_normalized)
        """
        frequency_ratio = self.frequency_profiles[power_state]
        target_frequency = int(self.min_frequency_mhz + 
                             (self.max_frequency_mhz - self.min_frequency_mhz) * frequency_ratio)
        
        # Voltage scales roughly with frequency (simplified model)
        voltage_ratio = 0.6 + 0.4 * frequency_ratio  # Non-linear relationship
        target_voltage = self.min_voltage + (self.max_voltage - self.min_voltage) * voltage_ratio
        
        return target_frequency, target_voltage
    
    def apply_dvfs_settings(self, frequency_mhz: int, voltage: float) -> bool:
        """
        Apply DVFS settings to hardware.
        
        Args:
            frequency_mhz: Target frequency in MHz
            voltage: Target voltage (normalized)
            
        Returns:
            True if settings applied successfully
        """
        try:
            # In a real implementation, this would interface with hardware
            # For simulation, we just update internal state
            with self.lock:
                self.current_frequency_mhz = frequency_mhz
                self.current_voltage = voltage
                
                self.logger.debug(f"Applied DVFS: {frequency_mhz}MHz, {voltage:.2f}V")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to apply DVFS settings: {e}")
            return False
    
    def update_workload_history(self, utilization: float) -> None:
        """Update workload history with current utilization."""
        with self.lock:
            current_time = time.time()
            self.workload_history.append((current_time, utilization))
            
            # Keep history bounded
            cutoff_time = current_time - self.prediction_window
            self.workload_history = [
                (t, u) for t, u in self.workload_history if t >= cutoff_time
            ]
    
    def get_current_power_consumption(self) -> float:
        """Estimate current power consumption based on DVFS settings."""
        # Simplified power model: P = C * V^2 * f
        frequency_ratio = self.current_frequency_mhz / self.max_frequency_mhz
        voltage_ratio = self.current_voltage / self.max_voltage
        
        # Base power consumption
        base_power = 15.0  # Watts
        dynamic_power = base_power * (voltage_ratio ** 2) * frequency_ratio
        
        return base_power + dynamic_power


class AcceleratorManager:
    """
    Hardware accelerator management and routing system.
    
    Manages NPUs, edge TPUs, specialized cores, and other accelerators
    for optimal task assignment and resource utilization.
    """
    
    def __init__(self):
        self.logger = get_component_logger("accelerator_manager")
        
        # Available accelerators
        self.accelerators: Dict[str, HardwareCapabilities] = {}
        
        # Task assignment tracking
        self.active_tasks: Dict[str, ComputeTask] = {}
        self.task_history: List[Tuple[str, str, float, bool]] = []  # (task_id, accelerator, duration, success)
        
        # Performance models for different accelerator types
        self.performance_models = self._initialize_performance_models()
        
        # Lock for thread safety
        self.lock = threading.RLock()
        
        # Initialize available accelerators
        self._discover_accelerators()
    
    def _initialize_performance_models(self) -> Dict[AcceleratorType, Dict[str, float]]:
        """Initialize performance models for different accelerator types."""
        return {
            AcceleratorType.CPU: {
                'gflops_per_core': 50.0,
                'memory_bandwidth_gbps': 100.0,
                'power_efficiency_gflops_per_watt': 5.0,
                'thermal_efficiency': 0.7
            },
            AcceleratorType.GPU: {
                'gflops_per_core': 200.0,
                'memory_bandwidth_gbps': 500.0,
                'power_efficiency_gflops_per_watt': 15.0,
                'thermal_efficiency': 0.6
            },
            AcceleratorType.NPU: {
                'gflops_per_core': 100.0,
                'memory_bandwidth_gbps': 200.0,
                'power_efficiency_gflops_per_watt': 50.0,  # Very efficient for AI
                'thermal_efficiency': 0.9
            },
            AcceleratorType.EDGE_TPU: {
                'gflops_per_core': 80.0,
                'memory_bandwidth_gbps': 150.0,
                'power_efficiency_gflops_per_watt': 100.0,  # Extremely efficient
                'thermal_efficiency': 0.95
            },
            AcceleratorType.FPGA: {
                'gflops_per_core': 150.0,
                'memory_bandwidth_gbps': 300.0,
                'power_efficiency_gflops_per_watt': 25.0,
                'thermal_efficiency': 0.8
            }
        }
    
    def _discover_accelerators(self) -> None:
        """Discover available hardware accelerators."""
        # CPU (always available)
        cpu_count = psutil.cpu_count(logical=False)
        self.register_accelerator(
            "cpu_main",
            HardwareCapabilities(
                accelerator_type=AcceleratorType.CPU,
                compute_units=cpu_count,
                memory_mb=int(psutil.virtual_memory().total / 1024 / 1024),
                peak_performance_gflops=cpu_count * 50.0,
                power_consumption_watts=65.0,
                thermal_design_power=95.0,
                supported_precisions=["fp32", "fp16", "int8"]
            )
        )
        
        # Simulate additional accelerators (in real implementation, use hardware detection)
        if platform.system() == "Linux":  # Simulate NPU availability on Linux
            self.register_accelerator(
                "npu_0",
                HardwareCapabilities(
                    accelerator_type=AcceleratorType.NPU,
                    compute_units=16,
                    memory_mb=8192,
                    peak_performance_gflops=1600.0,
                    power_consumption_watts=15.0,
                    thermal_design_power=25.0,
                    supported_precisions=["fp16", "int8", "int4"]
                )
            )
        
        # Simulate Edge TPU
        self.register_accelerator(
            "edge_tpu_0",
            HardwareCapabilities(
                accelerator_type=AcceleratorType.EDGE_TPU,
                compute_units=1,
                memory_mb=1024,
                peak_performance_gflops=80.0,
                power_consumption_watts=2.0,
                thermal_design_power=5.0,
                supported_precisions=["int8", "int4"]
            )
        )
    
    def register_accelerator(self, accelerator_id: str, capabilities: HardwareCapabilities) -> None:
        """Register a hardware accelerator."""
        with self.lock:
            self.accelerators[accelerator_id] = capabilities
            self.logger.info(f"Registered {capabilities.accelerator_type.value} accelerator: {accelerator_id}")
    
    def route_task(self, task: ComputeTask) -> Optional[SchedulingResult]:
        """
        Route compute task to optimal accelerator.
        
        Args:
            task: Compute task to schedule
            
        Returns:
            Scheduling result or None if no suitable accelerator
        """
        with self.lock:
            # Score all available accelerators
            accelerator_scores = {}
            
            for acc_id, capabilities in self.accelerators.items():
                if self._can_handle_task(capabilities, task):
                    score = self._score_accelerator(capabilities, task)
                    accelerator_scores[acc_id] = score
            
            if not accelerator_scores:
                self.logger.warning(f"No suitable accelerator found for task {task.task_id}")
                return None
            
            # Select best accelerator
            best_accelerator_id = max(accelerator_scores.keys(), 
                                    key=lambda x: accelerator_scores[x])
            best_capabilities = self.accelerators[best_accelerator_id]
            
            # Create scheduling result
            result = self._create_scheduling_result(task, best_accelerator_id, best_capabilities)
            
            # Update accelerator state
            self._assign_task_to_accelerator(task, best_accelerator_id)
            
            self.logger.debug(f"Routed task {task.task_id} to {best_accelerator_id}")
            return result
    
    def _can_handle_task(self, capabilities: HardwareCapabilities, task: ComputeTask) -> bool:
        """Check if accelerator can handle the task."""
        # Memory constraint
        if task.memory_requirement_mb > capabilities.available_memory_mb:
            return False
        
        # Precision support
        if task.precision_requirement not in capabilities.supported_precisions:
            return False
        
        # Exclusion list
        if capabilities.accelerator_type in task.excluded_accelerators:
            return False
        
        # Thermal constraint (simplified)
        if capabilities.current_temperature > 75.0:  # Too hot
            return False
        
        return True
    
    def _score_accelerator(self, capabilities: HardwareCapabilities, task: ComputeTask) -> float:
        """Score accelerator suitability for task."""
        score = 0.0
        
        # Performance score (0.3 weight)
        performance_model = self.performance_models[capabilities.accelerator_type]
        estimated_time = task.estimated_gflops / capabilities.peak_performance_gflops
        
        if estimated_time <= task.latency_budget_ms / 1000.0:
            performance_score = 1.0 - (estimated_time / (task.latency_budget_ms / 1000.0))
        else:
            performance_score = 0.0  # Cannot meet latency requirement
        
        score += 0.3 * performance_score
        
        # Energy efficiency score (0.25 weight)
        power_efficiency = performance_model['power_efficiency_gflops_per_watt']
        estimated_energy = task.estimated_gflops / power_efficiency
        
        if estimated_energy <= task.energy_budget_joules:
            energy_score = 1.0 - (estimated_energy / task.energy_budget_joules)
        else:
            energy_score = 0.0
        
        score += 0.25 * energy_score
        
        # Utilization score (0.2 weight) - prefer less utilized accelerators
        utilization_score = 1.0 - capabilities.current_utilization
        score += 0.2 * utilization_score
        
        # Thermal score (0.15 weight)
        thermal_efficiency = performance_model['thermal_efficiency']
        thermal_score = thermal_efficiency * (1.0 - capabilities.current_temperature / 100.0)
        score += 0.15 * thermal_score
        
        # Preference bonus (0.1 weight)
        if capabilities.accelerator_type in task.preferred_accelerators:
            score += 0.1
        
        return max(0.0, min(1.0, score))
    
    def _create_scheduling_result(self, 
                                 task: ComputeTask, 
                                 accelerator_id: str,
                                 capabilities: HardwareCapabilities) -> SchedulingResult:
        """Create scheduling result for task assignment."""
        performance_model = self.performance_models[capabilities.accelerator_type]
        
        # Estimate completion time
        estimated_time = task.estimated_gflops / capabilities.peak_performance_gflops
        
        # Estimate energy consumption
        power_efficiency = performance_model['power_efficiency_gflops_per_watt']
        estimated_energy = task.estimated_gflops / power_efficiency
        
        # Estimate temperature increase
        thermal_load = task.estimated_gflops / capabilities.compute_units
        thermal_efficiency = performance_model['thermal_efficiency']
        temp_increase = thermal_load * (1.0 - thermal_efficiency) * 0.1  # Simplified model
        
        # Determine thermal impact
        new_temperature = capabilities.current_temperature + temp_increase
        if new_temperature >= 80.0:
            thermal_impact = ThermalState.CRITICAL
        elif new_temperature >= 70.0:
            thermal_impact = ThermalState.HOT
        elif new_temperature >= 60.0:
            thermal_impact = ThermalState.WARM
        else:
            thermal_impact = ThermalState.COOL
        
        return SchedulingResult(
            task_id=task.task_id,
            assigned_accelerator=accelerator_id,
            estimated_completion_time=estimated_time,
            estimated_energy_consumption=estimated_energy,
            estimated_temperature_increase=temp_increase,
            scheduling_confidence=0.8,  # Simplified confidence score
            predicted_utilization=min(1.0, capabilities.current_utilization + 0.3),
            predicted_memory_usage=task.memory_requirement_mb,
            thermal_impact=thermal_impact
        )
    
    def _assign_task_to_accelerator(self, task: ComputeTask, accelerator_id: str) -> None:
        """Assign task to accelerator and update state."""
        capabilities = self.accelerators[accelerator_id]
        
        # Update utilization (simplified)
        additional_utilization = min(0.5, task.estimated_gflops / capabilities.peak_performance_gflops)
        capabilities.current_utilization = min(1.0, capabilities.current_utilization + additional_utilization)
        
        # Update available memory
        capabilities.available_memory_mb -= task.memory_requirement_mb
        
        # Track active task
        self.active_tasks[task.task_id] = task
    
    def complete_task(self, task_id: str, success: bool, actual_duration: float) -> None:
        """Mark task as completed and update accelerator state."""
        with self.lock:
            if task_id not in self.active_tasks:
                return
            
            task = self.active_tasks[task_id]
            
            # Find which accelerator was used
            accelerator_id = None
            for acc_id, capabilities in self.accelerators.items():
                # In a real implementation, we'd track task assignments more explicitly
                # For now, we'll update the first suitable accelerator
                if capabilities.accelerator_type in task.preferred_accelerators or not task.preferred_accelerators:
                    accelerator_id = acc_id
                    break
            
            if accelerator_id:
                capabilities = self.accelerators[accelerator_id]
                
                # Update utilization
                task_utilization = min(0.5, task.estimated_gflops / capabilities.peak_performance_gflops)
                capabilities.current_utilization = max(0.0, capabilities.current_utilization - task_utilization)
                
                # Restore memory
                capabilities.available_memory_mb += task.memory_requirement_mb
                
                # Record in history
                self.task_history.append((task_id, accelerator_id, actual_duration, success))
            
            # Remove from active tasks
            del self.active_tasks[task_id]
    
    def get_accelerator_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all accelerators."""
        with self.lock:
            status = {}
            
            for acc_id, capabilities in self.accelerators.items():
                status[acc_id] = {
                    'type': capabilities.accelerator_type.value,
                    'compute_units': capabilities.compute_units,
                    'utilization': capabilities.current_utilization,
                    'temperature': capabilities.current_temperature,
                    'available_memory_mb': capabilities.available_memory_mb,
                    'total_memory_mb': capabilities.memory_mb,
                    'power_draw_watts': capabilities.current_power_draw,
                    'peak_performance_gflops': capabilities.peak_performance_gflops
                }
            
            return status


class ThermalManager:
    """
    Thermal-aware performance management system.
    
    Monitors system temperature and implements graceful performance
    degradation to prevent thermal throttling and hardware damage.
    """
    
    def __init__(self):
        self.logger = get_component_logger("thermal_manager")
        
        # Temperature thresholds (°C)
        self.temperature_thresholds = {
            ThermalState.COOL: 60.0,
            ThermalState.WARM: 60.0,
            ThermalState.HOT: 70.0,
            ThermalState.CRITICAL: 80.0
        }
        
        # Performance scaling factors for thermal states
        self.thermal_scaling = {
            ThermalState.COOL: 1.0,      # Full performance
            ThermalState.WARM: 0.9,      # 90% performance
            ThermalState.HOT: 0.7,       # 70% performance
            ThermalState.CRITICAL: 0.5   # 50% performance
        }
        
        # Temperature monitoring
        self.temperature_history: List[Tuple[float, float]] = []  # (timestamp, temperature)
        self.monitoring_interval = 5.0  # seconds
        
        # Thermal prediction
        self.thermal_model_coefficients = {
            'ambient_temp': 25.0,
            'thermal_resistance': 0.5,  # °C/W
            'thermal_capacitance': 100.0,  # J/°C
            'cooling_efficiency': 0.8
        }
        
        # Lock for thread safety
        self.lock = threading.RLock()
    
    def get_current_temperature(self) -> float:
        """Get current system temperature."""
        try:
            # In a real implementation, this would read from hardware sensors
            # For simulation, we'll use a simple model based on CPU usage
            cpu_usage = psutil.cpu_percent(interval=0.1)
            base_temp = self.thermal_model_coefficients['ambient_temp']
            
            # Simple thermal model: temp increases with CPU usage
            current_temp = base_temp + (cpu_usage / 100.0) * 30.0
            
            # Add some realistic variation
            import random
            current_temp += random.uniform(-2.0, 2.0)
            
            return max(base_temp, min(95.0, current_temp))
            
        except Exception as e:
            self.logger.error(f"Failed to read temperature: {e}")
            return 50.0  # Safe default
    
    def get_thermal_state(self, temperature: Optional[float] = None) -> ThermalState:
        """Get current thermal state based on temperature."""
        if temperature is None:
            temperature = self.get_current_temperature()
        
        if temperature >= self.temperature_thresholds[ThermalState.CRITICAL]:
            return ThermalState.CRITICAL
        elif temperature >= self.temperature_thresholds[ThermalState.HOT]:
            return ThermalState.HOT
        elif temperature >= self.temperature_thresholds[ThermalState.WARM]:
            return ThermalState.WARM
        else:
            return ThermalState.COOL
    
    def predict_temperature(self, 
                           additional_power_watts: float,
                           time_horizon_seconds: float = 30.0) -> float:
        """
        Predict future temperature based on additional power load.
        
        Args:
            additional_power_watts: Additional power consumption
            time_horizon_seconds: Prediction time horizon
            
        Returns:
            Predicted temperature in °C
        """
        current_temp = self.get_current_temperature()
        ambient_temp = self.thermal_model_coefficients['ambient_temp']
        thermal_resistance = self.thermal_model_coefficients['thermal_resistance']
        
        # Simple thermal model: ΔT = P * R_th
        temp_increase = additional_power_watts * thermal_resistance
        
        # Account for thermal time constant (simplified exponential approach)
        thermal_time_constant = 60.0  # seconds
        time_factor = 1.0 - np.exp(-time_horizon_seconds / thermal_time_constant)
        
        predicted_temp = current_temp + (temp_increase * time_factor)
        
        return min(95.0, predicted_temp)
    
    def get_performance_scaling(self, thermal_state: Optional[ThermalState] = None) -> float:
        """Get performance scaling factor for current thermal state."""
        if thermal_state is None:
            thermal_state = self.get_thermal_state()
        
        return self.thermal_scaling[thermal_state]
    
    def should_throttle_task(self, 
                            task: ComputeTask,
                            predicted_power_increase: float) -> bool:
        """
        Determine if task should be throttled due to thermal constraints.
        
        Args:
            task: Compute task to evaluate
            predicted_power_increase: Expected power increase from task
            
        Returns:
            True if task should be throttled
        """
        # Predict temperature impact
        predicted_temp = self.predict_temperature(predicted_power_increase)
        
        # Check if temperature would exceed safe limits
        if predicted_temp > task.max_temperature_increase + self.get_current_temperature():
            return True
        
        # Check if we're already in critical thermal state
        current_thermal_state = self.get_thermal_state()
        if current_thermal_state >= ThermalState.CRITICAL:
            return True
        
        return False
    
    def update_temperature_history(self, temperature: float) -> None:
        """Update temperature history for trend analysis."""
        with self.lock:
            current_time = time.time()
            self.temperature_history.append((current_time, temperature))
            
            # Keep history bounded (last hour)
            cutoff_time = current_time - 3600.0
            self.temperature_history = [
                (t, temp) for t, temp in self.temperature_history if t >= cutoff_time
            ]
    
    def get_thermal_statistics(self) -> Dict[str, Any]:
        """Get thermal management statistics."""
        with self.lock:
            current_temp = self.get_current_temperature()
            thermal_state = self.get_thermal_state(current_temp)
            
            stats = {
                'current_temperature': current_temp,
                'thermal_state': thermal_state.name,
                'performance_scaling': self.get_performance_scaling(thermal_state),
                'temperature_thresholds': {
                    state.name: threshold for state, threshold in self.temperature_thresholds.items()
                }
            }
            
            # Add temperature trend if we have history
            if len(self.temperature_history) >= 2:
                recent_temps = [temp for _, temp in self.temperature_history[-10:]]
                stats['temperature_trend'] = recent_temps[-1] - recent_temps[0]
                stats['average_temperature'] = sum(recent_temps) / len(recent_temps)
            
            return stats


class HeterogeneousComputeScheduler:
    """
    Heterogeneous compute scheduling system.
    
    Coordinates multiple accelerators, DVFS controller, and thermal management
    for optimal resource utilization across diverse hardware.
    """
    
    def __init__(self):
        self.logger = get_component_logger("heterogeneous_scheduler")
        
        # Component managers
        self.dvfs_controller = DVFSController()
        self.accelerator_manager = AcceleratorManager()
        self.thermal_manager = ThermalManager()
        
        # Scheduling queue
        self.pending_tasks: List[ComputeTask] = []
        self.active_tasks: Dict[str, Tuple[ComputeTask, SchedulingResult]] = {}
        
        # Scheduling statistics
        self.total_tasks_scheduled = 0
        self.successful_completions = 0
        self.thermal_throttles = 0
        self.energy_savings = 0.0
        
        # Executor for async operations
        self.executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="hetero_scheduler")
        
        # Lock for thread safety
        self.lock = threading.RLock()
        
        # Start monitoring task
        self._monitoring_active = True
        self._monitoring_task = None
    
    async def start_monitoring(self) -> None:
        """Start system monitoring and optimization."""
        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("Started heterogeneous compute monitoring")
    
    async def stop_monitoring(self) -> None:
        """Stop system monitoring."""
        self._monitoring_active = False
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        self.logger.info("Stopped heterogeneous compute monitoring")
    
    async def schedule_task(self, task: ComputeTask) -> Optional[SchedulingResult]:
        """
        Schedule compute task across heterogeneous hardware.
        
        Args:
            task: Compute task to schedule
            
        Returns:
            Scheduling result or None if task cannot be scheduled
        """
        with self.lock:
            self.total_tasks_scheduled += 1
            
            # Check thermal constraints first
            estimated_power = self._estimate_task_power(task)
            if self.thermal_manager.should_throttle_task(task, estimated_power):
                self.thermal_throttles += 1
                self.logger.warning(f"Task {task.task_id} throttled due to thermal constraints")
                return None
            
            # Route task to appropriate accelerator
            scheduling_result = self.accelerator_manager.route_task(task)
            if not scheduling_result:
                self.logger.warning(f"No suitable accelerator for task {task.task_id}")
                return None
            
            # Apply DVFS optimization
            await self._optimize_dvfs_for_task(task, scheduling_result)
            
            # Track active task
            self.active_tasks[task.task_id] = (task, scheduling_result)
            
            self.logger.info(f"Scheduled task {task.task_id} on {scheduling_result.assigned_accelerator}")
            return scheduling_result
    
    async def complete_task(self, task_id: str, success: bool, actual_metrics: Dict[str, float]) -> None:
        """
        Mark task as completed and update system state.
        
        Args:
            task_id: Task identifier
            success: Whether task completed successfully
            actual_metrics: Actual performance metrics
        """
        with self.lock:
            if task_id not in self.active_tasks:
                return
            
            task, scheduling_result = self.active_tasks[task_id]
            
            # Update accelerator manager
            actual_duration = actual_metrics.get('duration', scheduling_result.estimated_completion_time)
            self.accelerator_manager.complete_task(task_id, success, actual_duration)
            
            # Update statistics
            if success:
                self.successful_completions += 1
                
                # Calculate energy savings
                estimated_energy = scheduling_result.estimated_energy_consumption
                actual_energy = actual_metrics.get('energy_consumption', estimated_energy)
                energy_saved = max(0, estimated_energy - actual_energy)
                self.energy_savings += energy_saved
            
            # Remove from active tasks
            del self.active_tasks[task_id]
            
            self.logger.debug(f"Completed task {task_id} (success: {success})")
    
    def _estimate_task_power(self, task: ComputeTask) -> float:
        """Estimate power consumption for task."""
        # Simple estimation based on computational requirements
        base_power = 10.0  # Watts
        compute_power = task.estimated_gflops * 0.1  # 0.1W per GFLOP
        memory_power = task.memory_requirement_mb * 0.001  # 1mW per MB
        
        return base_power + compute_power + memory_power
    
    async def _optimize_dvfs_for_task(self, task: ComputeTask, scheduling_result: SchedulingResult) -> None:
        """Optimize DVFS settings for scheduled task."""
        # Predict workload based on task requirements
        predicted_load = min(1.0, task.estimated_gflops / 1000.0)  # Normalize to 1000 GFLOPS
        
        # Get current thermal state
        thermal_state = self.thermal_manager.get_thermal_state()
        
        # Select optimal power state
        power_state = self.dvfs_controller.select_power_state(
            predicted_load, thermal_state, task.energy_budget_joules
        )
        
        # Calculate and apply DVFS settings
        frequency, voltage = self.dvfs_controller.calculate_frequency_voltage(power_state)
        self.dvfs_controller.apply_dvfs_settings(frequency, voltage)
        
        self.logger.debug(f"Applied DVFS for task {task.task_id}: {power_state.value}")
    
    async def _monitoring_loop(self) -> None:
        """Main monitoring and optimization loop."""
        while self._monitoring_active:
            try:
                # Update system state
                await self._update_system_state()
                
                # Optimize resource allocation
                await self._optimize_resource_allocation()
                
                # Sleep until next monitoring cycle
                await asyncio.sleep(5.0)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(1.0)
    
    async def _update_system_state(self) -> None:
        """Update system state measurements."""
        # Update temperature history
        current_temp = self.thermal_manager.get_current_temperature()
        self.thermal_manager.update_temperature_history(current_temp)
        
        # Update workload history
        cpu_usage = psutil.cpu_percent(interval=0.1) / 100.0
        self.dvfs_controller.update_workload_history(cpu_usage)
        
        # Update accelerator temperatures (simplified)
        for acc_id, capabilities in self.accelerator_manager.accelerators.items():
            # Simple model: temperature based on utilization
            base_temp = 30.0
            temp_increase = capabilities.current_utilization * 40.0
            capabilities.current_temperature = base_temp + temp_increase
    
    async def _optimize_resource_allocation(self) -> None:
        """Optimize resource allocation based on current conditions."""
        # Check if we need to adjust DVFS due to thermal conditions
        thermal_state = self.thermal_manager.get_thermal_state()
        
        if thermal_state >= ThermalState.HOT:
            # Reduce frequency to lower temperature
            current_freq = self.dvfs_controller.current_frequency_mhz
            target_freq = int(current_freq * 0.9)  # Reduce by 10%
            target_voltage = self.dvfs_controller.current_voltage * 0.95
            
            self.dvfs_controller.apply_dvfs_settings(target_freq, target_voltage)
            self.logger.info(f"Reduced DVFS due to thermal state: {thermal_state.name}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        with self.lock:
            success_rate = self.successful_completions / max(1, self.total_tasks_scheduled)
            throttle_rate = self.thermal_throttles / max(1, self.total_tasks_scheduled)
            
            return {
                'scheduling_stats': {
                    'total_tasks_scheduled': self.total_tasks_scheduled,
                    'successful_completions': self.successful_completions,
                    'success_rate': success_rate,
                    'thermal_throttles': self.thermal_throttles,
                    'throttle_rate': throttle_rate,
                    'energy_savings_joules': self.energy_savings
                },
                'dvfs_status': {
                    'current_frequency_mhz': self.dvfs_controller.current_frequency_mhz,
                    'current_voltage': self.dvfs_controller.current_voltage,
                    'current_power_watts': self.dvfs_controller.get_current_power_consumption()
                },
                'thermal_status': self.thermal_manager.get_thermal_statistics(),
                'accelerator_status': self.accelerator_manager.get_accelerator_status(),
                'active_tasks': len(self.active_tasks)
            }
    
    async def shutdown(self) -> None:
        """Shutdown the heterogeneous compute scheduler."""
        await self.stop_monitoring()
        self.executor.shutdown(wait=True)
        self.logger.info("Heterogeneous compute scheduler shutdown complete")