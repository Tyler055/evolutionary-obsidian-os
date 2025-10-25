"""
Base AI component architecture for ObsidianOS.

Provides abstract base class for all AI components with lifecycle management,
state tracking, taint detection, and inter-component communication.
"""

import asyncio
import hashlib
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Dict, List, Optional, Any, Callable, Set
import threading
from concurrent.futures import ThreadPoolExecutor

from obsidian_os.core.config import get_config
from obsidian_os.security.binary_frame import BinaryFrame, OpCode, FrameFlags
from obsidian_os.utils.logging import get_component_logger


class ComponentType(Enum):
    """Types of AI components in the system."""
    PERSONA = "persona"
    RELAY = "relay"
    SUPER_AI_ALPHA = "super_ai_alpha"
    SUPER_AI_OMEGA = "super_ai_omega"
    BRIDGER = "bridger"
    SENTINEL = "sentinel"
    INTERPRETER = "interpreter"
    ARCHITECT = "architect"
    WARDEN = "warden"
    CHRONICLER = "chronicler"
    UMBRA = "umbra"


class ComponentStatus(IntEnum):
    """Component lifecycle status."""
    UNINITIALIZED = 0
    INITIALIZING = 1
    RUNNING = 2
    DEGRADED = 3
    SHUTTING_DOWN = 4
    SHUTDOWN = 5
    ERROR = 6


class TaintLevel(IntEnum):
    """Component taint levels for integrity tracking."""
    CLEAN = 0
    SUSPICIOUS = 1
    COMPROMISED = 2
    QUARANTINED = 3


@dataclass
class PerformanceMetrics:
    """Performance tracking data for components."""
    requests_processed: int = 0
    average_response_time: float = 0.0
    error_count: int = 0
    last_activity: float = field(default_factory=time.time)
    energy_consumption: float = 0.0  # Joules
    
    def update_response_time(self, response_time: float) -> None:
        """Update average response time with new measurement."""
        if self.requests_processed == 0:
            self.average_response_time = response_time
        else:
            # Exponential moving average
            alpha = 0.1
            self.average_response_time = (alpha * response_time + 
                                        (1 - alpha) * self.average_response_time)
        self.requests_processed += 1
        self.last_activity = time.time()


@dataclass
class ComponentState:
    """Complete state information for an AI component."""
    id: str
    component_type: ComponentType
    status: ComponentStatus = ComponentStatus.UNINITIALIZED
    taint_level: TaintLevel = TaintLevel.CLEAN
    integrity_hash: str = ""
    performance_metrics: PerformanceMetrics = field(default_factory=PerformanceMetrics)
    last_attestation: float = field(default_factory=time.time)
    communication_keys: Dict[str, bytes] = field(default_factory=dict)
    health_score: float = 1.0  # 0.0 to 1.0
    
    def calculate_integrity_hash(self, component_data: bytes) -> str:
        """Calculate integrity hash for component state."""
        hasher = hashlib.sha256()
        hasher.update(component_data)
        hasher.update(str(self.requests_processed).encode())
        hasher.update(str(self.taint_level.value).encode())
        self.integrity_hash = hasher.hexdigest()
        return self.integrity_hash
    
    @property
    def requests_processed(self) -> int:
        """Get number of requests processed."""
        return self.performance_metrics.requests_processed
    
    def is_healthy(self) -> bool:
        """Check if component is in healthy state."""
        return (self.status == ComponentStatus.RUNNING and 
                self.taint_level <= TaintLevel.SUSPICIOUS and
                self.health_score >= 0.5)
    
    def is_tainted(self) -> bool:
        """Check if component is tainted."""
        return self.taint_level >= TaintLevel.COMPROMISED
    
    @property
    def is_running(self) -> bool:
        """Check if component is currently running."""
        return self.status == ComponentStatus.RUNNING


