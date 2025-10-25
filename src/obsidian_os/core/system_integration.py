"""
System Integration and Orchestration for ObsidianOS.

Provides end-to-end system integration, startup/shutdown sequences,
component lifecycle management, and system health monitoring.
"""

import asyncio
import time
import signal
import sys
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from enum import Enum
import threading

from obsidian_os.components.base_component import BaseAIComponent, ComponentType, ComponentStatus
from obsidian_os.core.super_ai_alpha import SuperAIAlpha
from obsidian_os.core.super_ai_omega import SuperAIOmega
from obsidian_os.core.bridger import BridgerCluster
from obsidian_os.interfaces.persona import Persona
from obsidian_os.interfaces.relay_network import RelayNetwork, NodeSpecialization
from obsidian_os.components.sentinel import SentinelComponent
from obsidian_os.components.interpreter import InterpreterComponent
from obsidian_os.components.architect import ArchitectComponent
from obsidian_os.components.warden import WardenComponent
from obsidian_os.components.chronicler import ChroniclerComponent
from obsidian_os.components.umbra import UmbraComponent
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.security.binary_frame import OpCode
from obsidian_os.core.config import get_config
from obsidian_os.utils.logging import get_component_logger
from obsidian_os.utils.system_monitor import get_system_monitor, SystemMonitor
from obsidian_os.interfaces.web_dashboard import get_web_dashboard, WebDashboard
from obsidian_os.core.quantum_computing import get_quantum_manager, QuantumComputingManager
from obsidian_os.core.generative_ai_systems import GenerativeAIManager


class SystemState(Enum):
    """Overall system states."""
    UNINITIALIZED = "uninitialized"
    INITIALIZING = "initializing"
    RUNNING = "running"
    DEGRADED = "degraded"
    SHUTTING_DOWN = "shutting_down"
    SHUTDOWN = "shutdown"
    ERROR = "error"


class StartupPhase(Enum):
    """System startup phases."""
    SECURITY_INIT = "security_initialization"
    CORE_COMPONENTS = "core_components"
    SPECIALIZED_COMPONENTS = "specialized_components"
    INTERFACE_LAYER = "interface_layer"
    COMMUNICATION_SETUP = "communication_setup"
    HEALTH_VERIFICATION = "health_verification"
    COMPLETE = "complete"


@dataclass
class ComponentInfo:
    """Information about a system component."""
    component: BaseAIComponent
    component_type: ComponentType
    startup_priority: int
    dependencies: List[str] = field(default_factory=list)
    is_critical: bool = True
    startup_timeout: float = 30.0


@dataclass
class SystemHealthStatus:
    """Overall system health status."""
    system_state: SystemState
    overall_health_score: float
    component_health: Dict[str, float]
    critical_issues: List[str]
    warnings: List[str]
    uptime: float
    last_health_check: float = field(default_factory=time.time)


