"""
System Health Dashboard for ObsidianOS.

Provides a comprehensive real-time monitoring dashboard with alerting,
historical analysis, and user-friendly interface for system administrators.
"""

import asyncio
import json
import time
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
from collections import defaultdict, deque

from obsidian_os.utils.system_monitor import SystemMonitor, AlertSeverity, Alert, MetricType
from obsidian_os.utils.logging import get_component_logger

# Optional imports
try:
    from obsidian_os.interfaces.web_dashboard import WebDashboard
except ImportError:
    WebDashboard = None

try:
    from obsidian_os.monitoring.prometheus_exporter import PrometheusExporter
except ImportError:
    PrometheusExporter = None

try:
    from obsidian_os.monitoring.grafana_integration import GrafanaDashboardManager
except ImportError:
    GrafanaDashboardManager = None


class DashboardTheme(Enum):
    """Dashboard visual themes."""
    DARK = "dark"
    LIGHT = "light"
    AUTO = "auto"


class AlertChannel(Enum):
    """Alert notification channels."""
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    SMS = "sms"


@dataclass
class DashboardConfig:
    """Health dashboard configuration."""
    theme: DashboardTheme = DashboardTheme.DARK
    refresh_interval: float = 5.0
    alert_channels: List[AlertChannel] = field(default_factory=list)
    enable_sound_alerts: bool = True
    show_historical_trends: bool = True
    max_alerts_display: int = 20
    enable_auto_refresh: bool = True


@dataclass
class HealthMetrics:
    """System health metrics summary."""
    overall_health_score: float
    component_count: int
    healthy_components: int
    degraded_components: int
    failed_components: int
    active_alerts: int
    critical_alerts: int
    uptime_seconds: float
    last_updated: float


