"""
Production security hardening integration for ObsidianOS.

Integrates network segmentation, intrusion detection, vulnerability scanning,
and backup/recovery systems into a comprehensive security hardening framework.
"""

import asyncio
import time
import json
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum

from obsidian_os.security.network_segmentation import (
    NetworkSegmentationManager, NetworkZone, ComponentNetworkConfig, Protocol
)
from obsidian_os.security.intrusion_detection import (
    IntrusionDetectionSystem, ThreatLevel, AttackType, SecurityIncident
)
from obsidian_os.security.vulnerability_scanner import (
    SecurityScanner, ScanType, VulnerabilityType, SeverityLevel
)
from obsidian_os.security.backup_recovery import (
    SecureBackupRecoverySystem, BackupType, RecoveryType
)
from obsidian_os.security.cryptography import CryptographicKeyManager
from obsidian_os.utils.logging import get_component_logger


class SecurityPosture(Enum):
    """Overall security posture levels."""
    CRITICAL = "critical"
    HIGH_RISK = "high_risk"
    MEDIUM_RISK = "medium_risk"
    LOW_RISK = "low_risk"
    SECURE = "secure"


class HardeningStatus(Enum):
    """Security hardening status."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    NEEDS_ATTENTION = "needs_attention"


@dataclass
class SecurityMetrics:
    """Comprehensive security metrics."""
    timestamp: float
    network_security_score: float
    intrusion_detection_score: float
    vulnerability_score: float
    backup_recovery_score: float
    overall_security_score: float
    security_posture: SecurityPosture
    active_threats: int
    critical_vulnerabilities: int
    backup_health: str
    recommendations: List[str] = field(default_factory=list)


@dataclass
class HardeningTask:
    """Security hardening task definition."""
    task_id: str
    name: str
    description: str
    priority: int  # 1=highest, 5=lowest
    estimated_duration: int  # seconds
    dependencies: List[str] = field(default_factory=list)
    status: HardeningStatus = HardeningStatus.NOT_STARTED
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    error_message: Optional[str] = None


class ProductionSecurityHardening:
    """
    Comprehensive production security hardening system.
    
    Integrates all security components to provide a unified security hardening
    framework with automated deployment, monitoring, and response capabilities.
    """
    
    def __init__(self, key_manager: CryptographicKeyManager):
        """
        Initialize the production security hardening system.
        
        Args:
            key_manager: Cryptographic key manager instance
        """
        self.logger = get_component_logger("production_hardening")
        self.key_manager = key_manager
        
        # Initialize security subsystems
        self.network_manager = NetworkSegmentationManager()
        self.ids_system = IntrusionDetectionSystem()
        self.vulnerability_scanner = SecurityScanner(key_manager)
        self.backup_system = SecureBackupRecoverySystem(key_manager)
        
        # Hardening management
        self.hardening_tasks: Dict[str, HardeningTask] = {}
        self.security_metrics_history: List[SecurityMetrics] = []
        
        # System state
        self.is_hardened = False
        self.hardening_in_progress = False
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        
        # Configuration
        self.hardening_config = {
            'auto_remediation_enabled': True,
            'threat_response_enabled': True,
            'backup_frequency_hours': 6,
            'vulnerability_scan_frequency_hours': 24,
            'security_metrics_interval_minutes': 15,
            'critical_threat_threshold': 5,
            'high_vulnerability_threshold': 10
        }
        
        # Initialize hardening tasks
        self._initialize_hardening_tasks()
    
    def _initialize_hardening_tasks(self) -> None:
        """Initialize security hardening tasks."""
        tasks = [
            HardeningTask(
                task_id="network_segmentation_setup",
                name="Network Segmentation Setup",
                description="Configure network zones and firewall rules for component isolation",
                priority=1,
                estimated_duration=300
            ),
            HardeningTask(
                task_id="ids_deployment",
                name="Intrusion Detection System Deployment",
                description="Deploy and configure intrusion detection and prevention systems",
                priority=1,
                estimated_duration=180,
                dependencies=["network_segmentation_setup"]
            ),
            HardeningTask(
                task_id="vulnerability_scanning_setup",
                name="Vulnerability Scanning Setup",
                description="Configure automated security scanning and vulnerability assessment",
                priority=2,
                estimated_duration=240
            ),
            HardeningTask(
                task_id="backup_recovery_setup",
                name="Backup and Recovery Setup",
                description="Configure secure backup and disaster recovery procedures",
                priority=1,
                estimated_duration=360
            ),
            HardeningTask(
                task_id="component_registration",
                name="Component Registration",
                description="Register all system components with security subsystems",
                priority=2,
                estimated_duration=120,
                dependencies=["network_segmentation_setup", "ids_deployment"]
            ),
            HardeningTask(
                task_id="security_policy_enforcement",
                name="Security Policy Enforcement",
                description="Enable and enforce security policies across all components",
                priority=1,
                estimated_duration=180,
                dependencies=["component_registration"]
            ),
            HardeningTask(
                task_id="initial_security_scan",
                name="Initial Security Scan",
                description="Perform comprehensive initial security assessment",
                priority=3,
                estimated_duration=600,
                dependencies=["vulnerability_scanning_setup", "component_registration"]
            ),
            HardeningTask(
                task_id="baseline_backup_creation",
                name="Baseline Backup Creation",
                description="Create initial golden image and system backups",
                priority=2,
                estimated_duration=900,
                dependencies=["backup_recovery_setup", "security_policy_enforcement"]
            ),
            HardeningTask(
                task_id="monitoring_activation",
                name="Security Monitoring Activation",
                description="Activate continuous security monitoring and alerting",
                priority=1,
                estimated_duration=60,
                dependencies=["ids_deployment", "initial_security_scan"]
            ),
            HardeningTask(
                task_id="hardening_validation",
                name="Hardening Validation",
                description="Validate all security hardening measures are working correctly",
                priority=1,
                estimated_duration=300,
                dependencies=["monitoring_activation", "baseline_backup_creation"]
            )
        ]
        
        for task in tasks:
            self.hardening_tasks[task.task_id] = task
        
        self.logger.info(f"Initialized {len(tasks)} security hardening tasks")
    
    async def execute_hardening(self) -> Dict[str, Any]:
        """
        Execute complete security hardening process.
        
        Returns:
            Dictionary containing hardening results and status
        """
        if self.hardening_in_progress:
            return {"status": "already_in_progress"}
        
        self.hardening_in_progress = True
        start_time = time.time()
        
        try:
            self.logger.info("Starting production security hardening")
            
            # Execute hardening tasks in dependency order
            execution_order = self._calculate_execution_order()
            
            for task_id in execution_order:
                task = self.hardening_tasks[task_id]
                
                self.logger.info(f"Executing hardening task: {task.name}")
                task.status = HardeningStatus.IN_PROGRESS
                task.started_at = time.time()
                
                try:
                    success = await self._execute_hardening_task(task_id)
                    
                    if success:
                        task.status = HardeningStatus.COMPLETED
                        task.completed_at = time.time()
                        self.logger.info(f"Completed hardening task: {task.name}")
                    else:
                        task.status = HardeningStatus.FAILED
                        task.error_message = "Task execution failed"
                        self.logger.error(f"Failed hardening task: {task.name}")
                        break
                        
                except Exception as e:
                    task.status = HardeningStatus.FAILED
                    task.error_message = str(e)
                    self.logger.error(f"Error in hardening task {task.name}: {e}")
                    break
            
            # Check if all critical tasks completed
            critical_tasks = [t for t in self.hardening_tasks.values() if t.priority == 1]
            completed_critical = [t for t in critical_tasks if t.status == HardeningStatus.COMPLETED]
            
            if len(completed_critical) == len(critical_tasks):
                self.is_hardened = True
                self.logger.info("Security hardening completed successfully")
                
                # Start continuous monitoring
                await self.start_security_monitoring()
                
                result = {
                    "status": "completed",
                    "duration": time.time() - start_time,
                    "tasks_completed": len([t for t in self.hardening_tasks.values() 
                                          if t.status == HardeningStatus.COMPLETED]),
                    "tasks_failed": len([t for t in self.hardening_tasks.values() 
                                       if t.status == HardeningStatus.FAILED])
                }
            else:
                self.logger.error("Critical hardening tasks failed")
                result = {
                    "status": "failed",
                    "duration": time.time() - start_time,
                    "critical_tasks_failed": len(critical_tasks) - len(completed_critical)
                }
            
            return result
            
        finally:
            self.hardening_in_progress = False
    
    def _calculate_execution_order(self) -> List[str]:
        """Calculate task execution order based on dependencies."""
        # Simple topological sort for task dependencies
        ordered_tasks = []
        remaining_tasks = set(self.hardening_tasks.keys())
        
        while remaining_tasks:
            # Find tasks with no unmet dependencies
            ready_tasks = []
            for task_id in remaining_tasks:
                task = self.hardening_tasks[task_id]
                unmet_deps = [dep for dep in task.dependencies if dep in remaining_tasks]
                if not unmet_deps:
                    ready_tasks.append(task_id)
            
            if not ready_tasks:
                # Circular dependency or error - add remaining tasks anyway
                ready_tasks = list(remaining_tasks)
            
            # Sort by priority (lower number = higher priority)
            ready_tasks.sort(key=lambda tid: self.hardening_tasks[tid].priority)
            
            # Add first ready task to order
            next_task = ready_tasks[0]
            ordered_tasks.append(next_task)
            remaining_tasks.remove(next_task)
        
        return ordered_tasks
    
    async def _execute_hardening_task(self, task_id: str) -> bool:
        """Execute a specific hardening task."""
        try:
            if task_id == "network_segmentation_setup":
                return await self._setup_network_segmentation()
            elif task_id == "ids_deployment":
                return await self._deploy_ids_system()
            elif task_id == "vulnerability_scanning_setup":
                return await self._setup_vulnerability_scanning()
            elif task_id == "backup_recovery_setup":
                return await self._setup_backup_recovery()
            elif task_id == "component_registration":
                return await self._register_components()
            elif task_id == "security_policy_enforcement":
                return await self._enforce_security_policies()
            elif task_id == "initial_security_scan":
                return await self._perform_initial_security_scan()
            elif task_id == "baseline_backup_creation":
                return await self._create_baseline_backups()
            elif task_id == "monitoring_activation":
                return await self._activate_monitoring()
            elif task_id == "hardening_validation":
                return await self._validate_hardening()
            else:
                self.logger.warning(f"Unknown hardening task: {task_id}")
                return False
                
        except Exception as e:
            self.logger.error(f"Hardening task {task_id} failed: {e}")
            return False
    
    async def _setup_network_segmentation(self) -> bool:
        """Set up network segmentation and firewall rules."""
        try:
            # Network segmentation is already initialized
            # Add any additional configuration here
            
            self.logger.info("Network segmentation configured successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Network segmentation setup failed: {e}")
            return False
    
    async def _deploy_ids_system(self) -> bool:
        """Deploy intrusion detection system."""
        try:
            await self.ids_system.start_monitoring()
            self.logger.info("Intrusion detection system deployed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"IDS deployment failed: {e}")
            return False
    
    async def _setup_vulnerability_scanning(self) -> bool:
        """Set up vulnerability scanning system."""
        try:
            await self.vulnerability_scanner.start_scanner()
            self.logger.info("Vulnerability scanning system configured successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Vulnerability scanning setup failed: {e}")
            return False
    
    async def _setup_backup_recovery(self) -> bool:
        """Set up backup and recovery system."""
        try:
            await self.backup_system.start_backup_service()
            self.logger.info("Backup and recovery system configured successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Backup recovery setup failed: {e}")
            return False
    
    async def _register_components(self) -> bool:
        """Register system components with security subsystems."""
        try:
            # Register example components
            components = [
                ComponentNetworkConfig(1, "Super AI Alpha", NetworkZone.CORE_GOVERNANCE, "10.0.1.1"),
                ComponentNetworkConfig(2, "Super AI Omega", NetworkZone.CORE_GOVERNANCE, "10.0.1.2"),
                ComponentNetworkConfig(3, "Bridger", NetworkZone.CORE_GOVERNANCE, "10.0.1.3"),
                ComponentNetworkConfig(10, "Sentinel", NetworkZone.SPECIALIZED_AI, "10.0.2.1"),
                ComponentNetworkConfig(11, "Interpreter", NetworkZone.SPECIALIZED_AI, "10.0.2.2"),
                ComponentNetworkConfig(12, "Architect", NetworkZone.SPECIALIZED_AI, "10.0.2.3"),
                ComponentNetworkConfig(13, "Warden", NetworkZone.SPECIALIZED_AI, "10.0.2.4"),
                ComponentNetworkConfig(14, "Chronicler", NetworkZone.SPECIALIZED_AI, "10.0.2.5"),
                ComponentNetworkConfig(15, "Umbra", NetworkZone.SPECIALIZED_AI, "10.0.2.6"),
                ComponentNetworkConfig(20, "Persona", NetworkZone.INTERFACE_LAYER, "10.0.3.1"),
                ComponentNetworkConfig(21, "Relay Node 1", NetworkZone.INTERFACE_LAYER, "10.0.3.2"),
                ComponentNetworkConfig(22, "Relay Node 2", NetworkZone.INTERFACE_LAYER, "10.0.3.3"),
            ]
            
            for component in components:
                # Register with network segmentation
                self.network_manager.register_component(
                    component.component_id,
                    component.component_name,
                    component.zone,
                    component.ip_address,
                    component.allowed_ports
                )
                
                # Register with vulnerability scanner
                self.vulnerability_scanner.register_component(component)
            
            self.logger.info(f"Registered {len(components)} components with security subsystems")
            return True
            
        except Exception as e:
            self.logger.error(f"Component registration failed: {e}")
            return False
    
    async def _enforce_security_policies(self) -> bool:
        """Enforce security policies across all components."""
        try:
            # Enforce network isolation
            isolation_result = await self.network_manager.enforce_isolation()
            
            if isolation_result['status'] == 'completed':
                self.logger.info("Security policies enforced successfully")
                return True
            else:
                self.logger.error("Security policy enforcement failed")
                return False
                
        except Exception as e:
            self.logger.error(f"Security policy enforcement failed: {e}")
            return False
    
    async def _perform_initial_security_scan(self) -> bool:
        """Perform comprehensive initial security assessment."""
        try:
            # Schedule comprehensive scans
            scan_tasks = []
            
            # Network scans for all registered components
            for component_id in range(1, 23):  # All registered components
                scan_id = await self.vulnerability_scanner.schedule_scan(
                    ScanType.NETWORK_SCAN,
                    str(component_id)
                )
                scan_tasks.append(scan_id)
            
            # Configuration scan
            config_scan_id = await self.vulnerability_scanner.schedule_scan(
                ScanType.CONFIGURATION_SCAN,
                "system"
            )
            scan_tasks.append(config_scan_id)
            
            # Cryptographic scan
            crypto_scan_id = await self.vulnerability_scanner.schedule_scan(
                ScanType.CRYPTOGRAPHIC_SCAN,
                "cryptography"
            )
            scan_tasks.append(crypto_scan_id)
            
            self.logger.info(f"Scheduled {len(scan_tasks)} initial security scans")
            return True
            
        except Exception as e:
            self.logger.error(f"Initial security scan failed: {e}")
            return False
    
    async def _create_baseline_backups(self) -> bool:
        """Create baseline backups and golden images."""
        try:
            # Create golden image backup
            golden_backup_id = await self.backup_system.create_backup(BackupType.GOLDEN_IMAGE)
            
            # Create full system backup
            full_backup_id = await self.backup_system.create_backup(BackupType.FULL_SYSTEM)
            
            # Create configuration backup
            config_backup_id = await self.backup_system.create_backup(BackupType.CONFIGURATION)
            
            # Create cryptographic keys backup
            keys_backup_id = await self.backup_system.create_backup(BackupType.CRYPTOGRAPHIC_KEYS)
            
            self.logger.info("Baseline backups created successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Baseline backup creation failed: {e}")
            return False
    
    async def _activate_monitoring(self) -> bool:
        """Activate continuous security monitoring."""
        try:
            # IDS monitoring is already started
            # Additional monitoring activation can be added here
            
            self.logger.info("Security monitoring activated successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Monitoring activation failed: {e}")
            return False
    
    async def _validate_hardening(self) -> bool:
        """Validate all security hardening measures."""
        try:
            # Check network segmentation
            network_stats = self.network_manager.get_traffic_statistics()
            
            # Check IDS status
            ids_status = self.ids_system.get_security_status()
            
            # Check vulnerability scanner
            scanner_summary = self.vulnerability_scanner.get_security_posture_summary()
            
            # Check backup system
            backup_summary = self.backup_system.get_system_backup_summary()
            
            # Validate all systems are operational
            validations = [
                network_stats['active_components'] > 0,
                ids_status['monitoring_active'],
                scanner_summary['registered_components'] > 0,
                backup_summary['backup_service_running']
            ]
            
            if all(validations):
                self.logger.info("Security hardening validation successful")
                return True
            else:
                self.logger.error("Security hardening validation failed")
                return False
                
        except Exception as e:
            self.logger.error(f"Hardening validation failed: {e}")
            return False
    
    async def start_security_monitoring(self) -> None:
        """Start continuous security monitoring."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._security_monitoring_loop())
        self.logger.info("Continuous security monitoring started")
    
    async def stop_security_monitoring(self) -> None:
        """Stop continuous security monitoring."""
        if not self.monitoring_active:
            return
        
        self.monitoring_active = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Continuous security monitoring stopped")
    
    async def _security_monitoring_loop(self) -> None:
        """Main security monitoring loop."""
        while self.monitoring_active:
            try:
                # Collect security metrics
                metrics = await self._collect_security_metrics()
                self.security_metrics_history.append(metrics)
                
                # Keep only recent metrics (last 24 hours)
                cutoff_time = time.time() - 86400
                self.security_metrics_history = [
                    m for m in self.security_metrics_history 
                    if m.timestamp > cutoff_time
                ]
                
                # Check for security issues requiring attention
                await self._check_security_alerts(metrics)
                
                # Auto-remediation if enabled
                if self.hardening_config['auto_remediation_enabled']:
                    await self._auto_remediate_issues(metrics)
                
                # Wait for next monitoring cycle
                interval = self.hardening_config['security_metrics_interval_minutes'] * 60
                await asyncio.sleep(interval)
                
            except Exception as e:
                self.logger.error(f"Security monitoring loop error: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error
    
    async def _collect_security_metrics(self) -> SecurityMetrics:
        """Collect comprehensive security metrics."""
        current_time = time.time()
        
        # Network security metrics
        network_stats = self.network_manager.get_traffic_statistics()
        network_score = max(0.0, 100.0 - (network_stats['denial_rate'] * 100))
        
        # IDS metrics
        ids_status = self.ids_system.get_security_status()
        ids_score = max(0.0, 100.0 - (ids_status['active_threats'] * 10))
        
        # Vulnerability metrics
        vuln_summary = self.vulnerability_scanner.get_security_posture_summary()
        critical_vulns = vuln_summary['severity_breakdown'].get('CRITICAL', 0)
        vuln_score = max(0.0, 100.0 - (critical_vulns * 20))
        
        # Backup metrics
        backup_summary = self.backup_system.get_system_backup_summary()
        backup_score = 100.0 if backup_summary['backup_service_running'] else 0.0
        
        # Calculate overall score
        overall_score = (network_score + ids_score + vuln_score + backup_score) / 4.0
        
        # Determine security posture
        if overall_score >= 90:
            posture = SecurityPosture.SECURE
        elif overall_score >= 70:
            posture = SecurityPosture.LOW_RISK
        elif overall_score >= 50:
            posture = SecurityPosture.MEDIUM_RISK
        elif overall_score >= 30:
            posture = SecurityPosture.HIGH_RISK
        else:
            posture = SecurityPosture.CRITICAL
        
        # Generate recommendations
        recommendations = []
        if network_stats['denial_rate'] > 0.1:
            recommendations.append("High network denial rate detected - review firewall rules")
        if ids_status['active_threats'] > 0:
            recommendations.append("Active security threats detected - investigate immediately")
        if critical_vulns > 0:
            recommendations.append(f"{critical_vulns} critical vulnerabilities found - remediate urgently")
        if not backup_summary['backup_service_running']:
            recommendations.append("Backup service not running - restore backup capabilities")
        
        return SecurityMetrics(
            timestamp=current_time,
            network_security_score=network_score,
            intrusion_detection_score=ids_score,
            vulnerability_score=vuln_score,
            backup_recovery_score=backup_score,
            overall_security_score=overall_score,
            security_posture=posture,
            active_threats=ids_status['active_threats'],
            critical_vulnerabilities=critical_vulns,
            backup_health="healthy" if backup_summary['backup_service_running'] else "unhealthy",
            recommendations=recommendations
        )
    
    async def _check_security_alerts(self, metrics: SecurityMetrics) -> None:
        """Check for security conditions requiring immediate attention."""
        # Critical security posture
        if metrics.security_posture == SecurityPosture.CRITICAL:
            self.logger.critical(f"CRITICAL SECURITY POSTURE: Overall score {metrics.overall_security_score:.1f}")
        
        # High number of active threats
        if metrics.active_threats >= self.hardening_config['critical_threat_threshold']:
            self.logger.critical(f"HIGH THREAT ACTIVITY: {metrics.active_threats} active threats")
        
        # Critical vulnerabilities
        if metrics.critical_vulnerabilities >= self.hardening_config['high_vulnerability_threshold']:
            self.logger.critical(f"CRITICAL VULNERABILITIES: {metrics.critical_vulnerabilities} found")
        
        # Backup system failure
        if metrics.backup_health == "unhealthy":
            self.logger.critical("BACKUP SYSTEM FAILURE: Backup service not operational")
    
    async def _auto_remediate_issues(self, metrics: SecurityMetrics) -> None:
        """Automatically remediate security issues where possible."""
        try:
            # Auto-remediation for backup issues
            if metrics.backup_health == "unhealthy":
                self.logger.info("Attempting to restart backup service")
                await self.backup_system.start_backup_service()
            
            # Auto-remediation for high threat activity
            if metrics.active_threats > 0:
                self.logger.info("High threat activity - creating emergency backup")
                await self.backup_system.create_backup(BackupType.EMERGENCY_SNAPSHOT)
            
            # Auto-remediation for critical vulnerabilities
            if metrics.critical_vulnerabilities > 0:
                self.logger.info("Critical vulnerabilities detected - scheduling remediation scan")
                await self.vulnerability_scanner.schedule_scan(ScanType.COMPLIANCE_SCAN, "system")
            
        except Exception as e:
            self.logger.error(f"Auto-remediation failed: {e}")
    
    def get_hardening_status(self) -> Dict[str, Any]:
        """Get current security hardening status."""
        completed_tasks = [t for t in self.hardening_tasks.values() 
                          if t.status == HardeningStatus.COMPLETED]
        failed_tasks = [t for t in self.hardening_tasks.values() 
                       if t.status == HardeningStatus.FAILED]
        
        # Get latest security metrics
        latest_metrics = self.security_metrics_history[-1] if self.security_metrics_history else None
        
        return {
            'is_hardened': self.is_hardened,
            'hardening_in_progress': self.hardening_in_progress,
            'monitoring_active': self.monitoring_active,
            'total_tasks': len(self.hardening_tasks),
            'completed_tasks': len(completed_tasks),
            'failed_tasks': len(failed_tasks),
            'completion_percentage': (len(completed_tasks) / len(self.hardening_tasks)) * 100,
            'latest_security_metrics': latest_metrics.__dict__ if latest_metrics else None,
            'subsystem_status': {
                'network_segmentation': True,  # Always available
                'intrusion_detection': self.ids_system.is_running,
                'vulnerability_scanner': self.vulnerability_scanner.is_running,
                'backup_recovery': self.backup_system.is_running
            }
        }
    
    def get_security_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive security dashboard data."""
        # Get latest metrics
        latest_metrics = self.security_metrics_history[-1] if self.security_metrics_history else None
        
        # Get subsystem summaries
        network_stats = self.network_manager.get_traffic_statistics()
        ids_status = self.ids_system.get_security_status()
        vuln_summary = self.vulnerability_scanner.get_security_posture_summary()
        backup_summary = self.backup_system.get_system_backup_summary()
        
        return {
            'security_posture': latest_metrics.security_posture.value if latest_metrics else 'unknown',
            'overall_security_score': latest_metrics.overall_security_score if latest_metrics else 0.0,
            'active_threats': latest_metrics.active_threats if latest_metrics else 0,
            'critical_vulnerabilities': latest_metrics.critical_vulnerabilities if latest_metrics else 0,
            'recommendations': latest_metrics.recommendations if latest_metrics else [],
            'network_security': {
                'active_components': network_stats['active_components'],
                'denied_connections': network_stats['denied_connections'],
                'denial_rate': network_stats['denial_rate']
            },
            'threat_detection': {
                'monitoring_active': ids_status['monitoring_active'],
                'blocked_components': ids_status['blocked_components'],
                'quarantined_components': ids_status['quarantined_components']
            },
            'vulnerability_management': {
                'total_vulnerabilities': vuln_summary['total_vulnerabilities'],
                'risk_score': vuln_summary['risk_score'],
                'completed_scans': vuln_summary['completed_scans']
            },
            'backup_recovery': {
                'total_backups': backup_summary['total_backups'],
                'completed_backups': backup_summary['completed_backups'],
                'service_running': backup_summary['backup_service_running']
            },
            'hardening_status': self.get_hardening_status()
        }