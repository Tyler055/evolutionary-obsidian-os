"""
Intelligent Alerting System for ObsidianOS Health Dashboard.

Provides advanced alerting capabilities with machine learning-based rules,
notification channels, and intelligent alert correlation and suppression.
"""

import asyncio
import time
import json
from typing import Dict, List, Optional, Any, Callable, Set
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import statistics
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart

from obsidian_os.utils.system_monitor import Alert, AlertSeverity, SystemMonitor
from obsidian_os.utils.logging import get_component_logger


class AlertCondition(Enum):
    """Alert condition types."""
    THRESHOLD = "threshold"
    ANOMALY = "anomaly"
    TREND = "trend"
    CORRELATION = "correlation"
    ML_PREDICTION = "ml_prediction"


class NotificationChannel(Enum):
    """Notification delivery channels."""
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    SMS = "sms"
    CONSOLE = "console"


@dataclass
class MLAlertRule:
    """Machine learning-based alert rule."""
    rule_id: str
    name: str
    description: str
    condition_type: AlertCondition
    metric_patterns: List[str]
    severity: AlertSeverity
    
    # ML-specific parameters
    anomaly_threshold: float = 2.0  # Standard deviations
    trend_window_minutes: int = 30
    correlation_threshold: float = 0.8
    prediction_confidence: float = 0.7
    
    # Rule configuration
    enabled: bool = True
    cooldown_minutes: int = 15
    max_alerts_per_hour: int = 10
    
    # Notification settings
    notification_channels: List[NotificationChannel] = field(default_factory=list)
    escalation_rules: Dict[str, Any] = field(default_factory=dict)
    
    # State tracking
    last_triggered: float = 0.0
    alert_count_hour: int = 0
    hour_reset_time: float = 0.0


@dataclass
class AlertCorrelation:
    """Alert correlation information."""
    correlation_id: str
    related_alerts: List[str]
    root_cause_alert: Optional[str]
    correlation_score: float
    created_time: float


@dataclass
class NotificationConfig:
    """Notification channel configuration."""
    channel: NotificationChannel
    enabled: bool = True
    
    # Email configuration
    smtp_server: Optional[str] = None
    smtp_port: int = 587
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    email_recipients: List[str] = field(default_factory=list)
    
    # Slack configuration
    slack_webhook_url: Optional[str] = None
    slack_channel: Optional[str] = None
    
    # Webhook configuration
    webhook_url: Optional[str] = None
    webhook_headers: Dict[str, str] = field(default_factory=dict)
    
    # SMS configuration (placeholder for future implementation)
    sms_provider: Optional[str] = None
    sms_recipients: List[str] = field(default_factory=list)