class HealthDashboard:
    """
    Comprehensive system health dashboard for ObsidianOS.
    
    Provides real-time monitoring, alerting, historical analysis,
    and administrative interface for system health management.
    """
    
    def __init__(self, 
                 system_monitor: SystemMonitor,
                 config: Optional[DashboardConfig] = None,
                 port: int = 8081):
        """Initialize health dashboard."""
        self.system_monitor = system_monitor
        self.config = config or DashboardConfig()
        self.port = port
        self.logger = get_component_logger("health_dashboard")
        
        # Dashboard components
        self.web_dashboard = None
        self.prometheus_exporter = None
        self.grafana_manager = None        

        # Alert management
        self.alert_handlers: Dict[AlertChannel, Callable] = {}
        self.alert_history: deque = deque(maxlen=1000)
        self.notification_queue: asyncio.Queue = asyncio.Queue()
        
        # Historical data
        self.health_history: deque = deque(maxlen=2880)  # 24 hours at 30-second intervals
        self.trend_analysis: Dict[str, Any] = {}
        
        # Dashboard state
        self.start_time = time.time()
        self.dashboard_task: Optional[asyncio.Task] = None
        self.notification_task: Optional[asyncio.Task] = None
        self.history_task: Optional[asyncio.Task] = None
        
        # User sessions and preferences
        self.user_sessions: Dict[str, Dict[str, Any]] = {}
        
        self.logger.info(f"Health dashboard initialized on port {port}")
    
    async def start(self) -> None:
        """Start the health dashboard system."""
        try:
            # Initialize web dashboard (optional)
            if WebDashboard:
                try:
                    self.web_dashboard = WebDashboard(host='0.0.0.0', port=self.port)
                    if not self.web_dashboard.start():
                        self.logger.warning("Failed to start web dashboard")
                        self.web_dashboard = None
                except Exception as e:
                    self.logger.warning(f"Web dashboard not available: {e}")
                    self.web_dashboard = None
            
            # Initialize Prometheus exporter (optional)
            if PrometheusExporter:
                try:
                    self.prometheus_exporter = PrometheusExporter(self.system_monitor, port=9090)
                    await self.prometheus_exporter.start_server()
                except Exception as e:
                    self.logger.warning(f"Prometheus exporter not available: {e}")
                    self.prometheus_exporter = None
            
            # Initialize Grafana manager (optional)
            if GrafanaDashboardManager:
                try:
                    self.grafana_manager = GrafanaDashboardManager()
                    await self.grafana_manager.initialize()
                    await self.grafana_manager.setup_default_dashboards()
                except Exception as e:
                    self.logger.warning(f"Grafana integration not available: {e}")
                    self.grafana_manager = None
            
            # Setup alert handlers
            self._setup_alert_handlers()
            
            # Start background tasks
            self.dashboard_task = asyncio.create_task(self._dashboard_update_loop())
            self.notification_task = asyncio.create_task(self._notification_loop())
            self.history_task = asyncio.create_task(self._history_collection_loop())
            
            # Register alert callback with system monitor
            self.system_monitor.add_alert_callback(self._handle_new_alert)
            
            self.logger.info(f"Health dashboard started at http://localhost:{self.port}")
            
        except Exception as e:
            self.logger.error(f"Failed to start health dashboard: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the health dashboard system."""
        try:
            # Cancel background tasks
            tasks = [self.dashboard_task, self.notification_task, self.history_task]
            for task in tasks:
                if task:
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
            
            # Stop components
            if self.web_dashboard:
                self.web_dashboard.stop()
            
            if self.prometheus_exporter:
                await self.prometheus_exporter.stop_server()
            
            if self.grafana_manager:
                await self.grafana_manager.cleanup()
            
            self.logger.info("Health dashboard stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping health dashboard: {e}")
    
    def get_health_metrics(self) -> HealthMetrics:
        """Get current system health metrics."""
        try:
            # Get system overview from monitor
            overview = self.system_monitor._get_system_overview()
            
            # Calculate overall health score
            total_components = overview['total_components']
            if total_components > 0:
                health_score = (
                    (overview['healthy_components'] * 1.0 + 
                     overview['degraded_components'] * 0.5 + 
                     overview['failed_components'] * 0.0) / total_components
                )
            else:
                health_score = 0.0
            
            # Get alert counts
            active_alerts = self.system_monitor.get_active_alerts()
            critical_alerts = len([a for a in active_alerts if a.severity == AlertSeverity.CRITICAL])
            
            return HealthMetrics(
                overall_health_score=health_score,
                component_count=total_components,
                healthy_components=overview['healthy_components'],
                degraded_components=overview['degraded_components'],
                failed_components=overview['failed_components'],
                active_alerts=len(active_alerts),
                critical_alerts=critical_alerts,
                uptime_seconds=time.time() - self.start_time,
                last_updated=time.time()
            )
            
        except Exception as e:
            self.logger.error(f"Error getting health metrics: {e}")
            return HealthMetrics(
                overall_health_score=0.0,
                component_count=0,
                healthy_components=0,
                degraded_components=0,
                failed_components=0,
                active_alerts=0,
                critical_alerts=0,
                uptime_seconds=0.0,
                last_updated=time.time()
            )
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive dashboard data."""
        try:
            health_metrics = self.get_health_metrics()
            
            # Get latest system metrics
            latest_metrics = self.system_monitor.get_latest_metrics()
            
            # Get active alerts
            active_alerts = self.system_monitor.get_active_alerts()
            
            # Get historical trends
            historical_data = self._get_historical_trends()
            
            # Component status details
            component_status = self._get_component_status_details()
            
            dashboard_data = {
                'timestamp': time.time(),
                'health_metrics': {
                    'overall_health_score': health_metrics.overall_health_score,
                    'component_count': health_metrics.component_count,
                    'healthy_components': health_metrics.healthy_components,
                    'degraded_components': health_metrics.degraded_components,
                    'failed_components': health_metrics.failed_components,
                    'active_alerts': health_metrics.active_alerts,
                    'critical_alerts': health_metrics.critical_alerts,
                    'uptime_seconds': health_metrics.uptime_seconds
                },
                'alerts': {
                    'active': [self._alert_to_dict(alert) for alert in active_alerts[:self.config.max_alerts_display]],
                    'total_count': len(active_alerts),
                    'by_severity': self._group_alerts_by_severity(active_alerts)
                },
                'metrics': {
                    'latest': latest_metrics,
                    'historical': historical_data
                },
                'components': component_status,
                'system_info': {
                    'uptime': health_metrics.uptime_seconds,
                    'start_time': self.start_time,
                    'dashboard_config': {
                        'theme': self.config.theme.value,
                        'refresh_interval': self.config.refresh_interval,
                        'auto_refresh': self.config.enable_auto_refresh
                    }
                },
                'integrations': {
                    'prometheus_available': self.prometheus_exporter is not None,
                    'grafana_available': self.grafana_manager is not None,
                    'prometheus_url': f"http://localhost:9090" if self.prometheus_exporter else None,
                    'grafana_url': self.grafana_manager.grafana_url if self.grafana_manager else None
                }
            }
            
            return dashboard_data
            
        except Exception as e:
            self.logger.error(f"Error getting dashboard data: {e}")
            return {'error': str(e), 'timestamp': time.time()}
    
    def get_historical_analysis(self, hours: int = 24) -> Dict[str, Any]:
        """Get historical analysis and trend reporting."""
        try:
            return self.system_monitor.get_historical_analysis(hours)
        except Exception as e:
            self.logger.error(f"Error getting historical analysis: {e}")
            return {'error': str(e)}
    
    async def acknowledge_alert(self, alert_id: str, user_id: str = "admin") -> bool:
        """Acknowledge an alert."""
        try:
            success = self.system_monitor.acknowledge_alert(alert_id)
            if success:
                # Log acknowledgment
                self.alert_history.append({
                    'action': 'acknowledged',
                    'alert_id': alert_id,
                    'user_id': user_id,
                    'timestamp': time.time()
                })
                self.logger.info(f"Alert {alert_id} acknowledged by {user_id}")
            return success
        except Exception as e:
            self.logger.error(f"Error acknowledging alert {alert_id}: {e}")
            return False
    
    async def resolve_alert(self, alert_id: str, user_id: str = "admin") -> bool:
        """Resolve an alert."""
        try:
            success = self.system_monitor.resolve_alert(alert_id)
            if success:
                # Log resolution
                self.alert_history.append({
                    'action': 'resolved',
                    'alert_id': alert_id,
                    'user_id': user_id,
                    'timestamp': time.time()
                })
                self.logger.info(f"Alert {alert_id} resolved by {user_id}")
            return success
        except Exception as e:
            self.logger.error(f"Error resolving alert {alert_id}: {e}")
            return False
    
    def add_alert_handler(self, channel: AlertChannel, handler: Callable) -> None:
        """Add alert notification handler."""
        self.alert_handlers[channel] = handler
        self.logger.info(f"Added alert handler for {channel.value}")
    
    def update_config(self, config: DashboardConfig) -> None:
        """Update dashboard configuration."""
        self.config = config
        self.logger.info("Dashboard configuration updated")
    
    def get_dashboard_url(self) -> str:
        """Get the dashboard URL."""
        return f"http://localhost:{self.port}"
    
    def get_prometheus_url(self) -> Optional[str]:
        """Get Prometheus metrics URL."""
        return f"http://localhost:9090/metrics" if self.prometheus_exporter else None
    
    def get_grafana_url(self) -> Optional[str]:
        """Get Grafana dashboard URL."""
        return self.grafana_manager.grafana_url if self.grafana_manager else None
    
    async def _dashboard_update_loop(self) -> None:
        """Background task for dashboard updates."""
        while True:
            try:
                await asyncio.sleep(self.config.refresh_interval)
                
                # Update Prometheus metrics
                if self.prometheus_exporter:
                    self.prometheus_exporter.update_metrics()
                
                # Collect health metrics for history
                health_metrics = self.get_health_metrics()
                self.health_history.append({
                    'timestamp': time.time(),
                    'health_score': health_metrics.overall_health_score,
                    'component_count': health_metrics.component_count,
                    'active_alerts': health_metrics.active_alerts,
                    'critical_alerts': health_metrics.critical_alerts
                })
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Dashboard update loop error: {e}")
    
    async def _notification_loop(self) -> None:
        """Background task for alert notifications."""
        while True:
            try:
                # Wait for notification
                notification = await self.notification_queue.get()
                
                # Send notifications through configured channels
                for channel, handler in self.alert_handlers.items():
                    try:
                        await self._send_notification(channel, handler, notification)
                    except Exception as e:
                        self.logger.error(f"Failed to send notification via {channel.value}: {e}")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Notification loop error: {e}")
    
    async def _history_collection_loop(self) -> None:
        """Background task for historical data collection."""
        while True:
            try:
                await asyncio.sleep(30)  # Collect every 30 seconds
                
                # Update trend analysis
                self._update_trend_analysis()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"History collection loop error: {e}")
    
    def _handle_new_alert(self, alert: Alert) -> None:
        """Handle new alert from system monitor."""
        try:
            # Add to alert history
            self.alert_history.append({
                'action': 'created',
                'alert_id': alert.alert_id,
                'severity': alert.severity.value,
                'component': alert.component_id,
                'message': alert.message,
                'timestamp': alert.timestamp
            })
            
            # Queue notification
            notification = {
                'type': 'alert',
                'alert': self._alert_to_dict(alert),
                'timestamp': time.time()
            }
            
            try:
                self.notification_queue.put_nowait(notification)
            except asyncio.QueueFull:
                self.logger.warning("Notification queue full, dropping notification")
            
        except Exception as e:
            self.logger.error(f"Error handling new alert: {e}")
    
    async def _send_notification(self, channel: AlertChannel, handler: Callable, notification: Dict[str, Any]) -> None:
        """Send notification through specific channel."""
        try:
            if asyncio.iscoroutinefunction(handler):
                await handler(notification)
            else:
                handler(notification)
        except Exception as e:
            self.logger.error(f"Notification handler error for {channel.value}: {e}")
    
    def _setup_alert_handlers(self) -> None:
        """Setup default alert handlers."""
        # Console logging handler
        def console_handler(notification: Dict[str, Any]) -> None:
            alert_data = notification.get('alert', {})
            severity = alert_data.get('severity', 'unknown')
            message = alert_data.get('message', 'No message')
            component = alert_data.get('component', 'unknown')
            
            self.logger.warning(f"ALERT [{severity.upper()}] {component}: {message}")
        
        # Add console handler by default
        self.alert_handlers[AlertChannel.WEBHOOK] = console_handler
    
    def _alert_to_dict(self, alert: Alert) -> Dict[str, Any]:
        """Convert alert object to dictionary."""
        return {
            'id': alert.alert_id,
            'severity': alert.severity.value,
            'component': alert.component_id,
            'metric': alert.metric_name,
            'message': alert.message,
            'timestamp': alert.timestamp,
            'acknowledged': alert.acknowledged,
            'resolved': alert.resolved,
            'metadata': alert.metadata
        }
    
    def _group_alerts_by_severity(self, alerts: List[Alert]) -> Dict[str, int]:
        """Group alerts by severity level."""
        severity_counts = defaultdict(int)
        for alert in alerts:
            severity_counts[alert.severity.value] += 1
        return dict(severity_counts)
    
    def _get_historical_trends(self) -> Dict[str, Any]:
        """Get historical trend data."""
        if len(self.health_history) < 2:
            return {}
        
        # Calculate trends over different time windows
        trends = {}
        
        # Last hour trend
        hour_ago = time.time() - 3600
        recent_data = [h for h in self.health_history if h['timestamp'] >= hour_ago]
        
        if len(recent_data) >= 2:
            first_score = recent_data[0]['health_score']
            last_score = recent_data[-1]['health_score']
            trends['health_score_1h'] = {
                'change': last_score - first_score,
                'direction': 'improving' if last_score > first_score else 'degrading' if last_score < first_score else 'stable'
            }
        
        # Alert trend
        if len(recent_data) >= 2:
            first_alerts = recent_data[0]['active_alerts']
            last_alerts = recent_data[-1]['active_alerts']
            trends['alerts_1h'] = {
                'change': last_alerts - first_alerts,
                'direction': 'increasing' if last_alerts > first_alerts else 'decreasing' if last_alerts < first_alerts else 'stable'
            }
        
        return trends
    
    def _get_component_status_details(self) -> Dict[str, Any]:
        """Get detailed component status information."""
        component_details = {}
        
        # Get latest metrics for each component
        latest_metrics = self.system_monitor.get_latest_metrics()
        
        # Group metrics by component
        components = defaultdict(dict)
        for metric_key, value in latest_metrics.items():
            if '.' in metric_key:
                component_id, metric_name = metric_key.split('.', 1)
                components[component_id][metric_name] = value
        
        # Build component status
        for component_id, metrics in components.items():
            health_score = metrics.get('health_score', 0.0)
            
            status = 'failed'
            if health_score >= 0.8:
                status = 'healthy'
            elif health_score >= 0.5:
                status = 'degraded'
            
            component_details[component_id] = {
                'status': status,
                'health_score': health_score,
                'metrics': metrics,
                'last_updated': time.time()
            }
        
        return component_details
    
    def _update_trend_analysis(self) -> None:
        """Update trend analysis data."""
        try:
            if len(self.health_history) < 10:
                return
            
            # Analyze health score trend
            recent_scores = [h['health_score'] for h in list(self.health_history)[-10:]]
            
            # Simple linear regression for trend
            n = len(recent_scores)
            x_mean = (n - 1) / 2
            y_mean = sum(recent_scores) / n
            
            numerator = sum((i - x_mean) * (recent_scores[i] - y_mean) for i in range(n))
            denominator = sum((i - x_mean) ** 2 for i in range(n))
            
            if denominator != 0:
                slope = numerator / denominator
                self.trend_analysis['health_score_slope'] = slope
                self.trend_analysis['health_score_trend'] = (
                    'improving' if slope > 0.01 else 
                    'degrading' if slope < -0.01 else 
                    'stable'
                )
            
            # Update timestamp
            self.trend_analysis['last_updated'] = time.time()
            
        except Exception as e:
            self.logger.error(f"Error updating trend analysis: {e}")


# Global health dashboard instance
_health_dashboard: Optional[HealthDashboard] = None


def get_health_dashboard(system_monitor: Optional[SystemMonitor] = None, **kwargs) -> HealthDashboard:
    """Get the global health dashboard instance."""
    global _health_dashboard
    if _health_dashboard is None:
        if system_monitor is None:
            from obsidian_os.utils.system_monitor import get_system_monitor
            system_monitor = get_system_monitor()
        _health_dashboard = HealthDashboard(system_monitor, **kwargs)
    return _health_dashboard