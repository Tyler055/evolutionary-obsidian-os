"""
System Health Dashboard for ObsidianOS Governance and Compliance.

Provides real-time monitoring dashboard for system health, performance metrics,
compliance status, and audit events with alerting and reporting capabilities.
"""

import asyncio
import time
import json
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import statistics

from obsidian_os.security.audit_portal import SecureAuditPortal, AuditScope, AccessLevel
from obsidian_os.security.governance_compliance import GovernanceComplianceSystem, ComplianceFramework
from obsidian_os.utils.logging import get_component_logger


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class DashboardWidget(Enum):
    """Available dashboard widgets."""
    SYSTEM_OVERVIEW = "system_overview"
    COMPLIANCE_STATUS = "compliance_status"
    SECURITY_EVENTS = "security_events"
    PERFORMANCE_METRICS = "performance_metrics"
    AUDIT_TRAIL = "audit_trail"
    TAINT_MONITORING = "taint_monitoring"
    EVOLUTION_TRACKING = "evolution_tracking"
    ALERT_CENTER = "alert_center"


@dataclass
class Alert:
    """Represents a system alert."""
    alert_id: str
    timestamp: float
    severity: AlertSeverity
    title: str
    description: str
    source_component: Optional[str] = None
    
    # Alert metadata
    category: str = "general"
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[float] = None
    
    # Resolution
    resolved: bool = False
    resolved_by: Optional[str] = None
    resolved_at: Optional[float] = None
    resolution_notes: Optional[str] = None
    
    # Additional data
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DashboardMetrics:
    """Dashboard metrics snapshot."""
    timestamp: float
    
    # System health
    system_uptime: float
    active_components: int
    total_components: int
    
    # Performance
    cpu_usage: float
    memory_usage: float
    network_throughput: float
    
    # Security
    security_events_count: int
    high_risk_events_count: int
    taint_events_count: int
    
    # Compliance
    compliance_score: float
    active_violations: int
    
    # Audit
    audit_events_count: int
    failed_integrity_checks: int


