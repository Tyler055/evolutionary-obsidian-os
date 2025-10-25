"""
Comprehensive System Monitoring and Metrics Collection for ObsidianOS.

Provides centralized monitoring, real-time dashboards, alerting systems,
and historical analysis capabilities for all system components.
"""

import asyncio
import time
import json
import statistics
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import threading

from obsidian_os.components.base_component import BaseAIComponent, ComponentType
from obsidian_os.utils.logging import get_component_logger


class MetricType(Enum):
    """Types of metrics collected by the monitoring system."""
    PERFORMANCE = "performance"
    SECURITY = "security"
    RESOURCE = "resource"
    HEALTH = "health"
    COMMUNICATION = "communication"
    EVOLUTION = "evolution"


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class TrendDirection(Enum):
    """Trend analysis directions."""
    IMPROVING = "improving"
    STABLE = "stable"
    DEGRADING = "degrading"
    VOLATILE = "volatile"


@dataclass
class MetricPoint:
    """Single metric data point."""
    timestamp: float
    value: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if self.timestamp <= 0:
            self.timestamp = time.time()


@dataclass
class MetricSeries:
    """Time series of metric points."""
    metric_name: str
    metric_type: MetricType
    component_id: str
    data_points: deque = field(default_factory=lambda: deque(maxlen=1000))
    unit: str = ""
    description: str = ""
    
    def add_point(self, value: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Add a new data point to the series."""
        point = MetricPoint(
            timestamp=time.time(),
            value=value,
            metadata=metadata or {}
        )
        self.data_points.append(point)
    
    def get_latest_value(self) -> Optional[float]:
        """Get the most recent metric value."""
        return self.data_points[-1].value if self.data_points else None
    
    def get_average(self, window_seconds: Optional[float] = None) -> Optional[float]:
        """Get average value over time window."""
        if not self.data_points:
            return None
        
        if window_seconds is None:
            values = [point.value for point in self.data_points]
        else:
            cutoff_time = time.time() - window_seconds
            values = [point.value for point in self.data_points 
                     if point.timestamp >= cutoff_time]
        
        return statistics.mean(values) if values else None
    
    def get_trend(self, window_seconds: float = 300) -> TrendDirection:
        """Analyze trend over specified time window."""
        if len(self.data_points) < 2:
            return TrendDirection.STABLE
        
        cutoff_time = time.time() - window_seconds
        recent_points = [point for point in self.data_points 
                        if point.timestamp >= cutoff_time]
        
        if len(recent_points) < 2:
            return TrendDirection.STABLE
        
        # Calculate linear trend
        values = [point.value for point in recent_points]
        n = len(values)
        
        # Simple linear regression slope
        x_mean = (n - 1) / 2
        y_mean = statistics.mean(values)
        
        numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            return TrendDirection.STABLE
        
        slope = numerator / denominator
        
        # Calculate volatility (coefficient of variation)
        std_dev = statistics.stdev(values) if len(values) > 1 else 0
        cv = std_dev / abs(y_mean) if y_mean != 0 else 0
        
        # Determine trend direction
        if cv > 0.3:  # High volatility
            return TrendDirection.VOLATILE
        elif abs(slope) < 0.01:  # Minimal change
            return TrendDirection.STABLE
        elif slope > 0:
            return TrendDirection.IMPROVING
        else:
            return TrendDirection.DEGRADING


@dataclass
class Alert:
    """System alert information."""
    alert_id: str
    severity: AlertSeverity
    component_id: str
    metric_name: str
    message: str
    timestamp: float = field(default_factory=time.time)
    acknowledged: bool = False
    resolved: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AlertRule:
    """Alert rule configuration."""
    rule_id: str
    metric_name: str
    component_id: str
    condition: str  # "greater_than", "less_than", "equals", "trend_degrading"
    threshold: float
    severity: AlertSeverity
    message_template: str
    cooldown_seconds: float = 300.0  # 5 minutes
    last_triggered: float = 0.0


@dataclass
class DashboardWidget:
    """Real-time dashboard widget configuration."""
    widget_id: str
    widget_type: str  # "gauge", "chart", "table", "alert_list"
    title: str
    metrics: List[str]
    refresh_interval: float = 5.0
    config: Dict[str, Any] = field(default_factory=dict)


class SystemMonitor:
    """
    Comprehensive system monitoring and metrics collection.
    
    Provides:
    - Real-time metric collection from all components
    - Historical data storage and analysis
    - Alert generation and management
    - Dashboard data for visualization
    - Trend analysis and reporting
    """
    
    def __init__(self):
        """Initialize system monitor."""
        self.logger = get_component_logger("system_monitor")
        
        # Metric storage
        self.metrics: Dict[str, MetricSeries] = {}
        self.metric_lock = threading.RLock()
        
        # Alert system
        self.alerts: Dict[str, Alert] = {}
        self.alert_rules: Dict[str, AlertRule] = {}
        self.alert_callbacks: List[Callable[[Alert], None]] = []
        
        # Dashboard configuration
        self.dashboard_widgets: Dict[str, DashboardWidget] = {}
        
        # Monitoring tasks
        self.collection_task: Optional[asyncio.Task] = None
        self.alert_task: Optional[asyncio.Task] = None
        self.cleanup_task: Optional[asyncio.Task] = None
        
        # Configuration
        self.collection_interval = 5.0  # seconds
        self.alert_check_interval = 10.0  # seconds
        self.cleanup_interval = 3600.0  # 1 hour
        self.data_retention_hours = 24  # Keep 24 hours of data
        
        # Component registry for monitoring
        self.monitored_components: Dict[str, BaseAIComponent] = {}
        
        # Shutdown event
        self.shutdown_event = asyncio.Event()
        
        self.logger.info("System monitor initialized")
    
    async def start_monitoring(self) -> None:
        """Start all monitoring tasks."""
        try:
            # Start metric collection
            self.collection_task = asyncio.create_task(self._metric_collection_loop())
            
            # Start alert processing
            self.alert_task = asyncio.create_task(self._alert_processing_loop())
            
            # Start cleanup task
            self.cleanup_task = asyncio.create_task(self._cleanup_loop())
            
            # Initialize default alert rules
            self._setup_default_alert_rules()
            
            # Initialize default dashboard widgets
            self._setup_default_dashboard()
            
            self.logger.info("System monitoring started")
            
        except Exception as e:
            self.logger.error(f"Failed to start monitoring: {e}")
            raise
    
    async def stop_monitoring(self) -> None:
        """Stop all monitoring tasks."""
        try:
            self.shutdown_event.set()
            
            # Cancel all tasks
            tasks = [self.collection_task, self.alert_task, self.cleanup_task]
            for task in tasks:
                if task:
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
            
            self.logger.info("System monitoring stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping monitoring: {e}")
    
    def register_component(self, component_id: str, component: BaseAIComponent) -> None:
        """Register a component for monitoring."""
        self.monitored_components[component_id] = component
        self.logger.info(f"Registered component for monitoring: {component_id}")
    
    def add_metric(self, 
                   component_id: str,
                   metric_name: str,
                   value: float,
                   metric_type: MetricType = MetricType.PERFORMANCE,
                   unit: str = "",
                   description: str = "",
                   metadata: Optional[Dict[str, Any]] = None) -> None:
        """Add a metric data point."""
        with self.metric_lock:
            series_key = f"{component_id}.{metric_name}"
            
            if series_key not in self.metrics:
                self.metrics[series_key] = MetricSeries(
                    metric_name=metric_name,
                    metric_type=metric_type,
                    component_id=component_id,
                    unit=unit,
                    description=description
                )
            
            self.metrics[series_key].add_point(value, metadata)
    
    def get_metric_series(self, component_id: str, metric_name: str) -> Optional[MetricSeries]:
        """Get metric series for a specific component and metric."""
        series_key = f"{component_id}.{metric_name}"
        return self.metrics.get(series_key)
    
    def get_latest_metrics(self, component_id: Optional[str] = None) -> Dict[str, float]:
        """Get latest values for all metrics, optionally filtered by component."""
        latest_metrics = {}
        
        with self.metric_lock:
            for series_key, series in self.metrics.items():
                if component_id is None or series.component_id == component_id:
                    latest_value = series.get_latest_value()
                    if latest_value is not None:
                        latest_metrics[series_key] = latest_value
        
        return latest_metrics
    
    def add_alert_rule(self, rule: AlertRule) -> None:
        """Add an alert rule."""
        self.alert_rules[rule.rule_id] = rule
        self.logger.info(f"Added alert rule: {rule.rule_id}")
    
    def add_alert_callback(self, callback: Callable[[Alert], None]) -> None:
        """Add callback function for alert notifications."""
        self.alert_callbacks.append(callback)
    
    def get_active_alerts(self, severity: Optional[AlertSeverity] = None) -> List[Alert]:
        """Get active (unresolved) alerts, optionally filtered by severity."""
        active_alerts = [alert for alert in self.alerts.values() 
                        if not alert.resolved]
        
        if severity:
            active_alerts = [alert for alert in active_alerts 
                           if alert.severity == severity]
        
        return sorted(active_alerts, key=lambda a: a.timestamp, reverse=True)
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert."""
        if alert_id in self.alerts:
            self.alerts[alert_id].acknowledged = True
            self.logger.info(f"Alert acknowledged: {alert_id}")
            return True
        return False
    
    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert."""
        if alert_id in self.alerts:
            self.alerts[alert_id].resolved = True
            self.logger.info(f"Alert resolved: {alert_id}")
            return True
        return False
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get real-time dashboard data."""
        dashboard_data = {
            'timestamp': time.time(),
            'widgets': {},
            'system_overview': self._get_system_overview(),
            'alerts': {
                'critical': len(self.get_active_alerts(AlertSeverity.CRITICAL)),
                'error': len(self.get_active_alerts(AlertSeverity.ERROR)),
                'warning': len(self.get_active_alerts(AlertSeverity.WARNING)),
                'info': len(self.get_active_alerts(AlertSeverity.INFO))
            }
        }
        
        # Generate data for each widget
        for widget_id, widget in self.dashboard_widgets.items():
            try:
                widget_data = self._generate_widget_data(widget)
                dashboard_data['widgets'][widget_id] = widget_data
            except Exception as e:
                self.logger.error(f"Failed to generate data for widget {widget_id}: {e}")
                dashboard_data['widgets'][widget_id] = {'error': str(e)}
        
        return dashboard_data
    
    def get_historical_analysis(self, 
                              hours: int = 24,
                              component_id: Optional[str] = None) -> Dict[str, Any]:
        """Get historical analysis and trend reporting."""
        cutoff_time = time.time() - (hours * 3600)
        analysis = {
            'time_range': {
                'start': cutoff_time,
                'end': time.time(),
                'hours': hours
            },
            'metrics_analyzed': 0,
            'trends': {},
            'performance_summary': {},
            'anomalies': []
        }
        
        with self.metric_lock:
            for series_key, series in self.metrics.items():
                if component_id and series.component_id != component_id:
                    continue
                
                # Filter data points within time range
                recent_points = [point for point in series.data_points 
                               if point.timestamp >= cutoff_time]
                
                if len(recent_points) < 2:
                    continue
                
                analysis['metrics_analyzed'] += 1
                
                # Trend analysis
                trend = series.get_trend(hours * 3600)
                analysis['trends'][series_key] = {
                    'direction': trend.value,
                    'current_value': series.get_latest_value(),
                    'average': series.get_average(hours * 3600),
                    'data_points': len(recent_points)
                }
                
                # Performance summary
                values = [point.value for point in recent_points]
                analysis['performance_summary'][series_key] = {
                    'min': min(values),
                    'max': max(values),
                    'mean': statistics.mean(values),
                    'median': statistics.median(values),
                    'std_dev': statistics.stdev(values) if len(values) > 1 else 0
                }
                
                # Anomaly detection (simple threshold-based)
                mean_val = statistics.mean(values)
                std_val = statistics.stdev(values) if len(values) > 1 else 0
                
                for point in recent_points[-10:]:  # Check last 10 points
                    if std_val > 0 and abs(point.value - mean_val) > 2 * std_val:
                        analysis['anomalies'].append({
                            'metric': series_key,
                            'timestamp': point.timestamp,
                            'value': point.value,
                            'deviation': abs(point.value - mean_val) / std_val
                        })
        
        return analysis
    
    async def _metric_collection_loop(self) -> None:
        """Main metric collection loop."""
        while not self.shutdown_event.is_set():
            try:
                await asyncio.sleep(self.collection_interval)
                
                if self.shutdown_event.is_set():
                    break
                
                # Collect metrics from all registered components
                await self._collect_component_metrics()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Metric collection error: {e}")
    
    async def _collect_component_metrics(self) -> None:
        """Collect metrics from all registered components."""
        for component_id, component in self.monitored_components.items():
            try:
                # Get component health status
                health_status = component.get_health_status()
                
                # Extract standard metrics
                self.add_metric(
                    component_id, "health_score", 
                    health_status.get('health_score', 0.0),
                    MetricType.HEALTH, unit="score", 
                    description="Component health score (0.0-1.0)"
                )
                
                # Performance metrics
                perf_data = health_status.get('performance', {})
                if perf_data:
                    self.add_metric(
                        component_id, "requests_processed",
                        perf_data.get('requests_processed', 0),
                        MetricType.PERFORMANCE, unit="count",
                        description="Total requests processed"
                    )
                    
                    self.add_metric(
                        component_id, "average_response_time",
                        perf_data.get('average_response_time', 0.0),
                        MetricType.PERFORMANCE, unit="seconds",
                        description="Average response time"
                    )
                    
                    self.add_metric(
                        component_id, "error_count",
                        perf_data.get('error_count', 0),
                        MetricType.PERFORMANCE, unit="count",
                        description="Total error count"
                    )
                    
                    self.add_metric(
                        component_id, "energy_consumption",
                        perf_data.get('energy_consumption', 0.0),
                        MetricType.RESOURCE, unit="joules",
                        description="Energy consumption"
                    )
                
                # Component-specific metrics
                await self._collect_specialized_metrics(component_id, component)
                
            except Exception as e:
                self.logger.error(f"Failed to collect metrics from {component_id}: {e}")
    
    async def _collect_specialized_metrics(self, component_id: str, component: BaseAIComponent) -> None:
        """Collect component-specific metrics."""
        try:
            component_type = component.state.component_type
            
            # Super AI Alpha metrics
            if component_type == ComponentType.SUPER_AI_ALPHA:
                if hasattr(component, 'efficiency_metrics'):
                    efficiency = component.efficiency_metrics
                    self.add_metric(
                        component_id, "processing_time",
                        efficiency.processing_time,
                        MetricType.PERFORMANCE, unit="seconds"
                    )
                    self.add_metric(
                        component_id, "optimization_score",
                        efficiency.optimization_score,
                        MetricType.PERFORMANCE, unit="score"
                    )
            
            # Bridger metrics
            elif component_type == ComponentType.BRIDGER:
                if hasattr(component, 'get_bridger_status'):
                    status = component.get_bridger_status()
                    threat_stats = status.get('threat_statistics', {})
                    
                    self.add_metric(
                        component_id, "total_assessments",
                        threat_stats.get('total_assessments', 0),
                        MetricType.SECURITY, unit="count"
                    )
                    self.add_metric(
                        component_id, "high_threats",
                        threat_stats.get('high_threats', 0),
                        MetricType.SECURITY, unit="count"
                    )
            
            # Persona metrics
            elif component_type == ComponentType.PERSONA:
                if hasattr(component, 'get_active_sessions_count'):
                    active_sessions = component.get_active_sessions_count()
                    self.add_metric(
                        component_id, "active_sessions",
                        active_sessions,
                        MetricType.PERFORMANCE, unit="count"
                    )
            
            # Relay network metrics
            elif component_type == ComponentType.RELAY:
                if hasattr(component, 'get_node_statistics'):
                    stats = component.get_node_statistics()
                    self.add_metric(
                        component_id, "cache_hit_rate",
                        stats.get('cache_hit_rate', 0.0),
                        MetricType.PERFORMANCE, unit="ratio"
                    )
                    self.add_metric(
                        component_id, "active_sessions",
                        stats.get('active_sessions', 0),
                        MetricType.PERFORMANCE, unit="count"
                    )
            
        except Exception as e:
            self.logger.error(f"Failed to collect specialized metrics for {component_id}: {e}")
    
    async def _alert_processing_loop(self) -> None:
        """Main alert processing loop."""
        while not self.shutdown_event.is_set():
            try:
                await asyncio.sleep(self.alert_check_interval)
                
                if self.shutdown_event.is_set():
                    break
                
                # Process all alert rules
                await self._process_alert_rules()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Alert processing error: {e}")
    
    async def _process_alert_rules(self) -> None:
        """Process all configured alert rules."""
        current_time = time.time()
        
        for rule_id, rule in self.alert_rules.items():
            try:
                # Check cooldown period
                if current_time - rule.last_triggered < rule.cooldown_seconds:
                    continue
                
                # Get metric series
                series = self.get_metric_series(rule.component_id, rule.metric_name)
                if not series or not series.data_points:
                    continue
                
                # Check rule condition
                triggered = False
                latest_value = series.get_latest_value()
                
                if rule.condition == "greater_than" and latest_value > rule.threshold:
                    triggered = True
                elif rule.condition == "less_than" and latest_value < rule.threshold:
                    triggered = True
                elif rule.condition == "equals" and abs(latest_value - rule.threshold) < 0.001:
                    triggered = True
                elif rule.condition == "trend_degrading":
                    trend = series.get_trend()
                    if trend == TrendDirection.DEGRADING:
                        triggered = True
                
                if triggered:
                    await self._create_alert(rule, latest_value)
                    rule.last_triggered = current_time
                
            except Exception as e:
                self.logger.error(f"Failed to process alert rule {rule_id}: {e}")
    
    async def _create_alert(self, rule: AlertRule, current_value: float) -> None:
        """Create and process a new alert."""
        alert_id = f"{rule.rule_id}_{int(time.time())}"
        
        # Format message
        message = rule.message_template.format(
            component_id=rule.component_id,
            metric_name=rule.metric_name,
            current_value=current_value,
            threshold=rule.threshold
        )
        
        alert = Alert(
            alert_id=alert_id,
            severity=rule.severity,
            component_id=rule.component_id,
            metric_name=rule.metric_name,
            message=message,
            metadata={
                'rule_id': rule.rule_id,
                'current_value': current_value,
                'threshold': rule.threshold,
                'condition': rule.condition
            }
        )
        
        self.alerts[alert_id] = alert
        
        # Notify callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                self.logger.error(f"Alert callback failed: {e}")
        
        self.logger.warning(f"Alert created: {alert.severity.value} - {alert.message}")
    
    async def _cleanup_loop(self) -> None:
        """Periodic cleanup of old data."""
        while not self.shutdown_event.is_set():
            try:
                await asyncio.sleep(self.cleanup_interval)
                
                if self.shutdown_event.is_set():
                    break
                
                await self._cleanup_old_data()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Cleanup error: {e}")
    
    async def _cleanup_old_data(self) -> None:
        """Clean up old metric data and resolved alerts."""
        cutoff_time = time.time() - (self.data_retention_hours * 3600)
        
        # Clean up old metric data
        with self.metric_lock:
            for series in self.metrics.values():
                # Remove old data points
                while (series.data_points and 
                       series.data_points[0].timestamp < cutoff_time):
                    series.data_points.popleft()
        
        # Clean up old resolved alerts (keep for 7 days)
        alert_cutoff = time.time() - (7 * 24 * 3600)
        old_alerts = [alert_id for alert_id, alert in self.alerts.items()
                     if alert.resolved and alert.timestamp < alert_cutoff]
        
        for alert_id in old_alerts:
            del self.alerts[alert_id]
        
        if old_alerts:
            self.logger.info(f"Cleaned up {len(old_alerts)} old alerts")
    
    def _setup_default_alert_rules(self) -> None:
        """Setup default alert rules for common issues."""
        default_rules = [
            AlertRule(
                rule_id="component_health_critical",
                metric_name="health_score",
                component_id="*",  # Apply to all components
                condition="less_than",
                threshold=0.3,
                severity=AlertSeverity.CRITICAL,
                message_template="Component {component_id} health critically low: {current_value:.2f}"
            ),
            AlertRule(
                rule_id="component_health_warning",
                metric_name="health_score",
                component_id="*",
                condition="less_than",
                threshold=0.7,
                severity=AlertSeverity.WARNING,
                message_template="Component {component_id} health degraded: {current_value:.2f}"
            ),
            AlertRule(
                rule_id="high_error_rate",
                metric_name="error_count",
                component_id="*",
                condition="greater_than",
                threshold=10,
                severity=AlertSeverity.ERROR,
                message_template="High error count in {component_id}: {current_value}"
            ),
            AlertRule(
                rule_id="slow_response_time",
                metric_name="average_response_time",
                component_id="*",
                condition="greater_than",
                threshold=5.0,
                severity=AlertSeverity.WARNING,
                message_template="Slow response time in {component_id}: {current_value:.2f}s"
            )
        ]
        
        for rule in default_rules:
            self.add_alert_rule(rule)
    
    def _setup_default_dashboard(self) -> None:
        """Setup default dashboard widgets."""
        default_widgets = [
            DashboardWidget(
                widget_id="system_health_overview",
                widget_type="gauge",
                title="System Health Overview",
                metrics=["*.health_score"],
                config={"aggregation": "average", "min": 0, "max": 1}
            ),
            DashboardWidget(
                widget_id="performance_metrics",
                widget_type="chart",
                title="Performance Metrics",
                metrics=["*.average_response_time", "*.requests_processed"],
                config={"chart_type": "line", "time_window": 3600}
            ),
            DashboardWidget(
                widget_id="security_status",
                widget_type="table",
                title="Security Status",
                metrics=["bridger*.total_assessments", "bridger*.high_threats"],
                config={"show_trends": True}
            ),
            DashboardWidget(
                widget_id="active_alerts",
                widget_type="alert_list",
                title="Active Alerts",
                metrics=[],
                config={"max_alerts": 10, "severity_filter": "warning"}
            )
        ]
        
        for widget in default_widgets:
            self.dashboard_widgets[widget.widget_id] = widget
    
    def _get_system_overview(self) -> Dict[str, Any]:
        """Get high-level system overview metrics."""
        overview = {
            'total_components': len(self.monitored_components),
            'healthy_components': 0,
            'degraded_components': 0,
            'failed_components': 0,
            'total_metrics': len(self.metrics),
            'active_alerts': len(self.get_active_alerts()),
            'system_uptime': 0.0  # Would be calculated from system start time
        }
        
        # Count component health status
        for component_id in self.monitored_components.keys():
            health_series = self.get_metric_series(component_id, "health_score")
            if health_series:
                health_score = health_series.get_latest_value()
                if health_score is not None:
                    if health_score >= 0.8:
                        overview['healthy_components'] += 1
                    elif health_score >= 0.5:
                        overview['degraded_components'] += 1
                    else:
                        overview['failed_components'] += 1
        
        return overview
    
    def _generate_widget_data(self, widget: DashboardWidget) -> Dict[str, Any]:
        """Generate data for a specific dashboard widget."""
        widget_data = {
            'widget_id': widget.widget_id,
            'title': widget.title,
            'type': widget.widget_type,
            'timestamp': time.time(),
            'data': {}
        }
        
        if widget.widget_type == "gauge":
            # Aggregate metrics for gauge display
            values = []
            for metric_pattern in widget.metrics:
                matching_series = self._find_matching_metrics(metric_pattern)
                for series in matching_series:
                    latest_value = series.get_latest_value()
                    if latest_value is not None:
                        values.append(latest_value)
            
            if values:
                aggregation = widget.config.get('aggregation', 'average')
                if aggregation == 'average':
                    widget_data['data']['value'] = statistics.mean(values)
                elif aggregation == 'min':
                    widget_data['data']['value'] = min(values)
                elif aggregation == 'max':
                    widget_data['data']['value'] = max(values)
                
                widget_data['data']['min'] = widget.config.get('min', 0)
                widget_data['data']['max'] = widget.config.get('max', 1)
        
        elif widget.widget_type == "chart":
            # Time series data for charts
            time_window = widget.config.get('time_window', 3600)
            cutoff_time = time.time() - time_window
            
            widget_data['data']['series'] = []
            for metric_pattern in widget.metrics:
                matching_series = self._find_matching_metrics(metric_pattern)
                for series in matching_series:
                    points = [(point.timestamp, point.value) 
                             for point in series.data_points 
                             if point.timestamp >= cutoff_time]
                    
                    if points:
                        widget_data['data']['series'].append({
                            'name': f"{series.component_id}.{series.metric_name}",
                            'data': points
                        })
        
        elif widget.widget_type == "table":
            # Tabular data with current values and trends
            widget_data['data']['rows'] = []
            for metric_pattern in widget.metrics:
                matching_series = self._find_matching_metrics(metric_pattern)
                for series in matching_series:
                    latest_value = series.get_latest_value()
                    if latest_value is not None:
                        row = {
                            'metric': f"{series.component_id}.{series.metric_name}",
                            'value': latest_value,
                            'unit': series.unit
                        }
                        
                        if widget.config.get('show_trends'):
                            trend = series.get_trend()
                            row['trend'] = trend.value
                        
                        widget_data['data']['rows'].append(row)
        
        elif widget.widget_type == "alert_list":
            # Active alerts list
            severity_filter = widget.config.get('severity_filter')
            max_alerts = widget.config.get('max_alerts', 10)
            
            if severity_filter:
                alerts = self.get_active_alerts(AlertSeverity(severity_filter))
            else:
                alerts = self.get_active_alerts()
            
            widget_data['data']['alerts'] = []
            for alert in alerts[:max_alerts]:
                widget_data['data']['alerts'].append({
                    'id': alert.alert_id,
                    'severity': alert.severity.value,
                    'component': alert.component_id,
                    'message': alert.message,
                    'timestamp': alert.timestamp,
                    'acknowledged': alert.acknowledged
                })
        
        return widget_data
    
    def _find_matching_metrics(self, pattern: str) -> List[MetricSeries]:
        """Find metric series matching a pattern (supports wildcards)."""
        matching_series = []
        
        with self.metric_lock:
            for series_key, series in self.metrics.items():
                if self._pattern_matches(pattern, series_key):
                    matching_series.append(series)
        
        return matching_series
    
    def _pattern_matches(self, pattern: str, text: str) -> bool:
        """Check if text matches pattern (simple wildcard support)."""
        if '*' not in pattern:
            return pattern == text
        
        # Simple wildcard matching
        parts = pattern.split('*')
        if not text.startswith(parts[0]):
            return False
        
        current_pos = len(parts[0])
        for part in parts[1:-1]:
            pos = text.find(part, current_pos)
            if pos == -1:
                return False
            current_pos = pos + len(part)
        
        if parts[-1] and not text.endswith(parts[-1]):
            return False
        
        return True


# Global system monitor instance
_system_monitor: Optional[SystemMonitor] = None


def get_system_monitor() -> SystemMonitor:
    """Get the global system monitor instance."""
    global _system_monitor
    if _system_monitor is None:
        _system_monitor = SystemMonitor()
    return _system_monitor