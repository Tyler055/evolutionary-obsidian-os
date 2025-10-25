"""
Advanced monitoring and alerting system for ObsidianOS.

This module provides comprehensive monitoring capabilities including:
- Prometheus metrics collection and export
- Grafana dashboard integration
- Distributed tracing for request flow analysis
- Automated anomaly detection for security and performance issues
- Intelligent alerting with machine learning-based rules
"""

from .prometheus_exporter import PrometheusExporter
from .grafana_integration import GrafanaDashboardManager
from .intelligent_alerting import IntelligentAlertManager, MLAlertRule, AlertCondition, NotificationChannel

# Optional imports (may not be available in all environments)
try:
    from .distributed_tracing import DistributedTracer, TraceContext
except ImportError:
    DistributedTracer = None
    TraceContext = None

try:
    from .anomaly_detector import AnomalyDetector, AnomalyType
except ImportError:
    AnomalyDetector = None
    AnomalyType = None

__all__ = [
    'PrometheusExporter',
    'GrafanaDashboardManager', 
    'IntelligentAlertManager',
    'MLAlertRule',
    'AlertCondition',
    'NotificationChannel'
]

# Add optional exports if available
if DistributedTracer:
    __all__.extend(['DistributedTracer', 'TraceContext'])

if AnomalyDetector:
    __all__.extend(['AnomalyDetector', 'AnomalyType'])