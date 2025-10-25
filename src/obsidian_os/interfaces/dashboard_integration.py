"""
Dashboard Integration Module for ObsidianOS Health Dashboard.

Integrates all monitoring components into a unified health dashboard system
with comprehensive monitoring, alerting, and administrative capabilities.
"""

import asyncio
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

from obsidian_os.utils.system_monitor import SystemMonitor, get_system_monitor
from obsidian_os.interfaces.health_dashboard import HealthDashboard, DashboardConfig, get_health_dashboard
from obsidian_os.interfaces.health_dashboard_server import HealthDashboardServer
from obsidian_os.utils.logging import get_component_logger

# Optional imports
try:
    from obsidian_os.monitoring.prometheus_exporter import PrometheusExporter, get_prometheus_exporter
except ImportError:
    PrometheusExporter = None
    get_prometheus_exporter = None

try:
    from obsidian_os.monitoring.grafana_integration import GrafanaDashboardManager, get_grafana_manager
except ImportError:
    GrafanaDashboardManager = None
    get_grafana_manager = None

try:
    from obsidian_os.monitoring.intelligent_alerting import IntelligentAlertManager, get_intelligent_alert_manager
except ImportError:
    IntelligentAlertManager = None
    get_intelligent_alert_manager = None


@dataclass
class DashboardIntegrationConfig:
    """Configuration for dashboard integration."""
    # Health dashboard settings
    dashboard_port: int = 8081
    dashboard_host: str = 'localhost'
    
    # Prometheus settings
    prometheus_port: int = 9090
    enable_prometheus: bool = True
    
    # Grafana settings
    grafana_url: str = "http://localhost:3000"
    grafana_username: str = "admin"
    grafana_password: str = "admin"
    enable_grafana: bool = False  # Optional, requires Grafana server
    
    # Intelligent alerting settings
    enable_intelligent_alerting: bool = True
    
    # Dashboard configuration
    dashboard_config: Optional[DashboardConfig] = None