class GovernanceDashboard:
    """
    Comprehensive system health dashboard for governance and compliance monitoring.
    
    Provides real-time monitoring, alerting, and reporting capabilities for
    system administrators and compliance officers.
    """
    
    def __init__(self, 
                 audit_portal: SecureAuditPortal,
                 governance_system: GovernanceComplianceSystem):
        """
        Initialize the governance dashboard.
        
        Args:
            audit_portal: Secure audit portal instance
            governance_system: Governance and compliance system
        """
        self.logger = get_component_logger("governance_dashboard")
        self.audit_portal = audit_portal
        self.governance_system = governance_system
        
        # Dashboard state
        self.is_running = False
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        
        # Metrics and monitoring
        self.metrics_history: deque = deque(maxlen=1440)  # 24 hours at 1-minute intervals
        self.alerts: deque = deque(maxlen=1000)
        self.alert_rules: List[Dict[str, Any]] = []
        
        # Dashboard configuration
        self.config = {
            'refresh_interval': 30,  # seconds
            'metrics_retention_hours': 24,
            'alert_retention_hours': 168,  # 1 week
            'auto_acknowledge_info_alerts': True
        }
        
        # Widget configurations
        self.widget_configs: Dict[DashboardWidget, Dict[str, Any]] = {
            DashboardWidget.SYSTEM_OVERVIEW: {
                'enabled': True,
                'refresh_rate': 30,
                'show_components': True,
                'show_uptime': True
            },
            DashboardWidget.COMPLIANCE_STATUS: {
                'enabled': True,
                'refresh_rate': 300,  # 5 minutes
                'frameworks': [ComplianceFramework.GDPR, ComplianceFramework.AI_ETHICS]
            },
            DashboardWidget.SECURITY_EVENTS: {
                'enabled': True,
                'refresh_rate': 60,
                'max_events': 50,
                'severity_filter': ['high', 'critical']
            }
        }
        
        # Statistics
        self.stats = {
            'dashboard_sessions': 0,
            'alerts_generated': 0,
            'alerts_acknowledged': 0,
            'reports_generated': 0,
            'widgets_rendered': 0
        }
        
        # Initialize alert rules
        self._initialize_alert_rules()
    
    def _initialize_alert_rules(self) -> None:
        """Initialize default alert rules."""
        self.alert_rules = [
            {
                'rule_id': 'high_taint_level',
                'name': 'High Taint Level Detected',
                'condition': lambda metrics: any(
                    event.get('taint_level', 0) > 0.8 
                    for event in metrics.get('recent_taint_events', [])
                ),
                'severity': AlertSeverity.ERROR,
                'category': 'security',
                'cooldown': 300  # 5 minutes
            },
            {
                'rule_id': 'compliance_violation',
                'name': 'Compliance Violation Detected',
                'condition': lambda metrics: metrics.get('active_violations', 0) > 0,
                'severity': AlertSeverity.WARNING,
                'category': 'compliance',
                'cooldown': 600  # 10 minutes
            },
            {
                'rule_id': 'system_performance_degradation',
                'name': 'System Performance Degradation',
                'condition': lambda metrics: (
                    metrics.get('cpu_usage', 0) > 90 or 
                    metrics.get('memory_usage', 0) > 95
                ),
                'severity': AlertSeverity.WARNING,
                'category': 'performance',
                'cooldown': 180  # 3 minutes
            }
        ]
        
        self.logger.info(f"Initialized {len(self.alert_rules)} alert rules")
    
    async def start_dashboard(self) -> None:
        """Start the governance dashboard service."""
        if self.is_running:
            return
        
        self.is_running = True
        
        # Start background tasks
        asyncio.create_task(self._metrics_collection_task())
        asyncio.create_task(self._alert_monitoring_task())
        asyncio.create_task(self._session_cleanup_task())
        
        self.logger.info("Governance dashboard started")
    
    async def stop_dashboard(self) -> None:
        """Stop the governance dashboard service."""
        if not self.is_running:
            return
        
        self.is_running = False
        
        # Clear active sessions
        self.active_sessions.clear()
        
        self.logger.info("Governance dashboard stopped")
    
    async def create_dashboard_session(self, 
                                     user_id: str, 
                                     session_token: str,
                                     widgets: List[DashboardWidget] = None) -> str:
        """
        Create a new dashboard session.
        
        Args:
            user_id: User ID from audit portal
            session_token: Valid session token
            widgets: Optional list of widgets to enable
            
        Returns:
            Dashboard session ID
        """
        try:
            # Validate user session with audit portal
            if session_token not in self.audit_portal.active_sessions:
                raise ValueError("Invalid session token")
            
            # Create dashboard session
            dashboard_session_id = f"dash_{int(time.time())}_{user_id[:8]}"
            
            session_data = {
                'session_id': dashboard_session_id,
                'user_id': user_id,
                'audit_session_token': session_token,
                'created_at': time.time(),
                'last_activity': time.time(),
                'enabled_widgets': widgets or list(DashboardWidget),
                'widget_data': {},
                'alert_subscriptions': [],
                'custom_filters': {}
            }
            
            self.active_sessions[dashboard_session_id] = session_data
            self.stats['dashboard_sessions'] += 1
            
            self.logger.info(f"Created dashboard session {dashboard_session_id} for user {user_id}")
            return dashboard_session_id
            
        except Exception as e:
            self.logger.error(f"Failed to create dashboard session: {e}")
            raise
    
    async def get_dashboard_data(self, 
                               session_id: str, 
                               widgets: List[DashboardWidget] = None) -> Dict[str, Any]:
        """
        Get dashboard data for a session.
        
        Args:
            session_id: Dashboard session ID
            widgets: Optional list of specific widgets to get data for
            
        Returns:
            Dashboard data
        """
        try:
            if session_id not in self.active_sessions:
                raise ValueError("Invalid session ID")
            
            session = self.active_sessions[session_id]
            session['last_activity'] = time.time()
            
            # Get widgets to render
            widgets_to_render = widgets or session['enabled_widgets']
            
            dashboard_data = {
                'session_id': session_id,
                'timestamp': time.time(),
                'widgets': {},
                'alerts': await self._get_recent_alerts(session_id),
                'system_status': await self._get_system_status()
            }
            
            # Render each widget
            for widget in widgets_to_render:
                if widget in session['enabled_widgets']:
                    widget_data = await self._render_widget(widget, session)
                    dashboard_data['widgets'][widget.value] = widget_data
                    self.stats['widgets_rendered'] += 1
            
            return dashboard_data
            
        except Exception as e:
            self.logger.error(f"Failed to get dashboard data: {e}")
            return {}
    
    async def _render_widget(self, 
                           widget: DashboardWidget, 
                           session: Dict[str, Any]) -> Dict[str, Any]:
        """Render data for a specific widget."""
        try:
            widget_config = self.widget_configs.get(widget, {})
            
            if widget == DashboardWidget.SYSTEM_OVERVIEW:
                return await self._render_system_overview(widget_config)
            elif widget == DashboardWidget.COMPLIANCE_STATUS:
                return await self._render_compliance_status(widget_config)
            elif widget == DashboardWidget.SECURITY_EVENTS:
                return await self._render_security_events(widget_config, session)
            elif widget == DashboardWidget.PERFORMANCE_METRICS:
                return await self._render_performance_metrics(widget_config)
            elif widget == DashboardWidget.AUDIT_TRAIL:
                return await self._render_audit_trail(widget_config, session)
            elif widget == DashboardWidget.TAINT_MONITORING:
                return await self._render_taint_monitoring(widget_config)
            elif widget == DashboardWidget.EVOLUTION_TRACKING:
                return await self._render_evolution_tracking(widget_config)
            elif widget == DashboardWidget.ALERT_CENTER:
                return await self._render_alert_center(widget_config, session)
            else:
                return {'error': f'Unknown widget: {widget.value}'}
                
        except Exception as e:
            self.logger.error(f"Widget rendering failed for {widget.value}: {e}")
            return {'error': str(e)}
    
    async def _render_system_overview(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Render system overview widget."""
        try:
            # Get latest metrics
            latest_metrics = self.metrics_history[-1] if self.metrics_history else None
            
            if not latest_metrics:
                return {'status': 'no_data'}
            
            # Get system status from governance system
            gov_status = self.governance_system.get_system_status()
            audit_status = self.audit_portal.get_portal_status()
            
            return {
                'timestamp': latest_metrics.timestamp,
                'system_health': {
                    'uptime': latest_metrics.system_uptime,
                    'active_components': latest_metrics.active_components,
                    'total_components': latest_metrics.total_components,
                    'health_score': self._calculate_health_score(latest_metrics)
                },
                'governance_status': {
                    'is_running': gov_status['is_running'],
                    'compliance_assessments': gov_status['statistics']['compliance_assessments'],
                    'audit_events': gov_status['statistics']['audit_events_processed']
                },
                'audit_portal_status': {
                    'is_running': audit_status['is_running'],
                    'active_users': audit_status['active_users'],
                    'total_queries': audit_status['statistics']['queries_executed']
                }
            }
            
        except Exception as e:
            self.logger.error(f"System overview rendering failed: {e}")
            return {'error': str(e)}
    
    async def _render_compliance_status(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Render compliance status widget."""
        try:
            frameworks = config.get('frameworks', [ComplianceFramework.GDPR, ComplianceFramework.AI_ETHICS])
            
            compliance_data = {
                'timestamp': time.time(),
                'frameworks': {},
                'overall_score': 0.0,
                'active_violations': 0,
                'recent_assessments': 0
            }
            
            total_score = 0.0
            framework_count = 0
            
            for framework in frameworks:
                # Get recent assessments for this framework
                recent_assessments = [
                    a for a in self.governance_system.compliance_assessments
                    if a.framework == framework and time.time() - a.timestamp < 86400  # Last 24 hours
                ]
                
                if recent_assessments:
                    latest_assessment = max(recent_assessments, key=lambda a: a.timestamp)
                    
                    compliance_data['frameworks'][framework.value] = {
                        'status': latest_assessment.overall_status.value,
                        'score': latest_assessment.compliance_score,
                        'violations': latest_assessment.rules_failed,
                        'last_assessment': latest_assessment.timestamp
                    }
                    
                    total_score += latest_assessment.compliance_score
                    framework_count += 1
                    compliance_data['active_violations'] += latest_assessment.rules_failed
                else:
                    compliance_data['frameworks'][framework.value] = {
                        'status': 'unknown',
                        'score': 0.0,
                        'violations': 0,
                        'last_assessment': None
                    }
            
            if framework_count > 0:
                compliance_data['overall_score'] = total_score / framework_count
            
            compliance_data['recent_assessments'] = len([
                a for a in self.governance_system.compliance_assessments
                if time.time() - a.timestamp < 86400
            ])
            
            return compliance_data
            
        except Exception as e:
            self.logger.error(f"Compliance status rendering failed: {e}")
            return {'error': str(e)}
    
    async def _render_security_events(self, 
                                    config: Dict[str, Any], 
                                    session: Dict[str, Any]) -> Dict[str, Any]:
        """Render security events widget."""
        try:
            max_events = config.get('max_events', 50)
            severity_filter = config.get('severity_filter', ['high', 'critical'])
            
            # Query security events from audit portal
            query_results = await self.audit_portal.execute_query(
                session['audit_session_token'],
                AuditScope.SECURITY_INCIDENTS,
                filters={'risk_level': severity_filter},
                limit=max_events
            )
            
            if not query_results:
                return {'status': 'no_data'}
            
            events = query_results.get('data', [])
            
            # Analyze events
            event_analysis = {
                'total_events': len(events),
                'by_severity': defaultdict(int),
                'by_component': defaultdict(int),
                'recent_events': events[:10],  # Last 10 events
                'trend': self._calculate_security_trend(events)
            }
            
            for event in events:
                event_analysis['by_severity'][event.get('risk_level', 'unknown')] += 1
                if event.get('component_id'):
                    event_analysis['by_component'][str(event['component_id'])] += 1
            
            return {
                'timestamp': time.time(),
                'events': dict(event_analysis['by_severity']),
                'components': dict(event_analysis['by_component']),
                'recent_events': event_analysis['recent_events'],
                'trend': event_analysis['trend'],
                'total_count': event_analysis['total_events']
            }
            
        except Exception as e:
            self.logger.error(f"Security events rendering failed: {e}")
            return {'error': str(e)}
    
    async def _render_performance_metrics(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Render performance metrics widget."""
        try:
            if not self.metrics_history:
                return {'status': 'no_data'}
            
            # Get recent metrics (last hour)
            recent_metrics = [
                m for m in self.metrics_history
                if time.time() - m.timestamp < 3600
            ]
            
            if not recent_metrics:
                return {'status': 'no_recent_data'}
            
            latest_metrics = recent_metrics[-1]
            
            performance_data = {
                'timestamp': time.time(),
                'current': {
                    'cpu_usage': latest_metrics.cpu_usage,
                    'memory_usage': latest_metrics.memory_usage,
                    'network_throughput': latest_metrics.network_throughput
                },
                'averages': {
                    'cpu_usage': statistics.mean([m.cpu_usage for m in recent_metrics]),
                    'memory_usage': statistics.mean([m.memory_usage for m in recent_metrics]),
                    'network_throughput': statistics.mean([m.network_throughput for m in recent_metrics])
                }
            }
            
            return performance_data
            
        except Exception as e:
            self.logger.error(f"Performance metrics rendering failed: {e}")
            return {'error': str(e)}
    
    async def _render_audit_trail(self, 
                                config: Dict[str, Any], 
                                session: Dict[str, Any]) -> Dict[str, Any]:
        """Render audit trail widget."""
        try:
            # Query recent audit events
            query_results = await self.audit_portal.execute_query(
                session['audit_session_token'],
                AuditScope.SYSTEM_EVENTS,
                limit=100
            )
            
            if not query_results:
                return {'status': 'no_data'}
            
            events = query_results.get('data', [])
            
            # Analyze audit trail
            audit_analysis = {
                'total_events': len(events),
                'by_type': defaultdict(int),
                'by_risk_level': defaultdict(int),
                'recent_events': events[:20]  # Last 20 events
            }
            
            for event in events:
                audit_analysis['by_type'][event.get('event_type', 'unknown')] += 1
                audit_analysis['by_risk_level'][event.get('risk_level', 'unknown')] += 1
            
            return {
                'timestamp': time.time(),
                'event_types': dict(audit_analysis['by_type']),
                'risk_levels': dict(audit_analysis['by_risk_level']),
                'recent_events': audit_analysis['recent_events'],
                'total_count': audit_analysis['total_events']
            }
            
        except Exception as e:
            self.logger.error(f"Audit trail rendering failed: {e}")
            return {'error': str(e)}
    
    async def _render_taint_monitoring(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Render taint monitoring widget."""
        try:
            # Get taint events from audit portal
            taint_events = list(self.audit_portal.taint_events)
            
            if not taint_events:
                return {'status': 'no_data'}
            
            # Analyze taint events
            taint_analysis = {
                'total_events': len(taint_events),
                'by_component': defaultdict(int),
                'by_taint_level': defaultdict(int),
                'by_status': defaultdict(int),
                'high_taint_components': [],
                'recent_events': []
            }
            
            for event in taint_events:
                taint_analysis['by_component'][str(event.component_id)] += 1
                
                # Categorize taint level
                if event.taint_level >= 0.8:
                    taint_analysis['by_taint_level']['critical'] += 1
                    taint_analysis['high_taint_components'].append({
                        'component_id': event.component_id,
                        'taint_level': event.taint_level,
                        'timestamp': event.timestamp
                    })
                elif event.taint_level >= 0.6:
                    taint_analysis['by_taint_level']['high'] += 1
                elif event.taint_level >= 0.4:
                    taint_analysis['by_taint_level']['medium'] += 1
                else:
                    taint_analysis['by_taint_level']['low'] += 1
                
                taint_analysis['by_status'][event.resolution_status] += 1
                
                # Add to recent events if within last 24 hours
                if time.time() - event.timestamp < 86400:
                    taint_analysis['recent_events'].append({
                        'event_id': event.event_id,
                        'component_id': event.component_id,
                        'taint_level': event.taint_level,
                        'taint_source': event.taint_source,
                        'timestamp': event.timestamp,
                        'status': event.resolution_status
                    })
            
            # Sort recent events by timestamp
            taint_analysis['recent_events'].sort(key=lambda x: x['timestamp'], reverse=True)
            taint_analysis['recent_events'] = taint_analysis['recent_events'][:10]
            
            return {
                'timestamp': time.time(),
                'taint_levels': dict(taint_analysis['by_taint_level']),
                'component_distribution': dict(taint_analysis['by_component']),
                'status_distribution': dict(taint_analysis['by_status']),
                'high_taint_components': taint_analysis['high_taint_components'][:5],
                'recent_events': taint_analysis['recent_events'],
                'total_count': taint_analysis['total_events']
            }
            
        except Exception as e:
            self.logger.error(f"Taint monitoring rendering failed: {e}")
            return {'error': str(e)}
    
    async def _render_evolution_tracking(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Render evolution tracking widget."""
        try:
            # Get evolution steps from audit portal
            evolution_steps = list(self.audit_portal.evolution_steps)
            
            if not evolution_steps:
                return {'status': 'no_data'}
            
            # Analyze evolution steps
            evolution_analysis = {
                'total_steps': len(evolution_steps),
                'by_type': defaultdict(int),
                'by_status': defaultdict(int),
                'by_component': defaultdict(int),
                'recent_steps': [],
                'pending_approvals': []
            }
            
            for step in evolution_steps:
                evolution_analysis['by_type'][step.evolution_type] += 1
                evolution_analysis['by_status'][step.approval_status] += 1
                evolution_analysis['by_component'][str(step.component_affected)] += 1
                
                # Add to recent steps if within last 7 days
                if time.time() - step.timestamp < 604800:  # 7 days
                    evolution_analysis['recent_steps'].append({
                        'step_id': step.step_id,
                        'evolution_type': step.evolution_type,
                        'component_affected': step.component_affected,
                        'description': step.change_description,
                        'timestamp': step.timestamp,
                        'status': step.approval_status,
                        'rollback_available': step.rollback_available
                    })
                
                # Add to pending approvals
                if step.approval_status == 'pending':
                    evolution_analysis['pending_approvals'].append({
                        'step_id': step.step_id,
                        'evolution_type': step.evolution_type,
                        'component_affected': step.component_affected,
                        'description': step.change_description,
                        'timestamp': step.timestamp
                    })
            
            # Sort by timestamp
            evolution_analysis['recent_steps'].sort(key=lambda x: x['timestamp'], reverse=True)
            evolution_analysis['recent_steps'] = evolution_analysis['recent_steps'][:10]
            
            evolution_analysis['pending_approvals'].sort(key=lambda x: x['timestamp'])
            
            return {
                'timestamp': time.time(),
                'evolution_types': dict(evolution_analysis['by_type']),
                'approval_status': dict(evolution_analysis['by_status']),
                'component_distribution': dict(evolution_analysis['by_component']),
                'recent_steps': evolution_analysis['recent_steps'],
                'pending_approvals': evolution_analysis['pending_approvals'],
                'total_count': evolution_analysis['total_steps']
            }
            
        except Exception as e:
            self.logger.error(f"Evolution tracking rendering failed: {e}")
            return {'error': str(e)}
    
    async def _render_alert_center(self, 
                                 config: Dict[str, Any], 
                                 session: Dict[str, Any]) -> Dict[str, Any]:
        """Render alert center widget."""
        try:
            # Get recent alerts
            recent_alerts = [
                alert for alert in self.alerts
                if time.time() - alert.timestamp < 86400  # Last 24 hours
            ]
            
            alert_analysis = {
                'total_alerts': len(recent_alerts),
                'by_severity': defaultdict(int),
                'by_category': defaultdict(int),
                'unacknowledged': 0,
                'unresolved': 0,
                'recent_alerts': []
            }
            
            for alert in recent_alerts:
                alert_analysis['by_severity'][alert.severity.value] += 1
                alert_analysis['by_category'][alert.category] += 1
                
                if not alert.acknowledged:
                    alert_analysis['unacknowledged'] += 1
                
                if not alert.resolved:
                    alert_analysis['unresolved'] += 1
                
                alert_analysis['recent_alerts'].append({
                    'alert_id': alert.alert_id,
                    'timestamp': alert.timestamp,
                    'severity': alert.severity.value,
                    'title': alert.title,
                    'description': alert.description,
                    'category': alert.category,
                    'acknowledged': alert.acknowledged,
                    'resolved': alert.resolved
                })
            
            # Sort by timestamp (most recent first)
            alert_analysis['recent_alerts'].sort(key=lambda x: x['timestamp'], reverse=True)
            alert_analysis['recent_alerts'] = alert_analysis['recent_alerts'][:20]
            
            return {
                'timestamp': time.time(),
                'severity_distribution': dict(alert_analysis['by_severity']),
                'category_distribution': dict(alert_analysis['by_category']),
                'unacknowledged_count': alert_analysis['unacknowledged'],
                'unresolved_count': alert_analysis['unresolved'],
                'recent_alerts': alert_analysis['recent_alerts'],
                'total_count': alert_analysis['total_alerts']
            }
            
        except Exception as e:
            self.logger.error(f"Alert center rendering failed: {e}")
            return {'error': str(e)}
    
    def _calculate_health_score(self, metrics: DashboardMetrics) -> float:
        """Calculate overall system health score."""
        try:
            # Component health (40% weight)
            component_health = (metrics.active_components / metrics.total_components) if metrics.total_components > 0 else 0
            
            # Performance health (30% weight)
            cpu_health = max(0, (100 - metrics.cpu_usage) / 100)
            memory_health = max(0, (100 - metrics.memory_usage) / 100)
            performance_health = (cpu_health + memory_health) / 2
            
            # Security health (30% weight)
            security_health = max(0, 1 - (metrics.high_risk_events_count / 10))  # Normalize to 0-1
            
            # Calculate weighted score
            health_score = (
                component_health * 0.4 +
                performance_health * 0.3 +
                security_health * 0.3
            )
            
            return min(1.0, max(0.0, health_score))
            
        except Exception as e:
            self.logger.error(f"Health score calculation failed: {e}")
            return 0.0
    
    def _calculate_security_trend(self, events: List[Dict[str, Any]]) -> str:
        """Calculate security trend from events."""
        if len(events) < 10:
            return "insufficient_data"
        
        # Split events into two halves by timestamp
        sorted_events = sorted(events, key=lambda x: x.get('timestamp', 0))
        mid_point = len(sorted_events) // 2
        
        first_half = sorted_events[:mid_point]
        second_half = sorted_events[mid_point:]
        
        # Count high-risk events in each half
        first_high_risk = len([e for e in first_half if e.get('risk_level') in ['high', 'critical']])
        second_high_risk = len([e for e in second_half if e.get('risk_level') in ['high', 'critical']])
        
        if second_high_risk > first_high_risk * 1.2:
            return "deteriorating"
        elif second_high_risk < first_high_risk * 0.8:
            return "improving"
        else:
            return "stable"
    
    async def _get_recent_alerts(self, session_id: str) -> List[Dict[str, Any]]:
        """Get recent alerts for a session."""
        try:
            session = self.active_sessions.get(session_id, {})
            alert_subscriptions = session.get('alert_subscriptions', [])
            
            # Get alerts from last 24 hours
            recent_alerts = [
                alert for alert in self.alerts
                if time.time() - alert.timestamp < 86400
            ]
            
            # Filter by subscriptions if any
            if alert_subscriptions:
                recent_alerts = [
                    alert for alert in recent_alerts
                    if alert.category in alert_subscriptions or alert.severity.value in alert_subscriptions
                ]
            
            # Convert to dict format
            alert_data = []
            for alert in recent_alerts[-10:]:  # Last 10 alerts
                alert_data.append({
                    'alert_id': alert.alert_id,
                    'timestamp': alert.timestamp,
                    'severity': alert.severity.value,
                    'title': alert.title,
                    'description': alert.description,
                    'category': alert.category,
                    'acknowledged': alert.acknowledged,
                    'resolved': alert.resolved
                })
            
            return alert_data
            
        except Exception as e:
            self.logger.error(f"Failed to get recent alerts: {e}")
            return []
    
    async def _get_system_status(self) -> Dict[str, Any]:
        """Get overall system status."""
        try:
            gov_status = self.governance_system.get_system_status()
            audit_status = self.audit_portal.get_portal_status()
            
            return {
                'governance_system': gov_status['is_running'],
                'audit_portal': audit_status['is_running'],
                'dashboard': self.is_running,
                'active_sessions': len(self.active_sessions),
                'recent_alerts': len([a for a in self.alerts if time.time() - a.timestamp < 3600])
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get system status: {e}")
            return {}
    
    async def _metrics_collection_task(self) -> None:
        """Background task to collect system metrics."""
        while self.is_running:
            try:
                # Collect current metrics
                metrics = await self._collect_system_metrics()
                if metrics:
                    self.metrics_history.append(metrics)
                
                # Check alert rules
                await self._check_alert_rules(metrics)
                
                await asyncio.sleep(self.config['refresh_interval'])
                
            except Exception as e:
                self.logger.error(f"Metrics collection error: {e}")
                await asyncio.sleep(60)
    
    async def _collect_system_metrics(self) -> Optional[DashboardMetrics]:
        """Collect current system metrics."""
        try:
            current_time = time.time()
            
            # Get data from governance system
            gov_status = self.governance_system.get_system_status()
            audit_status = self.audit_portal.get_portal_status()
            
            metrics = DashboardMetrics(
                timestamp=current_time,
                system_uptime=current_time - (current_time % 86400),  # Placeholder
                active_components=8,  # Placeholder
                total_components=10,  # Placeholder
                cpu_usage=50.0,  # Placeholder
                memory_usage=60.0,  # Placeholder
                network_throughput=100.0,  # Placeholder
                security_events_count=len([
                    e for e in self.governance_system.audit_events
                    if e.event_type.value == 'security_event' and current_time - e.timestamp < 3600
                ]),
                high_risk_events_count=len([
                    e for e in self.governance_system.audit_events
                    if e.risk_level in ['high', 'critical'] and current_time - e.timestamp < 3600
                ]),
                taint_events_count=len(self.audit_portal.taint_events),
                compliance_score=0.85,  # Placeholder
                active_violations=0,  # Placeholder
                audit_events_count=len(self.governance_system.audit_events),
                failed_integrity_checks=0  # Placeholder
            )
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Metrics collection failed: {e}")
            return None
    
    async def _check_alert_rules(self, metrics: Optional[DashboardMetrics]) -> None:
        """Check alert rules against current metrics."""
        if not metrics:
            return
        
        try:
            # Convert metrics to dict for rule evaluation
            metrics_dict = {
                'cpu_usage': metrics.cpu_usage,
                'memory_usage': metrics.memory_usage,
                'high_risk_events_count': metrics.high_risk_events_count,
                'active_violations': metrics.active_violations,
                'failed_integrity_checks': metrics.failed_integrity_checks,
                'recent_taint_events': [
                    {'taint_level': 0.9} if metrics.taint_events_count > 0 else {}
                ]  # Placeholder
            }
            
            for rule in self.alert_rules:
                try:
                    # Check cooldown
                    rule_id = rule['rule_id']
                    cooldown = rule.get('cooldown', 300)
                    
                    # Check if rule was recently triggered
                    recent_alerts = [
                        a for a in self.alerts
                        if a.source_component == rule_id and time.time() - a.timestamp < cooldown
                    ]
                    
                    if recent_alerts:
                        continue  # Skip due to cooldown
                    
                    # Evaluate rule condition
                    if rule['condition'](metrics_dict):
                        # Create alert
                        alert = Alert(
                            alert_id=f"alert_{int(time.time())}_{rule_id}",
                            timestamp=time.time(),
                            severity=rule['severity'],
                            title=rule['name'],
                            description=f"Alert triggered by rule: {rule_id}",
                            source_component=rule_id,
                            category=rule['category'],
                            details={'rule_id': rule_id, 'metrics': metrics_dict}
                        )
                        
                        self.alerts.append(alert)
                        self.stats['alerts_generated'] += 1
                        
                        self.logger.warning(f"Alert generated: {alert.title} ({alert.severity.value})")
                
                except Exception as e:
                    self.logger.error(f"Alert rule evaluation failed for {rule['rule_id']}: {e}")
            
        except Exception as e:
            self.logger.error(f"Alert rule checking failed: {e}")
    
    async def _alert_monitoring_task(self) -> None:
        """Background task for alert monitoring and notifications."""
        while self.is_running:
            try:
                # Process unacknowledged critical alerts
                critical_alerts = [
                    alert for alert in self.alerts
                    if (alert.severity == AlertSeverity.CRITICAL and 
                        not alert.acknowledged and 
                        time.time() - alert.timestamp < 3600)  # Last hour
                ]
                
                for alert in critical_alerts:
                    # Send notifications (placeholder)
                    await self._send_alert_notification(alert)
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                self.logger.error(f"Alert monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _send_alert_notification(self, alert: Alert) -> None:
        """Send alert notification (placeholder)."""
        # In a real implementation, this would send email/SMS/webhook notifications
        self.logger.warning(f"CRITICAL ALERT: {alert.title} - {alert.description}")
    
    async def _session_cleanup_task(self) -> None:
        """Background task to clean up expired sessions."""
        while self.is_running:
            try:
                current_time = time.time()
                expired_sessions = []
                
                for session_id, session_data in self.active_sessions.items():
                    # Check if session is inactive for more than 1 hour
                    if current_time - session_data['last_activity'] > 3600:
                        expired_sessions.append(session_id)
                
                # Remove expired sessions
                for session_id in expired_sessions:
                    del self.active_sessions[session_id]
                    self.logger.info(f"Cleaned up expired dashboard session: {session_id}")
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Session cleanup error: {e}")
                await asyncio.sleep(60)
    
    def acknowledge_alert(self, alert_id: str, user_id: str, notes: str = "") -> bool:
        """Acknowledge an alert."""
        try:
            for alert in self.alerts:
                if alert.alert_id == alert_id:
                    alert.acknowledged = True
                    alert.acknowledged_by = user_id
                    alert.acknowledged_at = time.time()
                    
                    if notes:
                        alert.details['acknowledgment_notes'] = notes
                    
                    self.stats['alerts_acknowledged'] += 1
                    
                    self.logger.info(f"Alert {alert_id} acknowledged by {user_id}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Alert acknowledgment failed: {e}")
            return False
    
    def resolve_alert(self, alert_id: str, user_id: str, resolution_notes: str = "") -> bool:
        """Resolve an alert."""
        try:
            for alert in self.alerts:
                if alert.alert_id == alert_id:
                    alert.resolved = True
                    alert.resolved_by = user_id
                    alert.resolved_at = time.time()
                    alert.resolution_notes = resolution_notes
                    
                    self.logger.info(f"Alert {alert_id} resolved by {user_id}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Alert resolution failed: {e}")
            return False
    
    def get_dashboard_status(self) -> Dict[str, Any]:
        """Get comprehensive dashboard status."""
        return {
            'is_running': self.is_running,
            'active_sessions': len(self.active_sessions),
            'statistics': self.stats.copy(),
            'metrics_history_size': len(self.metrics_history),
            'alerts_count': len(self.alerts),
            'alert_rules_count': len(self.alert_rules),
            'configuration': self.config.copy()
        }