class IntelligentAlertManager:
    """
    Intelligent alerting system with ML-based rules and correlation.
    
    Provides advanced alerting capabilities including:
    - Machine learning-based anomaly detection
    - Alert correlation and root cause analysis
    - Intelligent alert suppression and escalation
    - Multi-channel notification delivery
    """
    
    def __init__(self, system_monitor: SystemMonitor):
        """Initialize intelligent alert manager."""
        self.system_monitor = system_monitor
        self.logger = get_component_logger("intelligent_alerting")
        
        # Alert rules and state
        self.ml_rules: Dict[str, MLAlertRule] = {}
        self.active_correlations: Dict[str, AlertCorrelation] = {}
        self.suppressed_alerts: Set[str] = set()
        
        # Notification configuration
        self.notification_configs: Dict[NotificationChannel, NotificationConfig] = {}
        self.notification_handlers: Dict[NotificationChannel, Callable] = {}
        
        # Historical data for ML analysis
        self.metric_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.alert_history: deque = deque(maxlen=10000)
        
        # Background tasks
        self.analysis_task: Optional[asyncio.Task] = None
        self.notification_task: Optional[asyncio.Task] = None
        self.correlation_task: Optional[asyncio.Task] = None
        
        # Notification queue
        self.notification_queue: asyncio.Queue = asyncio.Queue()
        
        # Setup default handlers
        self._setup_default_handlers()
        
        self.logger.info("Intelligent alert manager initialized")
    
    async def start(self) -> None:
        """Start the intelligent alerting system."""
        try:
            # Start background tasks
            self.analysis_task = asyncio.create_task(self._ml_analysis_loop())
            self.notification_task = asyncio.create_task(self._notification_loop())
            self.correlation_task = asyncio.create_task(self._correlation_loop())
            
            # Register with system monitor
            self.system_monitor.add_alert_callback(self._handle_system_alert)
            
            # Setup default ML rules
            self._setup_default_ml_rules()
            
            self.logger.info("Intelligent alerting system started")
            
        except Exception as e:
            self.logger.error(f"Failed to start intelligent alerting: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the intelligent alerting system."""
        try:
            # Cancel background tasks
            tasks = [self.analysis_task, self.notification_task, self.correlation_task]
            for task in tasks:
                if task:
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
            
            self.logger.info("Intelligent alerting system stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping intelligent alerting: {e}")
    
    def add_ml_rule(self, rule: MLAlertRule) -> None:
        """Add a machine learning-based alert rule."""
        self.ml_rules[rule.rule_id] = rule
        self.logger.info(f"Added ML alert rule: {rule.rule_id}")
    
    def remove_ml_rule(self, rule_id: str) -> bool:
        """Remove an ML alert rule."""
        if rule_id in self.ml_rules:
            del self.ml_rules[rule_id]
            self.logger.info(f"Removed ML alert rule: {rule_id}")
            return True
        return False
    
    def configure_notification_channel(self, config: NotificationConfig) -> None:
        """Configure a notification channel."""
        self.notification_configs[config.channel] = config
        self.logger.info(f"Configured notification channel: {config.channel.value}")
    
    def suppress_alert(self, alert_id: str, duration_minutes: int = 60) -> None:
        """Suppress an alert for a specified duration."""
        self.suppressed_alerts.add(alert_id)
        
        # Schedule removal of suppression
        async def remove_suppression():
            await asyncio.sleep(duration_minutes * 60)
            self.suppressed_alerts.discard(alert_id)
        
        asyncio.create_task(remove_suppression())
        self.logger.info(f"Suppressed alert {alert_id} for {duration_minutes} minutes")
    
    async def _ml_analysis_loop(self) -> None:
        """Main ML analysis loop for intelligent alerting."""
        while True:
            try:
                await asyncio.sleep(30)  # Analyze every 30 seconds
                
                # Collect current metrics
                current_metrics = self.system_monitor.get_latest_metrics()
                
                # Update metric history
                timestamp = time.time()
                for metric_key, value in current_metrics.items():
                    self.metric_history[metric_key].append((timestamp, value))
                
                # Process ML rules
                await self._process_ml_rules(current_metrics, timestamp)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"ML analysis loop error: {e}")
    
    async def _process_ml_rules(self, current_metrics: Dict[str, float], timestamp: float) -> None:
        """Process all ML-based alert rules."""
        for rule_id, rule in self.ml_rules.items():
            try:
                if not rule.enabled:
                    continue
                
                # Check cooldown
                if timestamp - rule.last_triggered < rule.cooldown_minutes * 60:
                    continue
                
                # Check rate limiting
                if self._is_rate_limited(rule, timestamp):
                    continue
                
                # Evaluate rule condition
                triggered = await self._evaluate_ml_rule(rule, current_metrics, timestamp)
                
                if triggered:
                    await self._trigger_ml_alert(rule, current_metrics, timestamp)
                    rule.last_triggered = timestamp
                    rule.alert_count_hour += 1
                
            except Exception as e:
                self.logger.error(f"Error processing ML rule {rule_id}: {e}")
    
    async def _evaluate_ml_rule(self, rule: MLAlertRule, current_metrics: Dict[str, float], timestamp: float) -> bool:
        """Evaluate an ML rule condition."""
        try:
            # Get matching metrics
            matching_metrics = self._get_matching_metrics(rule.metric_patterns, current_metrics)
            
            if not matching_metrics:
                return False
            
            if rule.condition_type == AlertCondition.ANOMALY:
                return self._detect_anomaly(matching_metrics, rule.anomaly_threshold)
            
            elif rule.condition_type == AlertCondition.TREND:
                return self._detect_trend_anomaly(matching_metrics, rule.trend_window_minutes)
            
            elif rule.condition_type == AlertCondition.CORRELATION:
                return self._detect_correlation_anomaly(matching_metrics, rule.correlation_threshold)
            
            elif rule.condition_type == AlertCondition.ML_PREDICTION:
                return self._ml_prediction_alert(matching_metrics, rule.prediction_confidence)
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error evaluating ML rule {rule.rule_id}: {e}")
            return False
    
    def _detect_anomaly(self, metrics: Dict[str, float], threshold: float) -> bool:
        """Detect statistical anomalies in metrics."""
        for metric_key, current_value in metrics.items():
            history = self.metric_history.get(metric_key, deque())
            
            if len(history) < 10:  # Need sufficient history
                continue
            
            # Get recent values (excluding current)
            recent_values = [value for _, value in list(history)[-20:-1]]
            
            if len(recent_values) < 5:
                continue
            
            # Calculate statistical measures
            mean_val = statistics.mean(recent_values)
            std_val = statistics.stdev(recent_values) if len(recent_values) > 1 else 0
            
            if std_val > 0:
                z_score = abs(current_value - mean_val) / std_val
                if z_score > threshold:
                    return True
        
        return False
    
    def _detect_trend_anomaly(self, metrics: Dict[str, float], window_minutes: int) -> bool:
        """Detect trend-based anomalies."""
        cutoff_time = time.time() - (window_minutes * 60)
        
        for metric_key in metrics.keys():
            history = self.metric_history.get(metric_key, deque())
            
            # Get values within time window
            window_values = [(t, v) for t, v in history if t >= cutoff_time]
            
            if len(window_values) < 5:
                continue
            
            # Calculate trend slope
            values = [v for _, v in window_values]
            n = len(values)
            x_mean = (n - 1) / 2
            y_mean = statistics.mean(values)
            
            numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
            denominator = sum((i - x_mean) ** 2 for i in range(n))
            
            if denominator > 0:
                slope = numerator / denominator
                
                # Detect significant negative trends (degradation)
                if slope < -0.1:  # Configurable threshold
                    return True
        
        return False
    
    def _detect_correlation_anomaly(self, metrics: Dict[str, float], threshold: float) -> bool:
        """Detect correlation-based anomalies."""
        # Simplified correlation detection
        # In a full implementation, this would use more sophisticated correlation analysis
        
        metric_keys = list(metrics.keys())
        if len(metric_keys) < 2:
            return False
        
        # Check for unusual patterns in related metrics
        health_metrics = [k for k in metric_keys if 'health' in k.lower()]
        error_metrics = [k for k in metric_keys if 'error' in k.lower()]
        
        # If health is low and errors are high, that's expected correlation
        # If health is low but errors are also low, that might be anomalous
        if health_metrics and error_metrics:
            avg_health = statistics.mean([metrics[k] for k in health_metrics])
            avg_errors = statistics.mean([metrics[k] for k in error_metrics])
            
            # Anomalous: low health but also low errors (unexpected)
            if avg_health < 0.5 and avg_errors < 1.0:
                return True
        
        return False
    
    def _ml_prediction_alert(self, metrics: Dict[str, float], confidence_threshold: float) -> bool:
        """ML-based predictive alerting (simplified implementation)."""
        # This is a placeholder for more sophisticated ML prediction
        # In a full implementation, this would use trained models
        
        for metric_key, current_value in metrics.items():
            history = self.metric_history.get(metric_key, deque())
            
            if len(history) < 20:
                continue
            
            # Simple prediction: if current value deviates significantly from recent trend
            recent_values = [value for _, value in list(history)[-10:]]
            
            if len(recent_values) >= 3:
                # Linear extrapolation
                trend = (recent_values[-1] - recent_values[0]) / len(recent_values)
                predicted = recent_values[-1] + trend
                
                # If current value deviates significantly from prediction
                if abs(current_value - predicted) > abs(predicted * 0.2):  # 20% deviation
                    return True
        
        return False
    
    def _get_matching_metrics(self, patterns: List[str], metrics: Dict[str, float]) -> Dict[str, float]:
        """Get metrics matching the specified patterns."""
        matching = {}
        
        for pattern in patterns:
            for metric_key, value in metrics.items():
                if self._pattern_matches(pattern, metric_key):
                    matching[metric_key] = value
        
        return matching
    
    def _pattern_matches(self, pattern: str, text: str) -> bool:
        """Check if text matches pattern (simple wildcard support)."""
        if '*' not in pattern:
            return pattern in text
        
        # Simple wildcard matching
        parts = pattern.split('*')
        current_pos = 0
        
        for i, part in enumerate(parts):
            if i == 0:
                if not text.startswith(part):
                    return False
                current_pos = len(part)
            elif i == len(parts) - 1:
                if not text.endswith(part):
                    return False
            else:
                pos = text.find(part, current_pos)
                if pos == -1:
                    return False
                current_pos = pos + len(part)
        
        return True
    
    def _is_rate_limited(self, rule: MLAlertRule, timestamp: float) -> bool:
        """Check if rule is rate limited."""
        # Reset hourly counter if needed
        if timestamp - rule.hour_reset_time >= 3600:
            rule.alert_count_hour = 0
            rule.hour_reset_time = timestamp
        
        return rule.alert_count_hour >= rule.max_alerts_per_hour
    
    async def _trigger_ml_alert(self, rule: MLAlertRule, metrics: Dict[str, float], timestamp: float) -> None:
        """Trigger an ML-based alert."""
        try:
            # Create alert
            alert_id = f"ml_{rule.rule_id}_{int(timestamp)}"
            
            # Generate alert message
            message = f"ML Alert: {rule.name} - {rule.description}"
            if metrics:
                metric_info = ", ".join([f"{k}={v:.2f}" for k, v in list(metrics.items())[:3]])
                message += f" | Metrics: {metric_info}"
            
            # Create alert object
            alert = Alert(
                alert_id=alert_id,
                severity=rule.severity,
                component_id="ml_alerting",
                metric_name=rule.rule_id,
                message=message,
                timestamp=timestamp,
                metadata={
                    'rule_id': rule.rule_id,
                    'condition_type': rule.condition_type.value,
                    'metrics': metrics,
                    'ml_generated': True
                }
            )
            
            # Add to alert history
            self.alert_history.append({
                'alert': alert,
                'rule': rule,
                'timestamp': timestamp
            })
            
            # Queue notifications
            await self._queue_notifications(alert, rule)
            
            self.logger.warning(f"ML Alert triggered: {rule.name} - {message}")
            
        except Exception as e:
            self.logger.error(f"Error triggering ML alert for rule {rule.rule_id}: {e}")
    
    async def _queue_notifications(self, alert: Alert, rule: MLAlertRule) -> None:
        """Queue notifications for an alert."""
        for channel in rule.notification_channels:
            if channel in self.notification_configs:
                config = self.notification_configs[channel]
                if config.enabled:
                    notification = {
                        'alert': alert,
                        'rule': rule,
                        'channel': channel,
                        'config': config,
                        'timestamp': time.time()
                    }
                    
                    try:
                        await self.notification_queue.put(notification)
                    except asyncio.QueueFull:
                        self.logger.warning(f"Notification queue full for {channel.value}")
    
    async def _notification_loop(self) -> None:
        """Background task for processing notifications."""
        while True:
            try:
                # Wait for notification
                notification = await self.notification_queue.get()
                
                # Send notification
                await self._send_notification(notification)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Notification loop error: {e}")
    
    async def _send_notification(self, notification: Dict[str, Any]) -> None:
        """Send a notification through the specified channel."""
        try:
            channel = notification['channel']
            handler = self.notification_handlers.get(channel)
            
            if handler:
                if asyncio.iscoroutinefunction(handler):
                    await handler(notification)
                else:
                    handler(notification)
            else:
                self.logger.warning(f"No handler for notification channel: {channel.value}")
                
        except Exception as e:
            self.logger.error(f"Error sending notification: {e}")
    
    async def _correlation_loop(self) -> None:
        """Background task for alert correlation analysis."""
        while True:
            try:
                await asyncio.sleep(60)  # Analyze correlations every minute
                
                # Analyze recent alerts for correlations
                await self._analyze_alert_correlations()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Correlation loop error: {e}")
    
    async def _analyze_alert_correlations(self) -> None:
        """Analyze recent alerts for correlations."""
        try:
            # Get recent alerts (last 10 minutes)
            cutoff_time = time.time() - 600
            recent_alerts = [
                entry for entry in self.alert_history 
                if entry['timestamp'] >= cutoff_time
            ]
            
            if len(recent_alerts) < 2:
                return
            
            # Simple correlation: alerts from same component or related metrics
            component_groups = defaultdict(list)
            for entry in recent_alerts:
                alert = entry['alert']
                component_groups[alert.component_id].append(entry)
            
            # Create correlations for components with multiple alerts
            for component_id, alerts in component_groups.items():
                if len(alerts) >= 2:
                    correlation_id = f"corr_{component_id}_{int(time.time())}"
                    
                    correlation = AlertCorrelation(
                        correlation_id=correlation_id,
                        related_alerts=[entry['alert'].alert_id for entry in alerts],
                        root_cause_alert=alerts[0]['alert'].alert_id,  # First alert as root cause
                        correlation_score=0.8,  # Simplified scoring
                        created_time=time.time()
                    )
                    
                    self.active_correlations[correlation_id] = correlation
                    self.logger.info(f"Created alert correlation: {correlation_id}")
            
        except Exception as e:
            self.logger.error(f"Error analyzing alert correlations: {e}")
    
    def _handle_system_alert(self, alert: Alert) -> None:
        """Handle alerts from the system monitor."""
        try:
            # Check if alert should be suppressed
            if alert.alert_id in self.suppressed_alerts:
                self.logger.info(f"Alert suppressed: {alert.alert_id}")
                return
            
            # Add to history for correlation analysis
            self.alert_history.append({
                'alert': alert,
                'rule': None,  # System alert, not ML rule
                'timestamp': alert.timestamp
            })
            
            # Queue notifications for system alerts (if configured)
            # This would be based on system alert notification rules
            
        except Exception as e:
            self.logger.error(f"Error handling system alert: {e}")
    
    def _setup_default_handlers(self) -> None:
        """Setup default notification handlers."""
        # Console handler
        def console_handler(notification: Dict[str, Any]) -> None:
            alert = notification['alert']
            rule = notification.get('rule')
            
            rule_name = rule.name if rule else "System Alert"
            self.logger.warning(f"ALERT [{alert.severity.value.upper()}] {rule_name}: {alert.message}")
        
        self.notification_handlers[NotificationChannel.CONSOLE] = console_handler
        
        # Email handler
        async def email_handler(notification: Dict[str, Any]) -> None:
            await self._send_email_notification(notification)
        
        self.notification_handlers[NotificationChannel.EMAIL] = email_handler
        
        # Webhook handler
        async def webhook_handler(notification: Dict[str, Any]) -> None:
            await self._send_webhook_notification(notification)
        
        self.notification_handlers[NotificationChannel.WEBHOOK] = webhook_handler
    
    async def _send_email_notification(self, notification: Dict[str, Any]) -> None:
        """Send email notification."""
        try:
            config = notification['config']
            alert = notification['alert']
            rule = notification.get('rule')
            
            if not config.email_recipients or not config.smtp_server:
                return
            
            # Create email message
            msg = MimeMultipart()
            msg['From'] = config.smtp_username
            msg['To'] = ', '.join(config.email_recipients)
            msg['Subject'] = f"ObsidianOS Alert: {alert.severity.value.upper()} - {alert.component_id}"
            
            # Email body
            body = f"""
ObsidianOS Alert Notification

Alert ID: {alert.alert_id}
Severity: {alert.severity.value.upper()}
Component: {alert.component_id}
Metric: {alert.metric_name}
Message: {alert.message}
Time: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(alert.timestamp))}

Rule: {rule.name if rule else 'System Alert'}
Description: {rule.description if rule else 'Generated by system monitor'}

Metadata: {json.dumps(alert.metadata, indent=2)}
            """
            
            msg.attach(MimeText(body, 'plain'))
            
            # Send email
            server = smtplib.SMTP(config.smtp_server, config.smtp_port)
            server.starttls()
            if config.smtp_username and config.smtp_password:
                server.login(config.smtp_username, config.smtp_password)
            
            server.send_message(msg)
            server.quit()
            
            self.logger.info(f"Email notification sent for alert {alert.alert_id}")
            
        except Exception as e:
            self.logger.error(f"Failed to send email notification: {e}")
    
    async def _send_webhook_notification(self, notification: Dict[str, Any]) -> None:
        """Send webhook notification."""
        try:
            import aiohttp
            
            config = notification['config']
            alert = notification['alert']
            rule = notification.get('rule')
            
            if not config.webhook_url:
                return
            
            # Prepare webhook payload
            payload = {
                'alert_id': alert.alert_id,
                'severity': alert.severity.value,
                'component': alert.component_id,
                'metric': alert.metric_name,
                'message': alert.message,
                'timestamp': alert.timestamp,
                'rule_name': rule.name if rule else 'System Alert',
                'metadata': alert.metadata
            }
            
            # Send webhook
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    config.webhook_url,
                    json=payload,
                    headers=config.webhook_headers
                ) as response:
                    if response.status == 200:
                        self.logger.info(f"Webhook notification sent for alert {alert.alert_id}")
                    else:
                        self.logger.error(f"Webhook notification failed: {response.status}")
            
        except Exception as e:
            self.logger.error(f"Failed to send webhook notification: {e}")
    
    def _setup_default_ml_rules(self) -> None:
        """Setup default ML-based alert rules."""
        default_rules = [
            MLAlertRule(
                rule_id="health_anomaly_detection",
                name="Component Health Anomaly",
                description="Detects unusual patterns in component health scores",
                condition_type=AlertCondition.ANOMALY,
                metric_patterns=["*.health_score"],
                severity=AlertSeverity.WARNING,
                anomaly_threshold=2.5,
                notification_channels=[NotificationChannel.CONSOLE]
            ),
            MLAlertRule(
                rule_id="error_trend_detection",
                name="Error Rate Trend Analysis",
                description="Detects increasing error rate trends",
                condition_type=AlertCondition.TREND,
                metric_patterns=["*.error_count"],
                severity=AlertSeverity.ERROR,
                trend_window_minutes=15,
                notification_channels=[NotificationChannel.CONSOLE]
            ),
            MLAlertRule(
                rule_id="performance_correlation",
                name="Performance Correlation Anomaly",
                description="Detects unusual correlations in performance metrics",
                condition_type=AlertCondition.CORRELATION,
                metric_patterns=["*.response_time", "*.health_score"],
                severity=AlertSeverity.WARNING,
                correlation_threshold=0.7,
                notification_channels=[NotificationChannel.CONSOLE]
            )
        ]
        
        for rule in default_rules:
            self.add_ml_rule(rule)
    
    def get_alert_statistics(self) -> Dict[str, Any]:
        """Get alerting system statistics."""
        return {
            'ml_rules_count': len(self.ml_rules),
            'active_correlations': len(self.active_correlations),
            'suppressed_alerts': len(self.suppressed_alerts),
            'notification_channels': len(self.notification_configs),
            'alert_history_size': len(self.alert_history),
            'notification_queue_size': self.notification_queue.qsize()
        }


# Global intelligent alert manager instance
_intelligent_alert_manager: Optional[IntelligentAlertManager] = None


def get_intelligent_alert_manager(system_monitor: Optional[SystemMonitor] = None) -> IntelligentAlertManager:
    """Get the global intelligent alert manager instance."""
    global _intelligent_alert_manager
    if _intelligent_alert_manager is None:
        if system_monitor is None:
            from obsidian_os.utils.system_monitor import get_system_monitor
            system_monitor = get_system_monitor()
        _intelligent_alert_manager = IntelligentAlertManager(system_monitor)
    return _intelligent_alert_manager