class DashboardIntegration:
    """
    Unified dashboard integration system for ObsidianOS.
    
    Integrates all monitoring and dashboard components into a cohesive
    system health monitoring and management platform.
    """
    
    def __init__(self, config: Optional[DashboardIntegrationConfig] = None):
        """Initialize dashboard integration."""
        self.config = config or DashboardIntegrationConfig()
        self.logger = get_component_logger("dashboard_integration")
        
        # Core components
        self.system_monitor = None
        self.health_dashboard = None
        self.dashboard_server = None
        self.prometheus_exporter = None
        self.grafana_manager = None
        self.intelligent_alerting = None
        
        # Integration state
        self.is_running = False
        self.start_time: Optional[float] = None
        
        self.logger.info("Dashboard integration initialized")
    
    async def start(self) -> None:
        """Start the integrated dashboard system."""
        try:
            self.start_time = time.time()
            
            # Initialize system monitor
            self.system_monitor = get_system_monitor()
            await self.system_monitor.start_monitoring()
            
            # Initialize health dashboard
            dashboard_config = self.config.dashboard_config or DashboardConfig()
            self.health_dashboard = get_health_dashboard(
                self.system_monitor, 
                config=dashboard_config,
                port=self.config.dashboard_port
            )
            await self.health_dashboard.start()
            
            # Initialize dashboard server
            self.dashboard_server = HealthDashboardServer(
                self.health_dashboard,
                host=self.config.dashboard_host,
                port=self.config.dashboard_port
            )
            if not self.dashboard_server.start():
                raise Exception("Failed to start dashboard server")
            
            # Initialize Prometheus exporter (optional)
            if self.config.enable_prometheus and PrometheusExporter and get_prometheus_exporter:
                try:
                    self.prometheus_exporter = get_prometheus_exporter(self.system_monitor)
                    await self.prometheus_exporter.start_server()
                    self.logger.info("Prometheus exporter started")
                except Exception as e:
                    self.logger.warning(f"Prometheus exporter failed to start: {e}")
                    self.prometheus_exporter = None
            
            # Initialize Grafana integration (optional)
            if self.config.enable_grafana and GrafanaDashboardManager and get_grafana_manager:
                try:
                    self.grafana_manager = get_grafana_manager(
                        grafana_url=self.config.grafana_url,
                        username=self.config.grafana_username,
                        password=self.config.grafana_password
                    )
                    await self.grafana_manager.initialize()
                    await self.grafana_manager.setup_default_dashboards()
                    self.logger.info("Grafana integration started")
                except Exception as e:
                    self.logger.warning(f"Grafana integration failed to start: {e}")
                    self.grafana_manager = None
            
            # Initialize intelligent alerting (optional)
            if self.config.enable_intelligent_alerting and IntelligentAlertManager and get_intelligent_alert_manager:
                try:
                    self.intelligent_alerting = get_intelligent_alert_manager(self.system_monitor)
                    await self.intelligent_alerting.start()
                    self.logger.info("Intelligent alerting started")
                except Exception as e:
                    self.logger.warning(f"Intelligent alerting failed to start: {e}")
                    self.intelligent_alerting = None
            
            self.is_running = True
            
            # Log integration status
            self._log_integration_status()
            
            self.logger.info("Dashboard integration started successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to start dashboard integration: {e}")
            await self.stop()
            raise
    
    async def stop(self) -> None:
        """Stop the integrated dashboard system."""
        try:
            self.is_running = False
            
            # Stop components in reverse order
            if self.intelligent_alerting:
                await self.intelligent_alerting.stop()
            
            if self.grafana_manager:
                await self.grafana_manager.cleanup()
            
            if self.prometheus_exporter:
                await self.prometheus_exporter.stop_server()
            
            if self.dashboard_server:
                self.dashboard_server.stop()
            
            if self.health_dashboard:
                await self.health_dashboard.stop()
            
            if self.system_monitor:
                await self.system_monitor.stop_monitoring()
            
            self.logger.info("Dashboard integration stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping dashboard integration: {e}")
    
    def get_integration_status(self) -> Dict[str, Any]:
        """Get comprehensive integration status."""
        status = {
            'is_running': self.is_running,
            'start_time': self.start_time,
            'uptime_seconds': time.time() - self.start_time if self.start_time else 0,
            'components': {
                'system_monitor': self.system_monitor is not None,
                'health_dashboard': self.health_dashboard is not None,
                'dashboard_server': self.dashboard_server is not None,
                'prometheus_exporter': self.prometheus_exporter is not None,
                'grafana_manager': self.grafana_manager is not None,
                'intelligent_alerting': self.intelligent_alerting is not None
            },
            'urls': {
                'health_dashboard': f"http://{self.config.dashboard_host}:{self.config.dashboard_port}",
                'prometheus_metrics': f"http://localhost:{self.config.prometheus_port}/metrics" if self.prometheus_exporter else None,
                'grafana_dashboards': self.config.grafana_url if self.grafana_manager else None
            },
            'configuration': {
                'dashboard_port': self.config.dashboard_port,
                'prometheus_enabled': self.config.enable_prometheus,
                'grafana_enabled': self.config.enable_grafana,
                'intelligent_alerting_enabled': self.config.enable_intelligent_alerting
            }
        }
        
        # Add component-specific status
        if self.system_monitor:
            status['system_monitor_metrics'] = len(self.system_monitor.get_latest_metrics())
            status['active_alerts'] = len(self.system_monitor.get_active_alerts())
        
        if self.health_dashboard:
            health_metrics = self.health_dashboard.get_health_metrics()
            status['overall_health_score'] = health_metrics.overall_health_score
            status['component_count'] = health_metrics.component_count
        
        if self.intelligent_alerting:
            alert_stats = self.intelligent_alerting.get_alert_statistics()
            status['intelligent_alerting_stats'] = alert_stats
        
        return status
    
    def get_dashboard_urls(self) -> Dict[str, Optional[str]]:
        """Get all dashboard URLs."""
        return {
            'main_dashboard': f"http://{self.config.dashboard_host}:{self.config.dashboard_port}",
            'prometheus_metrics': f"http://localhost:{self.config.prometheus_port}/metrics" if self.prometheus_exporter else None,
            'grafana_dashboards': self.config.grafana_url if self.grafana_manager else None,
            'api_health': f"http://{self.config.dashboard_host}:{self.config.dashboard_port}/api/health",
            'api_dashboard': f"http://{self.config.dashboard_host}:{self.config.dashboard_port}/api/dashboard",
            'api_alerts': f"http://{self.config.dashboard_host}:{self.config.dashboard_port}/api/alerts"
        }
    
    async def register_component(self, component_id: str, component) -> None:
        """Register a component for monitoring."""
        if self.system_monitor:
            self.system_monitor.register_component(component_id, component)
            self.logger.info(f"Registered component for monitoring: {component_id}")
    
    async def add_custom_alert_rule(self, rule) -> None:
        """Add a custom alert rule."""
        if self.intelligent_alerting:
            self.intelligent_alerting.add_ml_rule(rule)
            self.logger.info(f"Added custom alert rule: {rule.rule_id}")
    
    async def configure_notification_channel(self, config) -> None:
        """Configure a notification channel."""
        if self.intelligent_alerting:
            self.intelligent_alerting.configure_notification_channel(config)
            self.logger.info(f"Configured notification channel: {config.channel.value}")
    
    async def get_comprehensive_health_report(self) -> Dict[str, Any]:
        """Get comprehensive system health report."""
        report = {
            'timestamp': time.time(),
            'integration_status': self.get_integration_status(),
            'system_health': None,
            'dashboard_data': None,
            'historical_analysis': None,
            'alert_statistics': None
        }
        
        try:
            if self.health_dashboard:
                report['system_health'] = self.health_dashboard.get_health_metrics()
                report['dashboard_data'] = self.health_dashboard.get_dashboard_data()
                report['historical_analysis'] = self.health_dashboard.get_historical_analysis()
            
            if self.intelligent_alerting:
                report['alert_statistics'] = self.intelligent_alerting.get_alert_statistics()
            
        except Exception as e:
            self.logger.error(f"Error generating health report: {e}")
            report['error'] = str(e)
        
        return report
    
    def _log_integration_status(self) -> None:
        """Log the current integration status."""
        status = self.get_integration_status()
        
        self.logger.info("=== Dashboard Integration Status ===")
        self.logger.info(f"Running: {status['is_running']}")
        self.logger.info(f"Uptime: {status['uptime_seconds']:.1f} seconds")
        
        self.logger.info("Components:")
        for component, enabled in status['components'].items():
            status_text = "✓ Enabled" if enabled else "✗ Disabled"
            self.logger.info(f"  {component}: {status_text}")
        
        self.logger.info("URLs:")
        for name, url in status['urls'].items():
            if url:
                self.logger.info(f"  {name}: {url}")
        
        if 'overall_health_score' in status:
            health_percent = int(status['overall_health_score'] * 100)
            self.logger.info(f"Overall Health: {health_percent}%")
        
        self.logger.info("=====================================")
    
    async def run_health_check(self) -> Dict[str, Any]:
        """Run comprehensive health check."""
        health_check = {
            'timestamp': time.time(),
            'overall_status': 'healthy',
            'components': {},
            'issues': [],
            'recommendations': []
        }
        
        try:
            # Check system monitor
            if self.system_monitor:
                latest_metrics = self.system_monitor.get_latest_metrics()
                active_alerts = self.system_monitor.get_active_alerts()
                
                health_check['components']['system_monitor'] = {
                    'status': 'healthy',
                    'metrics_count': len(latest_metrics),
                    'active_alerts': len(active_alerts)
                }
                
                if len(active_alerts) > 10:
                    health_check['issues'].append("High number of active alerts")
                    health_check['overall_status'] = 'degraded'
            
            # Check health dashboard
            if self.health_dashboard:
                health_metrics = self.health_dashboard.get_health_metrics()
                
                health_check['components']['health_dashboard'] = {
                    'status': 'healthy' if health_metrics.overall_health_score > 0.7 else 'degraded',
                    'health_score': health_metrics.overall_health_score,
                    'component_count': health_metrics.component_count
                }
                
                if health_metrics.overall_health_score < 0.5:
                    health_check['issues'].append("Low overall system health score")
                    health_check['overall_status'] = 'critical'
            
            # Check Prometheus exporter
            if self.prometheus_exporter:
                try:
                    metrics_summary = self.prometheus_exporter.get_metrics_summary()
                    health_check['components']['prometheus_exporter'] = {
                        'status': 'healthy',
                        'metrics_exported': metrics_summary['total_metrics']
                    }
                except Exception as e:
                    health_check['components']['prometheus_exporter'] = {
                        'status': 'failed',
                        'error': str(e)
                    }
                    health_check['issues'].append("Prometheus exporter issues")
            
            # Add recommendations
            if not self.prometheus_exporter and self.config.enable_prometheus:
                health_check['recommendations'].append("Enable Prometheus exporter for better metrics collection")
            
            if not self.grafana_manager and self.config.enable_grafana:
                health_check['recommendations'].append("Configure Grafana integration for advanced dashboards")
            
            if not self.intelligent_alerting:
                health_check['recommendations'].append("Enable intelligent alerting for proactive monitoring")
        
        except Exception as e:
            health_check['overall_status'] = 'failed'
            health_check['issues'].append(f"Health check error: {e}")
        
        return health_check


# Global dashboard integration instance
_dashboard_integration: Optional[DashboardIntegration] = None


def get_dashboard_integration(config: Optional[DashboardIntegrationConfig] = None) -> DashboardIntegration:
    """Get the global dashboard integration instance."""
    global _dashboard_integration
    if _dashboard_integration is None:
        _dashboard_integration = DashboardIntegration(config)
    return _dashboard_integration


async def start_health_dashboard_system(config: Optional[DashboardIntegrationConfig] = None) -> DashboardIntegration:
    """Start the complete health dashboard system."""
    integration = get_dashboard_integration(config)
    await integration.start()
    return integration


async def stop_health_dashboard_system() -> None:
    """Stop the complete health dashboard system."""
    global _dashboard_integration
    if _dashboard_integration:
        await _dashboard_integration.stop()
        _dashboard_integration = None