class ObsidianOSIntegration:
    """
    Main system integration orchestrator for ObsidianOS.
    
    Manages the complete system lifecycle including:
    - Component initialization and startup sequencing
    - Inter-component communication setup
    - System health monitoring and diagnostics
    - Graceful shutdown and cleanup
    """
    
    def __init__(self):
        """Initialize system integration orchestrator."""
        self.logger = get_component_logger("system_integration")
        
        # System state
        self.system_state = SystemState.UNINITIALIZED
        self.startup_time: Optional[float] = None
        
        # Component registry
        self.components: Dict[str, ComponentInfo] = {}
        self.component_startup_order: List[str] = []
        
        # Core system components
        self.key_manager: Optional[CryptographicKeyManager] = None
        self.bridger_cluster: Optional[BridgerCluster] = None
        self.super_ai_alpha: Optional[SuperAIAlpha] = None
        self.super_ai_omega: Optional[SuperAIOmega] = None
        self.persona: Optional[Persona] = None
        self.relay_network: Optional[RelayNetwork] = None
        
        # Specialized AI components
        self.sentinel: Optional[SentinelComponent] = None
        self.interpreter: Optional[InterpreterComponent] = None
        self.architect: Optional[ArchitectComponent] = None
        self.warden: Optional[WardenComponent] = None
        self.chronicler: Optional[ChroniclerComponent] = None
        self.umbra: Optional[UmbraComponent] = None
        
        # System monitoring
        self.system_monitor = get_system_monitor()
        self.web_dashboard = get_web_dashboard()
        self.quantum_manager: Optional[QuantumComputingManager] = None
        self.generative_ai_manager: Optional[GenerativeAIManager] = None
        self.health_monitor_task: Optional[asyncio.Task] = None
        self.health_check_interval = 30.0  # seconds
        self.system_health = SystemHealthStatus(
            system_state=SystemState.UNINITIALIZED,
            overall_health_score=0.0,
            component_health={},
            critical_issues=[],
            warnings=[],
            uptime=0.0
        )
        
        # Shutdown handling
        self.shutdown_event = asyncio.Event()
        self.shutdown_timeout = 60.0  # seconds
        
        self.logger.info("ObsidianOS Integration orchestrator initialized")
    
    async def startup_system(self) -> bool:
        """
        Start the complete ObsidianOS system with proper sequencing.
        
        Returns:
            True if startup successful, False otherwise
        """
        try:
            self.logger.info("Starting ObsidianOS system...")
            self.system_state = SystemState.INITIALIZING
            self.startup_time = time.time()
            
            # Phase 1: Security Infrastructure
            if not await self._startup_phase_security():
                return False
            
            # Phase 2: Core Governance Components
            if not await self._startup_phase_core():
                return False
            
            # Phase 3: Specialized AI Components
            if not await self._startup_phase_specialized():
                return False
            
            # Phase 4: Interface Layer
            if not await self._startup_phase_interface():
                return False
            
            # Phase 5: Communication Setup
            if not await self._startup_phase_communication():
                return False
            
            # Phase 6: Health Verification
            if not await self._startup_phase_verification():
                return False
            
            # Start system monitoring
            await self._start_system_monitoring()
            
            # Setup signal handlers for graceful shutdown
            self._setup_signal_handlers()
            
            self.system_state = SystemState.RUNNING
            uptime = time.time() - self.startup_time
            self.logger.info(f"ObsidianOS system startup complete in {uptime:.2f} seconds")
            
            return True
            
        except Exception as e:
            self.logger.error(f"System startup failed: {e}")
            self.system_state = SystemState.ERROR
            return False
    
    async def _startup_phase_security(self) -> bool:
        """Phase 1: Initialize security infrastructure."""
        self.logger.info("Phase 1: Initializing security infrastructure...")
        
        try:
            # Initialize cryptographic key manager
            self.key_manager = CryptographicKeyManager()
            await self.key_manager.initialize()
            
            # Initialize Bridger cluster (3-node consensus system)
            self.bridger_cluster = BridgerCluster(self.key_manager)
            if not await self.bridger_cluster.startup():
                self.logger.error("Failed to start Bridger cluster")
                return False
            
            self.logger.info("Security infrastructure initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Security initialization failed: {e}")
            return False
    
    async def _startup_phase_core(self) -> bool:
        """Phase 2: Initialize core governance components."""
        self.logger.info("Phase 2: Initializing core governance components...")
        
        try:
            # Initialize Super AI Alpha (Logic Director)
            self.super_ai_alpha = SuperAIAlpha()
            if not await self.super_ai_alpha.startup():
                self.logger.error("Failed to start Super AI Alpha")
                return False
            
            self._register_component("super_ai_alpha", self.super_ai_alpha, 1, is_critical=True)
            
            # Initialize Super AI Omega (Stability Director)
            self.super_ai_omega = SuperAIOmega()
            if not await self.super_ai_omega.startup():
                self.logger.error("Failed to start Super AI Omega")
                return False
            
            self._register_component("super_ai_omega", self.super_ai_omega, 1, is_critical=True)
            
            # Initialize Quantum Computing Manager
            self.quantum_manager = await get_quantum_manager()
            self.logger.info("Quantum computing manager initialized")
            
            # Initialize Generative AI Manager
            self.generative_ai_manager = GenerativeAIManager(get_config())
            await self.generative_ai_manager.initialize(input_dim=784)
            self.logger.info("Generative AI manager initialized")
            
            self.logger.info("Core governance components initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Core component initialization failed: {e}")
            return False
    
    async def _startup_phase_specialized(self) -> bool:
        """Phase 3: Initialize specialized AI components."""
        self.logger.info("Phase 3: Initializing specialized AI components...")
        
        try:
            # Alpha's managed components
            self.sentinel = SentinelComponent()
            self.interpreter = InterpreterComponent()
            self.architect = ArchitectComponent()
            
            # Omega's managed components
            self.warden = WardenComponent()
            self.chronicler = ChroniclerComponent()
            self.umbra = UmbraComponent()
            
            # Start all specialized components
            specialized_components = [
                ("sentinel", self.sentinel, 2),
                ("interpreter", self.interpreter, 2),
                ("architect", self.architect, 2),
                ("warden", self.warden, 2),
                ("chronicler", self.chronicler, 2),
                ("umbra", self.umbra, 2)
            ]
            
            for name, component, priority in specialized_components:
                if not await component.startup():
                    self.logger.error(f"Failed to start {name}")
                    return False
                
                self._register_component(name, component, priority, is_critical=True)
            
            # Register components with their respective Super AIs
            self.super_ai_alpha.register_managed_component("sentinel", self.sentinel)
            self.super_ai_alpha.register_managed_component("interpreter", self.interpreter)
            self.super_ai_alpha.register_managed_component("architect", self.architect)
            
            self.super_ai_omega.register_managed_component("warden", self.warden)
            self.super_ai_omega.register_managed_component("chronicler", self.chronicler)
            self.super_ai_omega.register_managed_component("umbra", self.umbra)
            
            self.logger.info("Specialized AI components initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Specialized component initialization failed: {e}")
            return False
    
    async def _startup_phase_interface(self) -> bool:
        """Phase 4: Initialize interface layer."""
        self.logger.info("Phase 4: Initializing interface layer...")
        
        try:
            # Initialize Persona (natural language interface)
            self.persona = Persona()
            if not await self.persona.startup():
                self.logger.error("Failed to start Persona")
                return False
            
            self._register_component("persona", self.persona, 3, is_critical=True)
            
            # Initialize Relay Network (6 specialized nodes)
            self.relay_network = RelayNetwork()
            if not await self.relay_network.initialize():
                self.logger.error("Failed to initialize Relay Network")
                return False
            
            self.logger.info("Interface layer initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Interface layer initialization failed: {e}")
            return False
    
    async def _startup_phase_communication(self) -> bool:
        """Phase 5: Setup inter-component communication channels."""
        self.logger.info("Phase 5: Setting up communication channels...")
        
        try:
            # Connect Persona to Relay Network
            for spec in NodeSpecialization:
                if spec in self.relay_network.nodes:
                    relay_node = self.relay_network.nodes[spec]
                    self.persona.add_relay_channel(spec.value, relay_node)
            
            # Setup communication between Super AIs and Bridger
            for node_id, bridger_node in self.bridger_cluster.nodes.items():
                self.super_ai_alpha.add_communication_channel(f"bridger_{node_id}", bridger_node)
                self.super_ai_omega.add_communication_channel(f"bridger_{node_id}", bridger_node)
            
            # Setup cross-tier communication (Alpha <-> Omega coordination)
            self.super_ai_alpha.add_communication_channel("omega", self.super_ai_omega)
            self.super_ai_omega.add_communication_channel("alpha", self.super_ai_alpha)
            
            self.logger.info("Communication channels established successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Communication setup failed: {e}")
            return False
    
    async def _startup_phase_verification(self) -> bool:
        """Phase 6: Verify system health and readiness."""
        self.logger.info("Phase 6: Verifying system health...")
        
        try:
            # Perform initial health check on all components
            health_results = await self._perform_comprehensive_health_check()
            
            # Check if all critical components are healthy
            critical_failures = []
            for name, info in self.components.items():
                if info.is_critical:
                    health_score = health_results.get(name, 0.0)
                    if health_score < 0.5:
                        critical_failures.append(f"{name}: {health_score:.2f}")
            
            if critical_failures:
                self.logger.error(f"Critical component health failures: {critical_failures}")
                return False
            
            # Verify inter-component communication
            if not await self._verify_communication_channels():
                self.logger.error("Communication channel verification failed")
                return False
            
            self.logger.info("System health verification completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Health verification failed: {e}")
            return False
    
    async def shutdown_system(self) -> bool:
        """
        Gracefully shutdown the complete ObsidianOS system.
        
        Returns:
            True if shutdown successful, False otherwise
        """
        try:
            self.logger.info("Initiating ObsidianOS system shutdown...")
            self.system_state = SystemState.SHUTTING_DOWN
            
            # Signal shutdown to all components
            self.shutdown_event.set()
            
            # Stop system monitoring
            await self.system_monitor.stop_monitoring()
            
            # Stop web dashboard
            self.web_dashboard.stop()
            
            if self.health_monitor_task:
                self.health_monitor_task.cancel()
                try:
                    await self.health_monitor_task
                except asyncio.CancelledError:
                    pass
            
            # Shutdown components in reverse order of startup
            shutdown_order = list(reversed(self.component_startup_order))
            
            for component_name in shutdown_order:
                if component_name in self.components:
                    component_info = self.components[component_name]
                    try:
                        self.logger.info(f"Shutting down {component_name}...")
                        
                        # Use timeout for shutdown
                        await asyncio.wait_for(
                            component_info.component.shutdown(),
                            timeout=component_info.startup_timeout
                        )
                        
                        self.logger.info(f"{component_name} shutdown complete")
                        
                    except asyncio.TimeoutError:
                        self.logger.error(f"{component_name} shutdown timed out")
                    except Exception as e:
                        self.logger.error(f"{component_name} shutdown failed: {e}")
            
            # Shutdown infrastructure components
            if self.relay_network:
                await self.relay_network.shutdown()
            
            if self.bridger_cluster:
                await self.bridger_cluster.shutdown()
            
            if self.key_manager:
                await self.key_manager.cleanup()
            
            self.system_state = SystemState.SHUTDOWN
            
            if self.startup_time:
                total_uptime = time.time() - self.startup_time
                self.logger.info(f"ObsidianOS system shutdown complete. Total uptime: {total_uptime:.2f} seconds")
            
            return True
            
        except Exception as e:
            self.logger.error(f"System shutdown failed: {e}")
            self.system_state = SystemState.ERROR
            return False
    
    async def get_system_health(self) -> SystemHealthStatus:
        """Get comprehensive system health status."""
        try:
            # Update health information
            component_health = await self._perform_comprehensive_health_check()
            
            # Calculate overall health score
            if component_health:
                overall_health = sum(component_health.values()) / len(component_health)
            else:
                overall_health = 0.0
            
            # Identify critical issues and warnings
            critical_issues = []
            warnings = []
            
            for name, health_score in component_health.items():
                component_info = self.components.get(name)
                if component_info and component_info.is_critical and health_score < 0.3:
                    critical_issues.append(f"Critical component {name} health: {health_score:.2f}")
                elif health_score < 0.7:
                    warnings.append(f"Component {name} degraded health: {health_score:.2f}")
            
            # Determine system state based on health
            if critical_issues:
                system_state = SystemState.ERROR
            elif warnings or overall_health < 0.8:
                system_state = SystemState.DEGRADED
            else:
                system_state = SystemState.RUNNING
            
            # Calculate uptime
            uptime = time.time() - self.startup_time if self.startup_time else 0.0
            
            self.system_health = SystemHealthStatus(
                system_state=system_state,
                overall_health_score=overall_health,
                component_health=component_health,
                critical_issues=critical_issues,
                warnings=warnings,
                uptime=uptime
            )
            
            return self.system_health
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return SystemHealthStatus(
                system_state=SystemState.ERROR,
                overall_health_score=0.0,
                component_health={},
                critical_issues=[f"Health check error: {str(e)}"],
                warnings=[],
                uptime=0.0
            )
    
    async def process_user_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process user request through the complete system pipeline.
        
        Args:
            request: User request data
            
        Returns:
            System response
        """
        try:
            if self.system_state != SystemState.RUNNING:
                return {
                    'error': f'System not ready (state: {self.system_state.value})',
                    'system_state': self.system_state.value
                }
            
            if not self.persona:
                return {'error': 'Persona interface not available'}
            
            # Process through Persona (natural language interface)
            response = await self.persona.process_request(request)
            
            # Add system metadata
            response['system_metadata'] = {
                'system_state': self.system_state.value,
                'processing_timestamp': time.time(),
                'system_uptime': time.time() - self.startup_time if self.startup_time else 0.0
            }
            
            return response
            
        except Exception as e:
            self.logger.error(f"Request processing failed: {e}")
            return {
                'error': f'Request processing failed: {str(e)}',
                'system_state': self.system_state.value
            }
    
    def _register_component(self, 
                          name: str, 
                          component: BaseAIComponent, 
                          priority: int,
                          dependencies: Optional[List[str]] = None,
                          is_critical: bool = True,
                          timeout: float = 30.0) -> None:
        """Register a component in the system registry."""
        self.components[name] = ComponentInfo(
            component=component,
            component_type=component.state.component_type,
            startup_priority=priority,
            dependencies=dependencies or [],
            is_critical=is_critical,
            startup_timeout=timeout
        )
        
        # Add to startup order (sorted by priority)
        self.component_startup_order.append(name)
        self.component_startup_order.sort(key=lambda x: self.components[x].startup_priority)
    
    async def _perform_comprehensive_health_check(self) -> Dict[str, float]:
        """Perform health check on all registered components."""
        health_results = {}
        
        for name, component_info in self.components.items():
            try:
                health_status = component_info.component.get_health_status()
                health_score = health_status.get('health_score', 0.0)
                health_results[name] = health_score
                
            except Exception as e:
                self.logger.error(f"Health check failed for {name}: {e}")
                health_results[name] = 0.0
        
        # Add quantum computing system health
        if self.quantum_manager:
            try:
                quantum_metrics = await self.quantum_manager.get_system_metrics()
                total_components = quantum_metrics.get('total_quantum_components', 0)
                # Health score based on number of active components (normalized)
                quantum_health = min(1.0, total_components / 10.0) if total_components > 0 else 1.0
                health_results['quantum_computing'] = quantum_health
            except Exception as e:
                self.logger.error(f"Quantum computing health check failed: {e}")
                health_results['quantum_computing'] = 0.0
        
        # Add generative AI system health
        if self.generative_ai_manager:
            try:
                gen_ai_status = self.generative_ai_manager.get_system_status()
                # Health score based on initialization and available models
                if gen_ai_status['initialized']:
                    model_count = len(gen_ai_status['models_available'])
                    gen_ai_health = min(1.0, model_count / 4.0)  # 4 expected models
                else:
                    gen_ai_health = 0.0
                health_results['generative_ai'] = gen_ai_health
            except Exception as e:
                self.logger.error(f"Generative AI health check failed: {e}")
                health_results['generative_ai'] = 0.0
        
        return health_results
    
    async def _verify_communication_channels(self) -> bool:
        """Verify that inter-component communication is working."""
        try:
            # Test Alpha -> Omega communication
            if self.super_ai_alpha and self.super_ai_omega:
                test_response = await self.super_ai_alpha.send_message(
                    self.super_ai_omega,
                    OpCode.PING,
                    {'test': 'communication_verification'}
                )
                if not test_response:
                    self.logger.error("Alpha -> Omega communication failed")
                    return False
            
            # Test Persona -> Relay Network communication
            if self.persona and self.relay_network:
                # Test communication with first available relay node
                for spec, node in self.relay_network.nodes.items():
                    test_response = await self.persona.send_message(
                        node,
                        OpCode.PING,
                        {'test': 'relay_verification'}
                    )
                    if test_response:
                        break
                else:
                    self.logger.error("Persona -> Relay Network communication failed")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Communication verification failed: {e}")
            return False
    
    async def _start_system_monitoring(self) -> None:
        """Start comprehensive system monitoring."""
        # Register all components with the system monitor
        for name, component_info in self.components.items():
            self.system_monitor.register_component(name, component_info.component)
        
        # Start the monitoring system
        await self.system_monitor.start_monitoring()
        
        # Start web dashboard
        if self.web_dashboard.start():
            self.logger.info(f"Web dashboard available at: {self.web_dashboard.get_dashboard_url()}")
        
        # Start health monitoring loop
        self.health_monitor_task = asyncio.create_task(self._health_monitoring_loop())
        
        self.logger.info("Comprehensive system monitoring started")
    
    async def _health_monitoring_loop(self) -> None:
        """Continuous health monitoring loop."""
        while not self.shutdown_event.is_set():
            try:
                await asyncio.sleep(self.health_check_interval)
                
                if self.shutdown_event.is_set():
                    break
                
                # Perform health check
                await self.get_system_health()
                
                # Log health status periodically
                if self.system_health.critical_issues:
                    self.logger.error(f"Critical issues detected: {self.system_health.critical_issues}")
                elif self.system_health.warnings:
                    self.logger.warning(f"System warnings: {self.system_health.warnings}")
                else:
                    self.logger.debug(f"System health: {self.system_health.overall_health_score:.2f}")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Health monitoring error: {e}")
    
    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            asyncio.create_task(self.shutdown_system())
        
        # Setup handlers for common shutdown signals
        if hasattr(signal, 'SIGTERM'):
            signal.signal(signal.SIGTERM, signal_handler)
        if hasattr(signal, 'SIGINT'):
            signal.signal(signal.SIGINT, signal_handler)
    
    def get_system_diagnostics(self) -> Dict[str, Any]:
        """Get comprehensive system diagnostic information."""
        diagnostics = {
            'system_state': self.system_state.value,
            'uptime': time.time() - self.startup_time if self.startup_time else 0.0,
            'component_count': len(self.components),
            'health_status': {
                'overall_score': self.system_health.overall_health_score,
                'critical_issues': len(self.system_health.critical_issues),
                'warnings': len(self.system_health.warnings)
            },
            'components': {}
        }
        
        # Add component-specific diagnostics
        for name, component_info in self.components.items():
            try:
                health_status = component_info.component.get_health_status()
                diagnostics['components'][name] = {
                    'type': component_info.component_type.value,
                    'health_score': health_status.get('health_score', 0.0),
                    'status': health_status.get('status', 'unknown'),
                    'is_critical': component_info.is_critical
                }
            except Exception as e:
                diagnostics['components'][name] = {
                    'error': str(e),
                    'is_critical': component_info.is_critical
                }
        
        return diagnostics
    
    def get_monitoring_dashboard(self) -> Dict[str, Any]:
        """Get real-time monitoring dashboard data."""
        return self.system_monitor.get_dashboard_data()
    
    def get_historical_analysis(self, hours: int = 24) -> Dict[str, Any]:
        """Get historical analysis and trend reporting."""
        return self.system_monitor.get_historical_analysis(hours)
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get active system alerts."""
        alerts = self.system_monitor.get_active_alerts()
        return [
            {
                'id': alert.alert_id,
                'severity': alert.severity.value,
                'component': alert.component_id,
                'metric': alert.metric_name,
                'message': alert.message,
                'timestamp': alert.timestamp,
                'acknowledged': alert.acknowledged
            }
            for alert in alerts
        ]
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge a system alert."""
        return self.system_monitor.acknowledge_alert(alert_id)
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve a system alert."""
        return self.system_monitor.resolve_alert(alert_id)
    
    async def generate_creative_content(self, 
                                      content_type: str,
                                      prompt: Optional[Any] = None,
                                      **kwargs) -> Any:
        """
        Generate creative content using the generative AI systems.
        
        Args:
            content_type: Type of content ("diffusion", "gan", "vae", "creative")
            prompt: Optional prompt for generation
            **kwargs: Additional generation parameters
            
        Returns:
            Generated content or error response
        """
        try:
            if not self.generative_ai_manager:
                return {'error': 'Generative AI system not available'}
            
            if self.system_state != SystemState.RUNNING:
                return {
                    'error': f'System not ready (state: {self.system_state.value})',
                    'system_state': self.system_state.value
                }
            
            # Generate content through the generative AI manager
            content = await self.generative_ai_manager.generate_content(
                content_type, prompt, **kwargs
            )
            
            return {
                'content': content,
                'content_type': content_type,
                'generation_timestamp': time.time(),
                'system_state': self.system_state.value
            }
            
        except Exception as e:
            self.logger.error(f"Creative content generation failed: {e}")
            return {
                'error': f'Content generation failed: {str(e)}',
                'content_type': content_type
            }
    
    def get_generative_ai_status(self) -> Dict[str, Any]:
        """Get status of generative AI systems."""
        if self.generative_ai_manager:
            return self.generative_ai_manager.get_system_status()
        else:
            return {'error': 'Generative AI system not initialized'}


# Global system integration instance
_system_integration: Optional[ObsidianOSIntegration] = None


def get_system_integration() -> ObsidianOSIntegration:
    """Get the global system integration instance."""
    global _system_integration
    if _system_integration is None:
        _system_integration = ObsidianOSIntegration()
    return _system_integration


async def main():
    """Main entry point for ObsidianOS system."""
    system = get_system_integration()
    
    try:
        # Start the system
        if await system.startup_system():
            print("ObsidianOS started successfully!")
            
            # Keep the system running until shutdown signal
            await system.shutdown_event.wait()
        else:
            print("ObsidianOS startup failed!")
            return 1
            
    except KeyboardInterrupt:
        print("\nReceived interrupt signal, shutting down...")
    except Exception as e:
        print(f"System error: {e}")
        return 1
    finally:
        # Ensure clean shutdown
        await system.shutdown_system()
    
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))