class BaseAIComponent(ABC):
    """
    Abstract base class for all AI components in ObsidianOS.
    
    Provides common functionality for:
    - Component lifecycle management
    - State tracking and taint detection
    - Inter-component communication via binary protocol
    - Health monitoring and performance metrics
    """
    
    def __init__(self, 
                 component_type: ComponentType,
                 component_id: Optional[str] = None,
                 source_id: Optional[int] = None):
        """
        Initialize base AI component.
        
        Args:
            component_type: Type of this component
            component_id: Unique identifier (generated if None)
            source_id: Numeric ID for binary frame communication (auto-assigned if None)
        """
        self.component_id = component_id or str(uuid.uuid4())
        self.source_id = source_id or hash(self.component_id) & 0xFFFF
        self.logger = get_component_logger(f"{component_type.value}_{self.component_id[:8]}")
        
        # Component state
        self.state = ComponentState(
            id=self.component_id,
            component_type=component_type
        )
        
        # Communication infrastructure
        self._message_handlers: Dict[OpCode, Callable] = {}
        self._communication_channels: Dict[str, 'BaseAIComponent'] = {}
        self._executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix=f"{component_type.value}")
        
        # Lifecycle management
        self._shutdown_event = threading.Event()
        self._health_check_interval = 30.0  # seconds
        self._health_check_task: Optional[asyncio.Task] = None
        
        # Taint detection
        self._anomaly_threshold = get_config().security.taint_threshold
        self._baseline_metrics: Optional[PerformanceMetrics] = None
        
        # Register default message handlers
        self._register_default_handlers()
        
        self.logger.info(f"Initialized {component_type.value} component {self.component_id[:8]}")
    
    def _register_default_handlers(self) -> None:
        """Register default message handlers."""
        self.register_message_handler(OpCode.PING, self._handle_ping)
        self.register_message_handler(OpCode.TAINT_ALERT, self._handle_taint_alert)
        self.register_message_handler(OpCode.SHUTDOWN, self._handle_shutdown)
    
    # Lifecycle Management
    
    async def startup(self) -> bool:
        """
        Start the component and initialize all subsystems.
        
        Returns:
            True if startup successful, False otherwise
        """
        try:
            self.logger.info(f"Starting up component {self.component_id[:8]}")
            self.state.status = ComponentStatus.INITIALIZING
            
            # Initialize component-specific resources
            if not await self._initialize():
                self.logger.error("Component initialization failed")
                self.state.status = ComponentStatus.ERROR
                return False
            
            # Start health monitoring
            self._health_check_task = asyncio.create_task(self._health_check_loop())
            
            # Calculate initial integrity hash
            self._update_integrity_hash()
            
            self.state.status = ComponentStatus.RUNNING
            self.logger.info(f"Component {self.component_id[:8]} started successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Startup failed: {e}")
            self.state.status = ComponentStatus.ERROR
            return False
    
    async def shutdown(self) -> bool:
        """
        Gracefully shutdown the component.
        
        Returns:
            True if shutdown successful, False otherwise
        """
        try:
            self.logger.info(f"Shutting down component {self.component_id[:8]}")
            self.state.status = ComponentStatus.SHUTTING_DOWN
            
            # Signal shutdown to all tasks
            self._shutdown_event.set()
            
            # Cancel health check task
            if self._health_check_task:
                self._health_check_task.cancel()
                try:
                    await self._health_check_task
                except asyncio.CancelledError:
                    pass
            
            # Component-specific cleanup
            await self._cleanup()
            
            # Shutdown executor
            self._executor.shutdown(wait=True)
            
            self.state.status = ComponentStatus.SHUTDOWN
            self.logger.info(f"Component {self.component_id[:8]} shutdown complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Shutdown failed: {e}")
            self.state.status = ComponentStatus.ERROR
            return False
    
    def get_health_status(self) -> Dict[str, Any]:
        """
        Get comprehensive health status of the component.
        
        Returns:
            Dictionary containing health information
        """
        return {
            'component_id': self.component_id,
            'component_type': self.state.component_type.value,
            'status': self.state.status.name,
            'taint_level': self.state.taint_level.name,
            'health_score': self.state.health_score,
            'is_healthy': self.state.is_healthy(),
            'performance': {
                'requests_processed': self.state.performance_metrics.requests_processed,
                'average_response_time': self.state.performance_metrics.average_response_time,
                'error_count': self.state.performance_metrics.error_count,
                'energy_consumption': self.state.performance_metrics.energy_consumption
            },
            'last_activity': self.state.performance_metrics.last_activity,
            'integrity_hash': self.state.integrity_hash
        }
    
    # Communication Infrastructure
    
    def register_message_handler(self, opcode: OpCode, handler: Callable) -> None:
        """Register a handler for specific message type."""
        self._message_handlers[opcode] = handler
        self.logger.debug(f"Registered handler for opcode {opcode.name}")
    
    def add_communication_channel(self, channel_name: str, target_component: 'BaseAIComponent') -> None:
        """Add a communication channel to another component."""
        self._communication_channels[channel_name] = target_component
        self.logger.debug(f"Added communication channel '{channel_name}' to {target_component.component_id[:8]}")
    
    async def send_message(self, 
                          target_component: 'BaseAIComponent',
                          opcode: OpCode,
                          params: Optional[Dict[str, Any]] = None,
                          confidence: int = 255,
                          priority: FrameFlags = FrameFlags.PRIORITY_NORMAL) -> Optional[BinaryFrame]:
        """
        Send a message to another component using binary protocol.
        
        Args:
            target_component: Destination component
            opcode: Operation code
            params: Message parameters
            confidence: Confidence score (0-255)
            priority: Message priority
            
        Returns:
            Response frame if applicable, None otherwise
        """
        try:
            # Generate task ID
            task_id = int(time.time() * 1000000) & 0xFFFFFFFFFFFFFFFF
            
            # Calculate parameter hash
            param_hash = b'\x00' * 8
            if params:
                frame = BinaryFrame(self.source_id, 0, OpCode.PING)  # Temporary frame for hash calculation
                param_hash = frame.calculate_param_hash(params)
            
            # Create frame
            frame = BinaryFrame(
                source_id=self.source_id,
                task_id=task_id,
                opcode=opcode,
                param_hash=param_hash,
                confidence=confidence,
                flags=priority
            )
            
            # Send frame
            response = await target_component.receive_message(frame, params)
            
            # Update performance metrics
            self.state.performance_metrics.requests_processed += 1
            self.state.performance_metrics.last_activity = time.time()
            
            return response
            
        except Exception as e:
            self.logger.error(f"Failed to send message: {e}")
            self.state.performance_metrics.error_count += 1
            return None
    
    async def receive_message(self, 
                             frame: BinaryFrame, 
                             params: Optional[Dict[str, Any]] = None) -> Optional[BinaryFrame]:
        """
        Receive and process a message from another component.
        
        Args:
            frame: Received binary frame
            params: Message parameters
            
        Returns:
            Response frame if applicable, None otherwise
        """
        start_time = time.time()
        
        try:
            # Validate frame
            if not frame.validate():
                self.logger.warning(f"Received invalid frame from source {frame.header.source_id}")
                return None
            
            # Check for handler
            if frame.opcode not in self._message_handlers:
                self.logger.warning(f"No handler for opcode {frame.opcode.name}")
                return None
            
            # Process message
            handler = self._message_handlers[frame.opcode]
            response = await self._execute_handler(handler, frame, params)
            
            # Update performance metrics
            response_time = time.time() - start_time
            self.state.performance_metrics.update_response_time(response_time)
            
            return response
            
        except Exception as e:
            self.logger.error(f"Failed to process message: {e}")
            self.state.performance_metrics.error_count += 1
            return None
    
    async def _execute_handler(self, 
                              handler: Callable, 
                              frame: BinaryFrame, 
                              params: Optional[Dict[str, Any]]) -> Optional[BinaryFrame]:
        """Execute message handler in thread pool."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._executor, handler, frame, params)
    
    # Taint Detection and State Tracking
    
    def update_taint_level(self, new_level: TaintLevel, reason: str = "") -> None:
        """
        Update component taint level.
        
        Args:
            new_level: New taint level
            reason: Reason for taint level change
        """
        old_level = self.state.taint_level
        self.state.taint_level = new_level
        
        self.logger.warning(f"Taint level changed from {old_level.name} to {new_level.name}: {reason}")
        
        # Update integrity hash
        self._update_integrity_hash()
        
        # Notify other components if severely tainted
        if new_level >= TaintLevel.COMPROMISED:
            asyncio.create_task(self._broadcast_taint_alert())
    
    def detect_anomalies(self) -> bool:
        """
        Detect anomalies in component behavior.
        
        Returns:
            True if anomalies detected, False otherwise
        """
        if not self._baseline_metrics:
            # Establish baseline if not set
            self._baseline_metrics = PerformanceMetrics(
                requests_processed=self.state.performance_metrics.requests_processed,
                average_response_time=self.state.performance_metrics.average_response_time,
                error_count=self.state.performance_metrics.error_count
            )
            return False
        
        current = self.state.performance_metrics
        baseline = self._baseline_metrics
        
        # Check for significant deviations
        anomalies = []
        
        # Response time anomaly (>3x baseline)
        if (baseline.average_response_time > 0 and 
            current.average_response_time > 3 * baseline.average_response_time):
            anomalies.append("response_time")
        
        # Error rate anomaly (>10x baseline)
        if (baseline.requests_processed > 0 and current.requests_processed > 0):
            baseline_error_rate = baseline.error_count / baseline.requests_processed
            current_error_rate = current.error_count / current.requests_processed
            if current_error_rate > 10 * baseline_error_rate:
                anomalies.append("error_rate")
        
        if anomalies:
            self.logger.warning(f"Anomalies detected: {anomalies}")
            
            # Calculate taint level based on anomaly severity
            if len(anomalies) >= 2:
                self.update_taint_level(TaintLevel.COMPROMISED, f"Multiple anomalies: {anomalies}")
            else:
                self.update_taint_level(TaintLevel.SUSPICIOUS, f"Anomaly detected: {anomalies[0]}")
            
            return True
        
        return False
    
    def _update_integrity_hash(self) -> None:
        """Update component integrity hash."""
        component_data = f"{self.component_id}{self.state.status.value}{time.time()}".encode()
        self.state.calculate_integrity_hash(component_data)
    
    async def _broadcast_taint_alert(self) -> None:
        """Broadcast taint alert to all connected components."""
        for channel_name, component in self._communication_channels.items():
            try:
                await self.send_message(
                    component,
                    OpCode.TAINT_ALERT,
                    {'taint_level': self.state.taint_level.value, 'component_id': self.component_id},
                    priority=FrameFlags.PRIORITY_HIGH
                )
            except Exception as e:
                self.logger.error(f"Failed to send taint alert to {channel_name}: {e}")
    
    # Health Monitoring
    
    async def _health_check_loop(self) -> None:
        """Continuous health monitoring loop."""
        while not self._shutdown_event.is_set():
            try:
                await asyncio.sleep(self._health_check_interval)
                
                if self._shutdown_event.is_set():
                    break
                
                # Perform health check
                health_score = await self._perform_health_check()
                self.state.health_score = health_score
                
                # Detect anomalies
                self.detect_anomalies()
                
                # Update integrity hash
                self._update_integrity_hash()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Health check failed: {e}")
    
    # Default Message Handlers
    
    def _handle_ping(self, frame: BinaryFrame, params: Optional[Dict[str, Any]]) -> BinaryFrame:
        """Handle ping message."""
        return BinaryFrame(
            source_id=self.source_id,
            task_id=frame.task_id,
            opcode=OpCode.PONG,
            confidence=255
        )
    
    def _handle_taint_alert(self, frame: BinaryFrame, params: Optional[Dict[str, Any]]) -> None:
        """Handle taint alert from another component."""
        if params:
            source_component = params.get('component_id', 'unknown')
            taint_level = params.get('taint_level', 0)
            self.logger.warning(f"Received taint alert from {source_component}: level {taint_level}")
    
    def _handle_shutdown(self, frame: BinaryFrame, params: Optional[Dict[str, Any]]) -> None:
        """Handle shutdown message."""
        self.logger.info("Received shutdown signal")
        asyncio.create_task(self.shutdown())
    
    # Abstract Methods (to be implemented by subclasses)
    
    @abstractmethod
    async def _initialize(self) -> bool:
        """
        Initialize component-specific resources.
        
        Returns:
            True if initialization successful, False otherwise
        """
        pass
    
    @abstractmethod
    async def _cleanup(self) -> None:
        """Clean up component-specific resources."""
        pass
    
    @abstractmethod
    async def _perform_health_check(self) -> float:
        """
        Perform component-specific health check.
        
        Returns:
            Health score between 0.0 and 1.0
        """
        pass
    
    @abstractmethod
    async def process_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a component-specific request.
        
        Args:
            request: Request parameters
            
        Returns:
            Response data
        """
        pass